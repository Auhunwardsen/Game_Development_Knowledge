# VFX and particles
Gameplay effects: lifetime, pools, readability, flipbooks, transparency and budgets. Primary category: `vfx-particles` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "particle emitter effect readability"`

## Rules and budgets
- Effects live in a capped pool: a lab burst stayed at 64 live and dropped 140 overflow. [T] ([lab report](../../lab/report_jolt.json))
- Flipbook: first frame under 5% of peak opacity, last under 2%, brightest within the first 20%, cell edge under 2%, coverage over 45%. [T] (`explosion/*` limits at 30 fps)
- At most 3 flashes in any second. [T] (`explosion/no_strobing`; not a certification)
- Danger marker edge is within 10 cm of the damage radius and has at least 3:1 contrast on dirt, sand, grass and snow. [T] (`telegraph/*`)
- Every emitter has an end and an owner; live count returns to 0 after a fight. [T] (`runtime/effects_clean_up`)
- Budget: at most 4 layers of screen-filling overdraw and 2,000 live CPU particles on low tier. [S]
- Far LOD costs under a quarter of near. [S]
- GPU particles cannot feel game physics; give them their own simple colliders (Godot). [D] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| | Godot | Unreal | Unity |
|---|---|---|---|
| System | `GPUParticles3D` / `CPUParticles3D` | Niagara | Particle System / VFX Graph |
| Gravity | -9.8 on Y, m | -980 on Z, cm | -9.81 on Y, m |

- Velocities, sizes and radii are 100 times larger in Unreal. [S]
- Flipbook row order and UV origin differ between tools: play frames 0, 1 and 8 on a numbered sheet first. [S]
- GPU particle results can differ by device: do not let gameplay depend on them. [S]
- Ship sheets as PNG or KTX2; keep alpha and premultiply before filtering. [T] ([batch 0006](../../training/suite/batches/0006/README.md))

## Common failures
- Effect pops in or out -> no ramp on first or last frame -> fade with a lifetime curve.
- Square edges visible -> particles cut by the cell -> add padding.
- Leaked emitters -> no finished signal handling -> return to pool on finish.
- Effect culled while visible -> bounds too small -> enlarge the visibility box.
- Fringes on smoke -> straight alpha filtering -> premultiplied alpha.
- Desync at slow motion -> own timer -> fire from animation events.

## Checks
- Tier A: `explosion/hits_fast` `explosion/ends_empty` `explosion/stays_inside_cell` `explosion/uses_the_cell` `explosion/no_strobing` `telegraph/marker_matches_damage_area` `telegraph/visible_on_every_ground` `texture_set/sprite_alpha_bounds`.
- Engine: `runtime/effects_clean_up` `runtime/effect_matches_pose_at_any_speed`; Tier B `python3 exams/run.py --tier b`.
- **[D]** Fog: lights that cast shadows into it cost [about three times as much](https://dev.epicgames.com/documentation/unreal-engine/volumetric-fog-in-unreal-engine?lang=en-US) in Unreal, so allow only a few.

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [materials](materials-shaders.md), [sound](sound-design-spatial-audio.md), [gameplay](gameplay-progression-inventory.md), [performance](performance-streaming-lod.md).
Hand to others: event ID, origin, radius, start and peak times, lifetime, reduced-flash variant.

## Limits
GPU cost was not measured. Niagara and Unity systems were not run. The flash count is a simple brightness test, not an accessibility certification.
