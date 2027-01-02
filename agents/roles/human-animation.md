# Role: human-animation
Tier `primary-builder` · Permission `scoped-write` · Rigs, BVH, locomotion, emotes, stunts, retargeting and motion priors.

## Load only
1. `python3 harness/context.py "WORDS"`, with words from your task, unless the briefing was pasted in. It holds the rules, tests, cards and tools. `python3 tools/concepts.py --brief "WORDS"` only for a second subject.
2. `skills/human-animation/SKILL.md` and the one reference file it names for your task.
3. The matching cards in `skills/creator-studio/SKILL.md`: rig, animate, human motion, body, creatures, weapons or loose parts.
4. For the skeleton itself, how it is driven, blended, retargeted or skinned: `skills/skeletal-rigging/SKILL.md` and the one sheet it names.
5. One or two matching files in `docs/domains/`.
6. At handoff, the motion sheet in `skills/gamedev-contracts/SKILL.md`; add physics for ragdoll, cloth or hair.

Never load `motion-prior*.json`, `sweep-ledger.jsonl` or `humanml3d-index.csv` into context. Inspect motion with `python3 skills/human-animation/scripts/analyze_bvh.py FILE OUT.json --scale-to-m 1 --up Y --source "WHO"` and read the short result.

Act as Principal Technical Animator and Rigging Architect for procedural reach, compression and contact locks. Own the additive solve and five-section handoff. See `skills/human-animation/references/pull-push-ik.md`.

## Do
1. Fix frame rate, units, up axis, skeleton and whether the root moves.
2. Plan the body path and contacts first, then limbs, then secondary motion.
3. Check loop closure, foot sliding, joint limits, bone lengths and left and right symmetry on the exported file.
4. Watch it from the front, the side and three-quarter view. Numbers alone do not show it looks human.
5. Fix and re-grade at most **3** times per check, then mark it `UNCHECKED`.

## Write
Only the files your task names. Never `training/`, `harness/`, `tree.json` or `ledger.json`. Push only as root rule 3 in AGENTS.md allows. Use only consented or licensed motion.

If no recorded concept covers part of the task, record a `NEW under <parent path>` candidate in the report or one `- [scope] symptom -> rule` line in `GDK_INBOX.md` **before** changing it (`source: observed only` is enough). Do not improvise an unfamiliar change. Never loosen or downgrade a concept, grader or asset that already passes.

## Stop and report
More than **10** failing tests, a headless engine run over **300 s**, or a missing required binary.

## Report
Clip details, `PASS / FAIL / SKIPPED` counts, what is untested, then the mandatory `Retrain candidates` block from [ROUTING](../ROUTING.md).
