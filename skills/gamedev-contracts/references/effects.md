---
name: contract-effects
description: Check that effects end, stay visible at screen edges, read in every scene and stay affordable.
---

# Effects
Finds leaks, effects that vanish at the screen edge, and clutter in a busy fight. Use on any particle or screen effect. Not for designing it: use the look and abilities cards in `skills/creator-studio/SKILL.md`.

## Inputs
- Effect in the engine, its trigger and socket
- Heaviest fight scene, frame budget

## Steps
1. Trigger it once. It ends by itself and is destroyed or returned to a pool. Count live effects before and after.
2. Look at the first frame: it starts exactly on its contact point or socket, in every pose.
3. Turn the camera so only the edge of the effect is on screen. If it vanishes, its bounds are too small. Fixed bounds cost less than computed ones, but must hold the whole path. [D] ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/scalability-and-best-practices-for-niagara))
4. Play it on a bright, a dark and a busy background. Shape and color still read.
5. Fire it ten times fast. The fighter and the next warning stay visible.
6. Measure the worst frame in the heaviest fight: see-through layers, game time, draw calls.
7. Turn flash and shake to zero. The move is still understandable.

## Output
Live count before and after, worst-frame cost, picture of ten at once.

## Constraints
- A cancelled move ends its effect too.
- At most 3 flashes in a second.
- Cost without the target machine is `UNCHECKED`.
