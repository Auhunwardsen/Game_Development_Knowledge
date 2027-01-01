const S = require("./studio_ui/skeleton_core.js");
const R = require("./studio_ui/rig_export.js");
const c = S.repair(S.demo()).clip;
const g = R.skeletonGltf(c, S, { rotation: true, skin: true });
const types = {};
for (const a of g.accessors) types[a.type] = (types[a.type] || 0) + 1;
console.log("accessor type counts", JSON.stringify(types));
const rot = g.animations[0].channels.filter(
  (x) => x.target.path === "rotation",
);
console.log("rot channels", rot.length);
for (const ch of rot.slice(0, 3)) {
  const smp = g.animations[0].samplers[ch.sampler];
  console.log("  sampler output", JSON.stringify(g.accessors[smp.output]));
}
const qs = g.accessors.filter((a) => a.type === "VEC4");
console.log("vec4 count", qs.length, JSON.stringify(qs[0]));
console.log("total accessors", g.accessors.length);
