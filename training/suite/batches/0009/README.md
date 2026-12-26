# Batch 0009: 80 sources, 25 skills, 40 drills, real programs, and two models refused

Session: 2026-12-25, evening. 80 sources inspected across all 18 tree branches (46 web pages through extracted summaries, 34 pages in pinned copies of openly licensed documentation) and 7 kept as leads. 9 of the 80 are talks or lectures read as slides or transcripts. 12 older sources read again. 78 of 100 web calls were used.

## Rounds 9 and 10: one network instead of two, refused
The adopted predictor is two networks and a gate. A single copy would cost half as much. The rule was set first: no movement style more than 0.5% worse than the pair.

| | Round 9 | Round 10 |
|---|---|---|
| What changed | learns from the pair's answers instead of the true position | three times the tracks, plus random smooth curves |
| Validation error, copy and pair | 0.2007 m, 0.1982 m | 0.2315 m, 0.2299 m |
| Unseen styles within 0.5% of the pair | 4 of 12 | 4 of 13 |
| Worst unseen style | weaving, 7% worse | weaving, 7% worse |
| Adopted | no | no |

- Learning from the pair's answers beat learning from the true position by 2% at equal updates.
- Validation sets differ between the rounds, so their errors cannot be compared with each other.
- Plateau: in round 10 doubling updates gained 0.03% and two pairs of seeds gained under 0.2% each. A wider network gained 0.17%. Round 9 did not test the seed plateau fully.
- 24 runs, 2,344,000 optimizer updates, three phases each, about 49 CPU minutes.
- New held-out styles: peeking and grappling. The copy still beat a straight line on every style except dashes.

Next lever: a small network that also receives the gate's roughness numbers as inputs, or real player tracks.

## Practice and real programs
- 40 new drills, 131 in total. One round of the ten failed 1 case of 200 in one drill, which judged a single noisy training run; it now averages five.
- `lab/app_checks.py` runs 36 checks in real programs: OpenCV, Open3D, MeshLab, OpenUSD, COLMAP, GIMP, Krita, Pure Data, LMMS, MLT, FFmpeg, the official glTF validator, CMake, Git and pytest. Each pairs the right way with a common wrong way.
- Kdenlive and Shotcut were tested through their shared engine only. Their windows were never opened.

## Corrected while practicing
- Carrying: older text said to shorten the step. At a steady speed the step stays and both feet stay down longer.
- Crafting prices must start from full raw material cost.
- An error budget must stop while one more bad release still fits, not at 70% spent.
- A smoothed camera still lags differently behind a steadily moving target.
- OpenUSD units come only from the layer that is opened.

## Limits
Simulated movement, small simulations and small files. Nothing here has run in Unreal. No formal session is counted.

## Reproduce
`OPENBLAS_NUM_THREADS=1 python3 round9.py round9`, then `round10.py round10`. `BPY_PYTHON lab/app_checks.py OUT.json NODE_DIR`.
