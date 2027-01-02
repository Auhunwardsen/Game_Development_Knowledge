---
name: rig-runtime-blending
description: Choose layering, motion matching, warping or retargeting for clips during play.
---

# Runtime blending and adaptation
Decides how finished clips mix, stretch or move to another body in play. Use when clips overlap, miss their target or change character. Not for fixing a bad clip: fix the clip.

## Inputs
- Clips, and whether each has root motion
- Skeleton, and the bone where upper and lower body split
- Target distances; for a new body, both rest poses

## Steps
1. Use **layers and masks** for two actions at once, such as running while aiming. Split at a spine bone.
2. Use **motion matching** only with a large clip library: loops, starts, stops, pivots. Otherwise use state blends.
3. Use **motion warping** to land a vault or strike on a target. In Unreal, turn on root motion, mark the warp window, and give target and window the same name. [D] ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-warping-in-unreal-engine))
4. Use **IK retargeting** for another body: match rest poses, map chains, scale root motion by leg length, redo foot and hand IK.
5. Blend by matching pose and speed.

## Output
Method per transition, mask bone, warp windows, retarget map.

## Constraints
- Code or clip moves the body, never both.
- Unreal motion matching needs root motion, and does not work with montages in the Animation Blueprint. [D] ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/motion-matching-in-unreal-engine))
- After retargeting, planted feet stay within 1 cm. Check fingers by hand.
