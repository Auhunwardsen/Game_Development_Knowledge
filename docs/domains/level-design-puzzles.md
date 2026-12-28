# Level design and puzzles
Objectives, layout, gating, pacing, sightlines and traversal. Primary category: `level-design-puzzles`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "level design puzzles"`

## Rules and budgets
- Set every gap and ledge from the measured jump: required jumps use at most 80% of maximum distance and height. [S]
- Door openings wider than 2 x agent radius plus 2 navmesh cells, because baking removes the radius on both sides: at least 1.5 m wide x 2.1 m high for a 0.5 m radius at 0.25 m cells. [S]
- Build on one module grid (1 m or 4 m) with pivots at grid corners, 0 gaps in engine. Checked by the kit exams; size [S].
- Keys before locks: search all puzzle states; every state must still reach the exit (0 softlocks). Same method found 2 planted softlocks in a small quest. [T] ([0003](../../training/suite/batches/0003/README.md)); levels [S].
- No dead end longer than about 10 s of walking without a reward; offer 1 clear main path plus loops. [S]
- Teach an idea safely, test it, then twist it: 1 new idea at a time. [S]
- Provide a route with 0 precise jumps, fast timing or color-only clues. [S]
- Let players review goals, see progress counts and get hints when stuck. [D] ([XAG 109](https://learn.microsoft.com/en-us/xbox/accessibility/xbox-accessibility-guidelines/109))
- Battle areas: size them from the longest attack and every camera, keep the ground that attacks cross empty, and give the place one job in the fight. `docs/WORLD_LEVEL_BATTLE_DESIGN.md` (in the repository) covers battle areas, levels and worlds; `docs/ENVIRONMENT_BRIEF.md` is the form to fill in first. [D]
- Look at fight pictures in gray: fighters differ from what is behind them, and the background varies less than they do. `tools/battle_area.py` measures both, and finds blocked paths and cameras. [T, simulated]
- Playtest greybox with about 5 people before art; record where each gets stuck over 2 minutes. [S]

## Across engines
| Engine | Blockout notes |
|---|---|
| Godot | CSG nodes or GridMap for blockout; meters, Y up, -Z forward [S] |
| Unreal | Modeling tools or cube meshes; centimeters, Z up, +X forward, so a 4 m wall is 400 units [S] |
| Unity | ProBuilder; meters, Y up, +Z forward [S] |
| Exchange | glTF is Y up, meters, +Z forward; apply scale and check one door's size after import [S] |

In Unreal, walls at least 10 cm thick avoid Lumen light leaks, and walls, floors and ceilings should be separate meshes. [D] ([Lumen](https://dev.epicgames.com/documentation/unreal-engine/lumen-technical-details-in-unreal-engine))

## Common failures
- Softlock after a consumed item -> no state search -> respawn the item or add a second route.
- NPC or player cannot pass a door -> opening not wider than 2 x radius plus cell rounding -> widen, rebake.
- Player lost -> no landmark or sightline to the goal -> one tall distinct shape per area, framed from the entry.
- Puzzle solved only by the designer -> goal not visible, no feedback on wrong tries -> show goal and response.
- Jump fails at low frame rate -> movement tied to frames -> fixed step ([physics](physics-destruction.md)).

## Checks
`kit/length_on_grid`, `kit/edge_profiles_match`, `kit/pivot_on_grid_corner`, `runtime/kit_has_no_gaps_in_engine`, `door/real_size`, `runtime/door_works_in_engine`, `telegraph/shape_tells_them_apart` (color is not the only cue). No check covers puzzle logic or pacing.

- **[D]** Signs belong where paths split: in [one study](https://arxiv.org/pdf/1706.08891) three worked as well as eight, and without any only 25 to 55% arrived. Landmarks teach the place; a [mini-map](https://cs.brown.edu/~nkhan6/docs/khan_rahman_ijhci17.pdf) only gets people there.
- Make the next goal at least 10% brighter than its surroundings or tilt it about 30 degrees; an odd shape alone is weak (36 people). Use several cues together, and keep bright decoration away from the route. [D] ([0015](../../training/suite/batches/0015/README.md))
- Walk every state of a story or puzzle file by program: an end is always in reach, and each fact that opens a way is found in two scenes (`exams/run.py --file story_graph FILE BRIEF.json`). [T] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Needs: player and agent sizes, jump numbers. Gives: objective graph, checkpoints, triggers. Related: [environments](environments-architecture-terrain.md), [navigation](npc-ai-navigation.md), [narrative](single-player-narrative.md), [procedural](procedural-generation.md), [traversal](locomotion-traversal.md).

## Limits
Layout numbers are starting points; no level was playtested here. Do not copy specific game levels; generated maps still need human playtests.
