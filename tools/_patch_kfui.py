import io

p = "tools/studio_ui/keyframe_ui.js"
raw = io.open(p, "r", encoding="utf-8", newline="").read()
crlf = "\r\n" in raw
s = raw.replace("\r\n", "\n")


def sub(old, new, count=1):
    global s
    n = s.count(old)
    assert n == count, (n, old[:70])
    s = s.replace(old, new, count)


# 1) Deeper history (24 -> 100)
sub(
    "if (history.length > 24) history.shift();",
    "if (history.length > 100) history.shift();",
)

# 2) Clear selection when the active clip changes; also reset history marker per clip.
sub(
    """  function activeClip() {
    return typeof STUDIO !== "undefined" && typeof curClipIdx !== "undefined"
      ? STUDIO.clips[curClipIdx]
      : null;
  }""",
    """  function activeClip() {
    return typeof STUDIO !== "undefined" && typeof curClipIdx !== "undefined"
      ? STUDIO.clips[curClipIdx]
      : null;
  }
  let lastClipIdx = -1;
  /* Switching clips must not keep a selection or track value from the previous clip. */
  function trackClipChange() {
    if (typeof curClipIdx === "undefined") return;
    if (curClipIdx !== lastClipIdx) {
      lastClipIdx = curClipIdx;
      state.sel = null;
    }
  }""",
)

# 3) call trackClipChange inside render() and frameNow-dependent paths
sub(
    """  function render() {
    buildTracks();
    drawCurve();
    syncInspector();
  }""",
    """  function render() {
    trackClipChange();
    buildTracks();
    drawCurve();
    syncInspector();
  }""",
)

# 4) addKey: allow adding a key on an unmeasured track (use interpolated/0 seed)
sub(
    """    let v = clip.frames[f] ? t.get(clip.frames[f]) : null;
    if (!isFinite(v)) {
      v = K.linear(clip, state.track, f);
    }
    if (!isFinite(v)) {
      $("kfStatus").textContent =
        "This track has no measured value on frame " + f + ".";
      return;
    }
    snapshot();
    K.setKey(clip, state.track, f, v);
    state.sel = f;""",
    """    let v = clip.frames[f] ? t.get(clip.frames[f]) : null;
    if (!isFinite(v)) v = K.linear(clip, state.track, f);
    /* A track the capture never measured has no sample to seed from; start at 0 and let
       the user set the value. The source clip is untouched until export. */
    if (!isFinite(v)) v = 0;
    snapshot();
    K.setKey(clip, state.track, f, v, state.ease || undefined);
    state.sel = f;""",
)

# 5) applyVal: keep the key's current ease when editing the value
sub(
    """    const f = state.sel !== null ? state.sel : frameNow();
    snapshot();
    K.setKey(clip, state.track, f, value);""",
    """    const f = state.sel !== null ? state.sel : frameNow();
    snapshot();
    const curEase = K.keys(clip, state.track).find((k) => k.frame === f)?.ease;
    K.setKey(clip, state.track, f, value, curEase ?? state.ease ?? undefined);""",
)

# 6) setEase UI function + state.ease default
sub(
    """    state = { track: "object_y", sel: null, drag: null, next: 0 };""",
    """    state = { track: "object_y", sel: null, drag: null, next: 0, ease: "linear" };""",
)

# 7) syncInspector: show the key's ease in the select
sub(
    """    if (preview)
      preview.textContent = K.hasKey(clip, state.track, cur)
        ? "Key present at frame " + cur
        : "No key on this frame";""",
    """    if (preview)
      preview.textContent = K.hasKey(clip, state.track, cur)
        ? "Key present at frame " + cur
        : "No key on this frame";
    const easeSel = $("kfEase");
    if (easeSel) {
      const keyEase = K.keys(clip, state.track).find((k) => k.frame === (state.sel ?? cur))?.ease;
      easeSel.value = keyEase || "linear";
      node_style_disabled(easeSel);
    }""",
)

# add the helper + setEase function before function render()
sub(
    """  function render() {
    trackClipChange();""",
    """  function node_style_disabled(easeSel) {
    /* Ease only matters when a key is selected or present on the current frame. */
    const clip = activeClip();
    const has = !!clip && (state.sel !== null || K.hasKey(clip, state.track, frameNow()));
    easeSel.disabled = !has;
    if (easeSel.dataset) easeSel.dataset.ready = has ? "1" : "0";
    else easeSel.removeAttribute("data-ready");
  }
  function setEase(ease) {
    const clip = activeClip();
    if (!clip) return;
    const f = state.sel !== null ? state.sel : frameNow();
    if (!K.hasKey(clip, state.track, f)) {
      state.ease = ease;
      render();
      return;
    }
    snapshot();
    K.setEase(clip, state.track, f, ease);
    state.ease = ease;
    syncPatchForClip(clip);
    afterEdit("Ease " + ease + " at frame " + f + ".");
  }
  function syncPatchForClip(clip) {
    if (typeof PATCH === "undefined") return;
    PATCH.keyframes = PATCH.keyframes || {};
    PATCH.keyframes[clip.file] = PATCH.keyframes[clip.file] || {};
    PATCH.keyframes[clip.file][state.track] = Object.fromEntries(
      K.keys(clip, state.track).map((k) => [k.frame, k.value]),
    );
  }
  function render() {
    trackClipChange();""",
)

# 8) wire the ease select in init
sub(
    """    $("kfAdd")?.addEventListener("click", addKey);""",
    """    $("kfAdd")?.addEventListener("click", addKey);
    $("kfEase")?.addEventListener("change", (e) => setEase(e.target.value));""",
)

# 9) expose setEase + state ease
sub(
    """    addKey,
    deleteKey,
    applyVal,""",
    """    addKey,
    deleteKey,
    applyVal,
    setEase,""",
)

if crlf:
    s = s.replace("\n", "\r\n")
io.open(p, "w", encoding="utf-8", newline="").write(s)
print("keyframe_ui patched")
