# Environment systems
Terrain, modular architecture, collision, navigation, occlusion and streaming for game worlds. Primary category: `environments-architecture-terrain` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "architecture kits world partition terrain"`

## Rules and budgets
- Kit piece length is a whole number of grid cells, within 1 mm. [T] ([kit exam](../../exams/README.md))
- Each kit pivot sits on a grid corner, within 1 mm; matching edge profiles agree within 1 mm. [T] ([kit exam](../../exams/README.md))
- A walkable doorway is at least 0.9 m wide and 2.0 m high. [T] (exam limit)
- Navigation is queried only after the map has updated: in the lab this took 1 physics frame. A sealed room returned a 5.25 m partial path ending 6.75 m short, so compare the path end with the goal. [T] ([lab report](../../lab/report_jolt.json))
- For Unreal Lumen, walls are at least 10 cm thick and walls, floors and ceilings are separate meshes. [D] ([Lumen details](https://dev.epicgames.com/documentation/unreal-engine/lumen-technical-details-in-unreal-engine)), kept from [batch 0006](../../training/suite/batches/0006/README.md)
- World Partition loads 256 m around the player by default. [D] ([World Partition](https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine?lang=en-US)) Set yours from top speed and the slowest disk you support. [S]
- Grid cell 1 m or 2 m, door module 2 cells, one texel density across the kit. [S]
- Ground color maps must share one size and format, and so must normal maps, when a terrain stores them as arrays (Terrain3D). [D] ([0009](../../training/suite/batches/0009/README.md))
- Move the extra border points of a fine terrain tile onto the coarse neighbour's edge, or the seam opens. [S] ([0012](../../training/suite/batches/0012/README.md))
- Before modeling a place, fill in `docs/ENVIRONMENT_BRIEF.md` (in the repository): what happened here, what it does in play, hero props against clutter, shapes and materials. [D]
- Ground that reaches for kilometers: pick the method in `docs/LARGE_TERRAIN.md` (in the repository). [D]
- Draw plants as one instanced mesh per tile (20 m for an 80 m view), not one for the field or one node each. [T] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
| | Godot | Unreal | Unity |
|---|---|---|---|
| Unit / up | m, Y up | cm, Z up | m, Y up |
| Forward | -Z | +X | +Z |
| Large worlds | stream scenes yourself | World Partition cells | additive scenes |

- Ship kits as glTF 2.0 (m, Y up) for Godot; FBX or glTF for Unreal; check scale with a 1 m cube. [S]
- Godot collision, navigation region and visual mesh are separate nodes: moving one does not move the others unless parented together. [S]
- In Blender (Z up) apply scale before export, or the kit imports with non-unit node scale. [S]

## Common failures
- Light or gaps at joints -> piece shorter than the grid or pivot off corner -> snap length and pivot, then run the kit exam.
- Agents walk under the floor or find no path -> navigation source faces point down -> flip normals and rebake ([batch 0003](../../training/suite/batches/0003/README.md)).
- Path ends early with no error -> disconnected region -> check end distance to the goal.
- Flickering surfaces -> two coplanar faces -> remove one or offset it.
- Jitter far from origin -> float precision -> move the origin or use cell-local coordinates.
- Mirrored level after import -> handedness converted twice or not at all -> test with an L-shaped marker.

## Checks
- Tier A: `kit/length_on_grid` `kit/pivot_on_grid_corner` `kit/edge_profiles_match`; for Unreal hand-off `ue_pack/centimeter_scale` `ue_pack/z_up_x_forward` `ue_pack/ucx_collision`.
- Engine: `runtime/kit_has_no_gaps_in_engine`. Tier B: `python3 exams/run.py --tier b` (SKIPPED when the tool is missing).
- Own asset: `python3 exams/run.py --file kit my_kit.glb brief.json`. Lab: [run_lab.sh](../../lab/run_lab.sh) `APPS_DIR`.
- Roads: search the cheapest path with a price for slope, look several cells away, refuse steps over the limit, then lay a flat bed and blend back. [T, simulated; D] ([0016](../../training/suite/batches/0016/README.md))
- Rooms are seen about a third too short in virtual reality, small ones most. Size doors for capsule plus camera; a window helps more than furniture. [D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [vehicles](vehicles.md), [lighting](lighting-camera-cinematics.md), [performance](performance-streaming-lod.md), [navigation](npc-ai-navigation.md).
Hand to others: kit names, grid size, pivots, collision layers, nav settings, cell IDs, material IDs.

## Limits
No terrain, foliage, water or road exam exists. World Partition and Lumen were not run here. Kit exams use synthetic pieces. Do not recreate proprietary level layouts.
