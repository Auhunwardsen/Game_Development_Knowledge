# Game Development Knowledge Repository
A private, portable, model- and agent-readable source of reusable game-development skills, original prototypes and auditable research. Separate from other projects.

## What is here today
- Four account skill snapshots: Natural Human Animation, Game Development Systems, Multimodal Modeling, and Game Creation Toolchain.
- 26 domain specifications, a shared integration contract, source and experiment governance, and agent onboarding instructions.
- Historical human-motion experiment: 33 actual recordings (not bundled), 14,616 indexed clip metadata rows (not source animation), earlier 1,000-fit results, 1,000,000 readout updates and 10,000 post updates. The measured stronger previous model was retained; the catalogs are rights-gated.
- First original human animation batch: 12 editable BVH prototypes numerically tested, not visually approved or training-approved. No other completed category assets are implied.
- Additional five-specialty modeling research and fine/post-tuning plan: [multimodal modeling](docs/MULTIMODAL_MODELING.md); separate reference and training gates.
- Research and cumulative wave gate: 26 categories, 5,000 new approved items per category per each of 3 initial waves, 500 additional per category in later waves, with at least 10,000 new deduplicated references per wave. New independent fits require appropriate datasets and compute; 130,000 per wave is a target, not executed training.

- [Game creation toolchain](docs/GAME_CREATION_TOOLCHAIN.md): 12-track application coverage, separate training targets and an actual Blender/Godot/FFmpeg smoke test.

## Fast agent onboarding
Read AGENTS.md, then docs/INDEX.md. Select the category specification and skills relevant to your task; read full evidence for empirical claims. Do not load every large file into context. Use tools/search_knowledge.py for targeted retrieval, tools/audit_repository.py for local consistency; run python -m unittest discover -s tests. Use skills/game-development-systems/scripts/wave_gate.py for declared gate only. Review original file sources and tests. Do not equate document text, synthetic prototypes, training steps, or index records with learned validated abilities.

## Git usage
This repository can be cloned from its exported Git bundle, e.g. `git clone Game_Development_Knowledge.bundle game-development-knowledge`. It contains actual Git history and can be independently hosted on a new private remote once authorized. The ZIP also contains an ordinary source snapshot for users who do not use Git. To update a previously cloned repo using a later bundle: `git fetch /path/to/Game_Development_Knowledge.bundle main && git merge --ff-only FETCH_HEAD`. If the local branch diverged, stop and review differences rather than force-pushing or resetting work.

## Scope and rights
Private research copy. External sources, model weights, and included factual index have distinct provenance; training permissions and redistribution permissions are separate. Do not publicly publish without auditing rights and user authorization. See docs/RESEARCH_AND_TRAINING.md and source attribution manifests. No raw mocap data included. No actual 400-game survey claimed. The domain specifications are engineering guidance, not 26 implemented or validated game subsystems. No foundation-model weights are altered.

## Full recursive training suite
[Skill family tree](docs/FULL_SKILL_TREE.md) and [training contract](training/suite/README.md): 18 top-level branches, 671 non-root nodes after two expansions, 10,000 fresh reference assignments per node per wave, 5,102,000 independent end-to-end retraining-session target. First batch: 17 inspected source excerpts, 3 unverified leads, 320 real optimizer updates in a synthetic pipeline-only experiment; zero formal completed sessions. Existing program evidence remains separate.

Batch 0002 (2026-12-25): [physics timestep and tunneling check](training/suite/batches/0002/README.md), 9 inspected sources, no training sessions.

Batch 0003 (2026-12-25): [engine lab and retraining](training/suite/batches/0003/README.md). Blender and Godot run from `lab/run_lab.sh`; 18 gameplay checks pass on two physics engines; 224 real training runs. Tree version 4 has 699 skills. [Evidence by branch](docs/SCIENTIFIC_EVIDENCE.md) covers all 18 branches. Branch `learned/latest` always holds the newest verified knowledge.

Batch 0004 (2026-12-25): [51 new sources, round 3 retraining and physics limits](training/suite/batches/0004/README.md). Every retraining must now add at least 50 new inspected sources.
