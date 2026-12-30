import io

p = "tools/studio_ui/rig_export.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")

# 1) signature accepts options
old_sig = "  function skeletonGltf(clip, S) {"
new_sig = "  function skeletonGltf(clip, S, opts = {}) {"
assert old_sig in s
s = s.replace(old_sig, new_sig, 1)

# 2) add rotation channels inside the node loop, right after the translation channel push.
old_ch = """      const output = add(xyz, "VEC3");
      samplers.push({ input: time, output, interpolation: "LINEAR" });
      channels.push({ sampler: i, target: { node: i, path: "translation" } });
    }
    /* Custom joints are static extension nodes"""
new_ch = """      const output = add(xyz, "VEC3");
      samplers.push({ input: time, output, interpolation: "LINEAR" });
      channels.push({ sampler: i, target: { node: i, path: "translation" } });
      if (opts.rotation) {
        /* Rotation = the quaternion turning the rest bone direction into each frame's
           direction. A joint with no child (a leaf) has no direction; it keeps identity. */
        const child = names.find((k) => parentOf.get(k) === n);
        if (child) {
          const qs = frames.flatMap((f) => {
            const a = f.joints[n]?.p, b = f.joints[child]?.p;
            if (!a || !b) return [0, 0, 0, 1];
            const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
            const len = Math.hypot(d[0], d[1], d[2]);
            if (len < 1e-8) return [0, 0, 0, 1];
            return dirQuat(d.map((x) => x / len), restDir[n] || d.map((x) => x / len));
          });
          const rotOut = add(qs, "VEC4");
          samplers.push({ input: time, output: rotOut, interpolation: "LINEAR" });
          channels.push({ sampler: i, target: { node: i, path: "rotation" } });
        }
      }
    }
    /* Custom joints are static extension nodes"""
assert old_ch in s, "channel block missing"
s = s.replace(old_ch, new_ch, 1)

# 3) compute restDir before the node loop (rest = frame 0)
old_rest = """    const times = frames.map((f) => f.t - frames[0].t),"""
new_rest = """    /* Rest directions for the rotation channels, from the first frame. */
    const restDir = {};
    for (const n of names) {
      const child = names.find((k) => parentOf.get(k) === n);
      if (!child) continue;
      const a = frames[0].joints[n]?.p, b = frames[0].joints[child]?.p;
      if (!a || !b) continue;
      const d = [b[0] - a[0], b[1] - a[1], b[2] - a[2]];
      const len = Math.hypot(d[0], d[1], d[2]);
      if (len > 1e-8) restDir[n] = d.map((x) => x / len);
    }
    const times = frames.map((f) => f.t - frames[0].t),"""
assert old_rest in s
s = s.replace(old_rest, new_rest, 1)

# 4) dirQuat helper + quaternion multiply, defined once near the top of the module.
anchor = "  function engineNote(engine) {"
assert anchor in s
helper = """  /* Smallest rotation taking unit direction a to b, as [x, y, z, w]. */
  function dirQuat(a, b) {
    const dot = a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    if (dot > 0.999999) return [0, 0, 0, 1];
    if (dot < -0.999999) {
      /* Opposite directions: any perpendicular axis works; pick the most stable. */
      const axis = Math.abs(a[0]) < 0.8 ? [1, 0, 0] : [0, 1, 0];
      const c = [a[1] * axis[2] - a[2] * axis[1], a[2] * axis[0] - a[0] * axis[2], a[0] * axis[1] - a[1] * axis[0]];
      const n = Math.hypot(c[0], c[1], c[2]) || 1;
      return [c[0] / n, c[1] / n, c[2] / n, 0];
    }
    const c = [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
    const w = 1 + dot;
    const n = Math.hypot(c[0], c[1], c[2], w);
    return [c[0] / n, c[1] / n, c[2] / n, w / n];
  }
  function engineNote(engine) {"""
s = s.replace(anchor, helper, 1)

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("rotation channels patched")
