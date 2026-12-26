# Batch 0013: deep expansion, first part (2026-12-26)
Requested by the user in four stages. Small machine, no Unreal, no graphics card, no lesson sweeps.

## Stage 1: discovery and hardening
- **Five stress tasks** became 18 repeatable checks in `lab/stress.py`: rigged export with LODs, ORM packing, audio loops, shader bindings, repeatable physics, plus Blender and glTF rules. All 18 hold, and the common wrong way fails in each.
- **8 lessons**, one for each failure. They have no switch, so they stay candidates.
- **20 drafts rewritten** with numbers, a pass or fail limit and their top 3 failure modes (shown by `tools/concepts.py --brief`). The failure modes are descriptions, not measurements. **9 of them are verified; 11 stay drafts**, because nothing here could prove them.
- **22 new skills** (tree version 13): 7 from the stress tasks and 15 on engine changes: 7 Godot, 3 Blender, 4 glTF, 1 Unreal. 8 pages were read for them, 7 new in the ledger. 7 of the 15 rest on documentation only.

## Stage 2: five tracks
- **New exam `depth`:** 10 checks, two for each track, with 27 broken twins.
- **9 new drills**, 144 in total. 36 were written. 16 were thrown away before the audit and 11 after it, because the right way could not fail by construction.

## Stage 3: graders and lookup
- **6 subtle twins** for existing graders: a fifth bone on one point, one draw call too many, 2 ms cut from a loop, 0.5% UV overlap, green flipped on a quarter of a normal map, one turned triangle. The graders caught all six without a change.
- **Lookup:** right skill in the first three went from 3 to 20 of 25 on the prompts used for tuning and from 5 to 19 of 25 on a second set opened once. Both sets and the word lists have one author, so expect less in real use.

## What the independent check changed
- It refused the first version. Claims: 16 skills (5 from batch 0012, 11 from this one) went back to draft; the clothing rule was wrong (a bend zone of exactly 1.0 times radius x angle always fails and 1.25 still fails in 6%; it is now 1.3, with 0 of 3,000 failing); the balance rule is now tested against a real swinging body instead of its own model; the 255 rule quoted 325 faults because of a wrong test, the honest number is 65.
- Graders: 12 realistic broken files got through and 5 valid ones were refused. All are fixed, as twins or tests. Known limits: a mirrored UV island, a loop that eases to a stop, and a lightmap face squashed up to 16 times one way still pass.
- **Loop runner:** a failed run could delete files that the user saved in the folder meanwhile. It now works in its own folder and branch.

## Stage 4
- Round on the final code, seeds 951-958: 198 checks, 1,584 of 1,584 passed, 2,112 of 2,112 broken twins caught. Rounds 931-938 and 941-948 also passed, but the independent check then found faults in the graders, the last one a check switched off by a misplaced comment.
- 542 of 817 skills verified.

See [shortfall](shortfall.md).
