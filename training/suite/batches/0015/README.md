# Batch 0015: 53 sources, 27 drills, five checks on real files, one predictor adopted (2026-12-26, evening)

- **Sources:** 53 new over 14 tree branches, 489 in total, 10 leads, 12 older ones read again.
- **Concepts:** 69 updated, at least 2 in each of the 18 tree branches, and 7 new skills (tree version 16). 654 of 836 skills verified, 182 drafts.
- **Drills:** 27 new, 184 in total.
- **Real files:** `lab/file_checks.py`, five checks, held on seven seeds; every wrong way failed.

## What was wrong and is corrected
- **"30% longer covers most languages"** cut off 28% of short labels. Measured on 49,271 published translations in 72 languages: 95% fit with twice the room up to 10 letters, 1.7 times at 11 to 20, about 1.5 at 21 to 50 and 1.3 to 1.4 above.
- **Point tracking:** the forward and backward check raised good points from 61% to 79% when something covered the view, but the average movement was still wrong in 84% of cases. The median was right in all.
- **Attack warnings:** 0.34 s, common in one hard game, is too short for a first reaction. Adding up seeing, choosing, moving and input delay gives up to 0.57 s; 0.5 s covers 95%.
- **Database backups:** a plain copy of a running database held none of the newest trades. The test switches off the automatic clean-up of the log, which is the worst case.
- **Loop alarm for agents:** counting repeated calls alone would stop an agent that only runs its tests again. The result must repeat too.

## Rounds 13 and 14: a third network, used only where it helps
| | Round 13 | Round 14 |
|---|---|---|
| Lever | 30,000 slow, smooth tracks and a fitted switch | networks frozen; switch on one number, chosen by the worst validation group |
| Validation error of the new network (pair 0.2299 m) | 0.2286 m | same network |
| Updates and seeds | plateau: doubling lost 0.2%, two pairs of seeds gained under 0.01% | none needed |
| Best style against the pair | dashes, 2% better | dashes, 2.2% better |
| Worst style against the pair | spiral, 1.5% worse | strafing, 0.2% worse |
| Adopted | no | yes |

- Upper 95% bounds in round 14 stay under 1.003 on all 17 styles, and again with fresh seeds. The limit was 1.005, set before running.
- The new network alone is still worse on slow, smooth movement, so it was refused as a replacement. More slow tracks did not fix that.
- Still open: on dashes, hopping and one wall style a straight line is as good as or better than every network.
- Limits: simulated movement only, the style list was looked at in the round before, and the Godot script still uses the old pair.
- 8 runs, 808,000 updates, three phases each, about 10 minutes on two cores for round 13 and under a minute for round 14.

## Exams, pictures and quiz
- Practice round of the unchanged exam code, seeds 1361-1368, without the Godot checks: 554 checks, 4,432 of 4,432 passed, 3,488 of 3,488 broken twins caught. It is not counted. Another session changed the exam code meanwhile (waves B and C) and ran its own counted round on the same seeds; this practice round belongs to the code before that.
- Real programs: 19 PASS, 0 FAIL, 15 SKIPPED (Unreal, Godot, dxc).
- Blind picture test: 12 of 12. The draw was easy: four of the twelve were the same movement.
- Exact values: 34 of 40 from memory, 40 of 40 with the finder. Four quizzes together: 138 against 160 of 160.

## Harness
- **Examples:** 322 added, 15,663 in total (2.10%). Twelve Python packages are new sources, among them two command line tools for Unreal. Three examples were dropped as junk. All branches have new ones again.
- **Finder:** retrained, right entry in the first eight 60.1% against 53.4% for plain search. Adopted.
- **Everyday wording:** 455 more skills now carry the words people use. Sealed requests 7: 13 to 21 of 40, none lost (p = 0.004), adopted. Used requests: 246 to 277 of 302. The same author wrote the words and the sealed requests, so real users will see less.
- **Lessons:** six new candidates. The older candidate `check-low-long-thumps` was tested on 1,600 briefs and adopted: 1,575 to 1,600, none broken (p < 0.0001).

See [shortfall](shortfall.md).

## Reproduce
`OPENBLAS_NUM_THREADS=1 python3 round13.py round13`, then `round14.py round14`. `APPS_DIR=... python3 lab/file_checks.py OUT.json`. `python3 harness/learn_said_as.py`.
