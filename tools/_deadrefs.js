const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "..");
const html = fs.readFileSync(
  path.join(ROOT, "Game_Knowledge_Studio_V25.html"),
  "utf8",
);
const ids = new Set(
  [...html.matchAll(/id="([A-Za-z0-9_]+)"/g)].map((m) => m[1]),
);
const uiDir = path.join(ROOT, "tools", "studio_ui");
const missing = new Map();
// Scan all UI scripts for $("x") / getElementById("x") references and report absent IDs.
for (const f of fs.readdirSync(uiDir).filter((x) => x.endsWith(".js"))) {
  const src = fs.readFileSync(path.join(uiDir, f), "utf8");
  for (const m of src.matchAll(/\$\(["']([A-Za-z0-9_]+)["']\)/g)) {
    const id = m[1];
    if (
      ids.has(id) ||
      id.startsWith("wsFocus-") ||
      id.startsWith("room-") ||
      id.startsWith("tab-") ||
      id === "wsShellStyle"
    )
      continue;
    missing.set(id, (missing.get(id) || new Set()).add(f));
  }
  for (const m of src.matchAll(/getElementById\(["']([A-Za-z0-9_]+)["']\)/g)) {
    const id = m[1];
    if (
      ids.has(id) ||
      id.startsWith("wsFocus-") ||
      id.startsWith("room-") ||
      id.startsWith("tab-") ||
      id === "wsShellStyle"
    )
      continue;
    missing.set(id, (missing.get(id) || new Set()).add(f));
  }
}
console.log("referenced-but-absent ids:", missing.size);
for (const [id, files] of [...missing].slice(0, 60))
  console.log(" ", id, "<-", [...files].join(","));
