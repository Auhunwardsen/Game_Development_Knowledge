# Physics and destruction
Fixed-step bodies, collision, constraints and breakage for games. Primary category: `physics-destruction`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "physics destruction"`

## Rules and budgets
- Run a fixed physics timestep (start at 60 Hz), cap catch-up at about 8 steps per frame and interpolate rendering between the last two states. [S] ([method](https://gafferongames.com/post/fix_your_timestep/))
- Springs: use semi-implicit Euler or the engine solver, never explicit Euler, which gains energy. With explicit damping, use more than pi / (sqrt(1 + z^2) - z) steps per period: 3.1 at z = 0, 4.2 at 0.3, 6.0 at 0.7. Add margin. A 14 Hz, z = 0.7 spring exploded at 60 Hz and was exact at 240 Hz. [T] ([0002](../../training/suite/batches/0002/README.md), [0003](../../training/suite/batches/0003/README.md))
- Speed / tick rate <= wall thickness + body diameter is needed for discrete collision, but it is not a guarantee: in Godot Physics about 32% of balls passed at 10 m/s and 60 Hz, inside that limit. At 30 m/s and 60 Hz, 75 to 85% passed a 10 cm wall in both engines. CCD stopped all of them, so use CCD for anything fast. [T] ([0003](../../training/suite/batches/0003/README.md), [reports](../../lab/report_godot_physics.json))
- CCD is not complete: test spinning long bodies, joints and moving-against-moving pairs. [D] ([Box2D](https://box2d.org/documentation/md_loose__ends.html), [Jolt](https://jrouwe.github.io/JoltPhysics/_motion_quality_8h.html))
- Spend budget on sub-steps before solver iterations: at equal cost, sub-steps left roughly 10 to 40 times less stretch. [T] ([0004](../../training/suite/batches/0004/README.md))
- 8-box stack with a heavier top box: at 60 Hz Jolt held 20x and Godot Physics 10x; at 240 Hz 100x and 20x. Keep mass ratios under about 10x. [T] ([0004](../../training/suite/batches/0004/README.md))
- Remove debris 1 s after it sleeps: 80 of 80 pieces cleared, none while moving; without the rule all 80 stayed. [T] ([0006](../../training/suite/batches/0006/README.md))
- With sub-stepping, dedupe collision callbacks by event ID so damage applies once per hit. [D] ([UE 4.26 sub-stepping](https://docs.unrealengine.com/4.26/en-US/InteractiveExperiences/Physics/Substepping))
- Hash every body position at the end of a fixed scene and compare it in each build; a change of one part in ten million shows. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| Engine or library | What differs |
|---|---|
| Godot 4 | Jolt or Godot Physics; meters, Y up. `continuous_cd` per RigidBody3D. With Jolt, areas ignore static bodies by default and some joint limits are unsupported ([D](https://docs.godotengine.org/uk/4.4/_sources/tutorials/physics/using_jolt_physics.rst.txt)) |
| Unreal 5 | Chaos replaces PhysX ([D](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-5-migration-guide)); centimeters, Z up, so gravity is about 980 cm/s2. Retune and retest after moving from PhysX [S] |
| Unity | PhysX for GameObjects; default fixed step 0.02 s (50 Hz), set it on purpose; CCD mode is per Rigidbody [S] |
| Bullet, custom | Bullet needs CCD thresholds set per body [S]. For custom rotation keep angular momentum and renormalize the quaternion each step [T] ([0006](../../training/suite/batches/0006/README.md)) |

Never assume equal results across engines, builds or CPUs. Replays need recorded states or a simulation you control. [S] In Unreal, merge tiny pieces and draw chips as particles. [S]

## Common failures
- Bullet-like object passes a wall -> step distance exceeds thickness + size -> CCD or a swept cast, then more ticks.
- Spring or suspension explodes -> too few steps per period -> raise rate or soften.
- Stack sinks or jitters -> mass ratio -> even the masses, add sub-steps.
- Jump height changes with frame rate -> velocity integrated per render frame -> fixed step; midpoint velocity for the arc. [S]
- Frame time spirals -> uncapped catch-up -> cap steps and let the game slow down.

## Checks
`replay/fixed_step_independent`, `replay/hash_matches`, `replay/no_tunneling` (Tier A, a replay file re-simulated from inputs). Tier B `replay/godot_physics_and_jolt`: `python3 exams/run.py --tier b`. Engine lab: [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR` runs tunneling, stacking, rover and debris on Jolt and Godot Physics.

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: collision shapes and layers, fixed step rate, contact event IDs, breakage state for saves and replication. Related: [vehicles](vehicles.md), [interactive props](interactive-props.md), [networking](multiplayer-networking.md).

## Limits
Engine results are from Godot 4.8 only; nothing tested in Unreal or Unity. Game simulation settings are not structural engineering advice.
