const fs = require("fs");
const s = fs.readFileSync("tools/studio_ui/skeleton.html", "utf8");
const ids = [...s.matchAll(/id="(sk[A-Za-z]+)"/g)].map((m) => m[1]);
console.log(ids.join(", "));
const ui = fs.readFileSync("tools/studio_ui/skeleton_ui.js", "utf8");
console.log("repair button ref:", /skRepair|Repair/.test(ui));
console.log("skDemo handler:", /skDemo/.test(ui));
