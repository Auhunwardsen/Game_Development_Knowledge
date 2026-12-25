# Concepts by branch

132 of 699 skills have a recorded concept. Verified means a source was read or a check ran. Draft means not checked yet.

## Production and design (6 of 23)

- **Scope And Risk** (draft, 2026-12-25): Prototype the riskiest feature first, in throwaway form. Test: The biggest unknown has a yes or no before art begins.
- **Milestone Gates** (draft, 2026-12-25): End each milestone with a playable build and a short pass or fail list. Test: Someone outside the team can finish the build.
- **Change Control** (verified, 2026-12-25): Keeping the shared code line stable and engine and game teams talking closely were key process points. Protect the main code line with automatic tests. Test: No untested change reaches the main line.
- **Game Feel** (verified, 2026-12-25): Longer questionnaires were more repeatable; among short ones, enjoyment and recommendation held up best. Track enjoyment and recommendation between builds. Test: Use the same questions every playtest.
- **Difficulty Curves** (verified, 2026-12-25): Most adaptive games change difficulty from gameplay data using simple rules. Start with simple rules from deaths and retries. Test: Struggling testers see fewer repeats without noticing the change.
- **Perceived balance validation** (verified, 2026-12-25): 71 responses: automated balancing mostly improved perceived balance, unevenly across levels. Confirm simulated balance with people. Test: Validate automated balancing with human playtests; pass only if perceived balance improves, not just a simulated win rate.

## Geometry and asset modeling (8 of 43)

- **Blockout** (draft, 2026-12-25): Build the level or prop from plain boxes at real size first; fix scale and flow before detail. Test: A 1.8 m character fits through every door and over every step.
- **Uv Unwrapping** (draft, 2026-12-25): Keep texel density even across a scene and hide seams along hard edges. Test: A checker texture shows equal squares on neighboring props.
- **Modular Design** (draft, 2026-12-25): Make kit pieces snap to one grid with shared edge profiles. Test: Random kit layouts show no gaps or overlaps.
- **Scale And Pivots** (draft, 2026-12-25): Put the pivot where the object turns or rests, such as a door hinge or a wheel center. Test: Rotate it in the engine; it must not swing off its mount.
- **Rig-Ready Meshes** (draft, 2026-12-25): Place edge loops around elbows, knees and shoulders so bends keep volume. Test: Bend each joint to its limit and check for collapse.
- **Hinges And Grips** (draft, 2026-12-25): Give doors and handles named sockets for the hinge and each hand. Test: Hand to handle error stays under 2 cm through the motion.
- **Quad preserving lod** (verified, 2026-12-25): Keeps about 30% more quads than plain quadric reduction with equal or better surface distance. Prefer quad-aware reduction when artists must edit LODs. Test: Reduce quad-dominant meshes while keeping editable edge flow; compare quads kept and surface error with plain quadric reduction.
- **Engine ready mesh gates** (verified, 2026-12-25): Automated gate: closed solids, no zero-area faces, applied scale, valid UVs, no n-gons above quads before tangent export.

## Rigging and animation (6 of 70)

- **Retargeting** (draft, 2026-12-25): Match rest poses and scale root motion by leg length when moving animation between bodies. Test: Planted feet stay within 1 cm after retargeting.
- **Stairs And Slopes** (draft, 2026-12-25): Set the pelvis from the lower foot, then place each foot on the ground with IK. Test: No foot is above or below a step by more than 1 cm.
- **Blending** (verified, 2026-12-25): Keep animation source clips separate from runtime blend and transition control.
- **Motion Matching** (verified, 2026-12-25): Motion matching can work with a small animation set; Epic's sample project shows a sparse setup. Start from the free Game Animation Sample in Unreal. Test: Direction changes respond within 0.2 s without foot sliding.
- **Foot slide measurement** (verified, 2026-12-25): A network trained on pressure insoles beats height and speed thresholds and tolerates noise better. Treat threshold foot contacts as a draft; verify slide numerically. Test: Measure planted-foot drift against authored ground speed after engine import; stay under 1 cm per stance.
- **Blender to unreal root scale** (verified, 2026-12-25): One tester removed the extra bone by converting the FBX to centimeters and naming the armature Armature. Unconfirmed; test on one asset first. Test: Import a Blender character into Unreal with bone count unchanged and every bone at scale 1.

