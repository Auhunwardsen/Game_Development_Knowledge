# Vehicle simulation
Ground, hover and water vehicle control: fixed-step body, suspension, tire grip, seats and presentation. Primary category: `vehicles` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "vehicle suspension tire friction"`

## Rules and budgets
- Author suspension as frequency f and damping ratio z; derive k = m(2 pi f)^2 and c = 2 z m (2 pi f) from the sprung mass per wheel. [D] ([batch 0002](../../training/suite/batches/0002/README.md))
- Explicit damping needs more steps: semi-implicit Euler needs at least 3.14, 4.22, 6.03 steps per spring period at z = 0, 0.3, 0.7. Use a margin. [T] (same batch)
- A 14 Hz, z 0.7 suspension blew up at 60 Hz (ride height 14.2 m) and was stable at 240 Hz. [T] ([lab report](../../lab/report_jolt.json))
- Ride height at rest = rest length + wheel radius - g/(2 pi f)^2 + mount offset, within 1 cm. [T] ([rover.gd](../../lab/godot/rover.gd))
- Friction from velocity alone lets a parked vehicle creep downhill (an early lab version did; no report was kept). A contact anchor on parked wheels kept creep at 0 cm in the lab; accept under 5 cm. [T] ([batch 0003](../../training/suite/batches/0003/README.md))
- Ride height differs by under 5 mm between 60 and 120 Hz. [T] (lab check)
- Interpolate the rendered body between the last two physics states. [S]

## Across engines
| | Godot | Unreal Chaos | Unity |
|---|---|---|---|
| Forward / up | -Z / Y | +X / Z | +Z / Y |
| Length | m | cm | m |
| Wheels | raycasts or `VehicleBody3D` | wheel class + bone per wheel | `WheelCollider` |

- Chaos Vehicles needs its plugin; share a wheel Blueprint only when size and suspension limits match. [D] ([setup](https://dev.epicgames.com/documentation/unreal-engine/how-to-set-up-vehicles-in-unreal-engine))
- Spring constants from meters are 100 times off if a length stays in cm: convert once at the boundary.
- A glTF car faces +Z; in Godot turn the visual child 180 degrees, not the physics body. [S]
- Triangulate n-gons before exporting tangents; Blender refused wheel caps until then. [T] ([batch 0003](../../training/suite/batches/0003/README.md))

## Common failures
- Bouncing or launch -> spring too stiff for the step -> lower f or add sub-steps.
- Parked car slides -> velocity friction only -> contact anchor.
- Flips in turns -> center of mass too high -> set it low explicitly.
- Wheels sink or hover -> visual offset differs from ray length -> derive both from one value.
- Fast car passes a thin wall -> discrete collision -> enable continuous detection; in the lab it missed 0% at 100 m/s versus 85% discrete at 60 Hz ([report](../../lab/report_jolt.json)).

## Checks
- Tier A: `replay/fixed_step_independent` `replay/no_tunneling` `replay/hash_matches` `lod_set/triangle_budget` `lod_set/draw_calls`.
- Tier B: `python3 exams/run.py --tier b`; lab: [run_lab.sh](../../lab/run_lab.sh) `APPS_DIR` runs the rover on Jolt and Godot Physics.
- **[T]** Planes: bank = heading error x speed / (9.81 x 4 s), at most 60 degrees. A fixed factor was too slow at high speed.

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [physics](physics-destruction.md) (step limits), [environments](environments-architecture-terrain.md), [networking](multiplayer-networking.md), [sound](sound-design-spatial-audio.md).
Hand to others: wheel and seat sockets, speed and surface for audio and VFX, authoritative state fields.

## Limits
Game simulation, not vehicle engineering. Tested in Godot 4.8 only; Chaos and Unity not run. Water and air handling have small drills only, no engine test.
