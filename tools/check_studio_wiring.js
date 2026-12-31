/* Integration check: every studio module, new element ID and onclick/event handler in the
   generated V25 HTML must be present and connected. Also checks the module files load in
   Node where they are pure (no DOM). Usage: node tools/check_studio_wiring.js [html] */
const fs = require('fs');
const path = require('path');
const ROOT = path.resolve(__dirname, '..');
const htmlPath = path.resolve(process.argv[2] || path.join(ROOT, 'studio/modules/regular_workspace.html'));
const html = fs.readFileSync(htmlPath, 'utf8');
const uiDir = path.join(ROOT, 'tools', 'studio_ui');

const problems = [];
const ok = (cond, msg) => { if (!cond) problems.push(msg); };

// Creator Studio is a single generated shell. V25's standalone keyframe/rig
// element IDs are intentionally not part of its merged workspace contract.
if (html.includes('id="creator-app"') && html.includes('id="workspace-nav"')) {
  for (const label of ['Scene Builder', 'Image & Capture', 'Asset Exchange', 'GUI Designer', 'Validate & Export', 'Motion Capture']) {
    ok(html.includes(label), 'merged workspace label missing: ' + label);
  }
  ok(!/<iframe\b/i.test(html), 'merged dashboard must not nest iframe workspaces');
  ok(html.includes('setCreatorWorkspace'), 'Creator workspace handler is not exported to the shell');
  ok(html.includes('id="creator-app"') && html.includes('id="studio-app"'), 'merged shell roots missing');
  console.log(JSON.stringify({ ok: problems.length === 0, problems, contract: 'merged Creator Studio' }, null, 2));
  process.exitCode = problems.length ? 1 : 0;
  return;
}

/* 1) Every V25 module constant is present in the generated page. */
const modules = ['GDKKeyframes', 'GDKRigEdit', 'GDKBinaryExport', 'GDKAssetSources', 'GDKDeepLink', 'GDKWorkspaceShell', 'GDKNarrative', 'GDKProduction', 'GDKAssetSourcesUI', 'GDKBinaryExportUI', 'GDKRigUI', 'GDKKeyframeUI'];
for (const m of modules) ok(html.includes('const ' + m) || html.includes(m + ' = (()'), 'missing module constant ' + m);

/* 2) Every new element ID referenced by a UI script exists in the HTML. */
const scripts = ['keyframe_ui.js', 'rig_export_ui.js', 'binary_export_ui.js', 'asset_sources_ui.js', 'deeplink_ui.js', 'workspace_shell.js'];
const idRefs = new Set();
for (const s of scripts) {
  const src = fs.readFileSync(path.join(uiDir, s), 'utf8');
  for (const m of src.matchAll(/\$\("([A-Za-z0-9_]+)"\)/g)) idRefs.add(m[1]);
  for (const m of src.matchAll(/getElementById\("([A-Za-z0-9_]+)"\)/g)) idRefs.add(m[1]);
}
const htmlIds = new Set([...html.matchAll(/id="([A-Za-z0-9_]+)"/g)].map((m) => m[1]));
const dynamic = new Set(['room-', 'tab-']); // built from room names, checked below
for (const id of idRefs) {
  if (htmlIds.has(id)) continue;
  if (id.startsWith('wsFocus-') || id.startsWith('tab-') || id.startsWith('room-') || id === 'wsShellStyle') continue; // generated
  problems.push('UI script references missing id: ' + id);
}

/* 3) Every new feature ID must be present and unique. */
const newIds = ['kfEase', 'kfExportClip', 'modelExportGlb', 'modelExportStatus', 'audioExportWav', 'audioExportStatus', 'rigExportRotation', 'rigExportSkin', 'rigSkinMesh', 'rigRepair', 'exSourceAdd', 'exSourceList', 'kfValuePreview', 'animFocus'];
for (const id of newIds) ok(htmlIds.has(id), 'missing new element id: ' + id);
const allIds = [...html.matchAll(/id="([A-Za-z0-9_]+)"/g)].map((m) => m[1]);
const dupes = allIds.filter((id, i) => allIds.indexOf(id) !== i);
ok(dupes.length === 0, 'duplicate element ids: ' + [...new Set(dupes)].join(', '));