## Worlds and level development (8 of 33)

- **Terrain** (verified, 2026-12-25): Large terrain scaled from phones to PCs by virtualizing more than textures; layered materials replace fixed types. Stream terrain in tiles. Test: No visible holes when crossing tiles at top speed.
- **Foliage** (verified, 2026-12-25): Meshes become 128-triangle clusters chosen by on-screen error; grass, leaves and tiny instances are the weak cases. Use Nanite for solid objects and test foliage separately. Test: Profile a dense foliage view against normal LODs.
- **Water** (verified, 2026-12-25): Ocean detail can come from stacked resolutions around the viewer, combining waves, foam and flow. Use view-centered wave detail for large water. Test: No popping when the camera rises.
- **Procedural generation** (verified, 2026-12-25): Mesh construction depends on primitive type and correctly typed vertex/index arrays.
- **Constraint Solving** (verified, 2026-12-25): Learned generators suffer from tiny training sets and can produce unplayable content. Pair any generator with hard rules and a repair step. Test: Every generated level must pass the rule checker.
- **Validation** (verified, 2026-12-25): Function metrics matched judges (0.84-0.85); no metric captured beauty or adaptability, and chance is possible. Automate function checks and leave beauty to people. Test: Report both scores separately.
- **World simulation persistence** (verified, 2026-12-25): Explicitly identify persistent objects and their serialized state; configuration persistence is distinct.
- **Connectivity repair** (verified, 2026-12-25): Of 86 papers, most used computed features or human play; only 11 compared with earlier systems. Report a baseline and held-out seeds for any generator. Test: Repair disconnected generated levels and prove every open cell reachable on held-out seeds.

## Materials and rendering (7 of 35)

- **Pbr** (verified, 2026-12-25): Distinguish shared mesh material, instance surface material, override and overlay. The Smith function is the more accurate choice; its height-correlated form costs about the same. Use height-correlated Smith with GGX.
- **Procedural Materials** (verified, 2026-12-25): Fixes energy loss and dark rings in rough matte materials at about 3 times the evaluation cost. Consider it for clay, dust and stone. Test: White furnace test on a matte sphere.
- **Global Illumination** (verified, 2026-12-25): Lumen combines distance-field ray tracing, a surface cache, hardware rays and final gathering, from consoles up to high-end PCs. Budget Lumen per platform and keep a fallback. Test: Measure GPU time with Lumen on and off.
- **Reflections** (verified, 2026-12-25): Cheaply restores light lost on rough metals under image-based lighting; less accurate for small lights. Add it when rough metals look too dark. Test: White furnace test: a white rough metal must not darken.
- **Gpu Compute** (verified, 2026-12-25): Per-pixel ray budgets kept quality steady, and giving an upscaler less to solve improved quality and cost. Set a fixed GPU budget and let detail vary. Test: GPU time stays within budget during fast camera turns.
- **Exposure** (draft, 2026-12-25): Fix exposure limits so moving from dark to bright stays readable. Test: Key objects stay visible 1 s after leaving a dark room.
- **Rough specular energy** (verified, 2026-12-25): GGX has a narrower peak and longer tails and fit ground glass much better than Beckmann; single scattering only, four samples. Use GGX by default; check energy loss at high roughness. Test: Check rough GGX materials for energy loss and compare single- and multiple-scattering models in a white furnace test.

## Audio and music (7 of 38)

