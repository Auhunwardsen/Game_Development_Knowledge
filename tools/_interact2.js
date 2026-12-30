const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const file = path.resolve(process.argv[2] || "Game_Knowledge_Studio_V25.html");
const port = 9800 + Math.floor(Math.random() * 150);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-int2-"));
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
    const ev = async (expression) =>
      (await send("Runtime.evaluate", { expression, returnByValue: true }))
        .result.value;
    await send("Runtime.enable");
    await send("Page.enable");
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(3000);
    await ev(`document.getElementById('tab-motion').click()`);
    await sleep(400);
    await ev(
      `document.getElementById('skDemo') && document.getElementById('skDemo').click()`,
    );
    await sleep(600);
    const out = {};
    out.disabledBefore = await ev(
      `document.getElementById('rigExportGltf').disabled`,
    );
    await ev(`document.getElementById('rigRepair').click()`);
    await sleep(700);
    out.disabledAfter = await ev(
      `document.getElementById('rigExportGltf').disabled`,
    );
    out.statusAfter = await ev(
      `(document.getElementById('rigStatus')||{}).textContent||''`,
    );
    out.export = await ev(
      `(function(){var clicks=0;var orig=HTMLAnchorElement.prototype.click;HTMLAnchorElement.prototype.click=function(){clicks++;};try{document.getElementById('rigExportGltf').click();}finally{HTMLAnchorElement.prototype.click=orig;}return JSON.stringify({clicks:clicks,status:(document.getElementById('rigStatus')||{}).textContent||''});})()`,
    );
    console.log(JSON.stringify(out, null, 2));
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
