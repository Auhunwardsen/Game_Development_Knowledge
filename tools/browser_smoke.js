/* Headless Chrome smoke test for the generated studio (V25+).
   Usage: node tools/browser_smoke.js path/to/studio.html [--interact]
   Loads the page, collects console/page errors, reports DOM state, and with --interact
   exercises the keyframe editor (add a key) and the rig panel in the live DOM. */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");

const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const file = path.resolve(process.argv[2] || "Game_Knowledge_Studio_V25.html");
const interact = process.argv.includes("--interact");
const port = 9333 + Math.floor(Math.random() * 400);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-chrome-"));

const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    "--disable-extensions",
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function getWs() {
  for (let i = 0; i < 60; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      const list = await r.json();
      const page = list.find((t) => t.type === "page");
      if (page) return page.webSocketDebuggerUrl;
    } catch {}
    await sleep(200);
  }
  throw new Error("Chrome did not expose a debugging target");
}

(async () => {
  const errors = [];
  try {
    const ws = new WebSocket(await getWs());
    await new Promise((res, rej) => {
      ws.onopen = res;
      ws.onerror = rej;
    });
    let id = 0;
    const pending = new Map();
    ws.onmessage = (ev) => {
      const msg = JSON.parse(ev.data);
      if (msg.id && pending.has(msg.id)) {
        pending.get(msg.id)(msg.result);
        pending.delete(msg.id);
      }
      if (msg.method === "Runtime.exceptionThrown")
        errors.push("exception: " + (msg.params.exceptionDetails.text || ""));
      if (
        msg.method === "Runtime.consoleAPICalled" &&
        msg.params.type === "error"
      ) {
        errors.push(
          "console.error: " +
            msg.params.args
              .map((a) => a.value || a.description || "")
              .join(" "),
        );
      }
    };
    const send = (method, params = {}) =>
      new Promise((res) => {
        const i = ++id;
        pending.set(i, res);
        ws.send(JSON.stringify({ id: i, method, params }));
      });
    const evalJs = async (expression) => {
      const r = await send("Runtime.evaluate", {
        expression,
        returnByValue: true,
      });
      return r.result && r.result.value;
    };
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(3500);
    const state = JSON.parse(
      await evalJs(`JSON.stringify({
      rooms: Array.from(document.querySelectorAll('.room')).map(r=>r.id),
      tabs: document.querySelectorAll('.tab').length,
      kfTracks: document.querySelectorAll('#kfTracks .kf-track').length,
      kfPill: (document.getElementById('kfPills')||{}).textContent||'',
      animClip: (document.getElementById('animClipName')||{}).textContent||'',
      wsRooms: Array.from(document.querySelectorAll('.room.ws-room')).map(r=>r.id),
      hasKeyframes: typeof GDKKeyframes !== 'undefined',
      hasRigEdit: typeof GDKRigEdit !== 'undefined',
      hasSources: typeof GDKAssetSources !== 'undefined',
      hasShell: typeof GDKWorkspaceShell !== 'undefined'
    })`),
    );
    let action = null;
    if (interact) {
      action = JSON.parse(
        await evalJs(`(function(){
        var before = (document.getElementById('kfStatus')||{}).textContent||'';
        var add = document.getElementById('kfAdd'); if (add) add.click();
        return JSON.stringify({before: before, after: (document.getElementById('kfStatus')||{}).textContent||'',
          keys: (window.STUDIO && STUDIO.clips && STUDIO.clips[0] && STUDIO.clips[0].keys) ? Object.keys(STUDIO.clips[0].keys).length : -1,
          patch: Object.keys((window.PATCH && PATCH.keyframes) || {}).length});
      })()`),
      );
      await sleep(400);
      // switch to Motion and confirm the rig panel is wired (hidden until a clip is loaded)
      await evalJs(`document.getElementById('tab-motion').click()`);
      await sleep(600);
      action.motion = JSON.parse(
        await evalJs(
          `JSON.stringify({rigStatus: (document.getElementById('rigStatus')||{}).textContent||'', rigHidden: (document.getElementById('rigPanelBody')||{}).hidden})`,
        ),
      );
    }
    console.log(
      JSON.stringify(
        { ok: errors.length === 0, errors, state, action },
        null,
        2,
      ),
    );
    ws.close();
  } catch (e) {
    console.log(
      JSON.stringify(
        { ok: false, errors: errors.concat(String(e)), state: null },
        null,
        2,
      ),
    );
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