- **Material Acoustics** (verified, 2026-12-25): Limiting contact force and varying pressure made scraping and rolling sounds most believable to listeners. Drive scrape sounds from contact force and speed, not a loop. Test: Volume and pitch must follow slide speed.
- **Synthesis** (verified, 2026-12-25): 6,000 synthetic clips in 30 categories; footsteps use physically informed plus additive synthesis. License not stated. Combine a thud and a texture layer for footsteps; do not train on it until the license is clear. Test: Compare the spectrum of a synthetic step with a recording.
- **Sound Variation** (verified, 2026-12-25): 30 listeners rated learned variations above simple procedural ones, but real recordings scored best. Record several real takes first, then vary them. Test: Blind-test variations against recordings.
- **Audio modeling** (verified, 2026-12-25): Track sample rate, channel layout and format separately during audio interchange; no music downloaded.
- **Loudness** (draft, 2026-12-25): Mix to one loudness target and leave peak headroom. Test: Measured loudness stays within 1 LU of the target.
- **Sound design spatial audio** (verified, 2026-12-25): Audio buses and effects need explicit hardware processing budgets. Wave methods are accurate but costly; ray methods are fast and suit high frequencies; hybrids balance both. Use geometric or baked hybrid propagation in games.
- **Non repeating footsteps** (verified, 2026-12-25): Original footstep variations without immediate repeats, clipping or DC offset, tied to animation contact events.

## Gameplay and controls (6 of 34)

- **Input Abstraction** (verified, 2026-12-25): Use semantic action names with remappable device input bindings.
- **Feedback** (verified, 2026-12-25): Over 80 users in 2 games lost about 25% performance per 100 ms of added delay. Show instant local feedback before the server answers. Test: Add 100 ms of delay and confirm input still gets a response within one frame.
- **State Machines** (draft, 2026-12-25): List allowed state changes in one table and reject the rest. Test: Random input for 10 minutes never reaches an invalid state.
- **Balance Simulation** (verified, 2026-12-25): Choosing the next test settings with active learning reached in about 70 samples a level random testing never did. Let results pick the next balance test. Test: Beat random settings with the same number of tests.
- **Tick rate independent jump** (verified, 2026-12-25): Jump apex within 1 cm between 30 and 120 Hz physics.
- **Input latency budget** (verified, 2026-12-25): 30 players: each extra 100 ms cut score by 4.4 points and experience by 0.5 of 5. Budget total latency, not only network latency. Test: Measure input-to-display latency and hold a stated budget, using human-performance studies to set it.

## Single player narrative (5 of 17)

- **Narrative Structure** (draft, 2026-12-25): Give each act one clear change in goal, place or stakes. Test: Testers can say what changed after each act.
- **Branching Dialogue** (draft, 2026-12-25): Store choices as named flags and let branches rejoin so content stays manageable. Test: Every line is reachable and no flag is read before it is set.
- **Objectives** (verified, 2026-12-25): Splitting quests into sub-goals reached more targets than random or reinforcement-learning testers; failed on very long quests. Give each objective small checkable sub-goals. Test: Each sub-goal has a flag a test can read.
- **Localization** (draft, 2026-12-25): Write whole sentences with named placeholders; never build sentences from pieces. Test: A pseudo-translated build shows no broken sentences.
- **Softlock search** (verified, 2026-12-25): Model checking on a compact abstraction finds softlocks and gives counterexamples. Abstract quests to states and search them all. Test: Enumerate reachable quest states and prove an ending stays reachable from each; the checker must catch a seeded fault.

## NPC AI and behavior (6 of 18)

- **Behavior Trees** (verified, 2026-12-25): Both controlled the robot equally well; behavior trees stayed easier to maintain as the task grew. State machines for small fixed NPCs, behavior trees for growing ones. Test: Add one behavior and count the edits needed.
- **Avoidance** (verified, 2026-12-25): Treat local avoidance and pathfinding as different systems; avoid applying outdated API without version check.
- **Perception** (draft, 2026-12-25): Give sight a cone, a distance, a blocked-view check and a short delay before reacting. Test: An NPC never reacts through a wall.
- **Crowds** (draft, 2026-12-25): Spread path requests over several frames and lower update rates for distant agents. Test: Adding 100 agents causes no frame spike.
- **Runtime rebake and partial paths** (verified, 2026-12-25): Bake from simple collision shapes on a background thread; judge reachability by where the path ends. Avoid visual meshes as bake input. Test: Reroute after a runtime bake and detect unreachable goals from the path end point, after the map update completes.
- **Behavior tree versus state machine** (verified, 2026-12-25): Behavior trees centralize switching logic, which improves modularity over state machines. Prefer behavior trees when NPC logic will grow. In simulation, edits to behavior trees stayed constant while state machine edits grew with size (6 against 26 changes). Expect state machines to get costly past a handful of states. Test: Compare edit effort, reactivity and cost for the same NPC in both designs before choosing one.

