# Batch 0002: physics timestep, stability and tunneling

Session: 2026-12-25 am. 9 sources inspected (targeted sections, not full text), 1 lead that returned no body text. These are the first inspected sources under physics and vehicles. No training session ran and none is claimed.

## Measured check
`python3 timestep_check.py report.json` simulates a 1D spring and a small sphere meeting a thin wall. Standard library only.

| Damping ratio | Steps per spring period needed (semi-implicit Euler) |
|---|---|
| 0 | 3.14 |
| 0.3 | 4.22 |
| 0.7 | 6.03 |

The bisection result matches the analytic limit pi / (sqrt(1 + z^2) - z). More damping needs MORE steps when damping is evaluated explicitly, so the common "4 steps per period" rule is not enough for well-damped springs. These are bare stability limits; use a margin for accuracy. The implicit form stayed bounded at every tested rate.

Tunneling, sphere radius 0.1 m and wall 0.1 m thick, discrete checks at 60 Hz: 0% missed at 10 m/s, 41% at 30 m/s, 82% at 100 m/s. At 240 Hz and 100 m/s, 28% still missed. A swept test missed none.

## Limits
Idealized 1D math, not an engine test. Engines may treat damping implicitly, so measure in the target engine. The swept test ignores rotation, moving walls and joints. The Unreal sub-stepping details come from the 4.26 page and need checking in UE 5.
