# Large terrain: which method, and when
Read this only when ground reaches far beyond what one mesh can show. A small arena, an interior or a fixed close camera needs none of it: use a normal mesh.

Evidence: every source below was read through a page summary, not measured here, except the check at the end. Timings come from different machines and years and cannot be compared with each other.

## Choose
| Method | Use it when | Do not use it when | Cost and evidence |
|---|---|---|---|
| Plain mesh or a few tiles with LODs | The whole ground is seen at once, or the camera stays close | The view reaches for kilometers | Least work |
| Engine terrain (Unreal Landscape, Unity Terrain, a Godot terrain plugin) | You use an engine: editing, painting, collision and streaming come with it | You need caves or overhangs from a height map | Start here before writing your own |
| Nanite on Unreal Landscape | Virtual shadow maps make the ground expensive | Memory is tight: Epic says twice the data is streamed | No visual change; rebuild after sculpting; turn on skirts against tiny holes far away ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-nanite-with-landscapes-in-unreal-engine)) |
| Unreal Mesh Terrain | Overhangs, tunnels and uneven detail matter, and it is a test | Shipping soon: still experimental in 5.9 | No limits or timings published on the page ([Epic](https://dev.epicgames.com/documentation/unreal-engine/mesh-terrain-in-unreal-engine?lang=en-US)) |
| Geometry clipmaps: rings of grids around the viewer | Own renderer, open height-map land or ocean, steady cost wanted | Sharp needles and cliffs matter, or detail should follow the shape | Nearly constant cost whatever the ground looks like, but more triangles than adaptive methods ([Losasso and Hoppe 2004](https://www.hhoppe.com/geomclipmap.pdf), [GPU version 2005](https://developer.nvidia.com/gpugems/gpugems2/part-i-geometric-complexity/chapter-2-terrain-rendering-using-gpu-based-geometry), [modern walkthrough](https://mikejsavage.co.uk/geometry-clipmaps/)) |
| CDLOD: a quadtree of one grid that morphs | Own renderer, very uneven ground, or no stitching strips wanted | View range is short for the roughness: a node allows only one detail change across it | 60 to 120 draws; its author reports better triangle spread than basic clipmaps ([Strugar 2010](https://studylib.net/doc/18275382/continuous-distance-dependent-level-of-detail-for-rendering)) |
| Concurrent binary trees | Planets, or detail over any mesh, on a modern compute GPU | Height-map land that a simpler method covers | Update under 0.2 ms and about 7 MiB on an AMD 6800 XT; planets needed double precision ([Benyoub and Dupuy 2024](https://arxiv.org/abs/2407.02215)) |

**Mesh shaders are not a terrain method by themselves.** They are another way to draw tiles. One thesis on an RTX 2060 found ordinary instanced drawing faster overall, most clearly on uneven ground ([Hedberg 2022](https://www.diva-portal.org/smash/get/diva2:1676474/FULLTEXT01.pdf)). One machine and one engine: measure on yours.

## Rules that hold for rings and tiles
- Snap each ring to multiples of its own spacing. Otherwise points slide over the ground and hills shimmer.
- Close the joint where fine meets coarse, with a seam strip or by morphing each point onto the coarse grid. Morph over the last 15 to 30% of the range (CDLOD) or a tenth of the grid width (clipmaps).
- Measure distance in 3D, including height. Otherwise full detail is drawn far below a flying camera. Clipmaps drop fine rings as the camera climbs.
- Read normals per pixel, not per point, or distant shape is lost.
- Keep collision apart from the visible rings. It must not change with the camera.
- Store heights with 16 bits; 8 bits make steps.
- Trees, rocks and buildings need their own detail system, and must follow the ground height that is drawn.

## Check
1. `python3 lab/scene_checks.py OUT.json` runs snapping and morphing the right and the wrong way (simulated).
2. Fly slowly over a ridge with a grid shown: points appear and disappear but never slide.
3. Move the camera across every detail border and look for cracks against a bright sky color.
4. Rise fast from the ground and drop again: no pop, and the triangle count falls with height.
5. Measure frame time on the roughest spot and at top speed, on the weakest target machine.
