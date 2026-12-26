# Fictional equipment
Invented, non-functional fantasy props: silhouette, sockets, equip states, cooldown feedback and cosmetic effects. Primary category: `fictional-weapons-equipment` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "fictional equipment cooldown attachment"`

## Rules and budgets
- Readiness uses shape plus light or sound, never color alone; gray, same-size pictures of two states correlate under 0.6. [T] (limit of `telegraph/shape_tells_them_apart`, a marker proxy)
- Effects fire from animation events and still match the pose at half and double speed. [T] (`runtime/effect_matches_pose_at_any_speed`)
- Effect pools have a hard cap: a lab burst held 64 live and dropped 140. [T] ([lab report](../../lab/report_jolt.json))
- One activation event ID gives one outcome, however often it arrives. [S]
- Attach point error at the grip stays under 2 cm through equip, idle and holster. [S] (same limit as door grips)
- Held prop: under 5,000 triangles and 1 material slot for third person; first person may use 2 to 3 times that. [S]
- Equip blend 0.15 to 0.3 s; the cooldown value is owned by the server, the display only predicts it. [S]

## Across engines
| | Godot | Unreal | Unity |
|---|---|---|---|
| Grip socket | `BoneAttachment3D` | skeletal mesh socket | child of hand bone |
| Unit / forward | m, -Z | cm, +X | m, +Z |

- glTF front is +Z and Godot forward is -Z, so an imported prop may need a 180 degree yaw on the attachment node. [S]
- Unreal names: `SM_` or `SK_` mesh, `M_` material, `T_` texture. [S]
- Keep one grip orientation rule (for example blade or emitter along one named axis) for every item. [S]

## Common failures
- Item pops on equip -> socket swap with no blend -> blend 0.15 s or more.
- Item floats or clips the hand -> pivot at model center -> move the pivot to the grip.
- Effect drifts from pose at slow motion -> separate timer -> use an animation event.
- Cooldown differs between players -> client-owned value -> replicate the server's end time.
- State unreadable to color-blind players -> color-only signal -> add a shape change.

## Checks
- Tier A: `prop/closed_and_clean` `prop/normals_outward` `prop/uv_coverage` `prop/material_slots` `ue_pack/name_prefixes` `ue_pack/orm_packing` `telegraph/shape_tells_them_apart`.
- Engine: `runtime/effect_matches_pose_at_any_speed`, `runtime/effects_clean_up`; Tier B `python3 exams/run.py --tier b`.

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [combat animation](fictional-game-combat-animation.md), [props](interactive-props.md), [VFX](vfx-particles.md), [sound](sound-design-spatial-audio.md).
Hand to others: socket names and transforms, state IDs, activation event IDs, effect and sound IDs, cooldown seconds.

## Limits
Purely fictional, non-functional assets only: no real weapon makes, construction, modification, targeting or operation. No dedicated equipment exam; the listed checks cover parts of it.
