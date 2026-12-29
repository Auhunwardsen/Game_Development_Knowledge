# Cross-domain integration contract
Status: canonical single source of truth (SSOT) for coordinates, units, normal maps, universal asset invariants, runtime ownership and adapter boundaries across every skill and guide.

## Coordinates, units and normal maps
Internal interchange convention: SI units (`m`, `s`, `rad`), right-handed `+Y` up (`glTF 2.0` baseline) for portable assets and rigs. Engine adapters convert units, axes and normal-map green channels **exactly once** at the import boundary.

| Format or engine | Handedness | Up | Forward (model front) | Unit | Normal map green | From glTF `(x, y, z)` |
|---|---|---|---|---|---|---|
| glTF 2.0 | right | `+Y` | `+Z` | `m` | `+Y` (OpenGL) | `(x, y, z)` |
| Godot 4 | right | `+Y` | `-Z` (camera / `look_at`) | `m` | `+Y` (OpenGL) | `(x, y, z)`; glTF front faces `+Z`, so yaw model child `180 deg` once to face `-Z` |
| Unity | left | `+Y` | `+Z` | `m` | `+Y` (OpenGL) | `(-x, y, z)` |
| Unreal Engine 5 | left | `+Z` | `+X` | `cm` | `-Y` (DirectX) | `(100z, -100x, 100y)` |
| Blender | right | `+Z` | `-Y` (front view) | `m` | `+Y` (OpenGL) | `(x, -z, y)`; for UE FBX armatures use scene unit scale `0.01` (`cm`) and disable leaf bones |
| OpenUSD | right | `Y` or `Z` (`upAxis`) | asset-defined | `metersPerUnit` | authoring-defined | `Y`-up: `(x, y, z)`; `Z`-up: `(x, -z, y)`, divided by `metersPerUnit` (set `upAxis` and `metersPerUnit` explicitly; `usd-core` defaults to `Y` and `0.01`) |
| BVH | right | unrecorded | source-defined | unrecorded | n/a | Record source unit scale and up axis explicitly in sidecar metadata before retargeting |

- **Handedness & winding:** Crossing between right-handed (`glTF`, `Godot`, `Blender`, `USD`) and left-handed (`Unreal`, `Unity`) flips triangle winding and yaw sign. Import an asymmetric marker mesh and measure bounds (`1 m` cube = `1.0` in Godot/Unity, `100.0` in Unreal) and orientation once per pipeline.
- **Gravity baseline:** Standard Earth gravity is `9.8 m/s^2` (`980 cm/s^2` in Unreal). Scale kinematic jump/fall curves and root-motion translations consistently with world units.

## Universal asset and data invariants
All domain guides, skills and studio standards inherit these baseline invariants instead of redefining them locally:

| Invariant | Canonical rule |
|---|---|
| Scale & transforms | Consistent metric scale (`3D`) or locked Pixels-Per-Unit (`2D`); freeze rotation `(0,0,0)` and scale `(1,1,1)` before export (`< 0.0001` error); forbid negative scale (`-1` mirroring inverts normals and physics hulls). |
| Pivot placement | Modular kit pieces: bottom-left corner on a power-of-two grid (`4 m`, `2 m`, `1 m`, `0.5 m`); static props: bottom-center at `0`; hinged/mounted parts: hinge or mount point; characters/sprites: world `(0,0,0)` between feet; held items: grip/socket at `(0,0,0)`. |
| Topology & tangents | Clean quads/tris only (no n-gons, slivers or non-manifold solids; flat cards/decals are open by design; keep Lumen-occluding walls `>= 10 cm` thick). Bake normals in **MikkTSpace**, triangulate before tangent export, enforce `Hard Edge = UV Seam`, and add mip padding (`4 px` @ `512` up to `32 px` @ `4K`) plus non-overlapping `UV2` where baked lightmaps apply. |
| Skinning & deform | Quad-dominant joint loops (`>= 3` loops per bending joint), `<= 4` bone influences per vertex by default (up to `8` only when target engine/platform path confirms preservation), normalized weights summing to `1.0`, zero unweighted vertices, and `1` consistent bone axis mirrored left/right. |
| PBR, alpha & packing | Default **Opaque**; use **Alpha Masked (Cutout)** for perforated silhouettes (foliage, grates, hard HD-2D sprites); reserve **Translucent** for glass, water and soft VFX. Clamp PBR albedo away from pure `0` and `255`. Pack **ORM/ARM** (`R` = Ambient Occlusion, `G` = Roughness, `B` = Metallic) as linear (`sRGB` off); use `BC5` for normals on PC/console (`ASTC`/`ETC2` on mobile). |
| Audio format & peak | True peak `<= -1.0 dBTP`, zero DC offset, click-free zero-crossing loops, `44.1` or `48 kHz` (`48 kHz` runtime default), `16` or `24 bit` PCM/lossless source (`WAV`/`FLAC`/`Ogg Vorbis` for sample-accurate loop length). |

## Identity, ownership and data boundaries
Every asset records schema version, category ID, source/author/rights, content digest, dependency IDs, collision representations, material/texture bindings, LOD levels, animation state/event names, interaction sockets, audio/visual events, and tests. Do not use display name as identity. Separate immutable asset definitions from runtime instances, authoritative state from presentation state, local data from server state, and save-game schema from transient animation state (`64-bit` IDs above `2^53` serialized as strings in JSON).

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
