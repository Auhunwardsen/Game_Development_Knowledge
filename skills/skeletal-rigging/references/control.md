---
name: rig-control
description: Choose FK, IK or a procedural control rig for each limb.
---

# Control: FK, IK, control rig
Decides what rotates each bone. Use when posing a limb, planting a foot or placing a hand. Not for choosing clips: see [runtime blending](runtime-blending.md).

## Inputs
- Limb chain, parent to tip
- Contacts: what is touched, from which frame to which
- Joint limits and bend direction

## Steps
1. Use **FK** for free swings, arcs and tails: rotate parent, then child (shoulder, elbow, wrist).
2. Use **IK** for contact: planted feet, hands on weapons and walls. Set the tip; the solver turns the parents.
3. Give every two-bone IK chain a pole target, so the elbow or knee bends one way.
4. Use a **control rig** for what follows by rule: twist bones, breathing, pistons. Do not key those by hand.
5. Match the pose when switching FK and IK.
6. For full-body reach or a planted crouch, follow `skills/human-animation/references/pull-push-ik.md`.

## Output
Table: limb, FK or IK, pole target, contact frames, helpers driven by rule.

## Constraints
- The FK/IK switch moves the limb under 1 mm. Planted feet drift under 1 cm.
- Put joint limits inside the solver, not after it.
- Digitigrade and hoofed legs need a three-bone chain: `docs/RIG_TAXONOMY.md`.

Background: [UCSD skeleton notes](https://cseweb.ucsd.edu/classes/sp16/cse169-a/readings/2-Skeleton.html), [skeletal animation](https://en.wikipedia.org/wiki/Skeletal_animation).
