# Cross-domain integration contract
Status: engineering specification (not a completed runtime).

## Coordinate, ownership and data boundaries
Internal world convention: meters, seconds, radians, documented handedness and Y-up default for portable rigs. Engine adapters explicitly convert units and axes once; verify transform handedness and nonuniform scale, pivots, bone rest orientations, tangent basis and normals. Every asset records schema version, category ID, source/author/rights, content digest, dependency IDs, collision representations, material/texture bindings, LOD levels, animation state/event names, interaction sockets, audio/visual events, and tests. Do not use display name as identity. Separate immutable asset definitions from runtime instances, authoritative state from presentation state, local data from server state, and save-game schema from transient animation state.

## Runtime flow
Input -> intent -> action arbitration -> locomotion/movement -> constraints/contact/physics -> authoritative outcome -> event bus -> animation, camera, audio, visual feedback, UI -> replication and persistence. AI acts through the same action API as players. Physics may simulate at a different fixed rate from rendering; use interpolation without changing authority. Store seeded randomness per system and define replay contract. Animation events may request interactions but cannot independently award objects or mutate authoritative inventory. Spatial queries use explicit layers and contact IDs. Asset streaming must not silently invalidate active interactions; reserve required objects and reacquire references through stable IDs. Save state includes version, positions and ownership, progression and world flags, but not transient particle pools or camera shakes.

## Cross-domain verification
Prototype an original exploration rover approaching an original modular station; boarding uses seat/hand sockets, suspension/terrain contacts and animation. Dismount invokes interaction ownership, camera blend and audio feedback. A door needs an authority-validated reservation and animation/VFX; an NPC uses navigation and action constraints; inventory changes once, quest state persists; rain toggles materials/weather and friction; multiplayer state converges under packet delay/reconnect; accessibility options support reduced motion, contrast, captions and input alternatives. Run offline, local host, and remote clients where available. Collect correctness, visual, performance and bandwidth tests separately. Do not assume that a scene plan is a playable scene.

## Adapter contracts
- Mesh: positions/normals/UV/tangents/material IDs, pivot, bounds, collision proxy, LOD naming, rig mapping where applicable.
- Motion: skeleton/rest version, root-motion/in-place mode, FPS, units, contacts and events; retarget and re-evaluate contacts.
- Physics: rigid body and constraint IDs; mass, inertia and friction only for game simulation; deterministic settings and fixed tick.
- Network: authoritative object ID, input command IDs, snapshot revision, reconciliation and event dedupe; validate ownership.
- Audio/VFX: event identity, spatial transform, effect lifetime, quality tier and accessibility alternative; no duplicate triggers.
- UI: data binding, focus order, input mapping, reduced motion and feedback; no authority over outcomes.
- Persistence: versioned migration, atomic write, checksum, restore/reconnect and missing optional asset fallback.
- Performance: per-platform budgets derived from profiling; report measured hardware, scene, resolution and settings.
