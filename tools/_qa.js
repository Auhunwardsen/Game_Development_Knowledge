const fs = require("fs");
const path = require("path");
const os = require("os");
const S = require("./studio_ui/skeleton_core.js");
const R = require("./studio_ui/rig_export.js");
const val = require(
  path.join(os.tmpdir(), "gdk-gltfval", "node_modules", "gltf-validator"),
);
const c = S.repair(S.demo()).clip;
const files = {
  translation: R.skeletonGltf(c, S),
  rotation: R.skeletonGltf(c, S, { rotation: true }),
  skin: R.skeletonGltf(c, S, { rotation: true, skin: true }),
};
(async () => {
  for (const [name, gltf] of Object.entries(files)) {
    const r = await val.validateBytes(
      new Uint8Array(Buffer.from(JSON.stringify(gltf))),
      { maxIssues: 50 },
    );
    console.log(
      name,
      "errors",
      r.issues.numErrors,
      "warn",
      r.issues.numWarnings,
      "infos",
      r.issues.numInfos,
      "hints",
      r.issues.numHints,
    );
    for (const m of r.issues.messages.slice(0, 4))
      console.log("  ", m.code, m.pointer);
  }
})();
