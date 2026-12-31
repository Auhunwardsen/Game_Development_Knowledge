const fs = require("fs");
const S = require("./studio_ui/skeleton_core.js");
const R = require("./studio_ui/rig_export.js");
const c = S.repair(S.demo()).clip;
fs.mkdirSync("_gltfqa", { recursive: true });
fs.writeFileSync(
  "_gltfqa/translation.gltf",
  JSON.stringify(R.skeletonGltf(c, S)),
);
fs.writeFileSync(
  "_gltfqa/rotation.gltf",
  JSON.stringify(R.skeletonGltf(c, S, { rotation: true })),
);
fs.writeFileSync(
  "_gltfqa/skin.gltf",
  JSON.stringify(R.skeletonGltf(c, S, { rotation: true, skin: true })),
);
console.log("written");
