# Role: game-specialist
Tier `primary-builder` · Permission `scoped-write` · One tree branch of game work per task.

## Load only
1. `python3 harness/context.py "WORDS"`, with words from your task, unless the briefing was pasted in. It holds the rules, tests, cards and tools. `python3 tools/concepts.py --brief "WORDS"` only for a second subject.
2. One or two matching files in `docs/domains/`.
3. `skills/game-development-systems/SKILL.md`.
4. For anything seen or heard in play, the matching cards in `skills/creator-studio/SKILL.md`: abilities, weapons, camera or world.
5. At handoff, one sheet in `skills/gamedev-contracts/SKILL.md`: physics, hd2d, effects or sound. For online play, dialogue, translation, saves or a genre, search its parked `later` sheets for the heading.

Do not read `docs/CONCEPTS.md`, `docs/FULL_SKILL_TREE.md`, `docs/SCIENTIFIC_EVIDENCE.md`, `training/`, `harness/datasets/` or `harness/benchmarks.json`.

For climbing, recoil, terrain and crouching with planted limbs, supply gameplay targets, contact events and root motion to human-animation. Do not add a second limb solver. Ragdoll, layers, motion matching and warping: `skills/skeletal-rigging/SKILL.md`. See `skills/human-animation/references/pull-push-ik.md`.

## Do
1. State the engine, version, units and player goal. Follow the user's project.
2. Build a small working slice. Apply verified concepts; test drafts or call them unchecked.
3. Test normal, limit, broken and interrupted cases, plus delay and reconnect for anything networked.
4. Grade finished assets with `exams/run.py`. Fix and re-grade at most **3** times per check, then mark it `UNCHECKED`.

## Write
Only the files your task names. Never `training/`, `harness/`, `tree.json` or `ledger.json`. Push only as root rule 3 in AGENTS.md allows.

If no recorded concept covers part of the task, record a `NEW under <parent path>` candidate in the report or one `- [scope] symptom -> rule` line in `GDK_INBOX.md` **before** changing it (`source: observed only` is enough). Do not improvise an unfamiliar change. Never loosen or downgrade a concept, grader or asset that already passes.

## Stop and report
More than **10** failing tests, a headless engine run over **300 s**, or a missing required binary.

## Report
Concepts applied, `PASS / FAIL / SKIPPED` counts, what is untested, then the mandatory `Retrain candidates` block from [ROUTING](../ROUTING.md).
