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
- Guardrails in `tools/audit_repository.py` and `harness/gate.py`: mirrors, tree page, record schemas (required from batch 0010), neutrality, write limits by role.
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

## Phase 4: tree lookup, leaf density, growth contract (2026-12-25)
- `tools/concepts.py --brief` prints Root > Branch > Sub-branch > Leaf: parent rule, status, rule, test, linked exam and drill IDs, at most 6 skills (`-n` for more). "vehicles" went from 9,035 to about 2,300 characters.
- It now also handles whole requests, through the same ranking as `harness/context.py`; the context pack uses the same layout. Right skill found: 0/92 to 51/92 and 0/40 to 16/40 on open requests. `context.py` itself is unchanged at 56/92 and 19/40.
- `suite_gate.py` refuses new skills from tree version 11 on that lack `parent_id`, `concept`, `failure_mode`, `test`/`verification_check` or `source_ref`; `concepts.py` checks that `source_ref` resolves and that both records agree. Existing skills were not rewritten: the gate holds a hash of their 768 IDs, so anything else must meet the contract.
- First check refused it: parent rules were missing for some skills, and a new skill without a version marker slipped through. Both fixed and tested. Known limit: everyday wording still brings in some unrelated skills.
- Gate: hollow test leaf refused with and without the older tree; audit 0 errors; unittest 45 of 45.

Leaves are skills without children (590 of 768 skills). `python3 tools/concepts.py --density` repeats this table.

| Tree branch | Leaves | Verified | Hollow (draft) | Verified share |
|---|---|---|---|---|
| Production and design | 19 | 5 | 14 | 26% |
| Geometry and asset modeling | 39 | 23 | 16 | 59% |
| Rigging and animation | 60 | 22 | 38 | 37% |
| Worlds and level development | 28 | 13 | 15 | 46% |
| Materials and rendering | 33 | 17 | 16 | 52% |
| Audio and music | 34 | 25 | 9 | 74% |
| Gameplay and controls | 30 | 18 | 12 | 60% |
| Single player narrative | 13 | 7 | 6 | 54% |
| NPC AI and behavior | 15 | 9 | 6 | 60% |
| Physics and vehicles | 22 | 17 | 5 | 77% |
| Multiplayer and online | 31 | 20 | 11 | 65% |
| Interfaces and accessibility | 16 | 14 | 2 | 88% |
| Engine architecture | 22 | 12 | 10 | 55% |
| Performance and platforms | 16 | 6 | 10 | 38% |
| Tools and content pipeline | 25 | 6 | 19 | 24% |
| Testing release and operations | 19 | 7 | 12 | 37% |
| Research and model training | 51 | 26 | 25 | 51% |
| Application Toolchains | 117 | 13 | 104 | 11% |
| **Total** | 590 | 260 | 330 | 44% |

## Added on request: global installer (2026-12-25)
- `tools/install_global_agents.py` links or copies `skills/*` for five agents and keeps one marked block in three instruction files. Flags: `--agents`, `--mode`, `--home`, `--dry-run`, `--uninstall`.
- `tests/test_install_global_agents.py`: 15 tests in temporary homes. The first check found ways to lose or misread user files; all are fixed and tested. Covers dry run, both modes, running twice, uninstall, name clashes, edited copies, blocked links, moved clones.
- Tested on Linux with Python 3.13 only. Not run on Windows or macOS, and not loaded inside the five agents themselves. README has the steps.

## Phase 5A: characters and motion, 7 guides and the animation skill (2026-12-25)
- Rewritten to one layout: look up first, rules and budgets, engine differences, failures, checks, links, limits. Every rule is tagged tested, documented or starting point.
- Gate: audit 0 errors, repository tests pass.

## Phase 5B: world, assets and presentation, 8 guides, toolchain registry and skill (2026-12-25)
- Rewritten to one layout: look up first, rules and budgets, engine differences, failures, checks, links, limits. Every rule is tagged tested, documented or starting point.
- Gate: audit 0 errors, repository tests pass.

## Phase 5C: simulation, AI and multiplayer, 6 guides and the systems skill (2026-12-25)
- Rewritten to one layout: look up first, rules and budgets, engine differences, failures, checks, links, limits. Every rule is tagged tested, documented or starting point.
- Gate: audit 0 errors, repository tests pass.

## Phase 5D: gameplay, UX, story and QA, 5 guides and the multimodal skill (2026-12-25)
- Rewritten to one layout: look up first, rules and budgets, engine differences, failures, checks, links, limits. Every rule is tagged tested, documented or starting point.
- Gate: audit 0 errors, repository tests pass.
- Two independent checks refused 5A to 5D first: 8 claims were marked tested or documented without enough evidence, and a door width and two physics statements were wrong or misleading. All were corrected or marked as starting points.

