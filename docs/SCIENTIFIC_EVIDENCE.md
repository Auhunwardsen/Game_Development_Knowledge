# Scientific and reputable evidence by branch

Read 2026-12-25 through extracted summaries, not full papers. Prefer sources in this order: peer-reviewed or university research, official standards and documentation, preprints, then community reports. Community reports never settle a rule alone. Combine every source with a measured check in the target engine.

## Production and design
- [Empirical evaluation of game balancing](https://arxiv.org/pdf/2407.11396) (peer-reviewed, IEEE CoG 2024): 71 responses: automated balancing mostly improved perceived balance, unevenly across levels. **Use:** Confirm simulated balance with people.

## Geometry and asset modeling
- [Single Edge Collapse Quad-Dominant Mesh Reduction](https://arxiv.org/abs/2411.16874) (preprint, arXiv 2411.16874): Keeps about 30% more quads than plain quadric reduction with equal or better surface distance. **Use:** Prefer quad-aware reduction when artists must edit LODs.

## Rigging and animation
- [Using AnimationTree](https://docs.godotengine.org/en/stable/tutorials/animation/animation_tree.html) (technical documentation, stable snapshot): Keep animation source clips separate from runtime blend and transition control.
- [UnderPressure: foot contact detection and footskate cleanup](https://arxiv.org/abs/2208.04598) (preprint, arXiv 2208.04598v1): A network trained on pressure insoles beats height and speed thresholds and tolerates noise better. **Use:** Treat threshold foot contacts as a draft; verify slide numerically.
- [Blender to UE 5.8: extra root bone at scale 100](https://forums.unrealengine.com/t/blender-to-ue-5-8-extra-root-bone-at-scale-100-is-renaming-the-armature-enough/2886290.md) (community report, UE 5.8.4, 2026-12-22): One tester removed the extra bone by converting the FBX to centimeters and naming the armature Armature. **Use:** Unconfirmed; test on one asset first.

## Worlds and level development
- [Saving games](https://docs.godotengine.org/en/latest/tutorials/io/saving_games.html) (technical documentation, latest): Explicitly identify persistent objects and their serialized state; configuration persistence is distinct.
- [Using the ArrayMesh](https://docs.godotengine.org/en/stable/tutorials/3d/procedural_geometry/arraymesh.html) (technical documentation, stable): Mesh construction depends on primitive type and correctly typed vertex/index arrays.
- [On the Evaluation of Procedural Level Generation Systems](https://arxiv.org/html/2404.18657v1) (peer-reviewed, FDG 2024): Of 86 papers, most used computed features or human play; only 11 compared with earlier systems. **Use:** Report a baseline and held-out seeds for any generator.

## Materials and rendering
- [Standard Material 3D and ORM Material 3D](https://docs.godotengine.org/en/latest/tutorials/3d/standard_material_3d.html) (technical documentation, latest): Distinguish shared mesh material, instance surface material, override and overlay.
- [Microfacet Models for Refraction through Rough Surfaces](https://www.cs.cornell.edu/~srm/publications/EGSR07-btdf.pdf) (peer-reviewed, EGSR 2007): GGX has a narrower peak and longer tails and fit ground glass much better than Beckmann; single scattering only, four samples. **Use:** Use GGX by default; check energy loss at high roughness.

## Audio and music
- [FFmpeg resampler documentation](https://www.ffmpeg.org/ffmpeg-resampler.html) (technical documentation, current snapshot): Track sample rate, channel layout and format separately during audio interchange; no music downloaded.
- [Audio buses](https://docs.godotengine.org/en/stable/tutorials/audio/audio_buses.html) (technical documentation, stable): Audio buses and effects need explicit hardware processing budgets.
- [Sound Synthesis, Propagation, and Rendering: A Survey](https://ar5iv.labs.arxiv.org/html/2011.05538) (survey preprint, arXiv 2011.05538): Wave methods are accurate but costly; ray methods are fast and suit high frequencies; hybrids balance both. **Use:** Use geometric or baked hybrid propagation in games.

## Gameplay and controls
- [Input examples](https://docs.godotengine.org/en/4.4/tutorials/inputs/input_examples.html) (technical documentation, 4.4): Use semantic action names with remappable device input bindings.
- [The Impact of Latency on Navigation in a First-Person Perspective Game](https://web.cs.wpi.edu/~claypool/papers/nav-chi-22/paper.pdf) (peer-reviewed, CHI 2022): 30 players: each extra 100 ms cut score by 4.4 points and experience by 0.5 of 5. **Use:** Budget total latency, not only network latency.

## Single player narrative
- [Softlock Detection for Super Metroid with Computation Tree Logic](https://searchworks.jioinstitute.edu.in/articles/edsair__edsair.doi...........76902ee879d7025fe4ded4581f0221f3) (peer-reviewed, FDG 2021 (abstract record)): Model checking on a compact abstraction finds softlocks and gives counterexamples. **Use:** Abstract quests to states and search them all.

## NPC AI and behavior
- [Using Agent Avoidance](https://docs.godotengine.org/en/4.0/tutorials/navigation/navigation_using_agent_avoidance.html) (technical documentation, 4.0): Treat local avoidance and pathfinding as different systems; avoid applying outdated API without version check.
- [A Survey of Behavior Trees in Robotics and AI](https://arxiv.org/abs/2005.05842) (survey preprint, arXiv 2005.05842v2): Behavior trees centralize switching logic, which improves modularity over state machines. **Use:** Prefer behavior trees when NPC logic will grow.
- [Optimizing Navigation Performance](https://docs.godotengine.org/uk/4.4/_sources/tutorials/navigation/navigation_optimizing_performance.rst.txt) (official documentation, Godot 4.4): Bake from simple collision shapes on a background thread; judge reachability by where the path ends. **Use:** Avoid visual meshes as bake input.

## Physics and vehicles
- [Integration Basics](https://gafferongames.com/post/integration_basics/) (web article, undated, read 2026-12-25): Explicit Euler gains energy on a damped spring at 1/100 s; semi-implicit Euler stays stable at the same cost. RK4 is not automatically better.
- [Fix Your Timestep!](https://gafferongames.com/post/fix_your_timestep/) (web article, undated, read 2026-12-25): Fixed step with an accumulator, a cap on frame time or steps, and render interpolation between the last two states.
- [Soft Constraints](https://box2d.org/files/ErinCatto_SoftConstraints_GDC2011.pdf) (conference slides, GDC 2011): Tune springs by frequency and damping ratio. Rule of thumb for semi-implicit Euler: at least 4 steps per oscillation period.
- [Loose Ends: limitations](https://box2d.org/documentation/md_loose__ends.html) (technical documentation, Box2D 3.2.0): Extreme mass ratios stretch joints and overlap; continuous collision omits joints and general dynamic-vs-dynamic; more sub-steps improve accuracy.
- [Troubleshooting physics issues](https://docs.godotengine.org/fr/4.5/_sources/tutorials/physics/troubleshooting_physics_issues.rst.txt) (technical documentation, 4.5): Tunneling remedies: continuous CD, thicker static colliders, higher tick rate. Too many steps per frame collapses framerate; precision falls far from origin.
- [MotionQuality.h](https://jrouwe.github.io/JoltPhysics/_motion_quality_8h.html) (API documentation, online, read 2026-12-25): LinearCast prevents linear tunneling but long thin bodies with high spin can still pass; time is lost at the hit; some reported contacts may not happen.
- [Physics Sub-Stepping](https://docs.unrealengine.com/4.26/en-US/InteractiveExperiences/Physics/Substepping) (technical documentation, UE 4.26 (older than UE5)): Sub-steps limited by max step time and max count; callbacks are delayed until the last sub-step, so one collision can produce several in a frame.
- [How to Set Up Vehicles](https://dev.epicgames.com/documentation/unreal-engine/how-to-set-up-vehicles-in-unreal-engine) (technical documentation, UE 5.9): Chaos Vehicles plugin; wheel class and bone per wheel; share a wheel Blueprint only if dimensions and suspension limits match.
- [FSuspensionUtility](https://dev.epicgames.com/documentation/unreal-engine/API/Runtime/ChaosVehiclesCore/FSuspensionUtility) (API documentation, online, stored copy 2026-10-28): Helpers compute damping from spring rate, sprung mass and damping ratio, and distribute sprung mass across springs.
- [Small Steps in Physics Simulation](https://mmacklin.com/smallsteps.pdf) (peer-reviewed, SCA 2019): Many sub-steps with one iteration beat one step with many iterations; limits are damping, per-frame collision detection and float precision. **Use:** Spend physics budget on sub-steps first; keep continuous collision on.

## Multiplayer and online
- [Godot interpolation](https://docs.godotengine.org/en/latest/tutorials/math/interpolation.html) (technical documentation, latest): Linear blends and vector cubic interpolation are distinct mathematical options.
- [Unity client interpolation](https://docs.unity.cn/Packages/com.unity.netcode.gameobjects%402.13/manual/learn/clientside-interpolation.html) (technical documentation, Netcode 2.13.0): Buffered presentation deliberately lags authoritative simulation to smooth arrival jitter.
- [MultiplayerSynchronizer](https://github.com/godotengine/godot/blob/master/modules/multiplayer/doc_classes/MultiplayerSynchronizer.xml) (technical documentation, master snapshot): Replicate authority-owned configured properties; peer-specific IDs and resource objects are not portable state.
- [The Effects of Network Latency on Competitive FPS Players](https://web.cs.wpi.edu/~claypool/papers/csgo-net-21/paper.pdf) (peer-reviewed, 2021): 25 experienced players: 100 ms less latency gave about 2% accuracy, 2 points per minute and 0.7 of 5 in experience. **Use:** Small latency gains matter; hide it with prediction.

## Interfaces and accessibility
- [Creating applications: screen reader integration](https://docs.godotengine.org/en/stable/tutorials/ui/creating_applications.html) (technical documentation, stable): Test logical navigation, control names and descriptions using actual platform screen readers.
- [Characteristics and Motivations of Players with Disabilities in Digital Games](https://arxiv.org/pdf/1805.11352) (preprint, arXiv 1805.11352): 230 disabled players: remapping (117) and subtitles (108) were the most used options, then larger text (46). **Use:** Ship remapping, subtitles and text size first.
- [Xbox Accessibility Guideline 102: Contrast](https://learn.microsoft.com/en-us/gaming/accessibility/xbox-accessibility-guidelines/102) (industry standard, XAG 102 (archived page)): 4.5:1 for standard text, 3:1 for large text, 7:1 in high contrast mode. **Use:** Automate contrast checks with these ratios.

## Engine architecture
- [glTF 2.0 specification](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html) (technical documentation, 2.0): Runtime asset delivery differs from authoring; preserve editable source alongside exchange format.
- [Resources](https://docs.godotengine.org/en/stable/tutorials/scripting/resources.html) (technical documentation, stable): Separate runtime behavior nodes from reusable data resources; shared instances require careful mutation.
- [The Essence of Entity Component System](https://arxiv.org/abs/2606.14919) (preprint, arXiv 2606.14919 abstract): Archetype ECS gave higher and steadier frame rates in one tower-defense simulation. **Use:** Consider ECS for thousands of similar entities; measure first.

## Performance and platforms
- [Frame timing manager introduction](https://docs.unity.com/en-us/engine/6000.0/manual/analysis/graphics-performance-profiling/profile-rendering/frame-timing-manager/manager) (technical documentation, 6000.0): Measure frame timing trends and drill into profiler; account for collection delay and platform overhead.
- [The Effects of Frame Rate Variation on Game Player Quality of Experience](https://web.cs.wpi.edu/~claypool/papers/frame-variation-chi-23/paper.pdf) (peer-reviewed, CHI 2023): 33 players, 3 games: the 95% frame-rate floor predicted experience best (R2 0.97). **Use:** Budget the slow frames, not the average.

## Tools and content pipeline
- [Dataset of Video Game Development Problems](https://ar5iv.labs.arxiv.org/html/2001.00491) (peer-reviewed, MSR dataset, arXiv 2001.00491): 200 postmortems and 1,035 problems: design, technical and team problems lead; production and management are each about 45%. **Use:** Track scope and team risks beside technical risks.

## Testing release and operations
- [Exporting for Windows](https://docs.godotengine.org/en/stable/tutorials/export/exporting_for_windows.html) (technical documentation, stable): Validate target architecture and packaged runtime rather than shipping editor binaries.
- [A Survey of Video Game Testing](https://ar5iv.labs.arxiv.org/html/2103.06431) (survey preprint, arXiv 2103.06431): 96 papers and 50 postmortems: teams rely almost only on manual play-testing. **Use:** Automate game-specific checks early and keep human playtests.

## Research and model training
- [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html) (technical documentation, 1.10.0 docs): Hold source families or trajectories together when splitting data to reduce leakage.
- [Leakage and the Reproducibility Crisis in ML-based Science](https://ar5iv.labs.arxiv.org/html/2207.07048) (peer-reviewed, Patterns 2023 (arXiv 2207.07048)): Eight leakage types; after fixing errors, complex models did no better than logistic regression in the case study. **Use:** Always compare with a simple model and review leakage.

## Application Toolchains
- [Using Jolt Physics](https://docs.godotengine.org/uk/4.4/_sources/tutorials/physics/using_jolt_physics.rst.txt) (official documentation, Godot 4.4): With Jolt, areas ignore static bodies by default, some joint limits are unsupported and ray face index is off by default. **Use:** Recheck triggers and joints when switching engines.