/* 4) Every module used by another module is loaded before the consumer in the page. */
const order = ['keyframe_core.js', 'keyframe_ui.js', 'rig_export.js', 'rig_export_ui.js', 'binary_export.js', 'binary_export_ui.js', 'asset_sources.js', 'asset_sources_ui.js', 'deeplink.js', 'deeplink_ui.js', 'workspace_shell.js'];
const gdkFileOrder = (() => {
  const g = fs.readFileSync(path.join(ROOT, 'tools', 'gdk_studio.py'), 'utf8');
  return g;
})();
for (const f of order) ok(gdkFileOrder.includes("'" + f + "'"), 'gdk_studio.py does not load ' + f);
const kfIndex = gdkFileOrder.indexOf("'keyframe_core.js'");
const kfUiIndex = gdkFileOrder.indexOf("'keyframe_ui.js'");
ok(kfIndex < kfUiIndex, 'keyframe_core must load before keyframe_ui');
const rigIndex = gdkFileOrder.indexOf("'rig_export.js'");
ok(rigIndex >= 0 && rigIndex < gdkFileOrder.indexOf("'rig_export_ui.js'"), 'rig_export must load before rig_export_ui');

/* 5) Pure (DOM-free) modules load in Node and expose their API. */
function need(mod, keys) {
  try {
    const m = require(path.join(uiDir, mod));
    for (const k of keys) ok(typeof m[k] !== 'undefined', mod + ' missing export ' + k);
  } catch (e) {
    problems.push('cannot require ' + mod + ': ' + e.message);
  }
}
need('keyframe_core.js', ['setKey', 'setEase', 'linear', 'exportKeys', 'exportClip', 'bake', 'applyKeys']);
need('rig_export.js', ['skeletonGltf', 'rigReport', 'keyframeGltf', 'applyJointEdit', 'removeJoint', 'addJoint']);
need('binary_export.js', ['encodeWav', 'parseWav', 'tuneAudio', 'exportTunedWav', 'exportTunedGlb']);
need('audio_seam_core.js', ['analyze']);
need('narrative_core.js', ['validate', 'audit', 'begin', 'step', 'available', 'sample']);
need('asset_sources.js', ['add', 'forFile', 'toText', 'demo']);
need('deeplink.js', ['build', 'parse', 'hash', 'selftest']);
need('workspace_shell.js', ['rooms', 'nextRoom', 'focusRoom', 'summary']);

/* 6) The rig-export options are wired end to end: UI reads checkboxes, core accepts them. */
const rigUi = fs.readFileSync(path.join(uiDir, 'rig_export_ui.js'), 'utf8');
ok(rigUi.includes('rigExportRotation'), 'rig_export_ui does not read rigExportRotation');
ok(rigUi.includes('rigExportSkin'), 'rig_export_ui does not read rigExportSkin');
ok(rigUi.includes('rigSkinMesh'), 'rig_export_ui does not read rigSkinMesh');
ok(rigUi.includes('opts.mesh = model.parts') || rigUi.includes("opts.mesh = model.parts"), 'rig_export_ui does not pass mesh parts to skeletonGltf');
ok(rigUi.includes('skeletonGltf(c, S, opts)'), 'rig_export_ui does not pass options to skeletonGltf');

/* 7) The keyframe UI wires the new ease + clip export. */
const kfUi = fs.readFileSync(path.join(uiDir, 'keyframe_ui.js'), 'utf8');
for (const s of ['kfEase', 'kfExportClip', 'setEase', 'trackClipChange']) ok(kfUi.includes(s), 'keyframe_ui missing ' + s);

/* 8) Binary export UI wires the two buttons and uses the embedded data. */
const binUi = fs.readFileSync(path.join(uiDir, 'binary_export_ui.js'), 'utf8');
for (const s of ['modelExportGlb', 'audioExportWav', 'exportTunedGlb', 'exportTunedWav']) ok(binUi.includes(s), 'binary_export_ui missing ' + s);

if (problems.length) {
  console.log(JSON.stringify({ ok: false, problems }, null, 2));
  process.exit(1);
}
console.log(JSON.stringify({ ok: true, modules: modules.length, idsChecked: newIds.length, htmlIds: htmlIds.size }, null, 2));