## Physics and vehicles (18 of 27)

- **Physics destruction** (verified, 2026-12-25): Fixed step with an accumulator, a cap on frame time or steps, and render interpolation between the last two states.
- **Rigid Bodies** (verified, 2026-12-25): Sub-steps limited by max step time and max count; callbacks are delayed until the last sub-step, so one collision can produce several in a frame.
- **Contact** (verified, 2026-12-25): LinearCast prevents linear tunneling but long thin bodies with high spin can still pass; time is lost at the hit; some reported contacts may not happen.
- **Constraints** (verified, 2026-12-25): Tune springs by frequency and damping ratio. The published 4-steps-per-period rule only suits lightly damped springs: with explicitly evaluated damping, semi-implicit Euler needs more than pi / (sqrt(1 + z^2) - z) steps per period, about 4.2 at z = 0.3 and 6.0 at z = 0.7. Add margin or use a soft constraint. Test: Simulate the stiffest spring at the game physics rate and confirm it settles.
- **Collision Filtering** (verified, 2026-12-25): Tunneling remedies: continuous CD, thicker static colliders, higher tick rate. Too many steps per frame collapses framerate; precision falls far from origin. Fixed 1/60 s steps with 4 sub-steps are recommended; bullet collision only for a few fast bodies. Mark only fast objects for continuous collision.
- **Stability** (verified, 2026-12-25): Explicit Euler gains energy on a damped spring at 1/100 s; semi-implicit Euler stays stable at the same cost. RK4 is not automatically better.
- **Solver Profiling** (verified, 2026-12-25): Extreme mass ratios stretch joints and overlap; continuous collision omits joints and general dynamic-vs-dynamic; more sub-steps improve accuracy.
- **Vehicles** (verified, 2026-12-25): Chaos Vehicles plugin; wheel class and bone per wheel; share a wheel Blueprint only if dimensions and suspension limits match.
- **Ground Handling** (verified, 2026-12-25): A racing simulator runs custom C++ physics at 1,000 Hz beside Godot for tire and steering detail. Run tire physics faster than the main loop when handling matters. Test: Lap times match at 60 and 144 fps.
- **Wheel Suspension** (verified, 2026-12-25): Helpers compute damping from spring rate, sprung mass and damping ratio, and distribute sprung mass across springs.
- **Vehicle Entry Exit** (draft, 2026-12-25): Reserve the seat on the server, then animate; pick an exit point that is not blocked. Test: Two players pressing at once never share a seat.
- **Cloth** (verified, 2026-12-25): Makes cloth stiffness independent of time step and iteration count; very few iterations still add softness. Prefer XPBD over PBD for cloth and ropes. Test: Cloth stretch at 60 and 120 Hz must match within a few percent.
- **Springs** (verified, 2026-12-25): Soft contacts are implicit springs set by frequency and damping, 4 sub-steps by default; fast spin with lasting contact is a weak spot. Tune contact softness by frequency, and test spinning objects. Test: Spin a long body on the floor for 10 s and check penetration.
- **Ragdolls** (verified, 2026-12-25): Sub-stepped XPBD handles hard and soft joint limits and stayed stable at a 1:760 mass ratio. Use sub-steps for ragdoll joints. Test: Drop a ragdoll 100 times; joints must not separate.
- **Physics Animation Blending** (verified, 2026-12-25): Ragdolls that follow animation give varied reactions; bad poses and cost must be limited. Blend physics onto animation for hits, with pose limits. Test: No joint exceeds its limit in 100 random hits.
- **Substeps versus iterations** (verified, 2026-12-25): Many sub-steps with one iteration beat one step with many iterations; limits are damping, per-frame collision detection and float precision. Spend physics budget on sub-steps first; keep continuous collision on. Our own chain test agrees: for the same number of solves, sub-steps left roughly 10 to 40 times less stretch. Test: Compare sub-steps with solver iterations at equal cost on stretch, stacking and joint error.
- **Extreme mass ratio stacks** (verified, 2026-12-25): In an 8-box stack at 60 Hz, a top box 50 times heavier collapsed in Jolt and 20 times heavier collapsed in Godot Physics. At 240 Hz Jolt held 100 times and Godot Physics held 20. Raise the physics rate or keep the ratio under about 10.
- **Parked contact anchors** (verified, 2026-12-25): Hold a parked vehicle on a slope without creep and release cleanly when driving.

