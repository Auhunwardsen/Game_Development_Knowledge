# Studio integrated asset trial
Scope: hub tooling and isolated trial asset. No production project edits or training.

## Retrain candidates (before repairs)
- skill: NEW under game-dev/tools-and-content-pipeline/asset-pipeline
  domain: pipeline
  project_profile: generic
  failed: V4 reported ok on missing files, zero model scale, invalid animation timing, and escaping project paths.
  cause: patch application trusted input and wrote each file immediately.
  rule: preflight paths, ranges and requested operations; stage supported outputs before replacing originals; explicit rejection and deferred recipes.
  check: invalid later edit cannot modify earlier model; missing/ambiguous/escaping paths rejected; valid multi-room patch remains compatible.
  source: observed only (independent QA trial).
- skill: NEW under game-dev/interfaces-and-accessibility/ux-testing
  domain: pipeline
  project_profile: generic
  failed: no reproducible combined asset and cross-tool handoff proof.
  cause: isolated room tests did not measure actual asset coordinates, texture, timeline, audio and engine import.
  rule: preserve provenance, compare numerical source-to-export and engine playback, and state unsupported/unchecked operations rather than reporting universal compliance.
  check: web-source digest, animation keyframes, native imported mesh and texture, linked cue, scene and rollback test.
  source: observed only.
- skill: NEW under game-dev/rigging-and-animation/skeletal-rigging
  domain: animation
  project_profile: generic
  failed: duplicate landmark IDs overwrote earlier observations, inconsistent manual confidence was trusted; zero-scale glTF markers triggered 97 native Godot quaternion errors.
  rule: reject duplicate observations and invalid manual confidence, use explicitly tiny nonzero scale for missing markers; capture accuracy and root-relative loop limits remain separate.
  check: duplicated ID and inconsistent manual metadata fail; native marker import produces no zero Basis errors.
  source: observed only (independent animation and engine QA).
- skill: NEW under game-dev/geometry-and-asset-modeling/video-modeling
  domain: animation
  project_profile: generic
  failed: repeated texture yielded 14.42 pixel error with matching confidence 1.
  rule: reject equally good spatially distinct alternatives; confidence describes template similarity, not verified physical motion.
  check: synthetic periodic pattern yields no accepted match, unique shifted patch retains precision.
  source: observed only.

## Results and scope
- Three independent roles: asset-toolchain (web source, geometry, texture and reimport), human-animation (known-truth pixel and skeletal measurements), QA-grader (baseline rejection, repair recheck, final native asset approval).
- 53 focused Studio tests and 27 Tier 0 tests passed. The initial independently broken patch matrix was fixed; explicit failures now reject, with original byte hashes unchanged. Sprite and lighting recipe notes remain deferred by the generic patcher, not claimed as applied.
- The repeated-pattern feature ambiguity, duplicate pose IDs, inconsistent correction confidence and zero-scale marker import defects were corrected. Repetitive tracking may have low coverage; uncalibrated video has no absolute world motion truth.
- Trial crate: 1,620 triangles, 15 mesh instances, three materials, embedded 512² albedo, 1.00 × 0.74 × 0.76 m. CC0 source texture, original geometry. No raw downloaded JPEG or video retained.
- Actual four-room patch on isolated copies, motion feature-inspired GLB slide, source sprite preview and validated GUI layout. Godot 4.8 native proof includes mesh, texture, animation, collision-shape following, WAV, camera, lighting and simple manually wired playback UI. 64 baked native keys; max evaluated/collider error 1.056 mm on 2 mm trial tolerance; 0 warnings/errors on final run. Audio -16.03 LUFS, -2.89 dBTP, cue/contact same frame (25/12).
- This is a scoped asset/bench trial, not no-issues certification of all nine rooms. No browser binary, visual browser screenshots, actual monocular human pose inference, skin/rotation retarget, all-format native export, production collision sweep, GPU performance or other engine tests. The Studio model viewport is geometry/flat-color preview, not material-faithful rendering. GUI layout is a separate exported document; Godot UI and light are wired explicitly, not automatic import. No training.
