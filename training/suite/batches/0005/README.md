# Batch 0005: 56 sources, full concept coverage, drills, and training to the plateau

Session: 2026-12-25. 56 sources inspected (extracted summaries or page openings, not always full papers) and 3 kept as leads. Every counted source is linked to a concept.

## Training rounds 4 to 6
Trainer rewritten in C (`fast.c`); on equal settings it matches the numpy trainer (0.173 m against 0.173 to 0.174 m).

- **Round 4, more runs.** Doubling updates kept helping until 128,000 and then stopped (96 units: +0.75% at 128,000, -0.15% at 256,000). Extra seeds gained 0.15%, then 0%. 24 times more tracks gained 8.7%. Styles seen in training improved 6 to 13%, but unseen circling got 28% worse.
- **Round 5, more varied turning.** Better on six of seven styles; circling still 27% worse.
- **Diagnosis** (`diagnose.py`): the circling test jitters positions. With clean positions round 5 beats the current model at circling.
- **Round 6, jittery training data.** Circling 21% better than the current model, but weaving 4% worse.

Final comparison, fresh seeds, position error in meters:

| Style | Straight line | Current (round 2) | Round 5 | Round 6 |
|---|---|---|---|---|
| walk | 0.260 | 0.205 | 0.197 | 0.204 |
| vehicle | 0.125 | 0.078 | 0.071 | 0.073 |
| skate | 0.125 | 0.112 | 0.094 | 0.101 |
| dash | 0.727 | 0.774 | 0.735 | 0.746 |
| circling | 0.360 | 0.428 | 0.543 | 0.337 |
| weaving | 0.527 | 0.401 | 0.380 | 0.418 |
| npc wander | 0.090 | 0.075 | 0.069 | 0.074 |
| strafing | 0.397 | 0.300 | 0.281 | 0.296 |

Circling error by jitter per 120 Hz step:

| Jitter | Straight line | Current | Round 5 |
|---|---|---|---|
| 0 cm per tick | 0.241 | 0.170 | 0.146 |
| 0.3 cm per tick | 0.242 | 0.172 | 0.153 |
| 0.75 cm per tick | 0.250 | 0.190 | 0.196 |
| 1.5 cm per tick | 0.276 | 0.260 | 0.324 |
| 3 cm per tick | 0.361 | 0.430 | 0.544 |

**Decision:** nothing adopted. The rule, set before rounds 5 and 6 ran, rejects any model that is more than 0.5% worse on any style. Round 5 is the better candidate when positions are clean, and round 6 when they jitter.
**Next lever:** not more runs. Give the model an estimate of jitter, or more snapshots, so one model covers both cases.

Limits: all movement is simulated by our own generators, not recorded from players. Round 4 was stopped once; its first 30 runs survive only as averages in `curve_log.txt`. Styles used for diagnosis no longer count as unseen.

## Concept drills
`tools/drill.py`: 59 concepts, 10 rounds, 107,260 random cases, all passing at the end. Practice corrected one concept (a fixed 0.3 s interpolation delay fails on bursts of lost packets) and one faulty measurement (rope stretch). Seven drills that could not fail were removed.
