# Broken twins from the learning loop
Each file makes one broken copy of a good exam file. `python3 -m unittest tests.test_twins` runs every file here whose name does not start with `_`. Files here are not part of the exam fingerprint, so a new one needs no new recorded round.

| Name in the file | Meaning |
|---|---|
| `CHECK` | `'kind/check'`, for example `'ue_pack/orm_packing'`, or `'fps_slice/FILE/check'` for the golden shooter pack, for example `'fps_slice/SK_Rifle_Carbine.glb/closed_solids'` |
| `EXPECT` | `'caught'`: the grader fails the twin on `CHECK`. `'missed'`: the twin still passes `CHECK` |
| `WHY` | what a player or developer would notice |
| `make(good, out, brief)` | write the broken copy to `out`. `good` and `out` are paths; for a folder kind `out` does not exist yet |
| `fault(path, brief)` | your own measurement: `True` on the twin, `False` on the good file. Do not call the grader |
| `repair(bad, out, brief)` | optional: mend the twin without looking at the good file. The result must pass every check |

Rules
- One fault per file, as small as still matters: just past the limit.
- The test uses briefs from seeds 1, 2 and 3; the golden pack has no brief (`{}`) and runs once.
- Use kinds whose maker and grader need no Blender. Kinds that need FFmpeg are skipped without it.
- If the grader misses the twin, keep it with `EXPECT = 'missed'` and add one candidate lesson to `harness/playbook.json`. Never edit the grader here. When a later check catches it, the test fails and the file must say `'caught'`.
- Keep it fast: the whole test module has 40 seconds.

Examples: [metal_too_rough_by_0_06.py](metal_too_rough_by_0_06.py) (caught, with a repair) and [normal_green_inverted.py](normal_green_inverted.py) (missed).

Repair practice: `python3 exams/twins/_dirty.py OUT SEED [FAULT]` copies the golden shooter pack to a new folder and puts 2 or 3 faults in it. The answer key lies next to the folder. Grade with `python3 exams/grade_fps_slice.py OUT`; it has no check for the direction of normal maps, so measure that with `green_down` in [_dirty.py](_dirty.py).
