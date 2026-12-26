# Lighting, camera, cinematics
Readable light, exposure, camera control and collision, cuts and motion comfort. Primary category: `lighting-camera-cinematics` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "camera exposure framing cuts"`

## Rules and budgets
- Camera arm uses a swept shape and margin: in the lab a 4 m arm shortened to 1.7 m at a wall and returned to 4.0 m clear (margin 0.1 m, sphere radius 0.2 m). [T] ([lab report](../../lab/report_jolt.json))
- Speed along a camera path varies by under 10% (reparameterize the spline by length). [T] ([drill](../../tools/drill.py))
- At very long view distance use reversed depth: surfaces 0.002% apart at 2 to 9 km kept their order. [T] (drill, not an engine)
- Dither slow dark gradients: average color stays within 0.0006. [T] (drill)
- Avoid shake, blur, head bob and speed lines, or let players turn each off, and make field of view adjustable; a 0 to 100% slider is one way. [D] ([XAG 117](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/117))
- Follow smoothing uses `1 - exp(-rate*dt)`, so it matches at 30 and 144 fps; input turns the camera the same frame. [S]
- Cutscenes can be skipped and always return control, camera and input map. [S]
- Smooth a camera with 1 - exp(-speed * time). A fixed blend per frame changes with frame rate. [T] ([0009](../../training/suite/batches/0009/README.md))
- Keep both cameras on one side of the action so people keep their screen direction. [D] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| | Godot | Unreal | Unity |
|---|---|---|---|
| Camera looks along | -Z | +X | +Z |
| Arm | `SpringArm3D` | Spring Arm component | script cast or camera package |
| Distance unit | m | cm | m |

- Light intensity units and exposure defaults differ: never copy numbers between engines; match a gray card by eye and by pixel value. [S]
- glTF cameras look along -Z even though glTF models face +Z. [D] ([glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html))
- Lumen needs walls 10 cm or thicker. [D] ([Lumen](https://dev.epicgames.com/documentation/unreal-engine/lumen-technical-details-in-unreal-engine))

## Common failures
- Camera inside walls -> ray instead of swept shape -> use shape and margin, exclude the player.
- Jerky follow at low fps -> fixed lerp factor per frame -> exponential with dt.
- Black room after outdoors -> unbounded auto exposure -> clamp minimum and maximum.
- Imported cutscene faces backwards -> forward-axis difference -> rotate the camera node.
- Player stuck after skip -> cleanup only at sequence end -> run it on every exit path.

## Checks
- Tier A: no dedicated lighting or camera exam. Related pixel checks: `telegraph/visible_on_every_ground`, `explosion/no_strobing`.
- Engine: camera check in [lab.gd](../../lab/godot/lab.gd), run with [run_lab.sh](../../lab/run_lab.sh) `APPS_DIR`. Tier B: `python3 exams/run.py --tier b`.
- **[T]** A path-traced picture may judge the game's lighting only once it has settled: two random seeds must agree within 3%. In a small Blender scene that took about 1,024 samples; at 4 they differed by 25%.

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [materials](materials-shaders.md), [environments](environments-architecture-terrain.md), [narrative](single-player-narrative.md), [UI and accessibility](ui-ux-accessibility.md).
Hand to others: sequence timing, camera and input ownership events, exposure range, comfort settings.

## Limits
Exposure, light placement and framing are unmeasured here. Screenshots on a headless machine are not proof of final looks. Do not recreate specific film or game shots.
