---
name: contract-motion
description: Test a rig through its full range and check clips and transitions frame by frame.
---

# Motion
Catches pops, slides and tangled changes between clips. Use on a finished rig, clip or state machine. Not for posing or timing: use `skills/human-animation/SKILL.md`.

## Inputs
- Exported rig with clips
- List of allowed transitions, and events per clip

## Steps
1. Run `python3 tools/inspect_rig.py FILE.glb`. Then remove stray weights near 0.001 and normalize again.
2. Play a range-of-motion clip, about 100 frames [S]: every joint to its limit, in full costume. Look for collapse and armor cutting in.
3. Play each clip at quarter speed. Look for sliding feet, one-frame jumps and a prop leaving the hand.
4. Close each loop in position, rotation **and** speed. Compare the last step with the first step.
5. Play ten loops. The root must not drift up, down or sideways unless the clip travels.
6. Make a table of every allowed transition. Test each twice: left foot forward, right foot forward.
7. Check that each hit, step and sound event sits on its contact frame, and still fires once when blended or cut short.

## Output
Transition table with pass or fail, worst frame per clip, pictures of the worst bend.

## Constraints
- Bone names, order and axes stay fixed once clips exist.
- A deliberate snap or smear is not a pop. Name it in the clip's notes.
- Count only transitions the game allows; list the rest as not used.
