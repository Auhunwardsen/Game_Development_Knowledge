# Game creation toolchain
Read the [skill](../skills/game-creation-toolchain/SKILL.md), [workflows](../skills/game-creation-toolchain/references/workflows.md), [official source leads](../skills/game-creation-toolchain/references/sources.md), [registry](../research/toolchain-registry.json) and [training plan](../research/toolchain-training-plan.json).

The registry has 12 `tracks` (application families) and an `ecosystem` list (the matrix below). Headless tools can be run and checked by a script. Reference items are documents or hand-off specs: listing one does not mean it was run here.

## Ecosystem matrix
| Domain | Headless tools (Tier A/B) | Reference and hand-off specs | Guides |
|---|---|---|---|
| Engines and runtimes | Godot 4 `godot --headless`; Unreal Engine 5.9 `UnrealEditor-Cmd -NullRHI` | Unity (C# Jobs, Burst, ECS parity); [canonical coordinate matrix](INTEGRATION_CONTRACT.md#coordinates-units-and-normal-maps) | [environments](domains/environments-architecture-terrain.md), [build](domains/tooling-build-qa.md) |
| 3D assets and interchange | Blender `--background`; glTF Validator; `gltf-transform` (meshopt, Draco, KTX2); `usdchecker`; `assimp info` | glTF 2.0 PBR extensions; OpenUSD layering; KTX2/Basis; Houdini and Geometry Nodes | [materials](domains/materials-shaders.md), [props](domains/interactive-props.md) |
| Shaders and graphics APIs | `glslangValidator`; `spirv-val`; `dxc`; `naga`; Godot and Unreal headless shader compile (no check yet) | Vulkan, DX12, Metal, WebGPU binding and barriers; RenderDoc | [materials](domains/materials-shaders.md) |
| Audio and spatial sound | `pd -nogui`; FluidSynth; FFmpeg/ffprobe; SoX; Godot headless `AudioServer` | FMOD and Wwise naming and buses; Steam Audio and OpenAL Soft HRTF and occlusion; FL Studio, Ardour, Audacity export specs | [sound](domains/sound-design-spatial-audio.md) |
| Physics, AI, navigation | GodotPhysics and Jolt (`lab/run_lab.sh`); Chaos (Unreal; no check yet); deterministic replay | Recast and Detour; PhysX and Bullet parity; fixed step, sub-steps, CCD | [physics](domains/physics-destruction.md), [navigation](domains/npc-ai-navigation.md) |
| Multiplayer | State-hash and reconciliation drills (`tools/drill.py`) | ENet; SteamNetworkingSockets; WebRTC; FlatBuffers, Protobuf; snapshot interpolation; lag compensation; rollback (GGPO) | [networking](domains/multiplayer-networking.md) |
| UI, accessibility, localization | Contrast, layout and schema checks | WCAG; Xbox Accessibility Guidelines; ICU, gettext, Fluent; right-to-left | [UI](domains/ui-ux-accessibility.md) |
| Build, profiling, operations | `tools/audit_repository.py`; `unittest`; `suite_gate.py` | Tracy, Perfetto, Superluminal; Git LFS; CMake, SCons; crash telemetry and soak tests | [build](domains/tooling-build-qa.md), [performance](domains/performance-streaming-lod.md) |

## Coordinates, units and asset invariants
Canonical handedness, up/forward axes, metric-to-centimeter conversions (`glTF`, `Godot`, `Unity`, `Unreal`, `Blender`, `OpenUSD`, `BVH`), normal-map `+Y`/`-Y` green channels, and ORM/pivot/transform baselines live in [INTEGRATION_CONTRACT.md](INTEGRATION_CONTRACT.md#coordinates-units-and-normal-maps). End-to-end 10-discipline AAA authoring baselines and free-tier licensing boundaries live in [AAA_DISCIPLINE_PIPELINES.md](AAA_DISCIPLINE_PIPELINES.md). Executable tool discovery and task-scoped optional tool recommendations live in `harness/toolbox.json` (`python3 harness/doctor.py --recommend "<task>"` checks local availability and recommends optional free tools without auto-installing anything).

## Names that change on import (Godot 4.8, measured)
- A clip whose name ends in `Loop` or `Cycle` loops, and loses that word: `Rifle_Fire_Cycle` arrives as `Rifle_Fire`.
- `UCX_` hulls and `_LOD0` to `_LOD2` meshes are all drawn. [`fps_slice_post_import.gd`](../lab/fps_slice/godot/fps_slice_post_import.gd) fixes names, looping, hulls and detail levels.
- The glTF validator reports 0 errors on models with a turned socket, a fifth bone influence, no occlusion, a late clip or sunken wheels. Use it next to other checks.

## From a short request to a graded material
```sh
echo '{"asset":"tactical_truck","genre":"tactical_fps"}' | python3 tools/resolve_spec.py - -o spec.json
python3 tools/material_library.py IN.glb spec.json OUT --slots slots.json   # needs Blender
python3 exams/grade_lookdev.py OUT/IN.glb spec.json
python3 tools/contact_sheet.py OUT/IN.glb sheet.png                          # needs Blender
```
The spec also covers `art2d.*`, `ui.*`, `animation.blendspace.*`, `camera.*`, `audio.vo.*`, `audio.music.*`, `gameplay.*` (feel), `ai.*`, `economy.*` and `netcode.*`. Their graders read small neutral JSON files, described in each `exams/grade_*.py`; engine and middleware files are "not checkable" here.

Add `"hardware"` (handheld, mid-range PC, high-end, mobile) and `"shipping": true` to the request for `optimization.*` limits. Then `python3 exams/grade_vram_compression.py FILE.glb spec.json --source|--shipping`, and `python3 tools/optimize_asset.py FILE.glb --spec spec.json` plans the packing (add `--run` to do it; a missing packer is SKIPPED).

Own reference pictures, videos and drawings go into `lab/local_ingest/refs/ASSET/` (never tracked by Git). `python3 tools/curate_references.py ASSET` keeps the 2 to 4 best views, puts the rest in the detail bank and writes `reference_manifest.json`. It never downloads anything and never guesses an angle: name files like `truck_front.jpg`.

Dense to light meshes, headless: `tools/ingest_mesh.py` cleans a .glb, .fbx or .obj (meters, normals, slots, optional light mesh with UVs), `tools/bake_high_to_low.py` bakes normal, occlusion and curvature maps, `exams/grade_bake_fidelity.py` checks the result. Each prints its options with `--help`. Where parts sit close together, lower the cage size and look at the maps. `detail_maps` in the spec and in glTF extras only work once an engine material reads them.

Characters, level pieces and scenes resolve too: `characters.*` (face shapes, hair, cloth), `environment.*` (kit grid, foliage, terrain, broken pieces) and `rendering.*` (lightmap, tone mapping, exposure, probes, distant groups). `COLOR_0` carries one meaning per mesh: material masks, cloth pins or wind.

`reality_alignment` in the spec says what each part, sound and clip should resemble. `null` there means that no rule fits: such a part is not graded, and that is not a pass.

The same spec also grades the mesh: `exams/grade_uv_forensics.py`, `exams/grade_lod_chain.py` and `exams/grade_deformation_topology.py`, each with `FILE.glb spec.json`. A `.glb` holds triangles only, so put the source mesh beside it as `FILE.obj` (Y up) to have n-gons checked. Limits: `harness/ontologies/geometry.json`.

A full example is `lab/lookdev/proof.py`. Then look at the sheet: the grader reads numbers, not beauty.

## Install the free tools
Use a separate folder for applications and pin versions.

```sh
export APPS_DIR="$HOME/labapps"
python3 -m venv "$APPS_DIR/bpy" && "$APPS_DIR/bpy/bin/pip" install bpy numpy
python3 -m venv "$APPS_DIR/usd" && "$APPS_DIR/usd/bin/pip" install usd-core
npm install --prefix "$APPS_DIR/node" gltf-validator @gltf-transform/cli
# or all at once: lab/install_tools.sh APPS_DIR
sudo apt install glslang-tools spirv-tools fluidsynth puredata-core sox assimp-utils ffmpeg
cargo install naga-cli --root "$APPS_DIR/naga"
```

[`lab/run_lab.sh`](../lab/run_lab.sh) `"$APPS_DIR"` downloads Godot 4.8 with a checksum check and installs the pinned `bpy` (needs Python 3.13). `gltf-transform` KTX2 commands also need KTX-Software installed. FluidSynth also needs a SoundFont with a clear license. `dxc` and Unreal are separate installs.

## Environment variables and local workstation paths
Tool discovery resolves from `harness/toolbox.json` (88 free and free-tier tools, engine plugins, addons, and reference kits) via `harness/tool_registry.py`. You can set paths through environment variables or in untracked `harness/local-private/tool_paths.json` (plus Unreal custom build GUIDs in `harness/local-private/engine_versions.json`). Run `python3 harness/doctor.py --recommend "<task>"` (or `git gdk recommend "<task>"` inside an attached game) to inspect installed vs recommended tools for a task; discovery is strictly read-only (`auto_install: false`).

| Variable / `tool_paths.json` key | Meaning |
|---|---|
| `APPS_DIR` | folder holding locally installed lab binaries and tool venvs |
| `UE_ROOT` | Unreal Engine 5.9 install root; without it Unreal checks are `SKIPPED` |
| `UE_SAMPLES_DIR` | local folder containing Unreal reference projects (`LyraStarterGame`, `GASP`, `ElectricDreamsEnv`, `CropoutSample`) |
| `FAB_LIBRARY_DIR` | local Fab / Quixel Megascans vault directory |
| `GODOT_BIN` | path to the Godot 4.8 binary |
| `GODOT_ADDONS_DIR` | folder holding shared Godot 4.x addons (`Terrain3D`, `LimboAI`, `PhantomCamera`, `FuncGodot`, `Dialogic2`, `GodotDialogueManager`, `ProtonScatter`, `GUT`) |
| `BLENDER_PYTHON` | a Python interpreter that can import `bpy` (or Blender's bundled Python) |
| `BLENDER_ADDONS_DIR` | folder holding Blender 5.x addons (`MPFB2`, `CharMorph`, `Ucupaint`, `TexTools`, `CharacterDNAAddon`) |
| `STEAM_AUDIO_SDK_DIR` | Steam Audio SDK / plugin root |
| `DNACALIB_PATH` | Epic `DNACalib` / `dna_viewer` checkout or build directory |
| `MPFB2_PATH` / `CHARMORPH_PATH` | standalone checkout paths for CC0 `MPFB2` or `CharMorph` (`Vitruvian`) digital-human rigs |
| `MATERIAL_MAKER_PATH` | `Material Maker` binary or install folder |
| `ASSET_VAULT` | local human-made CC0/approved asset library root |

## Run the exams
`python3 exams/run.py --tier b` runs the engine and tool checks. A missing program prints `SKIPPED`, never a pass. Offline asset and gameplay checks are Tier A (`--mode engine_gate` blocks only Tier 1 hard engine, data, license, and determinism bugs; `--mode craft_advisory` reports non-blocking Tier 2 craft guidance scoped to `style_profile`); see the [exam guide](../exams/README.md) and [10-discipline AAA pipelines](AAA_DISCIPLINE_PIPELINES.md). To run the 16 condensed repository test suites by validation tier, use `python3 tools/run_test_group.py tier0` (`tier0`, `tier1`, `tier2`, `tier3`, or `all`). For Unreal, pass a fresh empty report folder and judge only from `index.json` (`failed`, `notRun`, `inProcess` all 0, `total` at least 1).

## Rights
Unity, FL Studio, ElevenLabs, FMOD, Wwise, Houdini and Superluminal are proprietary; Unreal is source-available under its own terms. Check license, version, dependencies, output rights and source consent, especially for speech and commercial assets. Publicly visible material is not automatic training permission. No protected music fetching or reconstruction.

## Research and training targets
Two initial waves of 3,000 new inspected references per track (36,000 per wave, 72,000 across two), then 500 per track per later wave, deduplicated and reported as actual inspections. Program targets: 2.1 million optimizer updates and 60,000 post-tuning update or rerun target, with independent runs counted separately. None of this changes an assistant or a commercial application. No model tuning ran in the initial toolchain batch.

## Evidence
[Batch toolchain-0001](../assets/batches/toolchain-0001/report.json): Blender 4.3.2 exported an original static prop to BLEND, GLB and FBX. Godot 4.8 instantiated three mesh nodes from the GLB. FFmpeg converted a nonmusical audio fixture to 44.1 kHz and ffprobe confirmed duration. No visual rendering, full gameplay validation, or run of Unity, FL Studio, ElevenLabs or Unreal. It is an interoperability smoke test, not an evaluated trained model.

[Checks of real programs](../lab/report_apps.json), 2026-12-25: 36 paired checks of OpenCV, Open3D, MeshLab, OpenUSD, COLMAP, GIMP, Krita, Pure Data, LMMS, MLT, FFmpeg, the glTF validator, CMake, Git and pytest. Setup and usage are at the top of `lab/app_checks.py`. Unity, FL Studio, ElevenLabs and Unreal are still untested.

## Measured hand-off rules (batch 0012, Blender 5.3.1 module and Godot 4.8)
- **Blender to FBX:** default settings give the armature scale 100 and one extra end bone per chain. Scene unit scale 0.01 with centimeter modelling and no leaf bones gives scale 1 and the same bone count. Unreal itself was not run.
- **Names for Godot:** `-convcolonly` (hidden convex collider), `-col` (exact static collision), clips starting or ending in `loop` or `cycle`. Case, `_`, `$` and `.001` are accepted. `UCX_` is drawn as a normal mesh, `-looping` does not loop, and a one-shot clip ending in `loop` does.
- **Scale:** a collider node at scale 2, 1, 1 becomes a physics body with that scale. Apply scale before export.
- **Import settings** live in the `.import` file, not in `.godot/`. A settings change within the same second as the last import was missed; wait or touch the file again.

## Measured in stress tasks (batch 0013)
Each line is a check in `lab/stress.py`; the wrong way really fails there.
- **Blender 5.3.1 export:** first key on frame 0; at most 4 bones per point; occlusion only through a node group named "glTF Material Output"; V is flipped for you.
- **Blender scripts:** `action.fcurves`, `armature.layers`, `calc_normals_split` and `BLENDER_EEVEE_NEXT` are gone.
- **Audio files:** WAV, FLAC and Ogg Vorbis keep the sample count. MP3 without its length tag added 1,920 samples, AAC 256.
- **Shaders:** one binding for each texture and sampler (only naga objected to a shared one); array elements in uniform blocks take 16 bytes; no loose uniforms for Vulkan.
- **Godot 4.8 with Jolt:** the same creation order and tick rate give the same state; name the physics engine in `project.godot`; `Plane(UP, d)` sits at y = +d.
- **glTF:** byte weights add to 255, and key times always rise.

## Versions: newest stable that works
Look up the newest stable release before a run. Take it, run the lab and the exams, and keep it if they pass. If a bug blocks the work, stay on the newest version that passes and note the bug, its link and the date here. Bugs that do not touch the work are no reason to wait.

| Program | Used here | Newest stable, looked up 2026-12-26 |
|---|---|---|
| Blender | 5.3.1 | 5.3.1 |
| Godot | 4.8 | 4.8 (2026-12-10); C# needs .NET 10 |
| Unreal Engine | not installed | 5.9 (2026-12-10). Its new known issues concern web builds on iPhones and an old launcher that installs too few parts; no blocker for a Windows game was found |
| glslang, SPIRV-Tools, FFmpeg, SoX, FluidSynth | 15.1, 2025.1, 6.1.1, 14.4.2, 2.3.4 | not looked up; they come from the system packages and are probably older than the newest |

## Unreal target: 5.9
The user's game targets Unreal Engine 5.9 (released 2026-12-10). Use 5.9 documentation and settings first. Facts from an older version count for 5.9 only after a second look at the 5.9 page or a test in 5.9.
- No Unreal check has run here yet: they stay `SKIPPED` until `lab/unreal` runs on a computer with 5.9 and `UE_ROOT` set.
- Parts Epic marks experimental or beta are fine for trials, not for features the game depends on.
