# Studio V7–V12 production upgrade
Hub-only upgrade, no game or harness changes. Scope: retain nine rooms and existing controls. Production release numbers identify staged improvements, not certification.

## Retrain candidates (before implementation)
- NEW under game-dev/interfaces-and-accessibility/navigation: session-only settings are lost; use validated versioned local preferences and explicit snapshot exports, never automatically restore untrusted patches. Source: observed only.
- NEW under game-dev/rigging-and-animation/skeletal-rigging/retargeting: position-only marker export lacks rotational evidence; solve parent-relative direction quaternions from explicit rest directions, report unobservable twist and absent target skin. Reject planar, missing or degenerate observations. Source: observed only.
- NEW under game-dev/audio-and-music/audio-modeling: individually valid cues can clip when combined; measure resulting mix peaks before export, preserve explicit cue offsets and gains. Source: observed only.
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: previews and extension labels do not establish valid interchange; convert to a new file, re-read bytes, record hashes; reject unsupported input and never overwrite originals. Source: observed only.
- NEW under game-dev/performance-optimization: uncapped preview triangles and continuously polling inactive views waste resources; cap geometry and render on demand, report measured draw time not GPU frame rate. Source: observed only.
- NEW under game-dev/tools-and-content-pipeline/asset-pipeline: standalone checks do not establish shipping approval; export a typed evidence report, explicitly defer unavailable engine/human checks. Source: observed only.

## Implemented scope
| Stage | Implemented | Still pending |
|---|---|---|
| V7 | Production Center in Asset Exchange; graphite/light theme, bounded sidebar, saved room/density/quality settings, an explicit session snapshot of references and the tuning patch, extra WebGL model viewport with adjustable roughness/metalness | Dockable windows, full project/session autosave, texture-map PBR, HDRI/shadows |
| V8 | Compliance-gated directional local quaternions, shortest-arc solver including antiparallel cases, hemisphere continuity, first-frame rest positions and explicit limitations | actual MediaPipe inference, camera stabilization, target-rig bind pose, joint twist, hands, skinning/native retarget |
| V9 | Eight local cue layers, explicit start offsets and gain, 48 kHz mono WAV mix, sample-clipping rejection and audition control; existing semantic matching retained | full true-peak/loop analysis of mixed output, spatial/physical validation and human audition |
| V10 | CLI PNG/JPEG/WebP/TGA/BMP, WAV/FLAC/OGG/MP3, self-contained single-buffer GLB/glTF; no overwrite, temporary output, re-read and SHA-256 evidence | native Unity/Unreal/Blender round trips, FBX/BVH/USD interop, GUI invocation of native commands |
| V11 | Bounded preview triangles (8k/30k/80k), demand-driven WebGL and CPU submission measurement, input/audio bounds | measured hardware GPU frame rate, background worker queue, stress/VRAM profiling |
| V12 | Browser scoped evidence, CLI output integrity, broken twins, preserved V6 repair and patch guards | independent human verdict/all-engine delivery and full asset certification |

### Run and validate
```sh
python tools/gdk_studio.py --project-dir /path/to/game --studio all --out studio.html
python tools/studio_delivery.py input.glb output.gltf
python -m unittest discover -s tests -p 'test_studio*.py'
python tools/run_test_group.py tier0
```
- 74 Studio tests (63 retained + 11 new); 27 Tier 0 smoke tests passed. Node syntax and old 224-element V3 contract preserved. Chromium wrapper present but `/usr/lib/chromium/chromium` missing; interactive GUI/WebGL/audio playback SKIPPED. Do not infer a visual or hardware performance pass from script syntax.
- Actual V6 crate GLB → embedded glTF → GLB: the unpacked JSON including the embedded buffer was identical, 17 nodes and one animation. WAV → FLAC → WAV: 2.083333 s, mono 48 kHz; crate PNG → WebP: 512×512 RGB. Image conversion may be lossy; no perceptual approval. All source files remained unchanged.
- Actual Godot 4.8 headless trial used copies of the converted GLB and WAV: PASS, 15 mesh instances, one textured surface, 64 native animation keys, 2.083333 s, max animation/collision center error 0.0010560453 m, one synced positional cue. No console errors/warnings. This is one crate trial, not a universal engine claim. No new web media fetched, no training.
- MediaPipe missing. Unity/Unreal/target rig and human review unchecked. No Git push requested for V12; V6 remote authentication had failed.