## Multiplayer and online (9 of 35)

- **Replication** (verified, 2026-12-25): Replicate authority-owned configured properties; peer-specific IDs and resource objects are not portable state.
- **Reconciliation** (verified, 2026-12-25): Four families: feedback, prediction, time manipulation and world adjustment, split into 11 techniques. Pick a technique per action instead of one for the whole game. Test: Inject a wrong prediction and confirm the correction is smooth and final state matches the server.
- **Lag Testing** (verified, 2026-12-25): 42 players: a precise rifle lost about 15% accuracy per 100 ms while a shotgun barely changed. Test each tool or weapon type separately under lag. Test: Run every weapon at 0, 50 and 100 ms and compare hit rates.
- **Snapshots** (verified, 2026-12-25): The speaker calls shared time between players the most important multiplayer concept. Stamp every snapshot with synchronized time. Test: Clock error between clients stays under half a tick.
- **Migration** (verified, 2026-12-25): Combines player-hosted and cloud servers, with host handoff between regions and recovery from sudden host loss. Design host loss as a normal event. Test: Kill the host mid-mission; state survives.
- **Fair-Play Design** (verified, 2026-12-25): 24 players: the advantage depends mostly on the defender's latency and grows with distance from the corner. Check corner fights with a high-latency defender. Test: Compare win rates by role at 0, 30 and 60 ms.
- **Velocity-aware interpolation under noisy endpoint estimates** (verified, 2026-12-25): Linear blends and vector cubic interpolation are distinct mathematical options. Buffered presentation deliberately lags authoritative simulation to smooth arrival jitter.
- **Learned remote movement prediction** (verified, 2026-12-25): 25 experienced players: 100 ms less latency gave about 2% accuracy, 2 points per minute and 0.7 of 5 in experience. Small latency gains matter; hide it with prediction. Training on varied movement (round 3) beat ridge regression on gliding but was 2% worse at walking, and nothing beat a straight line on sudden dashes. Test: Beat linear and ridge prediction on held-out movement, including a movement style absent from training.
- **Persistent player identity** (verified, 2026-12-25): Keep ownership across reconnects using a persistent player ID, never the transport peer ID.

## Interfaces and accessibility (8 of 20)

- **UI UX accessibility** (verified, 2026-12-25): Test logical navigation, control names and descriptions using actual platform screen readers.
- **Readable Typography** (verified, 2026-12-25): Default text at 1080p should be at least 18 px on PC and 26 px on console, and scale to 200% without loss. Set these as minimum font sizes. Test: Render every screen at 200% text and check nothing is cut off.
- **Color Contrast** (verified, 2026-12-25): 4.5:1 for standard text, 3:1 for large text, 7:1 in high contrast mode. Automate contrast checks with these ratios.
- **Subtitles** (draft, 2026-12-25): Name the speaker, keep a solid background and let players resize the text. Test: Readable at the smallest supported screen over a bright scene.
- **Alternative Input** (verified, 2026-12-25): 230 disabled players: remapping (117) and subtitles (108) were the most used options, then larger text (46). Ship remapping, subtitles and text size first.
- **Reduced Motion** (draft, 2026-12-25): Offer switches for camera shake, motion blur and screen effects. Test: With them off, the camera has no added movement.
- **Automatic focus reachability** (verified, 2026-12-25): Prove every control is reachable by directional input and report the ones automatic focus misses.
- **Pseudo localization width** (verified, 2026-12-25): Survive expanded accented text without clipping in every screen.

