# Game systems integration guide

## Interface contract
Use stable asset and instance IDs, versioned schema, SI world units internally (convert to engine units at import), documented handedness/up axis, normalized quaternion, named sockets and explicit pivot. Collision layers separate query/physics/trigger and ownership. Maintain per-platform LOD, texture compression, streaming group, animation skeleton profile, audio routing, deterministic seed, object authority, saved-state fields, and provenance. Track source revision and dependency graph. Validate coordinate conversion, pose rest offsets and scale on imported assets.

## Mechanics and coupling
- Vehicles: separate input, drive state and visual suspension; use mass/inertia, wheel contact, friction/slip, spring-damper suspension, steering limit and collision. Test frame-rate independence, low traction, slopes and transitions. Animated actor boarding requires reachable socket and safe handoff of control; sync seat state over network.
- Fictional equipment: nonfunctional original meshes and abstract game effects; socket-based placement, equip/unequip/holster state, animation events, cooldown and feedback. Use clear ownership and state transitions; no real-world construction or operation.
- Environments: modular metrics, traversal clearance, collision proxies, lighting/visibility, navigation and occluders, world partition and streaming boundaries. Weather and world-state changes affect surface friction, visibility, audio and NPC paths through explicit interfaces.
- Props/interaction: use affordance and preconditions, reservation/authority, target alignment, inverse kinematics anchors, reversible state and failure timeout; interaction can change inventory, trigger narrative event, animation, sound and VFX exactly once.
- Creatures and human rigs: skeleton retarget mapping, root-motion contract, joint limits, contacts and motion state. Use human-animation skill for detailed physiology. Test rig import, mesh skin, gait/obstacle response.
- VFX/materials/audio: event-driven effects with bounded pools, LOD, physically based shading inputs, texture channels, lighting response and adaptive sound mix. Use original licensed music through Sound by default. Test readability, flashing accessibility, loudness and resource ceilings.
- Camera/cinematics: target following and blends, obstruction avoidance, stable horizon, input ownership, cutscene interruptibility; retain captions and reduced-motion settings.
- NPCs: hierarchical state/behavior trees or utility actions; sensory observations, navigation constraints and action reservations; use fixed-rate AI updates and deterministic tests; never assume all actors see authoritative world state.
- Physics: fixed timestep/substeps, collision filters, constraint stability, contact and trigger events, authoritative state. Destruction is a fictional simulation with budgeted fragments and state persistence.
- Procedural generation: deterministic seeded generation, constraints and connectivity checks; reserve interactable paths, generate navigation and streaming cells, verify reachability and asset budgets.
- Network: server authoritative gameplay outcomes, client prediction + reconciliation where appropriate, interpolation for remote actors, idempotent events, ownership, relevancy, replication budget, reliable/ordered messages only as required; test jitter, latency, disconnect, reconnect and invalid input. Use multiplayer architecture early even when first prototype is local.
- Narrative/quest: graph with conditions, state flags, branching and fallback paths; persist quest state and dependency version, avoid impossible softlocks; simulate completion and reset.
- Gameplay/economy: explicit game-only resources, inventory, cooldowns, progression and feedback, atomic transactions, deterministic simulation; test edge cases, balance and unintended loops.
- UI/accessibility: original readable information hierarchy, input remapping, controller focus, contrast, subtitles, difficulty and reduced motion; test keyboard/controller and multiple screen sizes.
- Level design: blockout and sightlines, path affordance, pacing, alternate paths, puzzles and encounter goals, not recreation of specific game levels. Test completion in expected modes and accessibility routes.
- Performance: measure representative frame times, memory and network before LOD, pooling, streaming, batching and async loads; set hardware budgets and capture regression traces.
- Build/QA: deterministic asset import, content validators, executable smoke tests, version-pinned dependencies, staged builds, deployment rollback and compatibility matrix; track actual pass/fail.
- World simulation/persistence: time/weather state with explicit tick, event scheduling, save schema version and migration; persistence of object ownership and quest state; handle streamed/unloaded actors and deterministic replay or state snapshots.

## Vertical slice example (original design)
A cooperative exploration rover arrives at a procedurally assembled weather station. Integrate suspension and terrain collision; player dismount animation through seat socket; a door prop controlled by shared authority and interaction reservation; an NPC route respects streaming navigation; inventory and quest flags are atomically updated; a storm triggers lighting, shader, particles and spatial sound; quest UI and subtitles are accessible; reconnect and save/resume restore state. Verify an original environment rather than copying an existing game's level. Test one player/offline and two clients with simulated delay. Measure CPU, GPU, memory, bandwidth and use gameplay outcome tests rather than only asset counts. These are architecture patterns and not proof of an implemented scene.

## Physics stepping rules (checked numerically, batch 0002)
- Fixed physics step, capped catch-up steps, interpolated rendering.
- Springs and suspension: author frequency f and damping ratio z; k = m (2 pi f)^2, c = 2 z m (2 pi f). Semi-implicit Euler with explicit damping needs more than pi / (sqrt(1 + z^2) - z) steps per period (4.2 at z = 0.3, 6.0 at z = 0.7), plus margin. Otherwise use an implicit or soft constraint.
- Use continuous or swept collision when speed / tick rate exceeds wall thickness + body diameter. Still test spin, joints and moving pairs.
- Dedupe collision events by ID; sub-stepping can report one hit several times.
- These came from idealized 1D checks. Confirm in the target engine.

## Engine-tested rules (batch 0003, Godot 4.8 with Jolt and Godot Physics)
- Network ownership uses a persistent player ID, not the connection's peer ID. Requests carry unique IDs and commit once on the server.
- Save atomically with a checksum and backup. Never put 64-bit IDs in JSON numbers.
- Wait for the navigation map to update before pathfinding, and detect unreachable goals from the path end.
- Parked vehicles need contact anchors; velocity friction alone creeps.
- Search quest states for softlocks, fuzz inventories for duplication, and test generators on held-out seeds.
- Check controller focus reachability, contrast ratios and expanded text automatically.
- Hold out whole behavior styles when testing a trained model. Retrain on failures, then test again with fresh data.
