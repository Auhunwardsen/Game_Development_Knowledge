# Concepts by branch

58 of 699 skills have a recorded concept. Verified means a source was read or a check ran. Draft means not checked yet.

## Production and design (1 of 23)

- **Perceived balance validation** (verified, 2026-12-25): 71 responses: automated balancing mostly improved perceived balance, unevenly across levels. Confirm simulated balance with people. Test: Validate automated balancing with human playtests; pass only if perceived balance improves, not just a simulated win rate.

## Geometry and asset modeling (2 of 43)

- **Quad preserving lod** (verified, 2026-12-25): Keeps about 30% more quads than plain quadric reduction with equal or better surface distance. Prefer quad-aware reduction when artists must edit LODs. Test: Reduce quad-dominant meshes while keeping editable edge flow; compare quads kept and surface error with plain quadric reduction.
- **Engine ready mesh gates** (verified, 2026-12-25): Automated gate: closed solids, no zero-area faces, applied scale, valid UVs, no n-gons above quads before tangent export.

## Rigging and animation (3 of 70)

- **Blending** (verified, 2026-12-25): Keep animation source clips separate from runtime blend and transition control.
- **Foot slide measurement** (verified, 2026-12-25): A network trained on pressure insoles beats height and speed thresholds and tolerates noise better. Treat threshold foot contacts as a draft; verify slide numerically. Test: Measure planted-foot drift against authored ground speed after engine import; stay under 1 cm per stance.
- **Blender to unreal root scale** (verified, 2026-12-25): One tester removed the extra bone by converting the FBX to centimeters and naming the armature Armature. Unconfirmed; test on one asset first. Test: Import a Blender character into Unreal with bone count unchanged and every bone at scale 1.

## Worlds and level development (3 of 33)

- **Procedural generation** (verified, 2026-12-25): Mesh construction depends on primitive type and correctly typed vertex/index arrays.
- **World simulation persistence** (verified, 2026-12-25): Explicitly identify persistent objects and their serialized state; configuration persistence is distinct.
- **Connectivity repair** (verified, 2026-12-25): Of 86 papers, most used computed features or human play; only 11 compared with earlier systems. Report a baseline and held-out seeds for any generator. Test: Repair disconnected generated levels and prove every open cell reachable on held-out seeds.

## Materials and rendering (2 of 35)

- **Pbr** (verified, 2026-12-25): Distinguish shared mesh material, instance surface material, override and overlay.
- **Rough specular energy** (verified, 2026-12-25): GGX has a narrower peak and longer tails and fit ground glass much better than Beckmann; single scattering only, four samples. Use GGX by default; check energy loss at high roughness. Test: Check rough GGX materials for energy loss and compare single- and multiple-scattering models in a white furnace test.

## Audio and music (3 of 38)

- **Audio modeling** (verified, 2026-12-25): Track sample rate, channel layout and format separately during audio interchange; no music downloaded.
- **Sound design spatial audio** (verified, 2026-12-25): Audio buses and effects need explicit hardware processing budgets. Wave methods are accurate but costly; ray methods are fast and suit high frequencies; hybrids balance both. Use geometric or baked hybrid propagation in games.
- **Non repeating footsteps** (verified, 2026-12-25): Original footstep variations without immediate repeats, clipping or DC offset, tied to animation contact events.

## Gameplay and controls (3 of 34)

- **Input Abstraction** (verified, 2026-12-25): Use semantic action names with remappable device input bindings.
- **Tick rate independent jump** (verified, 2026-12-25): Jump apex within 1 cm between 30 and 120 Hz physics.
- **Input latency budget** (verified, 2026-12-25): 30 players: each extra 100 ms cut score by 4.4 points and experience by 0.5 of 5. Budget total latency, not only network latency. Test: Measure input-to-display latency and hold a stated budget, using human-performance studies to set it.

## Single player narrative (1 of 17)

