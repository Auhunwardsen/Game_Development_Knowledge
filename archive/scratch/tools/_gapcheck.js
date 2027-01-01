/* Quick capability probe of the V25 studio modules (node, no browser). */
const K = require("./studio_ui/keyframe_core.js");
const R = require("./studio_ui/rig_export.js");
const S = require("./studio_ui/skeleton_core.js");
const A = require("./studio_ui/asset_sources.js");
const L = require("./studio_ui/deeplink.js");

const out = {};
// 1) Keyframe: can we author keys on a track that has NO measured samples?
const c = {
  frames: [{ object: [0, 0] }, { object: [1, 0] }],
  report: { fps: 24 },
};
out.authorOnMissingTrack = (() => {
  try {
    K.setKey(c, "tip_x", 0, 5);
    return "allowed";
  } catch (e) {
    return "error: " + e.message;
  }
})();
// 2) Keyframe: bake with keys on a missing track
out.bakeMissingTrack = (() => {
  try {
    const b = K.bake(K.demo());
    return "ok";
  } catch (e) {
    return "error: " + e.message;
  }
})();
// 3) Keyframe: delete key when track only has authored keys
// 4) Rig: does the skeleton gltf honor authored scale / rotation keys? (translation only)
out.rigHasScale = /scale/i.test(JSON.stringify(R.names));
// 5) Rig: can we export a clip whose joints exist but names not all present?
out.rigPartial = (() => {
  const demo = S.repair(S.demo()).clip;
  return { frames: demo.frames.length, names: R.names.length };
})();
// 6) Asset sources: does it validate URL scheme and dedupe?
let l = A.demo();
out.sourceDedupe = A.add(l, {
  file: "crate.glb",
  kind: "free",
  provider: "other",
  url: "",
}).length;
// 7) Deep link: does it expose room + asset keys only?
out.deeplinkKeys = Object.keys(L.build("model", { clip: "x", extra: "y" }));
console.log(JSON.stringify(out, null, 2));
