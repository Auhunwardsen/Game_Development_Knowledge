# Studio V25 — one workspace shell, real rig/keyframe editing, engine export and asset sources

V25 makes every studio room read as one docked workspace and turns Animation and Motion
Capture from viewers into editors. It keeps every prior room, element ID and patch contract.

## What changed

- **Shared workspace shell (`workspace_shell.css`, `workspace_shell.js`).** The seven
  asset/editor rooms (Animation, 3D Model, Sound & Mix, Sprite & Palette, Lighting & VFX,
  Level & Arena, Motion Capture) use the V24 dock: a heading row, an outliner, a large
  viewport and an inspector. Rooms with no outliner use two columns so the stage is not
  squeezed; wide rooms collapse to one column on small screens. Exchange, Designer and
  Narrative keep their own inner grids and receive the shared heading/metrics styling.
- **Keyframe editor (`keyframe_core.js`, `keyframe_ui.js`, Animation inspector).** Authored
  keys sit beside the measured samples; a ramp between authored keys is drawn over the
  trace. Add/remove a key, edit its value and frame, step between keys, undo, export and
  import `gdk-keyframes/1` JSON or glTF. Measured samples are never mutated; `bake()` returns
  a copy for preview. Keyframe edits travel in the existing patch shape
  `clips.<file>.keys.<track>.<frame>`, validated by `studio_patch_guard.py`.
- **Rig editing (`rig_export.js`, `rig_export_ui.js`, Motion Capture).** Move a joint, rotate a
  bone about its joint, set a bone length, add a custom joint or hide a joint on the loaded
  skeleton clip. Edits are reversible copies; the loaded capture stays intact until export.
  A "Repair & recheck" action runs the existing skeleton repair before export.
- **Engine export.** A self-contained glTF 2.0 of the edited skeleton clip (translation
  channels, stable glTF core only) plus an engine-neutral `gdk-rig-export/1` report with
  target-specific notes for Unreal Engine 5.9 and a generic Godot/Unity/Blender/future-UE
  path. No engine binary is invoked and no engine result is claimed.
- **Asset sources (`asset_sources.js`, `asset_sources_ui.js`, Asset Exchange).** Record which
  provider and license each local file came from (CC0, free/permissive, local/original) with
  an optional http(s) URL. The studio never downloads or fabricates a license.
- **Deep links (`deeplink.js`, `deeplink_ui.js`).** Open a room from `#gdk=...`.
- **Per-key easing (`keyframe_core.js`).** Each key carries an easing for the segment that
  starts at it: linear, step (hold), ease-in, ease-out or ease-in-out. Easing travels in the
  keyframe export and the baked preview/bake; linear stays the default.
- **Animation clip export (`exportClip`).** A `gdk-animation-clip/1` JSON with fps, duration,
  named events, the SFX frame and dense per-frame baked values per track, for a runtime that
  needs no interpolation logic of its own. No rig node is inferred for a 2D trace.
- **Rig rotation and skin (`skeletonGltf(clip, S, {rotation, skin, mesh})`).** Optional
  rotation channels (a quaternion per joint from the rest bone direction to the frame
  direction) and an optional skin. With `mesh` (the model's real geometry) every vertex is
  auto-weighted to the skeleton by inverse squared distance to each bone segment, keeping the
  four strongest influences normalized to 1 (`JOINTS_0` UNSIGNED_SHORT, `WEIGHTS_0`), with
  column-major inverse-bind matrices. Without a mesh it falls back to a small rigid cube per
  joint so the skin contract can still be checked; that fallback is not a character mesh.
  The Rig panel's **Skin mesh** select chooses a loaded model to weight. Validated with the
  official glTF 2.0 Validator (`tools/validate_rig_export.js`): 0 errors, 0 warnings on
  translation, rotation, joint-cube skin and real-mesh skin.
- **In-browser binary export (`binary_export.js`, `binary_export_ui.js`).** Model exports a
  tuned `.glb` built from the preview geometry with the part transforms; Sound & Mix exports
  a tuned `.wav` (trim, pitch, shelf, gain, ceiling) re-encoded from the embedded audio.
- **Narrative numeric variables (`narrative_core.js`).** Named variables with an initial
  value, choice conditions (`when`) and additive changes (`set`), alongside monotonic facts.
  Bounded state exploration cap raised to 16,384; truncation still reports `UNCHECKED`.
- **Loop-seam audio test (`audio_seam_core.js`).** A looping sound cue now gets a measured
  seam/phase-continuity check (seam jump vs peak, slope reversal, head/tail RMS) from the
  embedded audio, filling the check the sound-match audit previously deferred to a note.
  Without a seam supplied, the deferred note remains.
- **Integration checks.** `tools/check_studio_wiring.js` verifies every module, new element
  ID and handler is present and loaded in order; `tools/validate_rig_export.js` runs the glTF
  validator over the four export modes.

## Constraints kept

- Animation and every room retain all earlier element IDs; V24's animation workspace keeps
  its own V24 contract.
- No native engine, GPU, or real-engine import was run: engine export is data plus notes.
  Browser visual/behavior checks were run with headless Chrome (see below).
- Synthetic QA clips remain test fixtures and are not production assets.

## Build and verify

```
python tools/build_studio_v25.py           # rebuild Game_Knowledge_Studio_V25.html from the V24 payload
python -m unittest tests.test_studio_v25   # V25 unit + generated-HTML + patch tests
node tools/check_studio_wiring.js          # all modules/IDs/handlers wired and loaded in order
node tools/validate_rig_export.js          # glTF validator over translation/rotation/skin export
node tools/browser_smoke.js Game_Knowledge_Studio_V25.html --interact   # headless Chrome check
node tools/browser_shot.js Game_Knowledge_Studio_V25.html motion shot.png 1440 1100
```

The build keeps the V24 workspace identity and clip data. The V24 payload stores extracted
previews rather than source files, so model/audio/sprite/source assets are not carried into
the V25 standalone build; use `gdk_studio.py` on the project directory to include them.
