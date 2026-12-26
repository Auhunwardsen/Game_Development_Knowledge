# Materials and shaders
PBR channels, color space, normals, texture compression and shader portability. Primary category: `materials-shaders` (unchanged). Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "PBR normal basis texture color space"`

## Rules and budgets
- Metallic is 0 or 1: under 5% of pixels between 0.1 and 0.9. Base color stays in 30 to 240 of 255. [T] (`material/metal_is_yes_or_no`, `material/base_color_in_real_range`)
- Normals are unit length within 3%; no baked shadow (top to bottom brightness within 12%). [T] (exam limits)
- Tiles: edge step under 1.6 times the inner step. [T] (`material/tiles_without_seam`)
- glTF packs roughness in G, metallic in B; base color is sRGB, the rest linear. [D] ([glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html))
- Multiply color by alpha before filtering, and draw blended layers far to near. [T] ([batch 0006](../../training/suite/batches/0006/README.md))
- KTX2: identifier is 12 bytes, levelCount counts mips, ETC1S and UASTC use vkFormat 0; ETC1S must use BasisLZ (scheme 1), UASTC may use Zstandard (2). [D] ([KTX 2.0](https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html))
- Power-of-two textures with full mips; ETC1S for color, UASTC for normals and ORM. [S]
- Add bumps as slopes, not as averaged normals. [T] ([0009](../../training/suite/batches/0009/README.md))
- Blend two ground materials separately at three to five detail scales to hide the seam. [D] ([0009](../../training/suite/batches/0009/README.md))
- Texture memory is width times height times bits per pixel, plus a third. PNG size on disk says nothing about it. [T] ([0009](../../training/suite/batches/0009/README.md))

## Across engines
| API | Binding | Barriers / notes |
|---|---|---|
| Vulkan | set + binding | explicit layout transitions |
| DX12 | register `b/t/s/u`, space; root signature | explicit resource states |
| Metal | buffer, texture, sampler indices | mostly tracked for you unless opted out |
| WebGPU | `@group @binding` | implicit |

Barrier and Metal entries are [S]. HLSL `register(t2, space1)` or `[[vk::binding(2,1)]]` sets Vulkan binding 2, set 1; HLSL is row-major by default, GLSL column-major (`M*v` = `mul(v,M)`). [D] ([Vulkan guide](https://docs.vulkan.org/guide/latest/high_level_shader_language_comparison.html))
- WGSL has almost no implicit conversion (write `1.0`, `f32(i)`), and `textureSample` needs uniform control flow. [D] ([WGSL](https://www.w3.org/TR/WGSL/))
- GLSL Vulkan needs `#version 450`, explicit `location` and `binding`; GLSL ES needs a float precision; a `vec3` in a uniform block aligns to 16 bytes. [S]
- Unity reverses depth on DirectX, Metal and Vulkan, and render textures there start at top-left. [D] ([Unity](https://docs.unity.com/en-us/engine/6000.6/manual/materials-and-shaders/shaders/writing-custom/shader-writing/sl/writing-shader-writing-shader-programs-hlsl/sl-platform-differences))
- Normal green: glTF, Godot, Unity +Y; Unreal expects -Y. Flip once, at import. [S]

## Common failures
- Bumps look dented -> wrong green convention -> flip G.
- Washed out or plastic -> data map read as sRGB -> import as linear.
- Dark halo on cutouts -> filtering straight alpha -> premultiply.
- Black material after export -> node graph glTF cannot express -> bake to textures.
- Tangent seams -> different tangent basis at bake and render -> export tangents, triangulate first.

## Checks
- Tier A: `material/tiles_without_seam` `material/bumps_look_raised` `material/metal_is_yes_or_no` `shader_set/syntax` `shader_set/uniforms_declared` `shader_set/precision_declared` `texture_set/power_of_two` `texture_set/orm_packing` `texture_set/normal_y_direction` `texture_set/compressed_format`.
- Tier B (`python3 exams/run.py --tier b`): glslangValidator, spirv-val, naga, dxc, Godot; missing tools are SKIPPED.
- **[D]** Gray grid on a mesh in a packaged Unreal game: the material lacks the [usage flag](https://dev.epicgames.com/documentation/unreal-engine/unreal-engine-material-properties) for that mesh type. Tick it and save the asset.

## Workflow and links
[Toolchain skill](../../skills/game-creation-toolchain/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Related: [lighting](lighting-camera-cinematics.md), [VFX](vfx-particles.md), [environments](environments-architecture-terrain.md).
Hand to others: texture paths and hashes, channel map, color space, UV set, shader variants, memory budget.

## Limits
A syntax or compile pass says nothing about looks or cost. DX12, Metal and Unreal shaders were not compiled here. Do not republish texture packs without rights.