## Phase 6: six two-tier test tracks (2026-12-25)
- New: `exams/run.py --tier a|b`, `--all`, `--tools`, `--save`; `exams/toolbox.py`; graders and makers for `unreal`, `interchange`, `audiotech`, `shaders`, `systems`, `performance`; `lab/unreal`, `lab/audio`, `lab/shaders`, `lab/performance`, `lab/install_tools.sh`; `tests/test_tracks.py`.
- The first check refused it: hand-made bad files got past seven graders (clipped loops, a rigged starting state, junk extra meshes, hidden vertices and others), and a missing FFmpeg failed instead of skipping. A second check got past two more (a clipped sound with noise added, a texture hidden inside a mesh). Every case is now a broken twin or a test.
- Fresh round 821-828 failed twice on brief 826: a short, fast walker lifted a foot early (steps now fit leg length), and a smooth texture was called a seam (the edge is now compared with the rows beside it; clean textures reach 1.03, planted seams start at 9.9, limit 1.6).
- Round 831-838 then failed twice in the walking video: step sounds were compared with the middle of the widest pose instead of the landing, and a double step was taken for a single one. Both measurements were corrected and the offset limit tightened from 70 to 40 ms (32 older videos now read within 16 ms).
- Recorded round after all fixes, seeds 841-848: 153 checks, 1,224 of 1,224 passed, 1,344 of 1,344 broken twins caught.

| Track | Tier A checks (PASS/FAIL) | Twins caught | Tier B (PASS/FAIL/SKIPPED) |
|---|---|---|---|
| 1 Unreal compatibility | 7/0 | 18/18 | 1/0/1 |
| 2 Audio and music | 43/0 | 36/36 | 5/0/0 |
| 3 Geometry, rigging, motion | 10/0 | 17/17 | 7/0/0 |
| 4 Shaders and materials | 24/0 | 23/23 | 6/0/1 |
| 5 Physics, gameplay, multiplayer | 6/0 | 14/14 | 1/0/0 |
| 6 Performance and streaming | 5/0 | 11/11 | 1/0/0 |

- Skipped: Unreal automation (UE_ROOT not available) and dxc. The Unreal project was never built. Tier B performance has no GPU. The shader Tier A check is a lint for our own file style. Texture memory uses the format the pack declares.
- No concept became verified from the new checks; they are linked as partial tests.

## Added on request: floors and local targets (2026-12-25)
- `agents/roles/retrain-curator.md` now separates hard minimum floors from working targets for machines with 8 or more cores. Floors are unchanged. `AGENTS.md` and `docs/LEARNING_SCOPE.md` point to it. `training/`, `harness/benchmarks.json` and existing tests were not touched.

## Phase 7: release audit (2026-12-25)
| Measure | Phase 1 | Phase 7 |
|---|---|---|
| `context.py`, right skill in first 8 (open requests) | 56/92, 19/40 | 56/92, 19/40 |
| `concepts.py --brief`, right skill (same requests) | 0/92, 0/40 | 51/92, 16/40 |
| `compare.py` context-1 (recorded, not repeated: the user did not ask for new agent trials) | 19/24 against 10/24 | same record |
| `ablate.py` seeds 701-720, nine lessons with and without | see Phase 1 | identical, 0 regressions |
| Tests | 40 of 40 | 66 of 66 |
| Recorded exam round | 840/840, 696/696 twins | 1,224/1,224, 1,344/1,344 twins |
| Tier B with real programs | none | 21 PASS, 0 FAIL, 2 SKIPPED |
| Tree | version 10, 339 verified, 429 draft | unchanged |

Batch record: `training/suite/batches/0010`. Agent A (builder): done.

## Merge of the scheduled evening run (2026-12-25)
The scheduled run finished during this upgrade and pushed its own batch 0009 to `learned/latest`. Pull request 5 then brought this branch to `main` without that content. This merge restores it and keeps both sides.
- Kept from the run: 80 sources (319 in total), 25 skills (tree version 11, 793 skills), the `release` and `plans` exams, `lab/app_checks.py`, everyday wording, and its lessons and examples. Its findings were added to 18 topic guides in the new layout.
- The upgrade's batch record moved from 0009 to 0010. The rule for reference records starts at batch 0010.
- The 25 new skills now have all required fields. Their failure modes were written during this merge and are descriptions, not test results.
- `grade_video.py`: both sides fixed the same measurement; the version with the 40 ms limit stayed.
- Recorded round, seeds 851-858: 172 checks, 1,376 of 1,376 passed, 1,488 of 1,488 broken twins caught. Tier B again 21 PASS, 0 FAIL, 2 SKIPPED (Unreal, dxc).
- The open request scores now read 92/92 and 40/40 in `context.py` because the everyday wording was learned from those same requests. That is memory, not better finding. The fair number is the sealed test: 15 of 40, up from 9.
- Concepts now: 793, 475 verified, 318 draft. Leaves: 606, 371 verified, 235 hollow.
