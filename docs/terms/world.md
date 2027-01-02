# World terms
How to read the columns: [README](README.md). Source for waves: [GPU Gems, chapter 1](https://developer.nvidia.com/gpugems/gpugems/part-i-natural-effects/chapter-1-effective-water-simulation-physical-models). Planning a place: [environment brief](../ENVIRONMENT_BRIEF.md), [large terrain](../LARGE_TERRAIN.md).

## Sky and air
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Physical Sky Atmosphere; Rayleigh Scattering; Mie Scattering | Air scatters blue (Rayleigh), haze and dust glow around the sun (Mie). Sunset then comes by itself | A painted sky that ignores the sun. Check: lower the sun; horizon warms, zenith stays blue | part: sky color follows the sun height, from a table |
| Aerial Perspective; Height Fog; Exponential Height Fog; Dust / Haze | Far things fade toward the sky color. Gives depth and parts figure from ground | Gray veil over the hero. Check: near contrast is unchanged | part: Haze slider, even at all heights |
| Volumetric Fog; Froxel Fog; God Rays / Light Shafts; Crepuscular Rays | Light made visible in air, stored in view-shaped cells | Every scene is smoky; trails behind moving lamps. Check: a shaft starts at a real gap | no |
| Volumetric Clouds; Sky Dome; Star Field / Night Sky; Moonlight | The large shape of the sky. At night keep one soft cool light so play stays readable | Night is black, or is day tinted blue. Check: find the enemy in a gray picture | part: stars, moon and flat clouds |
| Weather System; Rain / Snow Particles; Wind System | One set of values drives sky, wetness, sound, plants and cloth | Rain falls indoors; flags and grass disagree. Check: change the wind once, everything turns | part: rain and snow drive sky, surfaces and plants; no wind, cloth or sound |
| Heat Shimmer | Bends the picture above fire and hot ground | Bends the hero or the interface. Check: hide it; is the heat still clear? | no |

## Water
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Gerstner Waves | Points move in circles, so crests are sharp. Few waves, cheap, same on all machines | Crests loop over. Check: steepness x frequency x height, added for all waves, stays at or below 1 [D] | no |
| FFT Ocean | Hundreds of waves from a wind spectrum for open sea | Visible repeat from above. Check: high camera; use two or three patch sizes | engine |
| Depth-Based Water Color; Refraction; Underwater Fog; Water Caustics | Shallow is clear, deep takes the water's color; light ripples on the bed | Things above water bend as well. Check: a post standing in the water | no |
| Foam; Shoreline Waves; Flow Maps; Ripples | Shows speed, edges and contact. A flow map steers water around rocks | Foam slides through the rocks; a wader leaves no ring. Check: follow one patch for 10 s | no |
| Water Reflections; Wet Surfaces | The bank above the water line is darker and smoother | A clean line between dry stone and water. Check: the band moves with the waves | no |

## Plants and ground
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Foliage Wind Animation; Vertex Wind; Pivot Painter | Trunk sways slowly, branches later, leaves flutter. Stored pivots let each branch turn at its own joint | All trees in step; roots slide. Check: trunk foot stays still, neighbors differ | no |
| Grass Instancing; Ground Cover; Grass Interaction | Mass from few meshes; grass bends away from feet and rises slowly | Grass through boots. Check: walk, stop, look back | part: real blades, they do not bend |
| Foliage Translucency; Leaf Backlighting | Leaves glow yellow-green with the sun behind | Dark cardboard leaves. Check: look toward the sun | no |
| Tree Impostors; Dithered LOD Transition; Alpha-to-Coverage | Far trees as pictures; a dotted fade hides the switch; smooth cutout edges with MSAA | Trees get thinner with distance, or shimmer. Check: walk back 100 m | part: smooth cutout for hair only |
| Procedural Scattering; Biome Rules; Rocks & Debris Scattering | Rules for slope, height, damp and distance to paths. Big stones first, then rubble at their feet | Even sprinkling. Check: groups and bare spots are visible from above | no |
| Terrain Blending; Landscape Layers | Props sink into the ground's own color; ground kinds mix by height | Hard line where a rock meets grass. Check: every contact line at knee height | no |

## Building the world
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| World Partition / Streaming; Open World Streaming; Data Layers; Level Instances | Cells load around the player; layers switch states such as before and after the fire; one room reused | Falling through ground that has not loaded. Check: fastest mount, slowest disk | engine |
| Procedural Content Generation (PCG); Spline Tools; Road Generation; Landscape Sculpting | Lines and rules make paths, fences and fields that can be changed later | Roads too steep, fences in the air. Check: same seed gives the same result; walk each road | engine |
| Set Dressing; Clutter / Props; Environmental Storytelling | Things people used, left where they used them | Random mess; the props say nothing. Check: a stranger tells what happened here | part: place actors on a plan |
| Composition; Leading Lines; Value Hierarchy; Silhouette Readability | Lead the eye to one thing. Group light and dark into three values first | Everything equally bright and detailed. Check: blur the picture; the target still leads | part: black shape view, no gray view |
| Color Scripting | One small color strip per scene, side by side, to plan mood over the whole game | Each place is nice alone, all feel alike. Check: lay thumbnails in order | no |
| Scale Reference | A figure, door and step in every blockout | Halls for giants. Check: door 2.0 to 2.2 m beside a 1.8 m figure | part: real units, no figure to add |
