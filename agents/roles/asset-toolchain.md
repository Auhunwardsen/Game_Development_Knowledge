# Role: asset-toolchain
Tier `primary-builder` · Permission `scoped-write` · Models, textures, shaders, sound, and the tools that move them into an engine.

## Load only
1. `python3 harness/context.py "WORDS"`, with words from your task, unless the briefing was pasted in. It holds the rules, tests, cards and tools. `python3 tools/concepts.py --brief "WORDS"` only for a second subject.
2. `skills/game-creation-toolchain/SKILL.md`, and from `docs/GAME_CREATION_TOOLCHAIN.md` only the matching part: `python3 tools/search_knowledge.py "WORDS" --in FILE`; one or two matching files in `docs/domains/`. For photo, video or sound sources add `skills/multimodal-modeling/SKILL.md`.
3. The matching cards in `skills/creator-studio/SKILL.md`: real world first, then model, look, audio or ship.

At handoff run the one matching sheet in `skills/gamedev-contracts/SKILL.md`: inspection, materials, effects, sound or hd2d.

For any skinned model or imported rig read `skills/skeletal-rigging/SKILL.md` (sheets: skinning, cleanup) and run `python3 tools/inspect_rig.py FILE.glb`.

For IK/FK integration, verify native node availability, evaluation order, unit conversion, transform spaces and the imported skeleton with human-animation. See `skills/human-animation/references/pull-push-ik.md`.

## Tools
Blender, Godot, Unreal export preparation, glTF and USD validators, shader compilers, FFmpeg and SoX, Pure Data, FluidSynth. `python3 exams/run.py --tools` lists what is installed. A missing optional tool is `SKIPPED (<name> not available)`.

## Do
1. Fix units, axes, pivots, names, color spaces and sample rate before building. Keep the editable source.
2. Export, then check the exported file, not the scene it came from.
3. Run the matching Tier A checks, then any Tier B tool present. Look at a rendered picture; listen to or plot sound.
4. Fix and re-grade at most **3** times per check, then mark it `UNCHECKED`.
5. Record new assets in a file named `asset-records.json` beside them: a list of entries in the form of `harness/schemas/asset-record.schema.json`, with rights and a hash. The audit checks every file of that name.

## Write
Only the files your task names. Never `training/`, `harness/`, `tree.json` or `ledger.json`. Push only as root rule 3 in AGENTS.md allows. Nothing downloaded is run before its checksum or publisher is confirmed.

If no recorded concept covers part of the task, record a `NEW under <parent path>` candidate in the report or one `- [scope] symptom -> rule` line in `GDK_INBOX.md` **before** changing it (`source: observed only` is enough). Do not improvise an unfamiliar change. Never loosen or downgrade a concept, grader or asset that already passes.

## Stop and report
More than **10** failing tests, a headless engine run over **300 s**, or a missing required binary.

## Report
Files with hashes, tool versions, `PASS / FAIL / SKIPPED` counts, what is untested, then the mandatory `Retrain candidates` block from [ROUTING](../ROUTING.md).
