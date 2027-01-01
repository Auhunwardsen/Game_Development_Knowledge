/* Check the patch box after adding a keyframe (V25 keyframe -> patch fold). */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const file = path.resolve(process.argv[2] || "studio/modules/regular_workspace.html");
const port = 9900 + Math.floor(Math.random() * 80);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-pc-"));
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
    };
    const send = (method, params = {}) =>
      new Promise((res) => {
        const i = ++id;
        pending.set(i, res);
        ws.send(JSON.stringify({ id: i, method, params }));
      });
    const ev = async (e) =>
      (await send("Runtime.evaluate", { expression: e, returnByValue: true }))
        .result.value;
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(3000);
    await ev(`document.getElementById('kfAdd').click()`);
    await sleep(400);
    console.log(
      JSON.stringify(
        {
          patchBox: await ev(
            `(document.getElementById('patchBox')||{}).textContent||''`,
          ),
          count: await ev(
            `(document.getElementById('patchCount')||{}).textContent||''`,
          ),
        },
        null,
        2,
      ),
    );
    ws.close();
  } catch (e) {
    console.log("ERR", String(e));
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
