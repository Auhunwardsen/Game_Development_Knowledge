const S = require("./studio_ui/skeleton_core.js");
const R = require("./studio_ui/rig_export.js");
const c = S.repair(S.demo()).clip;
const hid = R.removeJoint(c, "leftWrist");
const v = S.validate(hid);
console.log(
  "validate keeps hidden_bones:",
  JSON.stringify(v.hidden_bones || null),
);
console.log("validate keeps extensions:", JSON.stringify(v.extensions || null));
const custom = R.addJoint(c, "cape_01", [0, 1, 0], "chest");
const v2 = S.validate(custom);
console.log(
  "validate keeps custom extensions:",
  JSON.stringify(v2.extensions || null),
);
console.log("names", S.names.join(","));
console.log("parent keys", Object.keys(S.parent).length);
