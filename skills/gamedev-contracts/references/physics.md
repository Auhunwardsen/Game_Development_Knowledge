---
name: contract-physics
description: Check collision shapes, ragdoll, cloth and walkable space in play.
---

# Physics
Finds snags, exploding ragdolls and cloth that flies off. Use when a part collides, hangs or is walked on. Not for how loose parts move: use the loose parts card in `skills/creator-studio/SKILL.md`.

## Inputs
- Part with its collision shapes, player capsule size
- List of collision channels and who hits whom

## Steps
1. Moving parts use boxes, capsules or convex hulls, never the full visible mesh.
2. Write who blocks, overlaps or ignores whom as a table. Test every pair that matters, both ways.
3. Push the player capsule along every wall, stair, ramp and doorway, at walk and full speed. It must not catch.
4. Ragdoll: bodies do not overlap in the rest pose, joints have limits, and a light body never carries a far heavier one.
5. Cloth and hair: body capsules cover the skin in the widest pose. Inner layers stay inside outer ones.
6. Teleport, respawn and change outfit in full motion. Cloth and hair restart at rest, without a streak or burst.
7. Ask the navigation for a path to every place that must be reached, across jumps and ladders, and with a moved obstacle in the way.

## Output
Channel table, list of snag points, unreachable places, worst cloth frame.

## Constraints
- Shapes you see and shapes you hit may differ only where the player cannot notice.
- Fast objects need swept collision. Test at the highest speed and lowest frame rate.
- Fixed battle areas without walking skip step 7. Say so.
