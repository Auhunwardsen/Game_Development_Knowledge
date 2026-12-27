# Batch 0016: 58 sources, 14 drills, a story and play log exam, two radius models refused (2026-12-27, morning)

- **Sources:** 58 new over 16 tree branches, 547 in total, 7 leads, 11 older ones read again.
- **Concepts:** 77 updated, at least 2 in each of the 18 tree branches, 49 of them drafts before, and 8 new skills (tree version 17). 711 of 844 skills verified, 133 drafts.
- **Drills:** 14 new, 198 in total, ten clean rounds after two corrections.
- **Exams:** a new area with 11 checks and 12 broken twins, and the first counted round of a scheduled run since Godot could be installed again.

## Godot is back
Ubuntu's own package archive carries Godot 4.7.2. It was installed into a separate folder with signature checks, without reading another GitHub repository (`lab/godot_from_ubuntu.sh`). It is one release behind the 4.8 used before. Every engine check passes on it, with Jolt and with Godot Physics.
- **The adopted movement predictor now runs in the engine with its third network.** 30 test cases, 17 answered by the third network, at most 0.04 mm from the training code, about 0.3 ms per player.

## What was wrong and is corrected
- **"Three holds at all times" when climbing:** people on ladders had three or more holds in only 42 to 77% of pictures. The rule now describes pairs of hand and opposite foot.
- **"440 reports" in an older source:** it was 440 problems from 200 projects.
- **Our crash test for recordings was too easy.** A finished MP4 cut short still plays. When the recorder was killed while writing, plain MP4 kept nothing, and MKV and MP4 in fragments kept all but the last 1 to 4 seconds.
- **Two new drills failed 1 of 200 and 1 of 1,500 cases** because they counted too few strands and positions. The samples are larger now; the limits are the same.
- **Self-checks for agents:** a separate reviewer brings more for less than asking the maker to check itself.
- **Microsoft's accessibility pages** are marked as archived now; the numbers have not changed.

## Rounds 15 and 16: how far off may the prediction be?
The predictor itself is at its plateau, so the target changed: a radius that holds the true position 9 times out of 10.

| | Round 15 | Round 16 |
|---|---|---|
| Lever | new target, 34 inputs | tracks blown up 1 to 3 times, and how wrong a straight line was before |
| Validation loss: best simple rule, network | 0.0264, 0.0227 m | 0.0332, 0.0294 m (harder data) |
| Better than the linear rule | 12 of 17 styles | 13 of 18 styles |
| Worse than the linear rule | 5, by up to 39% (weaving) | 3, by up to 18% (skating) |
| Lowest share held | 70% (dash) | 78% (dash) |
| Adopted | no | no |

- Updates and seeds are at a plateau in both. 24 runs, 3.1 million updates, three phases each, about 11 minutes on two cores.
- On stop-and-go movement (strafing, hopping, peeking) a radius that depends only on the time ahead still beats both. On smooth movement it is 3 to 5 times worse.
- Not tried on purpose: a third look at the same styles. Next: a fresh list of styles, and the time since the last sudden change as an input.

## Exams, pictures and quiz
- **Counted round**, seeds 1391-1398, Godot 4.7.2: 982 checks, 7,856 of 7,856 passed, 5,752 of 5,752 broken twins caught. An earlier round on seeds 1381-1388 had the same result, but the full tests then showed that the new grader crashed on a junk file. That was fixed, so the round was repeated.
- The new area was run on 2,800 further briefs before the counted round: every good file passed and every twin failed only its own check.
- Real programs: 32 PASS, 0 FAIL, 2 SKIPPED (Unreal, dxc).
- Blind picture test: 12 of 12.
- Exact values: 37 of 40 from memory, 40 of 40 with the finder. One answer had been seen by accident in the log of an earlier quiz. Five quizzes together: 175 against 200 of 200.

## Harness
- **Examples:** 324 added, 15,987 in total (2.07%). Twelve Python packages are new sources: behavior trees, graphs, profiling, music theory, sound and testing. No branch is close to empty.
- **Finder:** retrained, right entry in the first eight 59.4% against 52.7% for plain search. Adopted.
- **Everyday wording:** words for 59 more skills, and a rule that a skill sharing three word beginnings with the request takes the eighth place. Sealed requests 8: 25 to 30 of 44, none lost (p = 0.031), adopted. **Read this with care:** the words were written by the same author, after writing the requests, so part of the gain may be memory. The rule alone, tested on used requests, fixed 4 of 342 and broke none.
- **Lessons:** five new candidates.

See [shortfall](shortfall.md).

## Reproduce
`OPENBLAS_NUM_THREADS=1 python3 round15.py round15`, then `round16.py round16`. `python3 lab/capture_checks.py OUT.json`. `lab/run_lab.sh APPS_DIR` with a `godot` program already in that folder.
