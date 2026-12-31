/* Screenshot a studio room in headless Chrome for visual QA.
   Usage: node tools/browser_shot.js path/to/studio.html room out.png [width] [height] */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");

const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const [fileArg, room = "anim", out = "shot.png", w = "1440", h = "900"] =
  process.argv.slice(2);
const file = path.resolve(fileArg || "studio/modules/regular_workspace.html");
const port = 8700 + Math.floor(Math.random() * 400);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-shot-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    `--window-size=${w},${h}`,
    "about:blank",
  ],
  { stdio: "ignore" },
);
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function wsUrl() {
  for (let i = 0; i < 60; i++) {
    try {
      const list = await (
        await fetch(`http://127.0.0.1:${port}/json/list`)
      ).json();
      const p = list.find((t) => t.type === "page");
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
    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride", {
      width: Number(w),
      height: Number(h),
      deviceScaleFactor: 1,
      mobile: false,
    });
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(1800);
    await send("Runtime.evaluate", {
      expression: `(() => { if (typeof window.setCreatorWorkspace === 'function') { window.setCreatorWorkspace(${JSON.stringify(room)}); return true; } const t=document.getElementById('tab-${room}'); if(t) t.click(); return !!t; })()`,
    });
    await sleep(1800);
    const shot = await send("Page.captureScreenshot", { format: "png" });
    fs.writeFileSync(out, Buffer.from(shot.data, "base64"));
    console.log(
      JSON.stringify({
        ok: true,
        out: path.resolve(out),
        bytes: fs.statSync(out).size,
      }),
    );
    ws.close();
  } catch (e) {
    console.log(JSON.stringify({ ok: false, error: String(e) }));
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
