---
name: game-development-systems
description: Design, build, integrate and validate original game assets and mechanics for single-player, multiplayer, Unreal Engine, Blender and engine-neutral workflows. Use for vehicles, environments, characters, fictional props, materials, VFX, sound, NPC behavior, networked play, quests, physics, procedural generation, UI, accessibility, performance, tools, QA, research and domain-specific model evaluation.
---

# Game Development Systems

Build actual original editable assets or executable prototypes when requested. Study high-level genre and game mechanics, not copies of existing proprietary characters, levels, interfaces, music, or distinctive assets. Keep user projects separate unless explicitly connected. Treat weapon assets as fictional nonfunctional visual/gameplay props, not real-world weapon design or operation.

## Workflow

1. Establish player goals, gameplay loop, mode (local, co-op, online), platform, engine/version, art direction, input and accessibility, performance budget, data and distribution rights. Prefer user's existing pipeline.
2. Consult [system integration](references/integration.md) for architecture and domain mechanics, and [research policy](references/research.md) for license and ranking methodology. Use the separate human-animation skill for realistic skeletal motion. For version-specific engine behavior consult official documentation.
3. Design data interfaces first: stable asset ID, semantic role, coordinate and unit contract, transforms/pivots, mesh/material/rig references, collision layers/shape, LOD, animation events and contact anchors, input/action ownership, replication state, persistence version, sound/VFX triggers, dependencies, provenance, test evidence. Never imply engine compatibility based only on file extension.
4. Prototype a playable vertical slice coupling player intent, movement/physics, interactions, camera and feedback; include single-player or multiplayer authority, save/resume, streaming, accessibility and failure state as relevant. Design original assets; use authorized reference captures as appropriate, not tracing distinctive assets. Verify using actual tests, engine imports/playback when available, and disclose missing tests.
5. Track correctness, visual quality, CPU/GPU/memory/bandwidth, accessibility and platform-specific budgets. Profile before optimization. Provide editable source, data, documented reproduction, tests and clear limitations; save deliverables through appropriate file or artifact tools in the host.
6. Curator only: for recurring research use [category registry](references/category-registry.json), [research policy](references/research.md), and `python scripts/wave_gate.py manifest.json` to evaluate declared eligibility. Verify actual source provenance, hashes, visual review and tests before setting approval fields, as the gate script is a ledger check rather than an independent quality audit. Keep existing checkpoints and never count repeated/pruned/failed assets as newly approved.
7. Persist verified transferable mechanics as modular personal skills, source references, testable scripts and evaluation evidence. Training is an external model experiment, not modification to the assistant's own weights. Keep separate measured counts of actual independent fits and optimizer updates; never train until wave and domain-specific evidence gates pass. Preserve the best held-out validation model, not merely the newest. Never promise work between scheduled runs.

## Finding the right skill
Run `python3 tools/concepts.py --brief "WORDS"` in the repository. It prints only the matching part of the skill tree, with each rule, test and linked exam. Do not open the tree, the training suite or the ledger for normal work. New rules reach them through your `Retrain candidates` block.

## Curator only
The canonical taxonomy is [full skill tree](references/full-skill-tree.json), with [training suite](references/full-training-suite.md) for phases, evidence and expansion, and `scripts/suite_gate.py tree.json ledger.json --summary` for declared progress. Only `agents/roles/retrain-curator.md` uses them. Newer copies in the repository win over this snapshot. Reference and session quotas are goals: report zero where nothing ran, keep independent sessions separate from optimizer updates, and raise targets, never lower them, when adding branches. For a new model pipeline see [interpolation calibration](references/interpolation-pilot.md) and `scripts/interpolation_pilot.py`: a synthetic pipeline check in which the analytic baseline won, not evidence of networking or animation quality.
