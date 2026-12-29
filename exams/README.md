# Hands-on exams
Concepts are checked on finished files, not on descriptions. A maker builds an asset from a random brief. A separate grader opens only the exported file and measures it. Each exam also grades broken twins: copies with one planted fault, which must fail the check meant for that fault.

| Area | What is made | Read from |
|---|---|---|
| Modeling | hinged door, modular wall kit, vase from front and side references with three detail levels | `.glb` |
| Animation | walk, jog, sprint, jump, stand up, look, grab; dog gaits; fish swim; robot arm | `.glb` |
| Audio | impact, footstep takes, looping music, dialogue mix, distance and panning, voice lines | `.wav`, `.srt` |
| Effects and textures | explosion sheet, danger and safe markers, tiling material | `.png` |
| Combined video | walk with footstep sound over a moving floor; warning, blast and delayed sound | pixels and sound of `.mp4` |
| Release pack | a shippable package with textures, sounds, texts and credits | `.zip` |
| Story and play log | a branching story with facts, choices and gates; a log of play events with consent | `.json`, `.csv` |
| Production plan | a table of tasks, people, builds, reserve and cuts | `.csv` |
| Runtime | effect cleanup, effects on animation events, door, wall kit, planted feet | played in Godot |
| Recognition | naming nine movements from video, and from one picture | `.mp4` |

## Six test tracks, two tiers
`python3 exams/run.py --tier a` runs offline with Python, NumPy, SciPy and Pillow: a fresh random brief, every check, and a broken twin for each new check. `--tier b` runs real programs and prints `SKIPPED (<name> not available)` for missing ones; `--all` runs both. `--tools` lists what was found, and `lab/install_tools.sh APPS_DIR` installs most of it. Blender, Godot, Unity and Unreal start only through [app_guard.py](app_guard.py): no window, never next to an open one, one retry. Blender runs once for all checks and Unreal once for both suites; the Godot checks still start one short headless Godot after another, because they test what a fresh import does. Programs are found through PATH, `APPS_DIR`, or variables such as `GODOT_BIN` and `UE_ROOT`. A broken twin that is not caught is a FAIL. Track 2 uses FFmpeg for the older audio set; without it that part is `SKIPPED` and the rest still runs.

| Track | Tier A graders | Tier B |
|---|---|---|
| 1 Unreal compatibility | `grade_unreal.py` (scale, axes, names, collision, detail levels, packed textures, FBX settings) | Blender FBX export; Unreal automation in `lab/unreal/`, judged only by a fresh `index.json` |
| 2 Audio and music | `grade_audio_systems.py` (voice lines with subtitles, layered music, bus and event description; no middleware file), `grade_audio_realism.py` (shape of shots, reloads, engine ramps and bird calls; tuned on synthetic sounds only), `grade_audio.py`, `grade_audiotech.py` (format, true peak, LUFS, DC offset, tail, loop click, phase) | Pure Data, FluidSynth, FFmpeg, SoX, Godot audio, in `lab/audio/` |
| 3 Geometry, rigging, motion | `grade_bake_fidelity.py` (baked normals, occlusion, bare metal per slot, outline against the dense mesh, detail map notes), `grade_locomotion_camera.py` (blend space, foot locks, springs, camera), `grade_character_rig.py` (face shapes, hair cards, cloth pins and proxies), `grade_environment_kit.py` (grid kits, foliage, terrain, broken pieces, decals), `grade_uv_forensics.py` (padding, stretch, density, overlap), `grade_lod_chain.py` and `grade_deformation_topology.py` for any `.glb` with its resolved spec; `grade_interchange.py` for any `.glb` or `.bvh`; `grade_depth.py` for lightmap UVs, rigged clips, shader bindings and block layout, music stems, and collision and key tables; `grade_mesh3d.py` for UV layout, skinned loops, Godot scene names and LOD switch distances; `grade_pipeline.py` for hand-off packages (USDZ layout, and a Godot project folder: names, paths, ignore rules, LFS); `grade_models.py` and `grade_animations.py` for the Blender-made sets | glTF validator, glTF Transform, OpenUSD, assimp, Blender, Godot import, the `.bvh` played in Godot after a trip through Blender, a USDZ opened by OpenUSD, the project run in Godot, a box unwrapped and LODs reduced in Blender, the scale in a Blender FBX, and what Godot's importer really makes of names, broken files and settings |
| 4 Shaders and materials | `grade_reference_pack.py` (2 to 4 sharp, different views of one object; labels and rights are only declared), `grade_2d_ui.py` (atlases, tiles, palettes, screens, fonts), `grade_scene_budget.py` (lightmap, tone mapping, exposure, probes, distant groups: declared settings, not the look), `grade_lookdev.py` (materials of a `.glb` against its resolved spec, per slot; also second UV set, masks and blend modes for master materials), `grade_unity.py` (HDRP mask map channels, applied scale; no Unity run), `grade_shaders.py`, `grade_effects.py` (a style lint, not a compiler; texture and KTX2 checks) | glslang with spirv-val, naga, dxc, Godot compile and a picture compared with the formula, in `lab/shaders/` |
| 5 Physics, gameplay, multiplayer | `grade_game_feel.py`, `grade_ai_contracts.py`, `grade_economy_save.py`, `grade_netcode_contracts.py` (declared numbers and graphs as JSON), `grade_story_ops.py` (a branching story walked through every state, and a play log checked against consent, privacy and whole sessions), `grade_systems.py` (fixed step, replay hash, tunneling, server authority, saves), plus every drill in `tools/drill.py` | the gameplay lab that `lab/run_lab.sh` runs, on Jolt and Godot Physics |
| 6 Performance and streaming | `grade_vram_compression.py` (texture memory, formats, vertex layout, shipping extensions), `grade_runtime_budgets.py` (declared draw calls, pools, culling, prewarm; no frame rate), `grade_performance.py` (triangles, vertices, bones, texture memory from the declared format, draw calls) | Godot load test, CPU and memory only, in `lab/performance/` |