- **Softlock search** (verified, 2026-12-25): Model checking on a compact abstraction finds softlocks and gives counterexamples. Abstract quests to states and search them all. Test: Enumerate reachable quest states and prove an ending stays reachable from each; the checker must catch a seeded fault.

## NPC AI and behavior (3 of 18)

- **Avoidance** (verified, 2026-12-25): Treat local avoidance and pathfinding as different systems; avoid applying outdated API without version check.
- **Runtime rebake and partial paths** (verified, 2026-12-25): Bake from simple collision shapes on a background thread; judge reachability by where the path ends. Avoid visual meshes as bake input. Test: Reroute after a runtime bake and detect unreachable goals from the path end point, after the map update completes.
- **Behavior tree versus state machine** (verified, 2026-12-25): Behavior trees centralize switching logic, which improves modularity over state machines. Prefer behavior trees when NPC logic will grow. Test: Compare edit effort, reactivity and cost for the same NPC in both designs before choosing one.

## Physics and vehicles (12 of 27)

- **Physics destruction** (verified, 2026-12-25): Fixed step with an accumulator, a cap on frame time or steps, and render interpolation between the last two states.
- **Rigid Bodies** (verified, 2026-12-25): Sub-steps limited by max step time and max count; callbacks are delayed until the last sub-step, so one collision can produce several in a frame.
- **Contact** (verified, 2026-12-25): LinearCast prevents linear tunneling but long thin bodies with high spin can still pass; time is lost at the hit; some reported contacts may not happen.
- **Constraints** (verified, 2026-12-25): Tune springs by frequency and damping ratio. The published 4-steps-per-period rule only suits lightly damped springs: with explicitly evaluated damping, semi-implicit Euler needs more than pi / (sqrt(1 + z^2) - z) steps per period, about 4.2 at z = 0.3 and 6.0 at z = 0.7. Add margin or use a soft constraint. Test: Simulate the stiffest spring at the game physics rate and confirm it settles.
- **Collision Filtering** (verified, 2026-12-25): Tunneling remedies: continuous CD, thicker static colliders, higher tick rate. Too many steps per frame collapses framerate; precision falls far from origin.
- **Stability** (verified, 2026-12-25): Explicit Euler gains energy on a damped spring at 1/100 s; semi-implicit Euler stays stable at the same cost. RK4 is not automatically better.
- **Solver Profiling** (verified, 2026-12-25): Extreme mass ratios stretch joints and overlap; continuous collision omits joints and general dynamic-vs-dynamic; more sub-steps improve accuracy.
- **Vehicles** (verified, 2026-12-25): Chaos Vehicles plugin; wheel class and bone per wheel; share a wheel Blueprint only if dimensions and suspension limits match.
- **Wheel Suspension** (verified, 2026-12-25): Helpers compute damping from spring rate, sprung mass and damping ratio, and distribute sprung mass across springs.
- **Substeps versus iterations** (verified, 2026-12-25): Many sub-steps with one iteration beat one step with many iterations; limits are damping, per-frame collision detection and float precision. Spend physics budget on sub-steps first; keep continuous collision on. Test: Compare sub-steps with solver iterations at equal cost on stretch, stacking and joint error.
- **Extreme mass ratio stacks** (verified, 2026-12-25): Find the mass ratio at which stacks collapse per engine and set a design limit below it.
- **Parked contact anchors** (verified, 2026-12-25): Hold a parked vehicle on a slope without creep and release cleanly when driving.

## Multiplayer and online (4 of 35)

- **Replication** (verified, 2026-12-25): Replicate authority-owned configured properties; peer-specific IDs and resource objects are not portable state.
- **Velocity-aware interpolation under noisy endpoint estimates** (verified, 2026-12-25): Linear blends and vector cubic interpolation are distinct mathematical options. Buffered presentation deliberately lags authoritative simulation to smooth arrival jitter.
- **Learned remote movement prediction** (verified, 2026-12-25): 25 experienced players: 100 ms less latency gave about 2% accuracy, 2 points per minute and 0.7 of 5 in experience. Small latency gains matter; hide it with prediction. Test: Beat linear and ridge prediction on held-out movement, including a movement style absent from training.
- **Persistent player identity** (verified, 2026-12-25): Keep ownership across reconnects using a persistent player ID, never the transport peer ID.

