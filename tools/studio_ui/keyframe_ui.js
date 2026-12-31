/* V25 keyframe editor: adds explicit, undoable keyframe authoring to Animation.
   Uses the existing animation clock and PATCH contract; never invents source samples. */
const GDKKeyframeUI = (() => {
  "use strict";
  if (typeof document === "undefined") return null;
  const K = GDKKeyframes,
    $ = (id) => document.getElementById(id);

  /* Keep the existing animation preview consistent with authored keys. A separate working
   copy is drawn whenever keys exist so the measured source clip stays untouched. */
  GDKKeyframes.applyPreview = function () {
    if (typeof STUDIO === "undefined" || !Array.isArray(STUDIO.clips))
      return null;
    const clip = STUDIO.clips[curClipIdx];
    if (!clip) return null;
    const baked = K.bake(clip);
    clip.preview_frames = baked.frames;
    return baked;
  };
  if (typeof drawAnim === "function") {
    const baseDraw = drawAnim;
    drawAnim = function () {
      const c = STUDIO.clips?.[curClipIdx];
      if (!c) {
        return baseDraw();
      }
      const prevFrames = c.frames;
      const baked = K.bake(c);
      c.frames = baked.frames;
      try {
        return baseDraw();
      } finally {
        c.frames = prevFrames;
      }
    };
  }

  const history = [],
    state = { track: "object_y", sel: null, drag: null, next: 0, ease: "linear" };
  function snapshot() {
    const c = STUDIO.clips[curClipIdx];
    if (!c) return;
    history.push({
      clip: curClipIdx,
      keys: c.keys ? JSON.parse(JSON.stringify(c.keys)) : null,
      events: { ...c.events },
      sfx_frame: c.sfx_frame,
    });
    if (history.length > 100) history.shift();
  }
  function activeClip() {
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
  }

  function buildTracks() {
    const host = $("kfTracks");
    if (!host) return;
    host.innerHTML = "";
    const clip = activeClip();
    if (!clip) {
      host.textContent = "Select a clip first.";
      return;
    }
    const sum = K.summary(clip);
    for (const t of sum) {
      const row = document.createElement("div");
      row.className = "kf-track" + (t.id === state.track ? " sel" : "");
      const left = document.createElement("button");
      left.type = "button";
      left.className = "kf-track-name";
      left.textContent = t.label;
      left.setAttribute("aria-pressed", String(t.id === state.track));
      left.onclick = () => {
        state.track = t.id;
        render();
      };
      const badge = document.createElement("small");
      badge.className = "kf-badge";
      badge.textContent = t.count
        ? t.count + " key" + (t.count === 1 ? "" : "s")
        : "samples only";
      const add = document.createElement("button");
      add.type = "button";
      add.className = "kf-add";
      add.textContent = "+ Key";
      add.title = "Add a key on the current frame";
      add.disabled = !t.base;
      add.onclick = () => {
        state.track = t.id;
        addKey();
      };
      row.append(left, badge, add);
      host.appendChild(row);
    }
  }
  function drawCurve() {
    const cv = $("kfCurve");
    if (!cv) return;
    const pills = $("kfPills");
    if (pills) pills.innerHTML = "";
    const clip = activeClip();
    const ctx = cv.getContext("2d");
    ctx.clearRect(0, 0, cv.width, cv.height);
    ctx.fillStyle = "#141923";
    ctx.fillRect(0, 0, cv.width, cv.height);
    if (!clip || !clip.frames?.length) {
      ctx.fillStyle = "#a5afc1";
      ctx.font = "12px system-ui";
      ctx.fillText("Load a trace to edit keyframes.", 16, 24);
      return;
    }
    const n = clip.frames.length,
      t = K.track(state.track),
      base = K.samples(clip, state.track),
      ks = K.keys(clip, state.track);
    const vals = base.map((s) => s.value).concat(ks.map((k) => k.value));
    let lo = Math.min(...vals),
      hi = Math.max(...vals);
    if (!isFinite(lo) || !isFinite(hi)) {
      lo = 0;
      hi = 1;
    }
    if (hi - lo < 1e-6) {
      lo -= 1;
      hi += 1;
    }
    const pad = 28,
      W = cv.width - 2 * pad,
      H = cv.height - 2 * pad;
    const px = (f) => pad + (f / Math.max(1, n - 1)) * W;
    const py = (v) => pad + (1 - (v - lo) / (hi - lo)) * H;
    ctx.strokeStyle = "#2c3a4c";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(pad, pad);
    ctx.lineTo(pad, pad + H);
    ctx.lineTo(pad + W, pad + H);
    ctx.stroke();
    ctx.fillStyle = "#8fa1b6";
    ctx.font = "10px system-ui";
    ctx.fillText(hi.toFixed(2), 4, pad + 3);
    ctx.fillText(lo.toFixed(2), 4, pad + H + 3);
    ctx.fillStyle = "#7b8da3";
    ctx.fillText(String(Math.round(hi * 1000) / 1000), 4, pad + 3);
    ctx.fillText(String(Math.round(lo * 1000) / 1000), 4, pad + H + 3);
    ctx.strokeStyle = "#93a8bf";
    ctx.lineWidth = 1.4;
    ctx.beginPath();
    let started = false;
    for (const s of base) {
      const x = px(s.frame),
        y = py(s.value);
      if (!started) {
        ctx.moveTo(x, y);
        started = true;
      } else ctx.lineTo(x, y);
    }
    ctx.stroke();
    if (ks.length) {
      ctx.strokeStyle = "#f0bd75";
      ctx.lineWidth = 2;
      ctx.beginPath();
      for (let f = 0; f < n; f++) {
        const v = K.linear(clip, state.track, f);
        if (v === null) continue;
        const x = px(f),
          y = py(v);
        if (f === 0 || !ks.some((k) => k.frame < f)) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.stroke();
      for (const k of ks) {
        const x = px(k.frame),
          y = py(k.value);
        ctx.fillStyle = state.sel === k.frame ? "#7bdfb6" : "#f0bd75";
        ctx.beginPath();
        ctx.arc(x, y, 4.5, 0, Math.PI * 2);
        ctx.fill();
      }
    }
    const cur = typeof animFrame !== "undefined" ? animFrame : 0;
    ctx.strokeStyle = "#f0bd75";
    ctx.lineWidth = 1;
    ctx.beginPath();
    ctx.moveTo(px(cur), pad - 6);
    ctx.lineTo(px(cur), pad + H + 6);
    ctx.stroke();
    if (pills && t) {
      const v = K.linear(clip, state.track, cur);
      pills.textContent =
        t.label +
        " @ frame " +
        cur +
        " = " +
        (v === null ? "—" : v.toFixed(3)) +
        " · " +
        ks.length +
        " authored key" +
        (ks.length === 1 ? "" : "s");
    }
  }
  function syncInspector() {
    const clip = activeClip();
    const t = K.track(state.track);
    const value = $("kfValue"),
      frame = $("kfFrame"),
      preview = $("kfValuePreview");
    if (!clip || !t) return;
    const cur = typeof animFrame !== "undefined" ? animFrame : 0;
    if (frame) {
      frame.max = K.maxFrame(clip);
      frame.value = cur;
    }
    const v =
      state.sel !== null ? K.linear(clip, state.track, state.sel) : null;
    if (value)
      value.value = v === null ? "" : String(Math.round(v * 1000) / 1000);
    if (preview)
      preview.textContent = K.hasKey(clip, state.track, cur)
        ? "Key present at frame " + cur
        : "No key on this frame";
    const easeSel = $("kfEase");
    if (easeSel) {
      const keyEase = K.keys(clip, state.track).find((k) => k.frame === (state.sel ?? cur))?.ease;
      easeSel.value = keyEase || "linear";
      /* Ease only matters when a key is selected or present on the current frame. */
      easeSel.disabled = !(state.sel !== null || K.hasKey(clip, state.track, cur));
    }
    const status = $("kfStatus");
    if (status && !status.dataset.locked)
      status.textContent =
        t.label +
        " · frame " +
        cur +
        " ± " +
        (value && value.value !== "" ? value.value : "—");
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
    trackClipChange();
    buildTracks();
    drawCurve();
    syncInspector();
  }
  function afterEdit(msg) {
    const clip = activeClip();
    if (clip) {
      if (typeof drawAnim === "function") drawAnim();
      if (typeof updatePatchUI === "function") updatePatchUI();
    }
    render();
    if (msg) $("kfStatus") && ($("kfStatus").textContent = msg);
    document.dispatchEvent(new CustomEvent("gdk-keyframe-change"));
  }
  function frameNow() {
    return typeof animFrame !== "undefined" ? animFrame : 0;
  }
  function addKey() {
    const clip = activeClip();
    if (!clip) return;
    const t = K.track(state.track);
    if (!t) return;
    const f = state.sel !== null ? state.sel : frameNow();
    let v = clip.frames[f] ? t.get(clip.frames[f]) : null;
    if (!isFinite(v)) v = K.linear(clip, state.track, f);
    /* A track the capture never measured has no sample to seed from; start at 0 and let
       the user set the value. The source clip is untouched until export. */
    if (!isFinite(v)) v = 0;
    snapshot();
    K.setKey(clip, state.track, f, v, state.ease || undefined);
    state.sel = f;
    if (typeof PATCH !== "undefined") {
      PATCH.keyframes = PATCH.keyframes || {};
      PATCH.keyframes[clip.file] = PATCH.keyframes[clip.file] || {};
      PATCH.keyframes[clip.file][state.track] = Object.fromEntries(
        K.keys(clip, state.track).map((k) => [k.frame, k.value]),
      );
    }
    afterEdit("Key added at frame " + f + ".");
  }
  function deleteKey() {
    const clip = activeClip();
    if (!clip || state.sel === null) return;
    if (!K.hasKey(clip, state.track, state.sel)) return;
    snapshot();
    K.removeKey(clip, state.track, state.sel);
    if (typeof PATCH !== "undefined" && PATCH.keyframes?.[clip.file]) {
      PATCH.keyframes[clip.file][state.track] = Object.fromEntries(
        K.keys(clip, state.track).map((k) => [k.frame, k.value]),
      );
    }
    afterEdit("Key removed.");
  }
  function applyVal() {
    const clip = activeClip();
    const value = Number($("kfValue").value);
    if (!clip || !isFinite(value)) {
      $("kfStatus").textContent = "Enter a finite value.";
      return;
    }
    const f = state.sel !== null ? state.sel : frameNow();
    snapshot();
    const curEase = K.keys(clip, state.track).find((k) => k.frame === f)?.ease;
    K.setKey(clip, state.track, f, value, curEase ?? state.ease ?? undefined);
    if (typeof PATCH !== "undefined") {
      PATCH.keyframes = PATCH.keyframes || {};
      PATCH.keyframes[clip.file] = PATCH.keyframes[clip.file] || {};
      PATCH.keyframes[clip.file][state.track] = Object.fromEntries(
        K.keys(clip, state.track).map((k) => [k.frame, k.value]),
      );
    }
    afterEdit("Key set at frame " + f + ".");
  }
  function undo() {
    if (!history.length) {
      $("kfStatus").textContent = "Nothing to undo.";
      return;
    }
    const p = history.pop();
    const clip = STUDIO.clips[p.clip];
    if (!clip) return;
    if (p.keys === null) delete clip.keys;
    else clip.keys = p.keys;
    clip.events = p.events;
    clip.sfx_frame = p.sfx_frame;
    state.sel = null;
    afterEdit("Undone.");
  }
  function exportJson() {
    const clip = activeClip();
    if (!clip) return;
    const data = K.exportKeys(clip);
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download =
      "keyframes_" + (clip.file || "clip").replace(/\.[^.]+$/, "") + ".json";
    a.click();
    $("kfStatus").textContent = "Exported authored keys.";
  }
  function importJson(text) {
    const clip = activeClip();
    if (!clip) throw Error("Select a clip first.");
    const data = JSON.parse(text);
    if (data.schema !== "gdk-keyframes/1" || !Array.isArray(data.tracks))
      throw Error("Not a keyframe file.");
    snapshot();
    clip.keys = {};
    for (const tr of data.tracks) {
      const t = K.track(tr.track);
      if (!t) continue;
      for (const k of tr.keys || []) {
        if (isFinite(k.value)) K.setKey(clip, tr.track, k.frame, k.value);
      }
    }
    afterEdit("Imported authored keys.");
  }
  function exportGltf() {
    const clip = activeClip();
    if (!clip || typeof GDKRigEdit === "undefined") return;
    try {
      const exported = K.exportKeys(clip),
        gltf = GDKRigEdit.keyframeGltf(exported);
      const blob = new Blob([JSON.stringify(gltf)], { type: "model/gltf+json" }),
        a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "keyframes_" + (clip.file || "clip").replace(/\.[^.]+$/, "") + ".gltf";
      a.click();
      $("kfEngineStatus").textContent = "Exported keyframe glTF (data-only, no rig node in a 2D trace).";
    } catch (e) {
      $("kfEngineStatus").textContent = "Export failed: " + e.message;
    }
  }
  function exportClip() {
    const clip = activeClip();
    if (!clip) return;
    try {
      const data = K.exportClip(clip);
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" }),
        a = document.createElement("a");
      a.href = URL.createObjectURL(blob);
      a.download = "clip_" + (clip.file || "clip").replace(/\.[^.]+$/, "") + ".json";
      a.click();
      $("kfEngineStatus").textContent =
        "Exported gdk-animation-clip/1 with " + Object.keys(data.tracks).length + " track(s) and " + Object.keys(data.events).length + " event(s).";
    } catch (e) {
      $("kfEngineStatus").textContent = "Clip export failed: " + e.message;
    }
  }
  function exportReport() {
    const clip = activeClip();
    if (!clip || typeof GDKRigEdit === "undefined") return;
    const engine = $("kfEngine")?.value || "unreal-5.9",
      report = GDKRigEdit.rigReport(clip, engine);
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
      a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "animation_export_report.json";
    a.click();
    $("kfEngineStatus").textContent = "Exported engine report for " + report.engine_label + ".";
  }
  function init() {
    const cv = $("kfCurve");
    if (!cv) return;
    cv.addEventListener("pointerdown", (e) => {
      const clip = activeClip();
      if (!clip || !clip.frames?.length) return;
      const r = cv.getBoundingClientRect(),
        x = (e.clientX - r.left) * (cv.width / r.width),
        pad = 28,
        W = cv.width - 2 * pad;
      const f = Math.round(
        Math.min(1, Math.max(0, (x - pad) / Math.max(1, W))) *
          Math.max(0, clip.frames.length - 1),
      );
      state.sel = f;
      if (typeof setAnimFrame === "function") setAnimFrame(f);
      else render();
    });
    $("kfAdd")?.addEventListener("click", addKey);
    $("kfEase")?.addEventListener("change", (e) => setEase(e.target.value));
    $("kfDelete")?.addEventListener("click", deleteKey);
    $("kfValue")?.addEventListener("keydown", (e) => {
      if (e.key === "Enter") applyVal();
    });
    $("kfApply")?.addEventListener("click", applyVal);
    $("kfUndo")?.addEventListener("click", undo);
    $("kfExport")?.addEventListener("click", exportJson);
    $("kfExportGltf")?.addEventListener("click", exportGltf);
    $("kfExportClip")?.addEventListener("click", exportClip);
    $("kfExportReport")?.addEventListener("click", exportReport);
    $("kfImport")?.addEventListener("change", (e) => {
      const f = e.target.files[0];
      if (!f) return;
      f.text()
        .then(importJson)
        .catch((err) => {
          $("kfStatus").textContent = err.message;
        });
      e.target.value = "";
    });
    $("kfPrevKey")?.addEventListener("click", () => {
      const clip = activeClip();
      const ks = K.keys(clip, state.track);
      const cur = frameNow();
      const p = ks.filter((k) => k.frame < cur).pop();
      state.sel = p ? p.frame : null;
      if (p && typeof setAnimFrame === "function") setAnimFrame(p.frame);
      else render();
    });
    $("kfNextKey")?.addEventListener("click", () => {
      const clip = activeClip();
      const ks = K.keys(clip, state.track);
      const cur = frameNow();
      const nx = ks.find((k) => k.frame > cur);
      state.sel = nx ? nx.frame : null;
      if (nx && typeof setAnimFrame === "function") setAnimFrame(nx.frame);
      else render();
    });
    document.addEventListener("gdk-anim-frame", () => syncInspector());
    document.addEventListener("gdk-room-change", (e) => {
      if (e.detail === "anim") render();
    });
    render();
  }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", init);
  else init();
  return {
    getState: () => ({ ...state }),
    undo,
    render,
    addKey,
    deleteKey,
    applyVal,
    setEase,
    exportJson,
    importJson,
    exportGltf,
    exportClip,
    exportReport,
  };
})();
