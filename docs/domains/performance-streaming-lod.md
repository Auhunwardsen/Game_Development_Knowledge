# Optimization and streaming
Frame, memory and bandwidth budgets, LOD, streaming and profiling. Primary category: `performance-streaming-lod`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "performance streaming lod"`

## Rules and budgets
- Frame budget: 33.3 ms at 30 fps, 16.7 ms at 60, 8.3 ms at 120; set it per target device and measure on it. [S]
- Budget the slowest 5% of frames: the 95% frame-rate floor predicted player experience best. [D] ([CHI 2023](https://web.cs.wpi.edu/~claypool/papers/frame-variation-chi-23/paper.pdf), noted in [0003](../../training/suite/batches/0003/README.md))
- Load ahead by speed x load time + margin; a fixed distance left gaps in about 70% of drill cases. [T] ([drill.py](../../tools/drill.py))
- Switch to lower detail farther away than you restore it (about 10% gap), at most 2 switches in 15 s of swaying. Rule [T] (0006); numbers [S].
- Each LOD has at most 60% of the triangles of the one before; keep bounds within 5%. [S]
- At most 4 bone influences per vertex; lower bone counts on far LODs. [S]
- Texture memory: width x height x bytes per pixel x 4/3 with mips; RGBA8 is 4, BC7 1, BC1 0.5. A 2048 BC7 map is about 5.3 MiB. [S] (arithmetic)
- Typed GDScript loops ran about 2.3x faster than untyped; at 1,600 active boxes Jolt used about 30 to 55% of Godot Physics time across runs on a shared 2-core machine. [T] ([lab reports](../../lab/report_jolt.json))
- Load every mesh, material and effect with the level; what is first seen in play can cause a hitch (Godot). [D] ([0009](../../training/suite/batches/0009/README.md))
- Size memory from the worst scene plus headroom, not the average. [T] ([0009](../../training/suite/batches/0009/README.md))
- LOD switch distance = gap to LOD0 x screen height / (2 x tan(vertical view angle / 2) x allowed pixels). [T] ([0012](../../training/suite/batches/0012/README.md))
- Compare builds by the slowest 5% of frames, three runs of one route; the average missed every slowdown of heavy frames. [T] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
- Godot: imports generate mesh LODs; hand-made levels can use visibility ranges; MultiMeshInstance3D for many copies. [S]
- Unreal: use Nanite for dense repeated scenery, not for see-through materials or morph targets [S] (documentation; [0006](../../training/suite/batches/0006/README.md)). World Partition loads cells by distance, 256 m by default [D] ([docs](https://dev.epicgames.com/documentation/unreal-engine/world-partition-in-unreal-engine?lang=en-US)). Units are cm.
- Unity: LODGroup switches by screen height, not distance; Addressables for async content. [S]
- glTF has no standard LOD switch: ship LOD0 to LOD3 as separate files or meshes plus a distance table. [S]

## Profilers
Tracy: CPU and GPU frame zones ([D](https://raw.githubusercontent.com/wolfpld/tracy/HEAD/README.md)); Perfetto: traces, in-app SDK on desktop and system traces on Android and Linux ([D](https://perfetto.dev/docs/)); RenderDoc: one captured frame, draw by draw ([D](https://renderdoc.org/docs/getting_started/quick_start.html)); Superluminal: sampling on Windows [S]. Profile release-like builds.

## Common failures
- Hitch on entering an area -> synchronous load -> async load and predictive distance.
- Popping or flicker -> one switch distance -> hysteresis, or cross-fade.
- Memory climbs each level -> nothing freed or pool unbounded -> cap pools; soak and compare after 10 loops.
- Low fps with few triangles -> draw calls or overdraw -> merge materials, instance, shrink transparent particles.
- Fast in editor, slow on device -> measured on the wrong hardware -> test the target.

## Checks
`lod_set/triangle_budget`, `lod_set/bone_cap`, `lod_set/texture_memory`, `lod_set/draw_calls` (Tier A, a folder with LOD0 to LOD3). Tier B `lod_set/godot_load_memory` (`python3 exams/run.py --tier b`) is headless: CPU and memory only, no GPU. Engine lab: `t_performance`, `t_pooling` in [`lab.gd`](../../lab/godot/lab.gd) via [`lab/run_lab.sh`](../../lab/run_lab.sh)` APPS_DIR`.
- Timing probes make tiny, often called functions look slow. Subtract calls times probe cost, or sample. [T, simulated; D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skill guide](../../skills/game-development-systems/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md). Art needs from here: triangle, bone, texture and draw budgets per asset. Related: [environments](environments-architecture-terrain.md), [VFX](vfx-particles.md), [tooling](tooling-build-qa.md).

## Limits
Lab timings came from 2 shared cloud cores, headless: compare ratios only. No GPU, console or phone was measured. Promise no frame rate without hardware and a measured scene.
