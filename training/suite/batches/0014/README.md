# Batch 0014: 50 sources, 13 drills, real-file checks, two models refused (2026-12-26, morning)

- **Sources:** 50 read (436 in total) over 17 tree branches, through extracted summaries; long papers only in part. 13 leads.
- **Concepts:** 79 updated, at least 2 in each of the 18 tree branches, and 9 new skills (tree version 14). 592 of 826 skills verified, 234 drafts.
- **New drills:** 13, 157 in total. Three more were written and dropped because the right way could not fail.
- **Real files:** `lab/asset_checks.py` builds a stop clip, held items, a path-traced picture and a fall with sound in Blender and measures the files without it. All four hold and each wrong way fails.

## What was corrected
- **Stopping distance:** the textbook formula misses half a step. Clips ended 48 to 56 mm off; with the correction 0.4 mm.
- **Label agreement:** "two people agree on 80%" was wrong. When nine in ten clips look the same, guessing reaches that. It now asks for agreement corrected for chance.
- **Win rates:** a 55% limit means nothing after 50 matches; about 3,000 are needed (2,000 still misjudged one case in thousands).
- **Planes:** a fixed bank factor failed 1 case in 200 at high speed. It now grows with speed.
- **Labels again:** the first version of that drill failed 1 case in 200, because careful people also score low on a lopsided set. The rule now asks for a mixed set.
- **Clock and plants:** two older drills failed 1 case in 200 for the first time. The clock now uses the best of 100 replies instead of 40, and plant tiles are 16 m instead of 20 m.

## Rounds 11 and 12: one network instead of two, refused again
Rounds 9 and 10 lost 7% on weaving. The new lever is the input: the small network now also gets the three roughness numbers that the pair's gate uses.

| | Round 11 | Round 12 |
|---|---|---|
| Width | 96 | 128 |
| Validation error (pair 0.2299 m) | 0.2286 m | 0.2288 m |
| Same network without the new inputs | 0.2322 m | not run |
| Weaving against the pair | 1.6% better | 0.2% better |
| Worst unseen style | spiral, 5.1% worse | spiral, 2.7% worse |
| Unseen styles inside the 0.5% rule | 8 of 14 | 8 of 15 |
| Adopted | no | no |

- The inputs help: 1.5% lower error at equal updates, and a single network now beats the pair on validation.
- It is still worse on smooth, slow movement: walking, vehicles, wandering and spirals. So the pair stays.
- Plateau: doubling the updates no longer helped in either round (-0.2% and -0.1%). In round 11 two pairs of seeds in a row gained nothing; round 12 ran out of time after one pair.
- 16 runs, 1,616,000 updates, three phases each, at most 68 CPU minutes for both rounds together, so slightly over the 60 minute limit; other jobs shared the two cores.
- Next lever: more smooth, slow tracks in the training data, which now hold mostly fast turning.

## Exams, pictures and quiz
- Practice round of the unchanged exam code, seeds 961-968, without the Godot checks: 193 checks, 1,544 of 1,544 passed, 2,072 of 2,072 broken twins caught. It is not counted.
- Blind picture test: 10 of 12. Two trots were called walks.
- Exact values: 32 of 40 from memory, 40 of 40 with the pack. Three quizzes together: 104 against 120 of 120 (p < 0.0001).

## Harness
- **Examples:** 309 added, one dropped because its question now has two answers, 15,341 in total (2.05% net). Nine Python packages are new sources; they are parsed, never run.
- **Finder:** retrained, right entry in the first eight 60.0% against 53.8% for plain search. Adopted.
- **Everyday wording:** on 40 new sealed requests the shipped finder got 26, plain search 20. A larger word list got 27 (p = 0.5), so the gate refused it.
- **Lessons:** five new candidates. `step-fits-leg` was tested on 400 briefs and adopted: 389 to 400 of 400, none broken (p = 0.016). `lift-foot-first` was not repeated: its failure shows once in 300, which needs thousands of briefs.

See [shortfall](shortfall.md).

## Reproduce
`OPENBLAS_NUM_THREADS=1 python3 round11.py round11`, then `round12.py round12`. `APPS_DIR=... python3 lab/asset_checks.py OUT.json`.