## Engine architecture (8 of 25)

- **Runtime systems** (verified, 2026-12-25): Separate runtime behavior nodes from reusable data resources; shared instances require careful mutation.
- **Entity Component Systems** (verified, 2026-12-25): Archetype ECS gave higher and steadier frame rates in one tower-defense simulation. Consider ECS for thousands of similar entities; measure first. Random lookups of other entities slow ECS libraries sharply once data outgrows the cache. Avoid entity-to-entity lookups inside hot loops.
- **Game Loop** (draft, 2026-12-25): Separate fixed-rate simulation from drawing and blend between the last two states. Test: Results match at 30, 60 and 144 fps.
- **Memory** (verified, 2026-12-25): Contiguous data and smaller structs improved throughput, mostly from better cache use; no rendering tested. Pack hot data that thousands of objects read every frame. Test: Measure entities per millisecond before and after.
- **Units** (verified, 2026-12-25): Moving objects behave best from 0.1 to 10 m and up to about 500 m/s; precision holds to about 5 km from the origin. Keep SI units and re-center large worlds. Test: Flag dynamic bodies outside 0.1-10 m at import.
- **Asset Import** (verified, 2026-12-25): Runtime asset delivery differs from authoring; preserve editable source alongside exchange format.
- **Format Validation** (verified, 2026-12-25): The glTF validator and online viewer catch export mistakes before engine import. Run the validator on every glTF export. Test: Zero validator errors in the build.
- **Integer safe atomic saves** (verified, 2026-12-25): Survive a truncated write, migrate old versions and round-trip 64-bit IDs exactly.

## Performance and platforms (6 of 20)

- **Cpu Profiling** (verified, 2026-12-25): 31 players: single spikes of 150 ms or more caused failed precise jumps, and enjoyment fell steadily with spike length. Hunt single long frames first, especially near precise actions. Test: Fail a build if any frame in the test route exceeds 75 ms.
- **Lod** (verified, 2026-12-25): A simplifier for messy, multi-part meshes was preferred by 82.5% of viewers over an earlier method. Clean or repair messy meshes before making LODs. Test: Compare silhouettes at the switch distance.
- **Frame Pacing** (verified, 2026-12-25): Measure frame timing trends and drill into profiler; account for collection delay and platform overhead. Small 4-12 ms variations changed perceived smoothness but not aiming time. Fix big spikes before small jitter.
- **Mobile** (verified, 2026-12-25): Shipping teams are bringing GPU-driven adaptive detail to phones. Plan mobile detail levels early. Test: Hold the frame target for 20 minutes on a warm phone.
- **Scalable Settings** (verified, 2026-12-25): 21 players: stutter hurt score and smoothness; graphics quality mostly changed looks. Drop graphics quality before accepting stutter. Test: Lowest preset must remove spikes on the target PC.
- **Frame rate floor budget** (verified, 2026-12-25): 33 players, 3 games: the 95% frame-rate floor predicted experience best (R2 0.97). Budget the slow frames, not the average. Test: Budget and test the 95% frame-rate floor, not only the average.

## Tools and content pipeline (7 of 31)

