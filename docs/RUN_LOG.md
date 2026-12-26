# Run log
Newest first. One entry per rerun, including runs that found nothing.

## 2026-12-25, agent-agnostic upgrade requested by the user
- Seven phases, each checked by a separate read-only agent before the next. Every first check except Phase 1 found real faults; all were fixed. Handoffs: docs/UPGRADE_CHECKPOINT.md. Batch 0009.
- Lookup: `concepts.py --brief` finds a right skill for 51 of 92 and 16 of 40 open everyday requests, up from 0. `context.py` is unchanged at 56 and 19.
- Exams: 153 checks in the recorded round, 1,224 of 1,224 passed, 1,344 of 1,344 broken twins caught. Real tools: 21 passed, 2 skipped because Unreal and dxc are not installed.
- Also added on request: a global installer for five agents, and higher working targets for machines with 8 or more cores.
- Not done: nothing has run in the Unreal editor; no new sources, drills or data (batch 0009 shortfall). No license is chosen for the original work.
- Next: first learning run on the new setup, shallowest branches first: production and design, application toolchains, tools and content pipeline, testing and release.

## 2026-12-25, agent comparison requested by the user
- Eight agents, 24 matched files: 19 passed every check with the context pack, 10 without (p = 0.006), for about 11% more tokens. Limits are in harness/experiments/context-1/README.md; the main one is that the result leans on explosions.
- All eight failed footstep loudness. New lesson: match the hit, 61 to 200 of 200 briefs. The older lesson compare-takes is now proven too, 182 to 200 of 200.
- Unclear brief wording found by the agents was fixed.
- Tree: version 10, 2 new skills.
- Next: repeat the comparison on new kinds (door, wall kit, vase, animation), and drop pack parts that did not help, such as the mix.

## 2026-12-25, training data for the harness, requested by the user
- Data: 14,400 checked examples, 800 per tree branch, from 23 openly licensed official sources. 400 of 400 sampled examples match their source. About 40,000 more are in reserve.
- Learned: the reference finder improved on 3,227 held-out questions, first place 25.6% to 32.6% and first eight 54.6% to 61.1%. Adopted.
- Refused: dictionary synonyms (57 to 52 of 92 on used requests) and a learned word model.
- Weak spot: everyday requests, 18 of 40 on a new sealed set.
- Quiz: Claude 36 of 40 from memory, context pack 40 of 40, not proven (p = 0.06).
- Sources: 29 new, 5 of them talks or lectures read as transcripts, slides or abstracts. Epic's tutorial pages gave no readable text and stay leads.
- Benchmark: GameDevBench registered as a sealed exam, not run yet.
- Tree: version 9, 4 new skills.
- Next: another source for production and design (75 left in reserve), then everyday phrasing collected from real requests and tested on a third sealed set.

## 2026-12-25, second learning step requested by the user
- New: harness/ hands an agent the concepts a task needs, grades one submission per brief, and keeps only lessons that pass an exact test on unseen briefs. Runs pull first and push last. 6 sources read.
- Lessons on 40 briefs, with and without each: 5 of 8 adopted, 3 refused as not proven (failures too rare to rule out luck).
- Context finding: 17 of 28 sealed requests. Learned weights did not help and were refused. That sealed set is now used up.
- A larger run also found a grader crash on a robot brief that asks for almost no turn; fixed.
- Moved back to draft: lower the body to reach, because its evidence did not pass the gate.
- Tree: version 8, agent harness learning with 10 skills.
- Not measured: whether agents do better with the context pack than without it.

## 2026-12-25, hands-on exams requested by the user
- New: exams/ makes real models, animations, sounds, effects, textures and videos from random briefs, and separate graders read only the finished files. 104 checks, 86 with broken twins.
- Results: first full round on 10 briefs passed 977 of 980. Three real flaws were fixed in the assets (a foot skimming the floor, a tall character who could not reach a low crate, two footstep takes too alike). Final round on 8 new briefs: 832 of 832, and 688 of 688 planted faults caught.
- Seen only by looking: a control bone showed through the floor.
- Recognition: video 270 of 270 on unseen characters and cameras, one picture 77%, shuffled labels 12%. The clips are clean and synthetic. Blind test by Claude: 11 of 12; a dog walk was called a trot.
- Concepts: 39 moved from draft to verified by exams. Tree: version 7, 12 new skills.
- Next: harder recognition (cluttered scenes, varied timing), exams for shallow branches in docs/LEARNING_SCOPE.md, and Unreal.

## 2026-12-25, morning scheduled run
- Sources: 50 new read across all 18 tree branches, 204 total. Leads: 10. Re-read: 9 of the 10 wanted; the tenth needed permission nobody was there to give. Web budget of 100 calls used up.
- Concepts: 105 updated, 739 of 739 covered, 283 verified. 14 entries went back to draft because only a talk or forum post supported them; tests now enforce that rule.
- Drills: 32 new, 91 total, 10 rounds, all pass. Corrected while practicing: the split-isolation drill held out too few groups, and the band-limited drill picked pitches where aliasing cannot be seen. Four trivial drills that could not fail were dropped before counting.
- Training: round 7 refused (worse at weaving). Round 8, a gate between two frozen models, passed the rule on two test sets and is the new default predictor. Update plateau reached; seed plateau not tested (CPU limit).
- Lab: Godot checks for the gated model, debris removal and dialog focus; FFmpeg and Blender export checks. All pass in both physics engines.
- Tree: version 6, 20 new skills, at least one per tree branch.
- Next: copy the gated pair into one cheaper network; drafts in rigging, worlds and application toolchains; nothing here has been run in Unreal.

## 2026-12-25, session requested by the user
- Sources: 56 new read, 154 total. Leads: 3.
- Concepts: all 719 skills have a concept and test.
- Drills: 59 concepts, 10 rounds, all pass.
- Training: rounds 4 to 6 reached a plateau; none adopted. See training/suite/batches/0005/README.md.
- Tree: version 5, 20 new skills.
- Next: one predictor for clean and jittery positions; drills for more drafts; nothing here has been run in Unreal.
