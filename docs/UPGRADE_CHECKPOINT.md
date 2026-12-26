# Upgrade checkpoint
Short handoff after each phase of the agent-agnostic upgrade (Git branch `upgrade/final-agent-agnostic-3d`, started from `bedca16`). Newest phase last.

## Phase 1: baseline (2026-12-25)
Clean tree, then `harness/sync.py start upgrade/final-agent-agnostic-3d`. Machine: 2 CPU cores, no GPU.

| Tool | At the start | After installing |
|---|---|---|
| python3 / node | 3.13.18 / 22.24.0 | same |
| ffmpeg, ffprobe | 6.1.1 | same |
| blender | MISSING on PATH; `bpy` 5.3.1 in the lab folder | same |
| godot | MISSING on PATH; 4.8.stable in the lab folder | same |
| UnrealEditor-Cmd / UE_ROOT | MISSING / unset | MISSING |
| pd | MISSING | 0.54.1 |
| fluidsynth | MISSING | 2.3.4, TimGM6mb soundfont |
| sox | MISSING | 14.4.2 |
| gltf-validator / gltf-transform | MISSING | 2.0.0-dev.3.10 / 4.5.1 |
| usdchecker | MISSING | MISSING; OpenUSD 0.26.11 Python validators instead |
| glslangValidator / spirv-val | MISSING | 15.1.0 / 2025.1 |
| naga / assimp | MISSING | 31.0.1 / 5.3 |
| dxc | MISSING | MISSING |

| Baseline | Result |
|---|---|
| `tools/audit_repository.py` | 0 errors |
| `unittest` | 40 of 40 |
| `lab/run_lab.sh` | exit 0, no failures on Jolt and Godot Physics |
| `harness/verify.py` | OK |
| Exams, recorded seeds 511-518 | 840/840 checks, 696/696 faults caught |
| `harness/context.py`, right skill in first 8 | 56/92 (`retrieval_tasks.json`), 19/40 (`sealed_requests_2.json`, already open) |
| `concepts.py --brief`, right skill found from the same sentences | 0/92 and 0/40; "physics timestep" finds nothing, "vehicles" prints 9,035 characters |
| `harness/compare.py` context-1 (recorded; submitted media are not stored, so not re-scored) | 19/24 with context, 10/24 without, p = 0.006 |
| `harness/ablate.py` seeds 701-720 | with lesson 20/20 for all nine; without: whole-frame 0, arms-opposite 0, lift-foot 20, lower-body 20, hide-bones 0, compare-takes 18, mix-limit 0, bright-attack 9, hit-loudness 5 (of 20); 0 regressions |
| Tree version 10 | 768 skills, 339 verified, 429 draft |

`harness/score_context.py` repeats the two retrieval rows. Those requests are open, so they show change, not proof.

## Phase 2: vendor-neutral setup, roles, rights, guardrails (2026-12-25)
- `harness/sync.py`: name from `AGENT_GIT_NAME`/`AGENT_GIT_EMAIL`, then Git settings, then `GameDev-Agent <agent@localhost>`. Refuses non-curator roles. `finish` also runs `harness/gate.py`.
- `AGENTS.md`: 8,611 to about 5,000 bytes, with the precedence block and routing link. Curator rules moved to `agents/roles/retrain-curator.md`.
- New: `agents/ROUTING.md`, five role files, five `.claude/agents` pointers, four small `openai.yaml` pointers, `.githooks/pre-commit` (optional).
- Guardrails in `tools/audit_repository.py` and `harness/gate.py`: mirrors, tree page, record schemas (required from batch 0009), neutrality, write limits by role.
- `tools/package_skills.py --sync` was built here because the guardrails need it; Phase 3 checks it.
- Rights: README and NOTICE now say the repository is public, no license is chosen for original work, and third-party passages keep their licenses.
- Gate: 0 matches for the old address in `harness/`; audit 0 errors; unittest 43 of 43.
- First check refused it: skill guides sent workers to forbidden files, asset records had no fixed name, and six old rules were dropped. All fixed, with four smaller points.
- Open for the owner: choose a `LICENSE`.
- README and roles already name `exams/run.py --tier` and `--tools`; Phase 6 adds them.

## Phase 3: retrieval and hygiene (2026-12-25)
- Removed 5 identical script copies from `training/human-motion/training/` (`analyze_bvh`, `generate_walk`, `generate_lift`, `learn_motion_prior`, `sweep_motion_prior`). The one maintained copy is `skills/human-animation/scripts/`; `train_megaprior.py` imports from there.
- Kept: `assets/batches/human-0001/tools/`, because its checksums record the exact code that made that batch. The three required mirrors stay identical.
- `tools/package_skills.py --sync`: validates the tree, writes temporary files, then swaps them in. Tested to change nothing when the tree is broken.
- `tools/search_knowledge.py`: top 6 passages as `file:line text`, at most about 240 characters each. Leaves out training, datasets, experiments, assets, logs and generated pages. `--include-archives` adds them back.
- First check refused it: one added line broke a frozen batch's checksum. Reverted, and the audit now checks every batch checksum. Sync also rolls back if a swap fails.
- Gate: "physics timestep" has 0 hits from `history/` or `harness/datasets/`; audit 0 errors; unittest 44 of 44.
