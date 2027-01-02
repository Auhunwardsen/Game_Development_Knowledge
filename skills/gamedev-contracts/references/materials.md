---
name: contract-materials
description: Check textures, value ranges and material cost before handoff.
---

# Materials
Finds wrong color settings, values that break in new light, and costly one-off materials. Use on any textured part. Not for choosing a look: use the look card in `skills/creator-studio/SKILL.md`.

## Inputs
- Exported model with textures
- Style profile, engine, texture memory limit

## Steps
1. Check color space: base color sRGB; normal, roughness, metal and occlusion linear.
2. Check the normal map's green direction in `docs/INTEGRATION_CONTRACT.md`, under a moving light.
3. Realistic non-metals: base color from 30 to 240 sRGB. Below 50, name the material that needs it, such as coal. [D] ([Adobe](https://www.adobe.com/learn/substance-3d-designer/web/the-pbr-guide-part-2))
4. Metal is 0 or 1. Grey only where dirt, rust or a soft edge mixes the two. [D] (same guide) Bare metal color: 180 to 255 sRGB.
5. Keep roughness between 0.05 and 0.95. [S] Look for one flat value.
6. Derive from a shared parent material. Write down texture samples and shader instructions next to the project's limit.
7. Check size, mip levels and compression in the engine, not in the source file.

## Output
Value ranges per material, cost against the limit, pictures under two lights.

## Constraints
- Steps 3 to 5 are for realistic styles. Stylized, cel, retro and pixel profiles waive them.
- No limit set for the project: write `[TBD]` and ask. Never invent one.
- No light or shadow painted into base color, unless the style does it on purpose.
