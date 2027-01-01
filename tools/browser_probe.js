/* Probe computed layout of a studio room in headless Chrome.
   Usage: node tools/browser_probe.js path/to/studio.html room */
const { spawn } = require("node:child_process");
const path = require("node:path");
const fs = require("node:fs");
const os = require("node:os");
const CHROME =
  process.env.GDK_CHROME ||
  "C:/Program Files/Google/Chrome/Application/chrome.exe";
const [fileArg, room = "model"] = process.argv.slice(2);
const file = path.resolve(fileArg || "studio/modules/regular_workspace.html");
const port = 9000 + Math.floor(Math.random() * 400);
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "gdk-probe-"));
const chrome = spawn(
  CHROME,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-sandbox",
    "--no-first-run",
    `--user-data-dir=${profile}`,
    `--remote-debugging-port=${port}`,
    "--window-size=1440,1000",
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
    await send("Page.enable");
    await send("Emulation.setDeviceMetricsOverride", {
      width: 1440,
      height: 1000,
      deviceScaleFactor: 1,
      mobile: false,
    });
    await send("Page.navigate", { url: "file:///" + file.replace(/\\/g, "/") });
    await sleep(1500);
    const merged = await send("Runtime.evaluate", {
      expression: `!!document.getElementById('creator-app') && !!document.getElementById('workspace-nav')`,
      returnByValue: true,
    });
    if (merged.result.value) {
      const overviewCheck = await send("Runtime.evaluate", {
        expression: `(() => {
          const trigger=document.getElementById('studio_studioOverview'),dialog=document.getElementById('studio_studioOverviewDialog'),issues=[];
          const open=()=>trigger.click();open();
          const count=dialog.querySelectorAll('.overview-room').length;
          for(let i=0;i<count;i++){
            if(!dialog.open)open();
            const card=dialog.querySelectorAll('.overview-room')[i],app=card.dataset.app,key=card.dataset.workspace;
            card.click();
            const selected=document.querySelector('#workspace-nav .workspace-tab[aria-selected="true"]');
            const root=document.getElementById(app+'-app');
            if(!selected||selected.dataset.app!==app||selected.dataset.workspace!==key||!root?.classList.contains('active'))issues.push({app,key,selected:selected?.id||null});
          }
          return JSON.stringify({count,issues});
        })()`,
        returnByValue: true,
      });
      const overview = JSON.parse(overviewCheck.result.value || "{}");
      if (overview.count !== 17 || overview.issues?.length) {
        console.log(JSON.stringify({ ok: false, overview }, null, 2));
        process.exitCode = 1;
      }
      const widths = [600, 800, 900, 1024, 1280, 1440];
      const reports = [];
      for (const width of widths) {
        await send("Emulation.setDeviceMetricsOverride", {
          width, height: width <= 800 ? 820 : 1000, deviceScaleFactor: 1, mobile: width <= 600,
        });
        const expr = `(() => {
          const reports=[]; const cats=document.querySelectorAll('.category-tab');
          for(let ci=0;ci<cats.length;ci++){
            document.getElementById('category-tab-'+ci).click();
            const nav=document.getElementById('workspace-nav');
            for(const tab of Array.from(nav.querySelectorAll('.workspace-tab'))){
              tab.click(); const root=document.getElementById(tab.dataset.app+'-app');
              const rect=root.getBoundingClientRect(), active=root.classList.contains('active');
              const labelled=root.getAttribute('aria-labelledby')===tab.id;
              const overflow=getComputedStyle(root).overflowY;
              const scrollable=Array.from(root.querySelectorAll('*')).filter(n=>{
                const s=getComputedStyle(n); return (s.overflowY==='auto'||s.overflowY==='scroll')&&n.scrollHeight>n.clientHeight+4;
              }).length;
              reports.push({category:ci,workspace:tab.dataset.workspace,app:tab.dataset.app,active,labelled,
                width:Math.round(rect.width),height:Math.round(rect.height),overflow,scrollable});
            }
          }
          return JSON.stringify(reports);
        })()`;
        const result = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
        const rows = JSON.parse(result.result.value || "[]");
        reports.push(...rows.map((row) => ({ viewport: width, ...row })));
      }
      const issues = reports.filter((r) => !r.active || !r.labelled || r.width < 300 || r.height < 200);
      console.log(JSON.stringify({ ok: issues.length === 0 && overview.count === 17 && overview.issues?.length === 0, overviewRoutes: overview.count, checked: reports.length, viewports: widths, issues, sample: reports.slice(0, 8) }, null, 2));
      if (issues.length) process.exitCode = 1;
      ws.close();
      return;
    }
    await send("Runtime.evaluate", {
      expression: `document.getElementById('tab-${room}').click()`,
    });
    await sleep(900);
    const expr = `(() => {
      const r = document.getElementById('room-${room}');
      const cs = getComputedStyle(r);
      const kids = Array.from(r.children).map(c => ({cls: c.className, area: getComputedStyle(c).gridArea, disp: getComputedStyle(c).display, w: Math.round(c.getBoundingClientRect().width), h: Math.round(c.getBoundingClientRect().height)}));
      return JSON.stringify({display: cs.display, cols: cs.gridTemplateColumns, areas: cs.gridTemplateAreas, active: r.className, kids});
    })()`;
    const res = await send("Runtime.evaluate", {
      expression: expr,
      returnByValue: true,
    });
    console.log(res.result.value);
    ws.close();
  } catch (e) {
    console.log(JSON.stringify({ error: String(e) }));
    process.exitCode = 1;
  } finally {
    chrome.kill();
    try {
      fs.rmSync(profile, { recursive: true, force: true });
    } catch {}
  }
})();
