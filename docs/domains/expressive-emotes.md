# Expressive emotes
Covers gestures, gaze, posture, facial channels and layered emotes. Primary category: `expressive-emotes`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "expressive emotes gestures gaze"`

## Rules and budgets
- Land a gesture peak within 3 frames of the stressed word. [S]
- Eyes start a look before the head, and the head before the chest (1 frame or more apart). [T] (exam threshold)
- One emote carries 1 idea: hold its key pose 0.2 to 0.5 s so it reads. [S]
- Blend an upper-body layer in and out over 0.15 to 0.3 s. [S]
- Legs under the layer keep planted-foot drift under 1 cm; only the plain walk was measured. [S]
- Offset left and right hands by 2 to 5 frames; exact mirroring looks mechanical. [S]
- A looping idle closes within 3 mm between first and last pose, the limit the exam uses for walk, jog and sprint. [S]
- Show mood with pelvis bob, head bob and arm reach before changing speed or sway. [D] ([MotionPersona](https://arxiv.org/html/2506.00173))
- Facial shape weights stay in 0 to 1, with a blink lasting 0.1 to 0.2 s. [S]

## Across engines
| Topic | Godot | Unreal | Unity |
| --- | --- | --- | --- |
| Layering | AnimationTree blend with a bone filter | layered blend per bone, montage slot | Animator layer with avatar mask |
| Face | blend shapes | morph targets | blend shapes (commonly 0 to 100) |

- Keep source clips separate from runtime blend control. [D] ([AnimationTree](https://docs.godotengine.org/en/stable/tutorials/animation/animation_tree.html))
- glTF stores morph weights as 0 to 1; rescale when a tool uses 0 to 100. [S]
- Check morph target names and count after FBX or glTF import; exporters can drop them when modifiers are applied. [S]
- Gaze targets convert between meters and centimeters and between Y up and Z up like any other point. [S]

## Common failures
- Wave kills the walk -> full-body clip over locomotion -> mask to spine and arms.
- Hand passes through hip or head -> retargeted proportions -> re-solve hand IK with a body proxy.
- Dead stare -> eyes locked with no shifts -> add small quick shifts around one target.
- Pose pops at the end -> one-shot returns without blend out -> blend to the current locomotion pose.
- Emote unreadable in play -> arms hide inside the silhouette -> check from the game camera in flat black.

## Checks
Tier A: `biped/eyes_then_head_then_chest`, `biped/loops_close`, `biped/control_bones_hidden`, `mocap/hierarchy_complete`, `mocap/foot_slide`. No exam checks facial shapes, gesture timing or readability: inspect those by eye and say so.
Build with `BPY_PYTHON exams/make_animations.py /tmp/emote/1 1`, grade with `python3 exams/run.py /tmp/emote animations`.

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [everyday motion](everyday-human-motion.md), [narrative](single-player-narrative.md), [voice and sound](sound-design-spatial-audio.md), [UI](ui-ux-accessibility.md). Needed: intent label, gaze target, word timing, which bones locomotion owns.

## Limits
A visible expression does not prove an emotion reads; confirm with viewers. Simple rigs have no hands or face.
