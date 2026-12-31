const K = require("./studio_ui/keyframe_core.js");
const c = {
  file: "x.json",
  frames: [{ object: [0, 0] }, { object: [1, 0] }, { object: [2, 0] }],
  report: { fps: 24 },
};
K.setKey(c, "tip_x", 0, 5);
K.setKey(c, "tip_x", 2, 9);
const b = K.bake(c);
console.log("baked frame1 tip:", JSON.stringify(b.frames[1].tip));
console.log("authored tip:", JSON.stringify(b.authored_keys.tip_x));
const t = K.track("tip_x");
console.log(
  "set on missing array:",
  t.set({ object: [0, 0] }, 5),
  JSON.stringify({ object: [0, 0] }),
);