Tier A outcomes of each recorded round are in `training/suite/exams.json`. The latest Tier B table is `lab/report_tier_b.json`.

## Golden shooter pack
`golden/fps_slice` holds a rifle, a grenade, a truck and five sounds that pass every check. `python3 exams/grade_fps_slice.py [FOLDER] [--tools]` grades them, or your own files with the same names; `make_fps_twins.py OUT` makes 26 broken copies. How they are built and what is still missing: [lab/fps_slice](../lab/fps_slice/README.md).

## Twins from the learning loop
Small broken copies in [`twins/`](twins/README.md), run by `tests/test_twins.py`. A twin marked `missed` is a known gap in a grader, not a caught fault.

## The hands-on set
Run all: `lab/run_lab.sh APPS_DIR`, then `exams/run_all.sh APPS_DIR WORK_DIR FIRST_SEED COUNT` with seeds not used before (see training/suite/exams.json).
Grade your own asset: `python3 exams/run.py --file door my_door.glb brief.json`. The grader expects the part names used in `make_models.py`, such as `Door`, `Frame` and `Socket_Hand_Out`; copy the brief layout from that maker.
Add `--mode prototype`, `--mode vertical_slice`, `--mode engine_gate`, or `--mode craft_advisory` (`exams/modes.py`):
- **`engine_gate` (Tier 1 Hard Engine Gate)**: Blocks strictly Tier 1 invariants (`BREAKS`, `KEEP`, `RUNTIME` determinism, damaged files, crashes, and `>= 50x` unit scale mix-ups) and downgrades all Tier 2 aesthetic/genre/feel checks (`shape_craft`, roughness/albedo taste, audio loudness/envelope, jump gravity feel, naming prefixes, LOD ratios) to non-blocking `WARN`.
- **`craft_advisory` (Tier 2 Craft Lens)**: Reports Tier 2 craft telemetry without blocking creativity (`python3 tools/run_test_group.py tier2`).
- **`prototype` / `vertical_slice`**: Early-stage development modes (`prototype` fails only on unreadable files, crashes, and ~100x scale errors; `vertical_slice` adds engine-breaking normals, color space, open meshes, rigs, sample rate, clipping, memory).
- **`shipping` + `style_profile`**: `shipping` is the full default check set. Setting `"style_profile"` in a brief or `tools/resolve_spec.py` request to `"stylized"`, `"npr_cel"`, `"retro_lowpoly"`, `"pixel_hd2d"`, or `"arcade_custom"` (`"photoreal"` keeps all photoreal defaults) automatically downgrades failed Tier 2 craft checks to `OVERRIDE` even in `shipping`, while never waiving Tier 1 engine, safety, authority, or determinism breakers. Explicit `creative_override` tags in the brief remain supported when requested by the user.

Run the condensed 16-suite repository test tiers via `python3 tools/run_test_group.py tier0` (fast pre-commit smoke), `tier1` (all 16 suites / 700+ tests), `tier2` (non-blocking Craft Lens), or `tier3` (`GDK_DEEP_FUZZ=1` deep soak + `--tier a` offline tracks).
`shape_craft` asks if a model is more than a valid box: forms of three sizes, varied edges with clean shading, visible parts. Its limits were set on generated props, one crate and 14 professional CC0 props, all of which pass, so those props are no independent proof. It cannot tell whether the shape is the right one.
Style switches a brief may set: `style_profile` (`photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, `arcade_custom`), `edges: hard`, `shading: flat`, `assembled: false` (shape_craft), `scale` and `beats_per_bar` (music), `gravity_mps2` (biped), `albedo_srgb` (look), any `W:H` aspect (screens). What no tag can excuse is listed in `modes.py`.
Recognition: make clips with `make_animations.py OUT SEED good`, then `python3 exams/recognize.py CLIPS --write`. For a blind test use `--blind OUT N`, write answers, then `--score KEY ANSWERS`. Do not open the key first.

`map.json` links each check to concepts. `proves` can make a concept verified; `partly_tests` only records the link. `awaiting_round` marks a new check that no recorded round has run yet, so it proves nothing. A concept that later fails its exam goes back to draft by itself.

Rules
- When an answer fails, fix the asset or prove the measurement wrong. Do not loosen a limit to get a pass.
- Every new check needs a broken twin before it can prove a concept.
- Look at the pictures too (`preview.py`). The first round passed with a control bone showing through the floor.

Limits: assets are simple and synthetic, made by our own scripts, and the same author wrote makers and graders. Passing shows the technique works to a stated tolerance. It does not show that a player will like the result. Voices are buzz tones, not speech. Recognition covers nine clean, single-character movements. Nothing here has run in the Unreal editor, and the project in `lab/unreal/` has never been built.
