# Batch 0006: 50 sources, 20 skills, 32 drills and a gated movement predictor

Session: 2026-12-25, morning. 50 sources inspected (extracted summaries, some only partly read) and 10 kept as leads. 9 older sources re-read. All 100 web calls of the session were used.

## Round 7: more history, not adopted
One change from round 6: eight snapshots instead of five. Validation error fell to 0.201 m (round 6: 0.204). Doubling updates gained 0.80, 0.61, 0.59, then 0.45% at 512,000, so the update plateau is reached. More seeds were not tested, because another pair of runs would pass the 60 CPU minute limit. Two seeds per setting were run.
It beat the current model on seven of nine styles but was 9% worse at weaving, so it was refused.

## Round 8: a gate between two experts, adopted
Round 5 (best on clean movement) and round 7 (best on shaky movement) stay frozen. A gate with 6 numbers reads how far the last eight snapshots stray from a line, a parabola and a cubic, plus speed and look-ahead time. It was fitted on training tracks (6,000 updates over two candidate pairs), and the pair was chosen on validation data.
Rule set before the test: no style more than 0.5% worse, at least one better. First test (4,000 tracks per style): better on 10 of 11 styles, tied on dashes. Because dashes were close, the whole test was repeated with new seeds and 10,000 tracks per style; both had to pass. Repeat, position error in meters:

| Style | Straight line | Earlier model (round 2) | Round 7 | Gated | Gated / earlier, 95% interval |
|---|---|---|---|---|---|
| walk | 0.262 | 0.206 | 0.205 | 0.201 | 0.972 to 0.981 |
| vehicle | 0.124 | 0.078 | 0.069 | 0.067 | 0.858 to 0.869 |
| skate | 0.125 | 0.112 | 0.098 | 0.094 | 0.828 to 0.837 |
| dash | 0.739 | 0.786 | 0.792 | 0.780 | 0.987 to 0.997 |
| circling | 0.360 | 0.430 | 0.322 | 0.325 | 0.751 to 0.762 |
| weaving | 0.538 | 0.409 | 0.441 | 0.389 | 0.945 to 0.959 |
| npc wander | 0.089 | 0.074 | 0.072 | 0.069 | 0.928 to 0.941 |
| strafing | 0.397 | 0.301 | 0.292 | 0.287 | 0.951 to 0.957 |
| knockback | 0.369 | 0.365 | 0.336 | 0.334 | 0.907 to 0.923 |
| spiral | 0.111 | 0.081 | 0.042 | 0.044 | 0.534 to 0.547 |
| jittery strafing | 0.456 | 0.455 | 0.401 | 0.399 | 0.872 to 0.882 |

Never trained on: skate, dash, circling, weaving, npc wander, strafing, knockback, spiral and jittery strafing. Knockback, spiral and jittery strafing are new styles in this batch.

In Godot the exported model matches the training code within 0.01 mm. It takes about 4 times as long per player as the small model.

## Limits
- The idea for the gate came from round 7 test results on weaving. Fresh seeds and the new styles guard against that only in part.
- A straight line still beats every model on dashes, by 5 to 6%.
- Simulated movement only: no real players, no real network, flat ground, nothing run in Unreal.
- None of this counts as a formal session; the source gate for that skill is not met.

## Next
Real or replayed player tracks, or a dash detector. More runs of the same setup are unlikely to help. A single network trained to copy the gated pair could remove most of the extra cost.

## Reproduce
`OPENBLAS_NUM_THREADS=1 python3 round7.py round7` (about 48 CPU minutes), then `python3 round8.py round8` (under a minute).
