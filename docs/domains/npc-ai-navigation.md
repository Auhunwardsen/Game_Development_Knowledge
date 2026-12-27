# NPC AI and navigation
Decisions, sensing, navmesh paths, avoidance and failure handling. Primary category: `npc-ai-navigation`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "navigation meshes"` and `--brief "npc ai behavior"`

## Rules and budgets
- Navmesh cell size: start at agent radius / 2 or / 3, cell height at half the cell size; about 0.05 m is the practical floor. [D] ([Recast rcConfig](https://recastnav.com/structrcConfig.html))
- Recast takes agent sizes in voxels: radius `ceil(r / cs)`, height `ceil(h / ch)` (at least 3), climb in cell heights. Passing meters is wrong. [D] (same page)
- Budget bake time: in Godot, 0.10 m cells took about 6 times longer than 0.25 m, and 0.05 m about 20 to 26 times. [T] ([0003](../../training/suite/batches/0003/README.md))
- After a runtime rebake, wait for the map iteration to advance before querying. An early query returned nothing or the old route. [T] (0003)
- A sealed goal returns a partial path: treat it as unreachable when the last point is over 0.5 m (tune) from the goal. Partial path [T] (0003); distance [S].
- Shorten paths by jumping to the farthest point in clear line. Skipping points blindly cut through walls. [T] ([0006](../../training/suite/batches/0006/README.md))
- Bake from simple collision shapes on a background thread, not visual meshes. [D] ([Godot](https://docs.godotengine.org/uk/4.4/_sources/tutorials/navigation/navigation_optimizing_performance.rst.txt))
- Think at 5 to 10 Hz, stagger agents across frames, give every action a timeout (about 10 s) and a fallback. [S]
- Small fixed NPCs: state machine. Growing logic: behavior tree; in one simulation, edits stayed constant for trees and grew for state machines (6 against 26 changes). [D] ([study](https://arxiv.org/html/2209.07392v1))
- Check "target is alive" on every tick, not only when the action starts. [T] ([0009](../../training/suite/batches/0009/README.md))
- Give full simulation to a fixed number of nearest characters with a margin, not to everyone within a distance. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| Engine | Navmesh differences |
|---|---|
| Godot | Meters. Defaults: cell 0.25, cell height 0.25, agent radius 0.5, height 1.5, max climb 0.25, slope 45 deg; radius and height round up to whole cells, climb rounds down [D] ([NavigationMesh](https://raw.githubusercontent.com/godotengine/godot/master/doc/classes/NavigationMesh.xml)) |
| Unreal | Recast-based, centimeters; set agents in project navigation settings and check the capsule fits [S] |
| Unity | Meters; agent types and area costs; rebuild surfaces for runtime changes [S] |
| Recast and Detour | Recast builds the mesh, Detour queries it, DetourCrowd steers groups ([D](https://raw.githubusercontent.com/recastnavigation/recastnavigation/HEAD/README.md)). Crowd capacity and max agent radius are fixed at init [S] |

Pathfinding and local avoidance are separate systems. [D] ([Godot avoidance](https://docs.godotengine.org/en/4.0/tutorials/navigation/navigation_using_agent_avoidance.html), old version)

## Common failures
- NPC hugs or clips walls -> baked radius smaller than the body -> bake per body size.
- Empty or stale path after a door closes -> queried before the update -> wait for the iteration.
- NPC walks to a wall and waits -> partial path read as success -> compare the end point.
- Stairs not walkable -> step above max climb after rounding -> make climb a whole number of cells.
- Two NPCs stuck in a doorway -> no reservation or avoidance -> reserve the slot, repath after a timeout.

## Checks
No exam file checks navigation yet. The engine lab (`t_navigation` in [`lab.gd`](../../lab/godot/lab.gd), run by [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`) covers reroute, sealed goals and bake time. A headless pass says nothing about whether behavior looks sensible.

- At most two ordinary enemies attack at once: a shared pool of tokens, longest wait first. [T, simulated; talk] ([0015](../../training/suite/batches/0015/README.md))
- Ask goals in order of urgency at every step; a goal locked in until it ends walks past danger. Balance by stepping aim one level when the score gap reaches 3 to 5. [T, simulated; D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Others need from here: agent radius and height (level design), action events (animation), authority and action IDs ([networking](multiplayer-networking.md)). Related: [level design](level-design-puzzles.md), [world simulation](world-simulation-persistence.md).

## Limits
Tested in Godot 4.7 and 4.8 only. Crowds, jump links and Unreal or Unity behavior are untested. Judge behavior by scenario results, not by claims of human-like thinking.
