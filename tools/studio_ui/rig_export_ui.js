/* V25 rig editing panel for Motion Capture / Skeleton QA and engine export.
   Edits are reversible operations: joint move, bone rotate, bone length, add/remove
   custom joints. The source capture remains untouched until the user exports. */
const GDKRigUI = (() => {
  "use strict";
  if (typeof document === "undefined") return null;
  const R = GDKRigEdit,
    S = typeof GDKSkeleton !== "undefined" ? GDKSkeleton : null,
    $ = (id) => document.getElementById(id);
  let working = null,
    base = null,
    selected = null,
    frame = 0,
    log = [];

  /* The skeleton UI keeps its own clip in closure scope; the rig editor mirrors edits
   through the same public events and a snapshot exposed on the workspace element. */
  function readClip() {
    const el = $("skWorkspace");
    if (el && el._gdkClip) return el._gdkClip;
    return null;
  }
  function writeClip(next) {
    const el = $("skWorkspace");
    if (!el) return;
    el._gdkClip = next;
    document.dispatchEvent(new CustomEvent("gdk-rig-apply", { detail: next }));
  }
  function refresh() {
    const c = readClip();
    working = c;
    base = base || (c ? R.clone(c) : null);
    render();
  }

  function missingJoints(c) {
    if (!c || !Array.isArray(c.frames) || !Array.isArray(R.names)) return [];
    const out = [];
    for (const f of c.frames) {
      for (const n of R.names) {
        if (!f.joints || !f.joints[n] || !f.joints[n].p) {
          out.push(f.frame != null ? f.frame : 0);
          break;
        }
      }
    }
    return out;
  }
  function render() {
    const c = working;
    const jointSel = $("rigJoint"),
      frameIn = $("rigFrame"),
      x = $("rigX"),
      y = $("rigY"),
      z = $("rigZ"),
      status = $("rigStatus");
    const missing = missingJoints(c);
    const exportBtn = $("rigExportGltf");
    if (exportBtn) exportBtn.disabled = !c || missing.length > 0;
    if ($("rigExportHint")) {
      $("rigExportHint").textContent = !c
        ? "Load a skeletal clip first."
        : missing.length
          ? "Export blocked: " + missing.length + " of " + c.frames.length + " frames are missing joints. Repair or fill them, then recheck."
          : "All frames have joints; export is enabled.";
    }
    if (!c) {
      if (status)
        status.textContent = "Load a skeletal clip in Motion Capture first.";
      if ($("rigPanelBody")) $("rigPanelBody").hidden = true;
      return;
    }
    if ($("rigPanelBody")) $("rigPanelBody").hidden = false;
    const names = Object.keys(c.frames?.[0]?.joints || {});
    if (jointSel && jointSel.options.length !== names.length) {
      jointSel.innerHTML = "";
      for (const n of names) {
        const o = document.createElement("option");
        o.value = n;
        o.textContent = n;
        jointSel.appendChild(o);
      }
    }
    frame = Math.min(
      Math.max(0, frame),
      Math.max(0, (c.frames?.length || 1) - 1),
    );
    if (frameIn) {
      frameIn.max = Math.max(0, (c.frames?.length || 1) - 1);
      frameIn.value = frame;
    }
    if (selected && c.frames?.[frame]?.joints?.[selected]) {
      const p = c.frames[frame].joints[selected].p;
      if (x) x.value = p[0];
      if (y) y.value = p[1];
      if (z) z.value = p[2];
    }
    const fps = c.fps ? c.fps + " fps" : "";
    const extra = c.extensions?.joints ? Object.keys(c.extensions.joints) : [];
    if (status)
      status.textContent =
        (c.space || "") +
        " · " +
        (c.frames?.length || 0) +
        " frames " +
        fps +
        (extra.length
          ? " · " +
            extra.length +
            " custom joint" +
            (extra.length === 1 ? "" : "s")
          : "") +
        " · " +
        log.length +
        " manual edit" +
        (log.length === 1 ? "" : "s");
    if ($("rigLog"))
      $("rigLog").textContent = log.length
        ? log.slice(-6).join(" · ")
        : "No manual edits yet.";
  }
  function withFrame() {
    const c = readClip();
    if (!c) throw Error("No skeletal clip loaded.");
    frame = Math.min(
      Math.max(0, frame),
      Math.max(0, (c.frames?.length || 1) - 1),
    );
    return c;
  }
  function editJoint() {
    const c = withFrame(),
      n = $("rigJoint").value;
    if (!n) return;
    const p = [
      Number($("rigX").value),
      Number($("rigY").value),
      Number($("rigZ").value),
    ];
    try {
      const next = R.applyJointEdit(c, frame, n, p);
      working = next;
      writeClip(next);
      log.push("move " + n + "@" + frame);
      selected = n;
      render();
      $("rigStatus").textContent =
        "Joint " + n + " moved on frame " + frame + ".";
    } catch (e) {
      $("rigStatus").textContent = e.message;
    }
  }
  function rotateBone() {
    const c = withFrame(),
      n = $("rigJoint").value,
      axis = $("rigRotAxis")?.value || "x",
      rad = (Number($("rigRotDeg")?.value || 0) * Math.PI) / 180;
    try {
      const next = R.rotateBone(c, frame, n, axis, rad);
      working = next;
      writeClip(next);
      log.push(
        "rotate " + n + " " + axis + " " + ($("rigRotDeg")?.value || 0) + "°",
      );
      render();
      $("rigStatus").textContent =
        "Rotated " +
        n +
        " " +
        axis +
        " by " +
        ($("rigRotDeg")?.value || 0) +
        "°. Run Repair & recheck to enforce lengths.";
    } catch (e) {
      $("rigStatus").textContent = e.message;
    }
  }
  function setLength() {
    const c = withFrame(),
      n = $("rigJoint").value,
      len = Number($("rigLength").value);
    try {
      const next = R.setBoneLength(c, n, len);
      working = next;
      writeClip(next);
      log.push("length " + n + "=" + len);
      render();
      $("rigStatus").textContent = "Bone length set for " + n + ".";
    } catch (e) {
      $("rigStatus").textContent = e.message;
    }
  }
  function addCustom() {
    const c = withFrame(),
      n = ($("rigNewName")?.value || "").trim(),
      p = [
        Number($("rigNewX")?.value || 0),
        Number($("rigNewY")?.value || 0),
        Number($("rigNewZ")?.value || 0),
      ];
    try {
      const next = R.addJoint(c, n, p, $("rigJoint").value || null);
      working = next;
      writeClip(next);
      log.push("add " + n);
      render();
      $("rigStatus").textContent = "Custom joint " + n + " recorded.";
    } catch (e) {
      $("rigStatus").textContent = e.message;
    }
  }
  function removeCustom() {
    const c = withFrame(),
      n = $("rigJoint").value;
    try {
      const next = R.removeJoint(c, n);
      working = next;
      writeClip(next);
      log.push("remove " + n);
      render();
      $("rigStatus").textContent = "Marked " + n + " hidden for export.";
    } catch (e) {
      $("rigStatus").textContent = e.message;
    }
  }
  function download(name, data, type = "application/json") {
    const blob = new Blob(
      [typeof data === "string" ? data : JSON.stringify(data)],
      { type },
    );
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
  }
  function exportGltf() {
    const c = readClip();
    if (!c) {
      $("rigStatus").textContent = "No skeletal clip loaded.";
      return;
    }
    if (!S) {
      $("rigStatus").textContent = "Skeleton core unavailable.";
      return;
    }
    try {
      const meshName = $("rigSkinMesh")?.value || "";
      const model = (typeof STUDIO !== "undefined" && Array.isArray(STUDIO.models))
        ? STUDIO.models.find((m) => m.file === meshName || m.id === meshName)
        : null;
      const opts = {
        rotation: !!$("rigExportRotation")?.checked,
        skin: !!$("rigExportSkin")?.checked,
      };
      if (model && Array.isArray(model.parts) && model.parts.length) {
        opts.mesh = model.parts;
        opts.meshName = model.file.replace(/\.[^.]+$/, "") + "_skin";
      }
      const gltf = R.skeletonGltf(c, S, opts);
      const data = R.rigReport(c, $("rigEngine")?.value || "unreal-5.9");
      data.export = { ...opts, mesh: opts.mesh ? opts.meshName : null };
      const skin = gltf.asset?.extras?.skin;
      if (skin) data.skin = skin;
      download("skeleton_edited.gltf", JSON.stringify(gltf));
      download("rig_export_report.json", JSON.stringify(data, null, 2));
      $("rigStatus").textContent =
        "Exported skeleton_edited.gltf and rig_export_report.json for " +
        data.engine_label +
        (skin ? " (" + skin.source + ", " + (skin.vertices || 0) + " vertices)." : ".");
    } catch (e) {
      $("rigStatus").textContent = "Export blocked: " + e.message;
    }
  }
  function exportReport() {
    const c = readClip();
    if (!c) {
      $("rigStatus").textContent = "No skeletal clip loaded.";
      return;
    }
    const data = R.rigReport(c, $("rigEngine")?.value || "unreal-5.9");
    download("rig_export_report.json", JSON.stringify(data, null, 2));
    $("rigStatus").textContent = "Exported rig export report.";
  }
  function repairAndRecheck() {
    const c = readClip();
    if (!c) {
      $("rigStatus").textContent = "No skeletal clip loaded.";
      return;
    }
    if (!S || !S.repair) {
      $("rigStatus").textContent = "Skeleton repair unavailable.";
      return;
    }
    try {
      const repaired = S.repair(c).clip;
      working = repaired;
      writeClip(repaired);
      log.push("repair");
      render();
      const missing = missingJoints(repaired);
      $("rigStatus").textContent = missing.length
        ? "Repaired; " + missing.length + " frame(s) still lack joints. Fix per joint, then recheck."
        : "Repaired; all frames have joints. Export is enabled.";
    } catch (e) {
      $("rigStatus").textContent = "Repair failed: " + e.message;
    }
  }
  function populateSkinMeshes() {
    const sel = $("rigSkinMesh");
    if (!sel) return;
    const models = (typeof STUDIO !== "undefined" && Array.isArray(STUDIO.models)) ? STUDIO.models : [];
    const current = sel.value;
    sel.innerHTML = "";
    const opt0 = document.createElement("option");
    opt0.value = "";
    opt0.textContent = "Rigid joint cubes (fallback)";
    sel.appendChild(opt0);
    for (const m of models) {
      if (!m || !Array.isArray(m.parts) || !m.parts.length) continue;
      const o = document.createElement("option");
      o.value = m.file;
      o.textContent = m.file + " (" + m.parts.length + " parts)";
      sel.appendChild(o);
    }
    if ([...sel.options].some((o) => o.value === current)) sel.value = current;
  }
  function init() {
    if (!$("rigPanel")) return;
    populateSkinMeshes();
    $("rigJoint")?.addEventListener("change", () => {
      selected = $("rigJoint").value;
      render();
    });
    $("rigFrame")?.addEventListener("input", () => {
      frame = Number($("rigFrame").value) || 0;
      render();
    });
    $("rigApply")?.addEventListener("click", editJoint);
    $("rigRotate")?.addEventListener("click", rotateBone);
    $("rigSetLength")?.addEventListener("click", setLength);
    $("rigAddJoint")?.addEventListener("click", addCustom);
    $("rigRemoveJoint")?.addEventListener("click", removeCustom);
    $("rigExportGltf")?.addEventListener("click", exportGltf);
    $("rigRepair")?.addEventListener("click", repairAndRecheck);
    $("rigExportReport")?.addEventListener("click", exportReport);
    $("rigResetAll")?.addEventListener("click", () => {
      if (base) {
        writeClip(R.clone(base));
        log = [];
        render();
        $("rigStatus").textContent = "Restored the loaded clip.";
      }
    });
    document.addEventListener("gdk-room-change", (e) => {
      if (e.detail === "motion") {
        populateSkinMeshes();
        refresh();
      }
    });
    document.addEventListener("gdk-rig-sync", refresh);
    if (typeof readinessShader === "undefined") {
    }
    refresh();
  }
  if (document.readyState === "loading")
    document.addEventListener("DOMContentLoaded", init);
  else init();
  return {
    refresh,
    populateSkinMeshes,
    editJoint,
    rotateBone,
    setLength,
    addCustom,
    removeCustom,
    exportGltf,
    exportReport,
    repairAndRecheck,
    getLog: () => log.slice(),
  };
})();