## Interfaces and accessibility (5 of 20)

- **UI UX accessibility** (verified, 2026-12-25): Test logical navigation, control names and descriptions using actual platform screen readers.
- **Color Contrast** (verified, 2026-12-25): 4.5:1 for standard text, 3:1 for large text, 7:1 in high contrast mode. Automate contrast checks with these ratios.
- **Alternative Input** (verified, 2026-12-25): 230 disabled players: remapping (117) and subtitles (108) were the most used options, then larger text (46). Ship remapping, subtitles and text size first.
- **Automatic focus reachability** (verified, 2026-12-25): Prove every control is reachable by directional input and report the ones automatic focus misses.
- **Pseudo localization width** (verified, 2026-12-25): Survive expanded accented text without clipping in every screen.

## Engine architecture (4 of 25)

- **Runtime systems** (verified, 2026-12-25): Separate runtime behavior nodes from reusable data resources; shared instances require careful mutation.
- **Entity Component Systems** (verified, 2026-12-25): Archetype ECS gave higher and steadier frame rates in one tower-defense simulation. Consider ECS for thousands of similar entities; measure first.
- **Asset Import** (verified, 2026-12-25): Runtime asset delivery differs from authoring; preserve editable source alongside exchange format.
- **Integer safe atomic saves** (verified, 2026-12-25): Survive a truncated write, migrate old versions and round-trip 64-bit IDs exactly.

## Performance and platforms (2 of 20)

- **Frame Pacing** (verified, 2026-12-25): Measure frame timing trends and drill into profiler; account for collection delay and platform overhead.
- **Frame rate floor budget** (verified, 2026-12-25): 33 players, 3 games: the 95% frame-rate floor predicted experience best (R2 0.97). Budget the slow frames, not the average. Test: Budget and test the 95% frame-rate floor, not only the average.

## Tools and content pipeline (2 of 31)

- **Tooling build QA** (verified, 2026-12-25): 200 postmortems and 1,035 problems: design, technical and team problems lead; production and management are each about 45%. Track scope and team risks beside technical risks.
- **Deterministic content packs** (draft, 2026-12-25): Build the same content twice and get identical hashes.

## Testing release and operations (2 of 24)

- **Release engineering** (verified, 2026-12-25): Validate target architecture and packaged runtime rather than shipping editor binaries.
- **Cross physics engine regression** (verified, 2026-12-25): 96 papers and 50 postmortems: teams rely almost only on manual play-testing. Automate game-specific checks early and keep human playtests. Test: Run the same gameplay checks on two physics engines and explain every difference.

## Research and model training (3 of 39)

- **Holdouts** (verified, 2026-12-25): Hold source families or trajectories together when splitting data to reduce leakage.
- **Unseen behavior style holdouts** (verified, 2026-12-25): Hold out an entire behavior style, not only random samples, and retest with fresh data after any retraining.
- **Leakage review sheet** (verified, 2026-12-25): Eight leakage types; after fixing errors, complex models did no better than logistic regression in the case study. Always compare with a simple model and review leakage. Test: Complete a leakage review covering the eight known leakage types before any result is accepted.

## Application Toolchains (3 of 167)

- **Godot** (verified, 2026-12-25): With Jolt, areas ignore static bodies by default, some joint limits are unsupported and ray face index is off by default. Recheck triggers and joints when switching engines.
- **Headless python asset builds** (verified, 2026-12-25): Build, check and export game assets from a script with no user interface.
- **Headless engine testing** (verified, 2026-12-25): Run repeatable gameplay checks from the command line and fail the build on regressions.
