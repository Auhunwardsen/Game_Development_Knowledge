# V13–V20 development upgrade
Hub-only work, no training or game edits. Keeps V12 rooms, IDs and workflows. Version labels identify scoped implementations, not production certification.

## Retrain candidates recorded before implementation
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: imported file metadata and tuning patches are session-only; use a bounded versioned registry with explicit recovery, dependency validation, undo, and atomic storage; test corrupted snapshots and cyclic links. Source: observed only.
- NEW under game-dev/geometry-and-asset-modeling/mesh-validation: byte conversion is not geometry validation; independently validate accessor bounds, skin weights, normals, triangle indices and material factors; repair only explicitly supported formats, new output, recheck. Source: observed only.
- NEW under game-dev/rigging-and-animation/skeletal-rigging: direction tracks cannot be interpreted as skinned retargets; serialize validated rotation hierarchy and explicit root motion, mark missing target skin/twist. Source: observed only.
- NEW under game-dev/level-design: visual layout is not traversability; run bounded grid connectivity on explicit blocked cells and distinguish grid reachability from native navigation. Source: observed only.
- NEW under game-dev/audio-and-music/audio-modeling: sample peak is not true peak; measure source/mix independently using FFmpeg and report seam error and loudness separately. Source: observed only.
- NEW under game-dev/performance-optimization: inactive animation RAF loops and repeated heavy work waste energy; schedule only during playback, cancel on hidden tabs, bound inputs, move heavy processing to a single worker, measure core latency. Source: observed only.
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: one maker check cannot certify delivery; maintain explicit independent evidence slots and missing checks, never mark shipping from UI alone. Source: observed only.

## Scope and honest status
| Stage | Implemented | Remaining |
|---|---|---|
| V13 | Shared 500-record reference registry, bounded dependencies, cycle rejection, metadata undo/redo, debounced autosave, previous snapshot, explicit import/export and recovered tuning-patch export | raw media persistence, full state restore into all editors, collaborative synchronization |
| V14 | Independent GLB/accessor/material/mesh/skin checks, triangle OBJ deduplication and degenerate removal in new files; opt-in native textured Cycles preview | live texture-map PBR, UV authoring, topology editing, native material baking |
| V15 | Rotation-bearing canonical glTF export with root motion, preserved V12 positional repair; native Godot rotation import trial | actual video model inference, general target bind-pose/skin retargeting, face/hands/cloth |
| V16 | Bounded interactive grid reachability, capped deterministic particle diagnostic and engine-neutral effect recipe | full native navmesh, terrain, physics, destruction and production VFX simulation |
| V17 | Single short-lived worker for eight-layer Foley render, transferable sample buffers, cancellation/compatibility mode; native FFmpeg true peak + LUFS checks | acoustic/room simulation, loop seam check, independent listening and spatial device validation |
| V18 | Bounded sequential batch conversion with output preflight and source hashes, no overwrite, relative path guard; opt-in Blender preview and Godot import evidence | direct Unreal/Unity export, FBX/BVH/USD round trip, native command invocation from browser |
| V19 | Lazy initialization of six heavy rooms, animation demand scheduling, hidden-tab pause, low/balanced/high quality selection, particle caps, no idle emitter, bounded inputs; repeatable CPU microbenchmarks | representative browser/GPU/phone/VRAM/battery profiling; some legacy operations still on main thread |
| V20 | Reference dependency and rights-review report, CLI preflight/evidence, separated approval requirements, original tools preserved | independent human and agent verdicts, all-engine certification, full Tier 1 result pending |

### Measured evidence
- 88/88 focused Studio tests (74 retained, 14 new), 27/27 Tier 0 tests. The 224-element V3 compatibility snapshot and all nine rooms remain. Final generated standalone: 324 unique IDs; JS parses in Node. The Chromium executable is absent; interactive UI, worker playback and mobile layout not tested in a real browser. Browser smoke expanded for execution on a supported installation.
- CPU-only Node v24 on this Linux EPYC 9V74 environment: 500-asset validation median 0.425 ms / p95 0.767 ms; 128×128 grid route median 0.333 ms / p95 0.480 ms; four one-second 48 kHz PCM layers and WAV encoding median 1.232 ms / p95 3.584 ms. Not browser latency, device energy or FPS. See included performance JSON. No unsupported performance guarantee.
- Real prior crate preflight: 1,620 triangles, 0 degenerate faces, 15 primitives, 3 materials, 1 texture; no implemented-check findings. Audio: 2.083333 s, 48 kHz mono, -20.1 LUFS, -1.5 dBTP, no implemented-check findings. Both remain REVIEW because rights/native/human approval are separate.
- Blender Cycles CPU preview: 320×320, 8 samples, 2 threads, textured crate visible. Installed build has no OpenImageDenoise, so a single corrected retry disabled denoising. Visible grain is expected in this low-cost preview; not a final render.
- Godot 4.8 native import: existing crate 15 mesh nodes, one motion track, 2.083333 s; synthetic 45-frame rotation fixture imported eight non-redundant rotation tracks and one root motion track (1.466667 s); pass, no errors/warnings. No skin or target character, so not full retarget certification.
- No new web media, no music or training, no external downloads. No remote push requested; local Git only.

### Quick start
1. Historical release notes. The standalone V20 dashboard has been retired; its surviving project and production workflows are available from Creator Studio. Choose Automatic or Low power for constrained devices. Select Save now to begin local recovery, or Recover if an earlier workspace exists. Media is not copied into the browser journal; relink files from your own storage.
2. Existing Studio rooms open lazily; motion and effect playback stop on background tabs. The Foley renderer uses one short-lived worker when permitted by the browser, with explicit compatibility mode available.
3. Native CLI commands are listed in `COMMANDS.md`. Use a new output filename; preflight never asserts shipping approval.
