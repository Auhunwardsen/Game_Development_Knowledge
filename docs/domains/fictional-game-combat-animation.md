# Fictional game combat animation
Covers combat animation states, warnings, cancel windows, reactions, fictional props and effect events. Primary category: `fictional-game-combat-animation`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "fictional game combat animation"`

Bones, IK, blending, retargeting, ragdoll or skinning: [skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md).

## Rules and budgets
- Fire effects from animation events, not separate timers: the event lands within 0.05 s of clip time from the marked pose at 0.5, 1 and 2 times speed. [T] (exam threshold)
- After a fight ends or is interrupted, 0 effect emitters remain. [T] (exam threshold)
- A large area attack shows its warning at least 0.7 s before it lands. [T] (exam threshold for one blast scene)
- A warning marker edge is within 10 cm of the real radius. [T] (exam threshold)
- A small fast move has 6 to 12 frames of windup at 60 fps; a heavy one 20 or more, with longer recovery. [S]
- Game rules own state and damage; a dropped animation event never blocks them, and a repeated event ID applies 0 extra times. [S]
- Mark every move's cancel window as frame ranges in data; outside them, inputs are buffered for at most 0.15 s. [S]
- Move a prop between holster and hand sockets on a frame where the hand covers it. [S]
- Announced attacks with reliable hits let players blame their own mistakes. [D] ([review study](https://arxiv.org/html/2604.15318), dedicated players only)

## Across engines
| Topic | Godot | Unreal | Unity |
| --- | --- | --- | --- |
| Events | call method or signal track | anim notify, notify state | animation event |
| Layering | AnimationTree state machine | montage with sections | Animator states and layers |

- Events near a blend can be skipped or fire on a fading clip in any engine: end states by rule as well as by event. [S]
- Sockets carry axes: Unreal is Z up in cm and +X forward, Godot -Z forward and Unity +Z forward in meters. Test one prop after import. [S]
- FBX sockets can arrive scaled by 100; glTF keeps them as meter-scale child nodes. [S]

## Common failures
- Effect early at high attack speed -> timer in code -> animation event.
- Stuck trail or invulnerability -> end event skipped by an interrupt -> clear on state exit.
- Hit looks weightless -> no reaction or hold -> react within 2 frames of contact.
- Prop jumps on equip -> different socket offsets -> match world transforms on the swap frame.
- Remote player plays twice -> event replayed after resync -> dedupe by event ID.

## Checks
Tier A: `runtime/effect_matches_pose_at_any_speed`, `runtime/effects_clean_up`, `blast/enough_warning`, `blast/marker_size_in_picture`, `telegraph/marker_matches_damage_area`, `session/server_owns_state`.
Grade one file with `python3 exams/run.py --file KIND FILE BRIEF.json`. Engine runs: `python3 exams/run.py --tier b`.

- A new attack needs at least 0.5 s from its first sign to the hit. Reaction plus input delay adds up to 0.17 to 0.57 s. [T, simulated] ([0015](../../training/suite/batches/0015/README.md))
- Start a stroke 0.33 s before the moment it should be fastest, for gestures as well. [T] ([0015](../../training/suite/batches/0015/README.md))

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [choreography](fictional-fighting-choreography.md), [equipment](fictional-weapons-equipment.md), [effects](vfx-particles.md), [networking](multiplayer-networking.md). Needed: move table (windup, active, recovery frames), event IDs, sockets, authority owner.

## Limits
Safety: game-only abstractions. No real attack technique or weapon operation. Frame counts are starting points; tune them with playtests.
