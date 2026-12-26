# Batch 0013: deep expansion, first part (2026-12-26)
Requested by the user in four stages. Small machine, no Unreal, no graphics card, no lesson sweeps.

## Stage 1: discovery and hardening
- **Five stress tasks** became 18 repeatable checks in `lab/stress.py`: rigged export with LODs, ORM packing, audio loops, shader bindings, repeatable physics, plus Blender and glTF rules. All 18 hold, and the common wrong way fails in each.
- **8 lessons**, one for each failure. They have no switch, so they stay candidates.
- **20 drafts hardened** with numbers, a test and their top 3 failure modes (shown by `tools/concepts.py --brief`). The failure modes are descriptions, not measurements.
- **22 new skills** (tree version 13): 7 from the stress tasks and 15 on engine changes: 7 Godot, 3 Blender, 4 glTF, 1 Unreal. 8 pages were read for them, 7 new in the ledger. 7 of the 15 rest on documentation only.

## Stage 2: five tracks
- **New exam `depth`:** 10 checks, two for each track, with 20 broken twins, one obvious and one subtle for each check.
- **20 new drills**, 160 in total. 36 were written; 16 were thrown away because the right way could not fail by construction or the numbers were assumptions.

## Stage 3: graders and lookup
- **6 subtle twins** for existing graders: a fifth bone on one point, one draw call too many, 2 ms cut from a loop, 0.5% UV overlap, green flipped on a quarter of a normal map, one turned triangle. The graders caught all six without a change.
- **Lookup:** right skill in the first three went from 3 to 20 of 25 on the prompts used for tuning and from 5 to 19 of 25 on a second set opened once. Both sets and the word lists have one author, so expect less in real use.

## Stage 4
- Round, seeds 931-938: 197 checks, 1,576 of 1,576 passed, 2,008 of 2,008 broken twins caught.
- 558 of 817 skills verified.

See [shortfall](shortfall.md).
