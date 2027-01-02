---
name: game-creation-toolchain
description: Learn and apply game-development application workflows across Blender, Unity, Unreal Engine, Godot, FL Studio, ElevenLabs, open-source modeling, photogrammetry, motion capture, texture painting, audio, video capture/editing, build tools, and interoperable production pipelines. Use for original playable games, cross-application assets, automation scripts, capture-to-engine workflows, documentation research, validation, and external model fine/post tuning.
---
# Game Creation Toolchain

Basics first: read the matching one-page cards named in `skills/creator-studio/SKILL.md` before starting. Importing or exporting a rig: `skills/skeletal-rigging/SKILL.md`.

Build original editable assets or runnable pipelines, not replicas of proprietary games or software. Treat named proprietary products as tools used through documented, authorized access. Use `game-development-systems` for architecture, `multimodal-modeling` for source reconstruction and audio modeling, `human-animation` for skeletal motion.

For bidirectional IK/FK, contact locks and body-driven reach, coordinate with the human-animation specialty and its `references/pull-push-ik.md` guide before changing any graph.

## Start
`python3 tools/concepts.py --brief "engine asset interchange"` (use your own task words), and check `python3 harness/doctor.py --recommend "WORDS"` plus `docs/AAA_DISCIPLINE_PIPELINES.md` to see installed tools vs optional free recommendations (never auto-install).
Fix engine and tool versions, OS, input and output formats, target platform, license and access. Pick tools from the tool registry (`research/toolchain-registry.json` in the repository, `references/tool-registry.json` in the exported package; `ecosystem` separates headless tools from hand-off specs) and follow the [workflows](references/workflows.md). Check current official docs for version-dependent behavior.

## Axis, unit and asset baseline
Use the canonical coordinate, normal-map (`+Y` OpenGL vs `-Y` DirectX), transform, pivot and ORM packing contract in `docs/INTEGRATION_CONTRACT.md`. Convert handedness and units once at import and verify winding/yaw with an asymmetric marker.

## Rules
1. Scale: a 1 m cube must measure 1 m after import (100 in Unreal units). [S]
2. Apply transforms before export; node scale error under 0.0001 (`door/scale_applied`). [T]
3. Triangulate n-gons before exporting tangents. [T]
4. Audio: true peak at most -1 dBTP. [T] (`mix/true_peak_headroom`) Deliver at 44.1 or 48 kHz, 16 or 24 bit. [S] (`sfx/sample_format` checks it)
5. Textures: roughness in green, metallic in blue, data maps linear. [D] ([glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)) Power-of-two sizes are an engine habit, not a glTF rule. [S]
6. A headless engine run over 300 s is a failure; a missing tool is `SKIPPED`, never a pass. [S]
7. Unreal automation: fresh empty report folder; pass only when `index.json` has failed 0, notRun 0, inProcess 0 and total at least 1, not from the exit code. [S]

## Work
1. Research permitted references. Record source ID, version, author, inspection scope and separate training and redistribution rights. Public availability is not permission. No protected music fetching or reconstruction; use the host's original-music tool by default (if none, say so) unless the user's workflow or a requested model permits another method. Use ElevenLabs only for the requested authorized purpose; assume no access. Personal video or audio needs authorization and consent.
2. Write the interchange contract: source and export formats, units, axes, pivots and rest pose, color spaces and channels, sample rate and timing, event and asset IDs, LOD and collision, test evidence and provenance.
3. Prefer open, versioned formats; keep an established user workflow. Build small end-to-end slices; save editable source, artifacts, scripts and logs.
4. Smoke test: `python scripts/toolchain_smoke.py OUTPUT_DIR` (Blender to GLB to Godot, plus an FFmpeg audio fixture). It is not a full editor or rendering test.

## Exam checks and grade-then-fix
| Asset | Checks |
|---|---|
| Unreal hand-off | `ue_pack/centimeter_scale` `ue_pack/z_up_x_forward` `ue_pack/name_prefixes` `ue_pack/ucx_collision` |
| Meshes, props | `prop/meters_y_up` `prop/pivot_at_base` `door/pivot_on_hinge` `kit/length_on_grid` |
| Sound | `sfx/sample_format` `sfx/true_peak` `loop/no_click` |
| Shaders, textures | `shader_set/syntax` `texture_set/compressed_format` |

Grade: `python3 exams/run.py --file KIND FILE BRIEF.json`; engine and tool runs: `python3 exams/run.py --tier b`. On a failure, fix the asset (not the limit) and regrade. Stop after 3 tries and report it `UNCHECKED` with the failing value.

## Free tools that run without a screen
Blender installs from PyPI as `bpy` and builds, checks and exports from a script. Godot runs gameplay tests with `--headless --fixed-fps 60 -s script.gd`, imports with `--import`, and packs with `--export-pack`. Verify download checksums. Repeat important checks in the user's own engine. Install commands: `docs/GAME_CREATION_TOOLCHAIN.md` in the repository.

## Training and records
Track reference and training waves in the [training plan](references/training-plan.json). Improve only external models and tool-planning policies with rights-cleared data, independent holdouts and real compute; never claim to change the assistant's or a vendor's weights. Count fine-tuning steps, post-tuning updates, independent fits and test reruns separately, and stop on regressions. The repository is public: no private data, credentials or restricted media; push only as `agents/roles/retrain-curator.md` allows.

## Finding rules and reporting back
Run `python3 tools/concepts.py --brief "WORDS"` in the repository for the matching rules and tests. End with a `Retrain candidates` block (`agents/ROUTING.md`). Growing the skill tree, reference quotas and model retraining belong to `agents/roles/retrain-curator.md`; this work never counts as a completed training session and never changes an assistant's own weights.
