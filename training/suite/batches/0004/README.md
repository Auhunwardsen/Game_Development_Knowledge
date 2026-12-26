# Batch 0004: 51 new sources, round 3 retraining and physics checks

Session: 2026-12-25. 51 sources inspected (extracted summaries, not full papers), 15 more kept as leads because the page was unreadable, stated no findings, or was a recording nobody watched.

## Retraining, round 3
128 three-phase runs, 1,024,000 updates. Fine-tuning added domain-randomized movement. Fresh test seeds, plus an unseen stop-start dash style.

| Position error (m) | Straight line | Ridge | Round 2 model | Round 3 model |
|---|---|---|---|---|
| Walking | 0.259 | 0.227 | 0.202 | 0.207 |
| Vehicles | 0.124 | 0.100 | 0.078 | 0.077 |
| Skating | 0.123 | 0.107 | 0.112 | 0.104 |
| Dashes, never seen | 0.735 | 0.761 | 0.782 | 0.750 |

Decision: keep round 2 as the default because round 3 is 2% worse at walking. Round 3 is the better candidate for gliding movement. Neither beats a straight line on sudden dashes, which cannot be predicted from past motion; send the dash input instead.

## Physics
`substep_check.py`: for equal solver cost, sub-steps left 0.391% stretch against 4.707% for iterations (heavy load, 10 solves) and 0.033% against 1.27% (30 solves). Engine lab: see the stacking section of both lab reports. Idealized chain and simple boxes; not tested in Unreal.
