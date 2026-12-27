# Better shapes and detail in Blender
Craft habits, tools and free libraries for models that are more than valid boxes. Advice, not limits: nothing here changes a grader. The measured part is `shape_craft` in `exams/grade_mesh3d.py`; the part that needs eyes is `geometry.form_hierarchy`, `geometry.edge_craft` and `geometry.functional_assembly` in `harness/critic_rubrics.json`.
Evidence tags: **[D]** documented (linked), **[S]** sensible starting point, not checked. The list was supplied by the repository owner; only linked statements were looked up (December 2026). Numbers of files on a site change.

## Habits
1. Block out the main form first and compare it with the reference, then middle forms (panels, lids, handles), then small ones (bolts, seams, vents). [D] ([GarageFarm](https://garagefarm.net/blog/hard-surface-modeling-in-blender))
2. Every detail has a job: a lid needs a seam, hinges, a latch and clearance to open; a heavy thing needs feet and handles. [S]
3. Vary bevel widths: wide on the shell, narrow on small parts. A perfectly sharp edge looks fake because it catches no light. [S]
4. Usual modifier order: Mirror, Boolean, Bevel, Smooth by Angle, Weighted Normal. Check the last two on the exported file, not only in the viewport. [S]
5. Smooth by Angle sets edge sharpness from the angle between faces and is an asset of the Essentials library. [D] ([manual](https://docs.blender.org/manual/en/4.2/modeling/modifiers/normals/smooth_by_angle.html))
6. Put small forms into the normal map when the triangle budget is tight; the check counts them there too. [S]
7. Join parts only where they really are one part. Remove pieces that nobody can see. [S]

Grade it: `python3 exams/run.py --file shape_craft MODEL.glb BRIEF.json --mode vertical_slice`, with a brief such as `{"detail":"detailed","min_secondary":2,"min_tertiary":3,"min_parts":5,"edges":"modeled"}`. Use `"detail":"simple"` for a thing that is meant to be plain, and `"edges":"baked"` when the edge rounding is in the normal map.

## What 14 finished props show
`harness/datasets/extract_blender.py --cc0 14` fetches 14 CC0 props into a temporary folder, reads them in one background Blender and deletes them; no prop is kept. Ranges are in [craft_baseline.json](../harness/craft_baseline.json), five habits in `harness/playbook.json` as candidates. The props also corrected `shape_craft`: its first limits refused 13 of these 14. Powered by [Poly Haven](https://polyhaven.com).

## Guides
| Source | Use it for |
|---|---|
| CG Cookie, topology guide; also [6 principles of 3D modeling](https://cgcookie.com/posts/6-principles-of-great-3d-modeling) | edge loops, poles, quads and flat n-gons, shading pinches |
| Tachyon Studio, hard-surface modeling for game assets | modifier stacks, kitbashing from the Asset Browser |
| [GarageFarm, hard-surface modeling](https://garagefarm.net/blog/hard-surface-modeling-in-blender) | functional detail and the order of forms |
| Blender Tutoring, hard-surface fundamentals | blockout to bevel in four stages |
| Experience Points | trim sheets, props with several UV sets |
| 80 Level, for example [hard-surface tips](https://80.lv/articles/hard-surface-modeling-tips-and-tricks) | production breakdowns, modular kits |
| Josh Gambrell and Blender Bros | boolean cleanup, shading fixes |
| Ponte Ryuurui | mechanical props step by step |
| ArtOfSoulburn and CG Boost | form theory, curves, cables, normal transfer |
| [6 hard-surface tricks (video)](https://www.youtube.com/watch?v=Ml2t8uxPAQU) | curves, pipe joins, mesh decals, normal transfer; not watched for this page |

## Tools
| Tool | Note |
|---|---|
| LoopTools, [Bool Tool](https://extensions.blender.org/add-ons/bool-tool/), [Node Wrangler](https://extensions.blender.org/add-ons/node-wrangler/versions/) | free. Since Blender 4.2 many add-ons moved from the bundle to the [extensions platform](https://code.blender.org/2024/05/extensions-platform-beta-release/), so look there when one is missing [D] |
| LilySurfaceScraper | brings CC0 materials in from a web address; downloads files, so ask first |
| Awesome Bump | separate program: normal, height and occlusion maps from one picture |
| Lava | sculpting helpers; not looked up |
| Asset Browser | built in: own library of bolts, vents, hinges and brackets |
| Awesome Blender (GitHub) | list of further add-ons; check each license |

## Free models and textures
Read the license on the page of the file itself, note it in the asset record, and never put a download into this public repository without checking [the rights rules](../harness/datasets/NOTICE.md).
| Library | Note |
|---|---|
| Poly Haven, ambientCG | textures; Poly Haven also models and HDRIs |
| The Base Mesh | plain CC0 meshes at real scale, over 1,100 by [one count](https://smbcommunity.lenovo.com/events-deals-giveaways/post/1-100-free-base-mesh-models-from-the-base-mesh-h6Mf5Re58vUA0yF); good for proportions |
| Kenney, Quaternius | modular and stylized packs |
| Smithsonian Open Access | scans of real objects for scale. Only items marked CC0 are free of conditions [D] ([FAQ](https://dashboard.si.edu/openaccess/faq)) |
| Blend Swap, Sketchfab | mixed licenses: filter by CC0, then check the file |
| Texture Ninja | over 5,000 CC0 pictures [D] ([2018 report](https://www.cgchannel.com/2018/12/download-5000-free-texture-images-from-texture-ninja/)) |
| [Awesome CC0](https://github.com/madjin/awesome-cc0) | directory of further public domain sources |

These are reading lists for people and agents. They are not in `harness/datasets/sources.json`, which only holds pinned repositories that `build.py` downloads and turns into data.
