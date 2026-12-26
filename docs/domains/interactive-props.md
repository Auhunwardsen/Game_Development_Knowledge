# Interactive world objects
Doors, levers, pickups and consoles: moving parts, sockets, collision, state and ownership. Primary category: `interactive-props` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "interactive prop hinge collision sockets"`

## Rules and budgets
- Hinge pivot is within 2 cm of the rotating edge. [T] (`door/pivot_on_hinge`)
- Closed door leaves a 0.1 to 1 cm gap in its frame; size matches the brief within 1 cm. [T] (exam limits)
- Hand sockets sit within 2 cm of the grip; handle height is 0.85 to 1.1 m. [T] (exam limits)
- Door collision is at most 64 triangles, convex, and within 3 cm of the visible leaf. [T] (exam limits)
- One server commit per interaction: 20 duplicated requests produced 1 commit in the lab. [T] ([lab report](../../lab/report_jolt.json))
- Reconnect restores state, and ownership does not stay with the old peer ID. [T] (same report)
- State changes come from one allowed-transition table; anything else is rejected. [S]
- Give every state of a prop one origin (the hinge for doors and lids) and one order of material slots; states centered on themselves jumped by over 1 cm. [S] ([0012](../../training/suite/batches/0012/README.md))
- Move each held item so its grip is at the origin before export; then any item fits any socket with no offset. [S] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
| | Godot | Unreal | Unity |
|---|---|---|---|
| Lengths | m | cm (2 cm limit = 2.0) | m |
| Hinge axis | usually +Y | usually +Z | usually +Y |
| Attach point | `Marker3D` / `BoneAttachment3D` | socket | child transform |

- glTF keeps the node pivot and empty sockets; name them by purpose (`Socket_Hand_Out`) and verify after import. [S]
- A positive yaw opens to the opposite side after a handedness change (glTF to Unreal or Unity). Test the swing direction, not only the angle. [S]

## Common failures
- Door orbits its center -> origin not moved to the hinge -> set the pivot before export.
- Door resizes when opened -> unapplied non-uniform scale -> apply transforms.
- Player snags on the frame -> render mesh used as collision -> replace with a box or convex hull.
- Double reward or double open -> no request ID or lock -> reserve, commit, release, with a timeout.
- Reload shows a closed door with an open passage -> only visuals saved -> save state ID and rebuild collision from it.
- Saved 64-bit ID changes -> JSON turned it into a float -> store IDs as strings ([lab report](../../lab/report_jolt.json)).

## Checks
- Tier A: `door/pivot_on_hinge` `door/real_size` `door/scale_applied` `door/hand_sockets_on_grip` `door/collision_fits` `door/collision_simple` `session/server_owns_state` `session/save_round_trip` `prop/closed_and_clean` `prop/pivot_at_base`.
- Engine: `runtime/door_works_in_engine`; Tier B `python3 exams/run.py --tier b`.
- Run: `python3 exams/run.py --file door my_door.glb brief.json`; lab [net_door.gd](../../lab/godot/net_door.gd) via [run_lab.sh](../../lab/run_lab.sh).
- **[T]** Export held items with the grip at the origin; then any item fits any socket with no offset of its own (checked on exported files).

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [networking](multiplayer-networking.md), [human motion](everyday-human-motion.md), [inventory](gameplay-progression-inventory.md), [UI](ui-ux-accessibility.md).
Hand to others: prop ID, socket transforms, state list, interaction tags, collision layer, save fields, event IDs for sound and VFX.

## Limits
Hand contact still needs a visual check with the real rig. `pivot_at_base` suits standing props, not hinged parts. No Unreal or Unity run.
