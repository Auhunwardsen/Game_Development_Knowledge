import io

p = "tools/studio_ui/keyframe_core.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")

# Add an engine-ready animation clip builder before the export list.
marker = "  return {\n    TRACKS,"
assert marker in s, "return marker missing"
clip_fn = """  /* Engine-ready animation clip: named events, fps, duration and per-track key values
     with per-key ease. Bakes the authored keys (linear ramps or per-key ease) into dense
     per-frame values so a runtime needs no interpolation logic of its own. */
  function exportClip(clip) {
    const fps = clip?.report?.fps || 24;
    const n = clip?.frames?.length || 0;
    const tracks = {};
    for (const t of TRACKS) {
      const ks = keys(clip, t.id);
      if (!ks.length) continue;
      const frames = [];
      for (let f = 0; f < n; f++) {
        const v = linear(clip, t.id, f);
        if (v !== null) frames.push(v);
      }
      tracks[t.id] = { keys: ks, frames };
    }
    const events = {};
    for (const [k, v] of Object.entries(clip?.events || {})) {
      if (Number.isInteger(v) && v >= 0 && v < n) events[k] = v;
    }
    return {
      schema: 'gdk-animation-clip/1',
      name: (clip?.file || 'clip').replace(/\\.[^.]+$/, ''),
      fps,
      frame_count: n,
      duration: n ? (n - 1) / fps : 0,
      loop: !!clip?.loop,
      events,
      sfx_frame: Number.isInteger(clip?.sfx_frame) ? clip.sfx_frame : null,
      tracks,
      notes: [
        'Per-frame values are the baked authored keys; the measured source remains in keyframe export.',
        'No rig node is inferred for a 2D trace; drive sprites or 2D actors from these tracks.',
      ],
    };
  }
  return {
    exportClip,"""
s = s.replace(marker, clip_fn, 1)

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("exportClip added")
