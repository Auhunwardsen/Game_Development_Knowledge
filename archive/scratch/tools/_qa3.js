const fs = require("fs");
const s = fs.readFileSync("tools/studio_ui/rig_export.js", "utf8");
const i = s.indexOf("function addN");
console.log(s.slice(i, i + 500));
