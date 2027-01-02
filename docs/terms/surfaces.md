# Surface and geometry terms
How to read the columns: [README](README.md). Sources: [glTF material extensions](https://www.khronos.org/gltf/pbr/), [rendering of wet materials](https://graphics.cs.yale.edu/publications/rendering-wet-materials). Limits for colors and maps: [materials guide](../domains/materials-shaders.md).

## Base materials
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| PBR (Physically Based Rendering); Metallic / Roughness Workflow; GGX / Microfacet BRDF | One material that holds up in any light | Half-metal values. Check: metal is 0 or 1 except at dirt edges | yes |
| Albedo / Base Color; Roughness Maps; Normal Maps | Color without light, polish, small relief | Shadows painted in; one flat roughness. Check: view each map alone | yes |
| Multi-Scatter Energy Compensation | Gives rough metal back its lost light | Rough gold looks dull and dark. Check: white rough metal in an even white room does not darken | no |
| Detail Normal Maps; Detail Textures | Fine pores and weave up close on large things | Detail of another scale, such as weave as wide as a finger. Check: measure the repeat in mm | part: real-size pattern per material |
| Height Maps; Parallax Occlusion Mapping (POM); Displacement; Tessellation; Micro-Displacement | Relief. Parallax fakes depth inside the surface; displacement really moves the edge | Parallax gives itself away at the outline. Check: look along the surface | no |
| Clear Coat | Varnish, car paint, glazed clay: a clear layer over the color | Looks like plain shiny plastic. Check: a second, sharper highlight sits on top of the softer one; the engine imports the extension | no |
| Anisotropy | Brushed metal and hair: highlights stretched across the grain | The stretch runs along the grain, or stays while the light turns. Check: turn the light; the streak stays across the grain | part: hair only |
| Sheen | Soft light edge of wool, velvet and felt | Dry cloth looks like plastic, or hard metal gets fuzz. Check: the edge of a fold is a little lighter than its middle | part: on cloth |
| Thin-Film Iridescence | Oil, soap and beetle shells change color with the angle | Rainbow on everything. Check: the color moves when the view turns; only thin films have it | no |
| Subsurface Scattering (SSS); Screen-Space Subsurface Scattering; Translucency; Transmission; Two-Sided Foliage Shading | Light passing through skin, wax, leaves, thin cloth and glass | Skin glows like wax. Check: light behind the ear reddens it, the forehead does not change | part: skin edge glow only |

## Large areas
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Triplanar Mapping | Texture from three sides, no unwrap needed | Soft blend on hard corners. Check: a 45 degree slope | yes |
| Tileable Textures; Texture Bombing / Anti-Tiling; Stochastic Texturing | Repeat without showing it | The same stain in rows. Check: from a high camera, squint | part: tiles, no anti-repeat |
| Layered Materials; Material Blending; Vertex Color Blending; Height-Based Blending | Mix materials. By height, sand fills the gaps between stones first | A soft airbrush edge between stone and grass. Check: the border follows the stones | no |
| Texture Atlases; Trim Sheets | Many parts share one picture, so fewer draw calls | Colors leak between neighbors far away. Check: smallest mip level | no |
| Decals; Deferred Decals; Mesh Decals | Cracks, blood, signs, dirt without a new texture | Smeared over an edge or onto the player; flicker. Check: walk through each one | no |
| Procedural Materials; Curvature Maps | Rules that build a surface. Curvature finds edges and dents | Every edge equally worn. Check: hands and boots touch where it is worn | yes |

## Age and weather
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Wear & Tear / Edge Wear; Weathering; Grime / Dirt Masks; Moss / Age Layers | History: polish where touched, dirt where nobody cleans, moss where damp and shaded | Random noise everywhere. Check: give a cause for each mark | yes |
| Wetness / Rain Puddles | Water darkens what soaks it up and smooths the surface; metal hardly darkens; puddles lie in hollows | Everything just gets shinier. Check: dry and wet side by side; under a roof stays dry | yes |
| Snow Accumulation | Lies on what faces up, thins on slopes, slides off moving parts | White on the underside. Check: turn the model; snow stays on top | part: stays on top and off covered spots, does not slide off |

## Shape
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Bevel / Chamfer Edges; Weighted Normals; Smoothing Groups | Real edges catch light; weighted normals keep the flat sides flat | Dark smears on flat faces. Check: clay view under a moving light | part: bevel; normals cannot be edited |
| Silhouette Detail | Spend triangles where the outline changes | Detail inside, straight lines outside. Check: black shape at game size | yes, black shape view |
| Kitbashing; Modular Assets | Build much from few parts on one grid | Seams, parts pushed through each other, one scale off. Check: part colors, full circle | part: combines parts, no grid kit |

## Detail for distance
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Level of Detail (LOD); Mesh Simplification; HLOD (Hierarchical LOD) | Simpler meshes far away; whole areas merged into one | Popping, hands turning to mittens. Check: walk away slowly; the outline holds at each switch | no |
| Virtual Geometry (Nanite-style); Meshlets / Cluster Culling | The engine picks detail per small cluster | Leaf cards with cutouts cost much. Check: overdraw view | engine |
| Instancing; Hierarchical Instanced Meshes | One mesh drawn many times in one call | One huge group is never skipped. Check: draw calls facing away from it | engine |
| GPU-Driven Rendering; Indirect Draw | The graphics card decides what to draw | Hard to debug. Check: compare with culling frozen | engine |
| Impostors; Octahedral Impostors; Billboards | A far tree as a picture, from many angles | Light does not match the real one; it turns with the camera. Check: circle it at the switch distance | no |

## Not drawing what is not seen
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Frustum Culling; Occlusion Culling; Hi-Z Occlusion; Distance Culling | Skips what is outside, hidden or tiny | Things vanish at the screen edge because their box is too small for the motion. Check: fast turn, tall attack | engine |
| Streaming; Mipmapping; Texture Streaming; Virtual Texturing; Runtime Virtual Texturing | Loads only the detail needed now. Runtime kinds store blended ground once | Blurry for a second after a cut. Check: cold start and teleport, with the pool size shown | engine |
