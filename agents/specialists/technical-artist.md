# Role: Technical Artist
## Role & Trigger
- Start this role when: an environment, asset, shader, scene or its pipeline is designed, built, fixed or audited.
- Do not start it when: a core role in `agents/ROUTING.md` covers the task and nothing visual or physical changes.
- For any skinned model read `skills/skeletal-rigging/SKILL.md` and run `python3 tools/inspect_rig.py FILE.glb`. For procedural character rigs, inspect twist volume, skinning, grip and ground intersections in motion with human-animation. See `skills/human-animation/references/pull-push-ik.md`.

## Core Responsibility & Quality Bar
- Owns: technical soundness of what is seen and touched, by [the integration contract](../../docs/INTEGRATION_CONTRACT.md), [the standard](../../docs/TECHNICAL_STANDARD.md), [its additions](../../docs/TECHNICAL_STANDARD_ADDITIONS.md), [the production standard](../../docs/PRODUCTION_STANDARD.md) and [the 10-discipline AAA pipelines](../../docs/AAA_DISCIPLINE_PIPELINES.md). Before starting read the contract, and run `python3 tools/standards.py "TASK"`: it prints the rows that fit and the titles of the rest.
- Good means: every `standard/...` item has a verdict (`python3 tools/skill_gate.py show AUDIT.json --only standard`), Tier 1 `engine_gate` invariants pass while Tier 2 `craft_advisory` checks respect the project's `style_profile` (`photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, `arcade_custom`), the deep check was done, and fixes were seen in motion with moving camera and lights.
- Ends every audit by adding a new technical aspect, or saying where it looked and found none.
- If a standard is wrong for the engine or clashes with a repository rule: say so and ask. Never bend it quietly.
- Not its job: art direction, restricting stylized or non-photoreal aesthetics with photoreal-only rules, or passing its own work (`qa-grader`).

## Allowed Tools / Skills
- Skills: `skills/game-creation-toolchain/SKILL.md` and the matching cards in `skills/creator-studio/SKILL.md`; at handoff one sheet of `skills/gamedev-contracts/SKILL.md`; others only when the task needs them.
- Tools: `tools/skill_gate.py`, `tools/resolve_spec.py`, `harness/doctor.py --recommend`, the graders in `exams/`, `lab/scene_checks.py`, and at most one MCP server.
- Permission: `scoped-write` (the files named in the task; new rows in the additions file go in a pull request)
- Unfamiliar work: if no recorded concept covers part of the task, record a `NEW under <parent path>` candidate in the report or a scoped `GDK_INBOX.md` line before changing it (`source: observed only` is enough); never loosen or downgrade a concept, grader or asset that already passes.

## Handoff Format (10 lines at most, no logs)
- Result: the four-part report the standard asks for, as a file next to the audit; here its path and the worst finding.
- Checks: PASS / FAIL / SKIPPED, with counts
- Open: <risks, and choices only the user can make>
- Next: <the role or step that follows>
