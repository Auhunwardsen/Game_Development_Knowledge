# Procedural generation
Seeded levels and geometry that are connected, legal and reproducible. Primary category: `procedural-generation`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "procedural generation"`

## Rules and budgets
- Always check connectivity: only 25% of 200 raw cellular caves (40 x 40) were fully connected; a corridor repair made 100% connected and repeatable by seed. [T] ([0003](../../training/suite/batches/0003/README.md))
- Generate every chunk from world positions with one seeded function; separate random grids leave cracks at borders (gap 0 mm is the target). [T] ([0006](../../training/suite/batches/0006/README.md))
- Test on at least 200 held-out seeds, never only the seeds used to tune, and report a baseline. [D] ([FDG 2024](https://arxiv.org/html/2404.18657v1) on baselines; seed count [S])
- Pair any generator with hard rules and a repair or reject step; 100% of shipped layouts must pass. [D] ([PCGML survey](https://ar5iv.labs.arxiv.org/html/1702.00539))
- Build the room graph with keys and locks first, then geometry: 0 locks before their key. [S]
- Store seed plus generator version in every save; a version change must not silently alter old worlds (0 changed cells for old saves). [S]
- Use one RNG stream per system (layout, loot, decoration), so 1 added draw does not shift the others. [S]
- Bound retries (about 20), then fall back to a hand-made layout. [S]
- Place plants by height, slope and moisture rules, not by chance alone. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
- Godot: set `RandomNumberGenerator.seed`; build meshes with ArrayMesh using correctly typed arrays ([D](https://docs.godotengine.org/en/stable/tutorials/3d/procedural_geometry/arraymesh.html)). Meters, Y up, -Z forward.
- Unreal: use a `FRandomStream`; centimeters, Z up, so a 4 m module is 400 units. [S]
- Unity: prefer your own or `System.Random` instance over shared global random state; Y up, +Z forward. [S]
- Across machines or engines, do not rely on built-in RNGs or float math matching: ship the integer algorithm, or send the finished layout. [S]
- Data format: JSON or binary with seed, generator version, graph nodes and edges, module IDs, transforms. [S]

## Common failures
- Unreachable exit -> no flood fill -> repair corridors, then re-check.
- Cracks or doubled walls at chunk edges -> per-chunk random grids -> sample world coordinates.
- Same seed, different level -> iteration over an unordered set, timing or threads -> fixed order, one stream per chunk.
- Navmesh missing in new rooms -> queried before the bake finished -> see [navigation](npc-ai-navigation.md).
- Levels feel identical -> only the seed varies -> vary topology and landmarks, and check by eye.

## Checks
No procedural exam kind exists yet. The engine lab (`t_procgen` in [`lab.gd`](../../lab/godot/lab.gd), run with [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`) asserts all 200 repaired caves connected and one seed repeatable. For modular pieces, `kit/length_on_grid`, `kit/edge_profiles_match`, `kit/pivot_on_grid_corner` and `runtime/kit_has_no_gaps_in_engine` apply.

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: walkable areas and spawn points (NPCs), module IDs (art), seed and version ([persistence](world-simulation-persistence.md)). Related: [level design](level-design-puzzles.md), [environments](environments-architecture-terrain.md), [streaming](performance-streaming-lod.md).

## Limits
Caves were 2D grids in Godot 4.8. Metrics can confirm function but not beauty ([D](https://ar5iv.labs.arxiv.org/html/2107.02457)). A new seed alone does not make a distinct asset; people still need to play the results.
