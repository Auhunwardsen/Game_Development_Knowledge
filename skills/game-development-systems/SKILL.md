---
name: game-development-systems
description: Design, build, integrate and validate original game assets and mechanics for single-player, multiplayer, Unreal Engine, Blender and engine-neutral workflows. Use for vehicles, environments, characters, fictional props, materials, VFX, sound, NPC behavior, networked play, quests, physics, procedural generation, UI, accessibility, performance, tools, QA, research and domain-specific model evaluation.
---

# Game Development Systems

Basics first: read the matching one-page cards named in `skills/creator-studio/SKILL.md` before starting. Ragdoll, animation layers, motion matching or warping: `skills/skeletal-rigging/SKILL.md`.

Build original editable assets or working prototypes when asked. Study genre mechanics, never copy existing characters, levels, interfaces, music or distinctive assets. Keep user projects separate unless connected. Weapons are fictional, nonfunctional game props, not real weapon design or operation.

For bidirectional IK/FK, contact locks and body-driven reach, coordinate with the human-animation specialty and its `references/pull-push-ik.md` guide before changing any graph.

## Workflow
1. Fix player goal, loop, mode (local, co-op, online), platform, engine and version, art direction (`style_profile`), input and accessibility, budgets and rights. Prefer the user's pipeline; check `docs/AAA_DISCIPLINE_PIPELINES.md` and `python3 harness/doctor.py --recommend "WORDS"` for verified free plugins, kits and tools (recommend missing ones with license/limits; never auto-install).
2. Read [system integration](references/integration.md) for architecture and domain mechanics and [research policy](references/research.md) for licenses and ranking. Use the human-animation skill for skeletal motion, and official documentation for version-specific behavior.
3. Design data first: stable IDs, units and axes, pivots, mesh/material/rig references, collision layers, LOD, animation events, input ownership, replication state, save version, sound and VFX triggers, provenance. A file extension never proves engine compatibility.
4. Build one playable vertical slice: intent, movement and physics, interaction, camera, feedback, then authority, save/resume, streaming, accessibility and failure states where relevant.
5. Grade, then fix: run the matching checks, fix only what failed, grade again, at most 3 tries. Then report the remaining failures with their numbers. Never loosen a limit to pass.
6. Profile before optimizing. Hand over editable source, reproduction steps, test output and limits, and name every test that did not run.
7. Save only verified, transferable mechanics with their evidence. Writing notes does not change model weights; never promise work between runs.

## Rules with numbers
Tags: **[T]** tested in this repository, **[D]** documented, **[S]** starting point, not checked.
1. Fixed physics step, about 60 Hz, at most 8 catch-up steps, interpolated rendering. [S]
2. Use continuous collision for anything fast. Speed / tick rate <= thickness + diameter is necessary but not enough: 30 m/s balls passed a 10 cm wall 75-85% of the time at 60 Hz, and in Godot Physics about 32% passed even at 10 m/s. [T]
3. Keep stacked mass ratios under about 10x at 60 Hz; prefer sub-steps to iterations. [T]
4. The server owns state; 20 competing requests must give 1 commit; key ownership to a player ID, not a peer ID. [T]
5. Saves: version, checksum, temp file plus backup; IDs above 2^53 as strings. [T]
6. Navmesh cell = agent radius / 2 or / 3; wait for the map update after a rebake. Sizing [D], waiting [T].
7. Text contrast 4.5:1 (large 3:1); 18 px PC and 26 px console at 1080p. [D]
8. Budget the 95% frame-rate floor (16.7 ms frames at 60 fps), not the average. [D]

## Axis, unit and asset baseline
Use the canonical coordinate, normal-map, gravity (`9.8 m/s^2` / `980 cm/s^2`), transform, pivot and ORM packing contract in `docs/INTEGRATION_CONTRACT.md`. Convert at import once, never twice, and verify one known metric dimension after import.

## Exam checks
Run `python3 exams/run.py --file KIND FILE BRIEF.json` or the area's runner; `--tier b` runs engine and tool checks, which report SKIPPED (not passed) when a tool is missing.
- Simulation: `replay/fixed_step_independent`, `replay/hash_matches`, `replay/no_tunneling`.
- Network and saves: `session/server_owns_state`, `session/save_round_trip`.
- Performance: `lod_set/triangle_budget`, `lod_set/bone_cap`, `lod_set/texture_memory`, `lod_set/draw_calls`.
- Assets in engine: `door/*`, `kit/*`, `runtime/*`, `material/*`, `telegraph/*`, `voice/*`, `explosion/*`.

## Finding the right skill
Run `python3 tools/concepts.py --brief "WORDS"` in the repository. It prints only the matching part of the skill tree, with each rule, test and linked exam. Do not open the tree, the training suite or the ledger for normal work. New rules reach them through your `Retrain candidates` block.

## Curator only
Use the repository's training/suite/tree.json, README.md and suite_gate.py for taxonomy, evidence and declared progress. Exported packages include them under references/full-skill-tree.json, references/full-training-suite.md and scripts/suite_gate.py. Only `agents/roles/retrain-curator.md` uses them. Newer copies in the repository win over this snapshot. For recurring research use [category registry](references/category-registry.json), [research policy](references/research.md) and `python scripts/wave_gate.py manifest.json`; the gate is a ledger check, not a quality audit, so verify provenance, hashes, review and tests first. Never count repeated or failed assets. Quotas are goals: report zero where nothing ran, keep sessions separate from optimizer updates, and raise targets, never lower them, when adding branches. Keep the best held-out model, not the newest. For a new model pipeline see [interpolation calibration](references/interpolation-pilot.md) and `scripts/interpolation_pilot.py`: a synthetic check in which the analytic baseline won, not evidence of networking or animation quality.
