import io

p = "tools/studio_ui/keyframe_core.js"
s = io.open(p, encoding="utf-8").read()
anchor = "module.exports = GDKKeyframes;"
idx = s.rfind(anchor)
assert idx > 0, "anchor missing"
add = """
function applyKeys(clip, patchKeys) {
  /* Merge an edited key map from a patch into a clip without discarding other tracks. */
  if (!clip || !patchKeys || typeof patchKeys !== "object") return clip;
  const out = clone(clip);
  out.keys = out.keys || {};
  for (const [id, ks] of Object.entries(patchKeys)) {
    if (!BY_ID[id] || !ks || typeof ks !== "object") continue;
    out.keys[id] = out.keys[id] || {};
    for (const [f, v] of Object.entries(ks)) {
      const n = Number(f);
      if (Number.isInteger(n) && n >= 0 && n <= maxFrame(out) && finite(v)) out.keys[id][n] = v;
    }
  }
  return out;
}
"""
if "function applyKeys(" not in s:
    s = s[:idx] + add + s[idx:]
# export applyKeys in the returned object
if "applyKeys" not in s[s.find("return {") :] if False else False:
    pass
io.open(p, "w", encoding="utf-8").write(s)
print("added", "function applyKeys(" in s)
