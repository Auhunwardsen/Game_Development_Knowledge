const fs = require("fs");
const path = require("path");
const os = require("os");
const val = require(
  path.join(os.tmpdir(), "gdk-gltfval", "node_modules", "gltf-validator"),
);
(async () => {
  for (const f of ["translation", "rotation", "skin"]) {
    const p = `_gltfqa/${f}.gltf`;
    const data = new Uint8Array(fs.readFileSync(p));
    const report = await val.validateBytes(data, { maxIssues: 50 });
    console.log(
      f,
      "errors",
      report.issues.numErrors,
      "warnings",
      report.issues.numWarnings,
      "infos",
      report.issues.numInfos,
      "hints",
      report.issues.numHints,
    );
    if (report.issues.messages.length)
      console.log(
        "  first:",
        JSON.stringify(report.issues.messages[0]).slice(0, 200),
      );
  }
})();
