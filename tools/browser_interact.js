/* Interactive headless Chrome check for the V25 editors.
   Usage: node tools/browser_interact.js path/to/studio.html
   Exercises: add a keyframe, verify patch box + UI, open Motion, load a skeleton and export. */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const file = path.resolve(process.argv[2] || "studio/modules/regular_workspace.html");
const port = 9500 + Math.floor(Math.random() * 300);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-int-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function wsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const l = await (
        await fetch(`http://127.0.0.1:${port}/json/list`)
      ).json();
      const p = l.find((t) => t.type === "page");
      if (p) return p.webSocketDebuggerUrl;
    } catch {}
    await sleep(200);
  }
  throw new Error("no target");
}
(async () => {
  const errors = [];
  try {
    const ws = new WebSocket(await wsUrl());
    await new Promise((res, rej) => {
      ws.onopen = res;
      ws.onerror = rej;
    });
    let id = 0;
    const pending = new Map();
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) {
        pending.get(m.id)(m.result);
        pending.delete(m.id);
      }
      if (m.method === "Runtime.exceptionThrown")
        errors.push("exception: " + (m.params.exceptionDetails.text || ""));
    };
    const send = (method, params = {}) =>
      new Promise((res) => {
        const i = ++id;
        pending.set(i, res);
        ws.send(JSON.stringify({ id: i, method, params }));
      });
    const ev = async (expression) =>
      (await send("Runtime.evaluate", { expression, returnByValue: true }))
        .result.value;
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(3000);

    const out = {};
    // 1) Keyframe editor: add a key on the current frame and read patch box + status.
    out.kfBefore = await ev(
      `(document.getElementById('kfStatus')||{}).textContent||''`,
    );
    await ev(`document.getElementById('kfAdd').click()`);
    await sleep(300);
    out.kfAfter = await ev(
      `(document.getElementById('kfStatus')||{}).textContent||''`,
    );
    out.patchBox = await ev(
      `(document.getElementById('patchBox')||{}).textContent||''`,
    );
    out.kfUndoEnabled = await ev(`!!document.getElementById('kfUndo')`);
    await ev(`document.getElementById('kfUndo').click()`);
    await sleep(200);
    out.kfUndoStatus = await ev(
      `(document.getElementById('kfStatus')||{}).textContent||''`,
    );

    // 2) Motion room: open, load the corrupted demo, confirm the rig panel fills and export works.
    await ev(`document.getElementById('tab-motion').click()`);
    await sleep(500);
    await ev(
      `document.getElementById('skDemo') && document.getElementById('skDemo').click()`,
    );
    await sleep(800);
    out.rigHiddenAfterLoad = await ev(
      `(document.getElementById('rigPanelBody')||{}).hidden`,
    );
    out.rigStatus = await ev(
      `(document.getElementById('rigStatus')||{}).textContent||''`,
    );
    out.rigJointOptions = await ev(
      `Array.from((document.getElementById('rigJoint')||{options:[]}).options).length`,
    );
    // Export gltf: intercept Blob/anchor click by spying.
    out.rigExport = await ev(`(function(){
      var clicks=0; var orig=HTMLAnchorElement.prototype.click;
      HTMLAnchorElement.prototype.click=function(){clicks++;};
      try{ document.getElementById('rigExportGltf').click(); }catch(e){ HTMLAnchorElement.prototype.click=orig; return 'error:'+e.message; }
      var status=(document.getElementById('rigStatus')||{}).textContent||'';
      HTMLAnchorElement.prototype.click=orig;
      return JSON.stringify({clicks:clicks,status:status});
    })()`);

    console.log(
      JSON.stringify({ ok: errors.length === 0, errors, out }, null, 2),
    );
    ws.close();
  } catch (e) {
    console.log(
      JSON.stringify({ ok: false, errors: errors.concat(String(e)) }),
    );
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
