po /* V25 binary export UI: tuned GLB from the Model room and tuned WAV from Sound & Mix.
   Uses the embedded preview geometry and audio the studio already holds; no server call. */
const GDKBinaryExportUI = (() => {
  'use strict';
  if (typeof document === 'undefined') return null;
  const B = typeof GDKBinaryExport !== 'undefined' ? GDKBinaryExport : null;
  const $ = (id) => document.getElementById(id);

  function download(name, bytes, type) {
    const blob = new Blob([bytes], { type });
    const a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    a.click();
  }

  function exportModel() {
    const status = $('modelExportStatus');
    if (!B) return;
    try {
      const idx = typeof curModelIdx !== 'undefined' ? curModelIdx : 0;
      const model = STUDIO.models[idx];
      if (!model) throw Error('No model loaded');
      /* Collect the tuned transforms for every part from the PATCH record. */
      const rec = (typeof PATCH !== 'undefined' && PATCH.models[model.file]) || {};
      const transforms = {};
      for (const [part, t] of Object.entries(rec)) {
        transforms[part] = { scale: t.scale ?? 1, dx: t.dx ?? 0, dy: t.dy ?? 0, dz: t.dz ?? 0 };
      }
      const out = B.exportTunedGlb(model, transforms);
      download(model.file.replace(/\.[^.]+$/, '') + '_tuned.glb', out.bytes, 'model/gltf-binary');
      status.textContent = 'Exported tuned GLB (' + out.vertices + ' vertices, ' + out.triangles + ' triangles). Preview geometry, not the full source mesh.';
    } catch (e) {
      status.textContent = 'GLB export failed: ' + e.message;
    }
  }

  function exportAudio() {
    const status = $('audioExportStatus');
    if (!B) return;
    try {
      const idx = typeof curAudioIdx !== 'undefined' ? curAudioIdx : 0;
      const item = STUDIO.audio[idx];
      if (!item) throw Error('No audio loaded');
      const cfg = (typeof PATCH !== 'undefined' && PATCH.audio[item.file]) || {};
      const out = B.exportTunedWav(item, cfg);
      download(item.file.replace(/\.[^.]+$/, '') + '_tuned.wav', out.bytes, 'audio/wav');
      status.textContent = 'Exported tuned WAV (' + out.sampleRate + ' Hz, mono, ' + out.samples + ' samples).';
    } catch (e) {
      status.textContent = 'WAV export failed: ' + e.message;
    }
  }

  function init() {
    $('modelExportGlb')?.addEventListener('click', exportModel);
    $('audioExportWav')?.addEventListener('click', exportAudio);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
  return { exportModel, exportAudio };
})();