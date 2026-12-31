/* Round-trip validator for the rig/engine export.
   Usage: node tools/validate_rig_export.js
   Runs the official glTF 2.0 Validator (gltf-validator) over the translation, rotation,
   joint-cube skin and real-mesh skin exports built from the synthetic skeleton demo.
   If the validator package is not installed it reports SKIPPED (never a pass). */
const path = require('path');
const os = require('os');
const ROOT = path.resolve(__dirname, '..');

function loadValidator() {
  const candidates = [
    path.join(ROOT, 'node_modules', 'gltf-validator'),
    path.join(os.tmpdir(), 'gdk-gltfval', 'node_modules', 'gltf-validator'),
  ];
  for (const c of candidates) {
    try {
      return require(c);
    } catch {}
  }
  return null;
}

(async () => {
  const validator = loadValidator();
  if (!validator) {
    console.log(JSON.stringify({ ok: false, status: 'SKIPPED', reason: 'gltf-validator not installed' }));
    process.exit(0);
  }
  const S = require(path.join(ROOT, 'tools', 'studio_ui', 'skeleton_core.js'));
  const R = require(path.join(ROOT, 'tools', 'studio_ui', 'rig_export.js'));
  const clip = S.repair(S.demo()).clip;
  const mesh = [
    {
      name: 'hero_body',
      v: [[-0.3, 0.9, 0.2], [0.3, 0.9, 0.2], [0.3, 1.6, 0.0], [-0.3, 1.5, 0.1]],
      f: [[0, 1, 2], [1, 2, 3]],
    },
  ];
  const files = {
    translation: R.skeletonGltf(clip, S),
    rotation: R.skeletonGltf(clip, S, { rotation: true }),
    skin: R.skeletonGltf(clip, S, { rotation: true, skin: true }),
    meshskin: R.skeletonGltf(clip, S, {
      rotation: true,
      skin: true,
      mesh,
      meshName: 'hero_skin',
    }),
  };
  const results = {};
  let ok = true;
  for (const [name, gltf] of Object.entries(files)) {
    const r = await validator.validateBytes(new Uint8Array(Buffer.from(JSON.stringify(gltf))), { maxIssues: 50 });
    results[name] = { errors: r.issues.numErrors, warnings: r.issues.numWarnings };
    if (r.issues.numErrors > 0) ok = false;
  }
  console.log(JSON.stringify({ ok, results }, null, 2));
  process.exit(ok ? 0 : 1);
})();