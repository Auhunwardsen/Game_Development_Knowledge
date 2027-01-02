---
name: contract-sprites
description: Check sprites, and sprites inside 3D places, for size, sorting, edges and grounding.
---

# Sprites and HD-2D
Finds mixed pixel sizes, wrong overlap and floating figures. Use for 2D sprites alone or in a 3D scene. Not for drawing them: use the look card in `skills/creator-studio/SKILL.md`.

## Inputs
- Sprite sheets with pivots, 3D scene, game camera

## Steps
1. Fix one pixels-per-meter for sprites and one for nearby 3D textures. Write down the ratio. Hold it everywhere.
2. Flat pixel game: whole-number zoom only. Perspective camera: whole numbers cannot hold, so check shimmer in motion.
3. Pivot on the ground contact, never the picture's edge. Overlay all frames: a resting body may not jitter by a pixel.
4. Cut-out sprites write depth and need no sorting. Soft-edged sprites sort along the ground, not by camera distance: Unity custom axis [D] ([Unity](https://docs.unity3d.com/2023.2/Documentation/Manual/2DSorting.html)), Unreal `SortAlongAxis` [D] ([Epic](https://docs.unrealengine.com/4.26/en-US/API/Runtime/Engine/Engine/ETranslucentSortPolicy__Type/index.html)).
5. Group a figure's parts so they sort as one. Split tall props, such as trunk and crown. Give bridges their own layer.
6. Walk in front of, behind, under and over each tall prop. A figure fully hidden shows an outline or the prop fades.
7. Check shadow at the feet, normal map under a light from each side, and focus blur: the fighters stay sharp.

## Output
Density ratio, overlay picture, clip of the walk test.

## Constraints
- Leave 2 to 4 pixels between atlas frames, more with mip levels.
- Unity: keep Read/Write off; it doubles texture memory. [D] ([Unity](https://docs.unity3d.com/2022.3/Documentation/Manual/class-SpriteAtlas.html))
- No colored fringe on light or dark ground.
