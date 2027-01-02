---
name: skeletal-rigging
description: Pick, build and check a character, creature or machine skeleton. Use for bones, FK/IK, mocap, ragdoll, blending, retargeting, skin weights or cleaning up an imported rig.
---

# Skeletal rigging
Chooses the control, motion, blending and skinning methods for one skeleton, and checks the result. Use before making or changing a rig, its weights or the way it is driven.
Not for the action itself: poses, timing and weight are in `skills/human-animation/SKILL.md`.

## Inputs
- Model or `.glb`, and its body plan
- Engine and version
- What it must touch, hold or react to
- Motion source: keys, capture or physics

## Steps
1. Read the [rig card](../creator-studio/references/rig.md), named in `skills/creator-studio/SKILL.md`. Joint limits live there.
2. Pick the body plan and leg type in `docs/RIG_TAXONOMY.md`.
3. Open only the sheets the task needs:

| Question | Sheet |
|---|---|
| Who turns the bones: FK, IK, control rig? | [control](references/control.md) |
| Where does motion come from: keys, capture, ragdoll? | [motion source](references/motion-source.md) |
| How do clips mix or adapt in play? | [runtime blending](references/runtime-blending.md) |
| How does skin follow: LBS or DQS? | [skinning](references/skinning.md) |
| Imported, generated or automatic rig? | [cleanup](references/cleanup.md) |

4. Write down one choice per sheet before building.
5. Run `python3 tools/inspect_rig.py FILE.glb`. Fix every FAIL; look at every WARN.
6. Bend and twist each joint to its limit, in a full circle of pictures.

## Output
Choices, inspector result, pictures of the worst bend and twist, untested engine work marked `UNCHECKED`.

## Constraints
- One system moves a bone at a time. Order: clip, blending, retarget, IK, twist, physics.
- Conflict: `docs/INTEGRATION_CONTRACT.md` wins on units and axes, the rig card on limits.
- Never rename, reorder or re-orient bones of a rig that already has clips.
