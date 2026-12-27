# Everyday movement
Covers reaching, carrying, sitting, standing, looking and handling objects. Primary category: `everyday-human-motion`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "everyday motion sit reach carry"`

## Rules and budgets
- After contact the hand stays within 2 cm of the grip, and the object moves under 2 m/s on the grab frame (no teleport). [T] (exam threshold)
- Plan the body first, then correct hands onto the object: one study raised hand contact from 61% to 100% and cut penetration to 0.29 cm. [D] ([paper](https://arxiv.org/html/2406.17840v1), noted in [batch 0006](../../training/suite/batches/0006/README.md))
- To stand up, the chest leans at least 0.3 rad, starting 0.1 s or more before the hips rise. [T] (exam threshold)
- At seat-off the weight is no more than 25 cm behind the ankles (1.8 m body; scale with height). [T] (exam threshold)
- A look starts eyes, then head, then chest, each on a later frame. [T] (exam threshold)
- Hand speed on a reach has 1 peak, near the middle of a 0.4 to 1.0 s move. [S]
- Blend between idle and action over 0.15 to 0.3 s. [S]
- Feet planted through that blend drift under 1 cm; only the plain walk was measured. [S]
- Judge a clip with several measures plus a viewer: 7 measures together predicted 48 people's realism ratings, no single one did. [D] ([paper](https://arxiv.org/html/2505.23301v1), 2 motions only)
- Mood shows mostly in pelvis bob, head bob and reach; speed and sway belong to the person. [D] ([MotionPersona](https://arxiv.org/html/2506.00173))
- Carrying a heavy pack at a steady speed leaves step length alone and raises the time with both feet down from about 29 to 38%. One-handed loads add sideways sway (8 and 19 people). [D] ([0009](../../training/suite/batches/0009/README.md))
- Aim each eye at the target separately; one shared direction looks past near objects. [D] ([0009](../../training/suite/batches/0009/README.md))
- Clean capture in order: swapped markers, short gaps, light smoothing. Never fill a gap over a foot landing with a smooth curve. [T] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
| Topic | Godot | Unreal | Unity |
| --- | --- | --- | --- |
| Hand target data | meters, Y up, right-handed | centimeters, Z up, left-handed | meters, Y up, left-handed |
| Forward | -Z | +X | +Z |

- Store grip and seat sockets on the object, not as world points. Convert position and rotation together; flipping one axis without the rotation mirrors the grip. [S]
- glTF (meters, Y up, +Z forward) carries sockets as named child nodes. Recheck their axes after FBX export, which may add a rotation or scale 100. [S]
- Run final hand and foot IK after retargeting, because a new arm length moves every contact. [S]

## Common failures
- Short character's hand stops short of a low crate -> only the arm moves -> crouch or step in before the hand arrives.
- Object pops into the hand -> parented on a fixed frame at a distance -> attach when the gap is under 2 cm, blending the offset over 3 to 6 frames.
- Sitting looks like a lift rising -> hips move before the chest -> lean first.
- Carried load looks weightless -> no counter-lean or shorter steps -> keep body plus load center over the feet.
- Head snaps like a turret -> head, chest and eyes start together -> stagger them.

## Checks
Tier A: `biped/object_follows_hand`, `biped/rises_after_leaning`, `biped/eyes_then_head_then_chest`, `biped/loops_close`, `mocap/foot_slide`.
Build with `BPY_PYTHON exams/make_animations.py /tmp/ev/1 1`, grade with `python3 exams/run.py /tmp/ev animations`. Engine runs: `python3 exams/run.py --tier b`.

- **[D]** [Measured](https://pmc.ncbi.nlm.nih.gov/articles/PMC8183776/) on 30 men from a 43 cm seat: standing up takes 1.6 s; the body center goes 11 cm forward and 7 cm up first, then 4 cm forward and 17 cm up.
- Talkers stand 1.3 to 1.5 m apart. A character that gives way in a corridor reads as friendlier. Nodding showed no gain in one study of 36 people. [D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [interactive props](interactive-props.md), [emotes](expressive-emotes.md), [rigs](creatures-character-rigs.md). Needed from others: object size and weight, grip and seat anchors, hand occupancy, floor height. Game rules own who holds the object; animation only shows it.

## Limits
Exam skeletons are simplified: no finger grasp, soft seat or real load test. Passing numbers does not prove the motion looks human.
