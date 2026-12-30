const S = require("./studio_ui/skeleton_core.js");
const R = require("./studio_ui/rig_export.js");
const c = S.repair(S.demo()).clip;
const g = R.skeletonGltf(c, S, { rotation: true, skin: true });
// rotation sampler accessors
const ch = g.animations[0].channels;
const rotCh = ch.find((x) => x.target.path === "rotation");
const smp = g.animations[0].samplers[rotCh.sampler];
console.log("rot output accessor:", JSON.stringify(g.accessors[smp.output]));
const prim = g.meshes[0].primitives[0];
for (const k of Object.keys(prim.attributes)) {
  console.log(k, JSON.stringify(g.accessors[prim.attributes[k]]));
}
console.log("indices", JSON.stringify(g.accessors[prim.indices]));
console.log(
  "invbind",
  JSON.stringify(g.accessors[g.skins[0].inverseBindMatrices]),
);
console.log("skins", JSON.stringify(g.skins[0]).slice(0, 200));
console.log(
  "bufferViews sample",
  JSON.stringify(g.bufferViews[0]),
  JSON.stringify(g.bufferViews[1]),
);