- **Motion Capture** (verified, 2026-12-25): Single-camera capture at 25 fps uses detected foot contacts and physics to stop floating and sliding. Clean video capture with contact labels before use. Test: Foot drift under 1 cm while planted.
- **Naming Conventions** (draft, 2026-12-25): Use one prefix per asset type and check names at import. Test: A wrongly named file fails the import check.
- **Version Control** (draft, 2026-12-25): Keep binary art in large-file storage with locks, and code in normal Git. Test: Two people cannot overwrite the same asset.
- **Tooling build QA** (verified, 2026-12-25): 200 postmortems and 1,035 problems: design, technical and team problems lead; production and management are each about 45%. Track scope and team risks beside technical risks.
- **Regression Testing** (verified, 2026-12-25): A planner built from game logs found winning action plans quickly in a role-playing demo; poor fit for fast action games. Use planners for quests and crafting, bots for action. Test: The planner still finds a win after each content change.
- **Automated Validation** (verified, 2026-12-25): Bots can explore a level by turning its navigation mesh into a graph; no numbers were reported. Send a bot to every reachable area each build. Test: Bot reaches all key locations.
- **Deterministic content packs** (draft, 2026-12-25): Build the same content twice and get identical hashes.

## Testing release and operations (5 of 24)

- **Playtests** (verified, 2026-12-25): 63 bug categories in 8 groups; testing is still mostly manual and sound bugs are almost untested. Use the 8 groups as a playtest checklist, including sound. Test: Each playtest covers all 8 groups.
- **Performance Regression** (draft, 2026-12-25): Replay one fixed route each build and compare slow-frame time, not only the average. Test: Fail when the slowest 5% gets 10% worse.
- **Release engineering** (verified, 2026-12-25): Validate target architecture and packaged runtime rather than shipping editor binaries.
- **Patching** (verified, 2026-12-25): Crashes, graphics and triggered events were the bugs most likely to come back after a fix. Add a regression test for every fixed crash. Test: A fixed bug stays fixed for the next 3 builds.
- **Cross physics engine regression** (verified, 2026-12-25): 96 papers and 50 postmortems: teams rely almost only on manual play-testing. Automate game-specific checks early and keep human playtests. Test: Run the same gameplay checks on two physics engines and explain every difference.

## Research and model training (6 of 39)

- **Deduplication** (draft, 2026-12-25): Remove near-duplicates before splitting data, and keep families in one split. Test: No test item has a close match in training.
- **Holdouts** (verified, 2026-12-25): Hold source families or trajectories together when splitting data to reduce leakage.
- **Reproducibility** (verified, 2026-12-25): A 32-item checklist in 8 modules covering data, code, leakage, uncertainty and generalization. Complete it for each accepted model. Test: A stranger can rerun the result from the repository.
- **Open Code** (verified, 2026-12-25): Free engine with wheeled, tracked and motorcycle vehicles, two character types and deterministic simulation. Read permissive engine code before writing physics from scratch. Test: Record license and version for every open source reference.
- **Unseen behavior style holdouts** (verified, 2026-12-25): Hold out an entire behavior style, not only random samples, and retest with fresh data after any retraining.
- **Leakage review sheet** (verified, 2026-12-25): Eight leakage types; after fixing errors, complex models did no better than logistic regression in the case study. Always compare with a simple model and review leakage. Test: Complete a leakage review covering the eight known leakage types before any result is accepted.

## Application Toolchains (6 of 167)

- **Validation and performance** (draft, 2026-12-25): Run a script that rejects unapplied scale, open meshes and missing UVs before export. Test: A deliberately broken file is rejected.
- **Godot** (verified, 2026-12-25): With Jolt, areas ignore static bodies by default, some joint limits are unsupported and ray face index is off by default. Recheck triggers and joints when switching engines.
- **Unreal Engine** (verified, 2026-12-25): UE 5.8 adds reusable Dataflow templates for physics and destruction assets; Epic compares Nanite with normal LODs. Use Dataflow templates for repeated destructible props. Test: Confirm the feature exists in the project engine version.
- **Validation and performance** (draft, 2026-12-25): Check imported assets in Unreal for scale, bone count, collision and missing materials. Test: The import report shows zero warnings.
- **Headless python asset builds** (verified, 2026-12-25): Build, check and export game assets from a script with no user interface.
- **Headless engine testing** (verified, 2026-12-25): Run repeatable gameplay checks from the command line and fail the build on regressions.
