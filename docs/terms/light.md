# Light terms
How to read the columns: [README](README.md). Sources: [light units](https://dev.epicgames.com/documentation/en-us/unreal-engine/using-physical-lighting-units-in-unreal-engine), [virtual shadow maps](https://dev.epicgames.com/documentation/en-us/unreal-engine/virtual-shadow-maps-in-unreal-engine), [MegaLights](https://dev.epicgames.com/documentation/unreal-engine/megalights-in-unreal-engine).

## Placing light
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Directional Light; Physical Sun & Sky; Time-of-Day Lighting; Kelvin Color Temperature | One sun sets direction, color and mood. Low sun is warm and long-shadowed, noon is white and short, the open sky is blue | Sun color, shadow length and sky disagree. Check: name the hour from the picture alone | yes: Light and lens, Time of day moves sun, color, sky and shadow |
| Point / Spot / Rect / Area Lights; LTC Area Lights; IES Light Profiles; Light Functions / Gobos / Cookies | Local lamps. Larger sources give softer shadows and wider shine; a profile or cookie shapes the beam | Small lights make hard sparkles on smooth floors. Check: the highlight has the shape of the lamp | part: the four strongest lamps light what is near, the two strongest throw shadows; no beam shapes |
| Emissive Lighting; Practical Lights; Motivated Lighting | Every light has a visible cause: a fire, a window, a lamp | A flame that glows but lights nothing. Check: point at the source of each light; hide it and the light must go | part: glowing parts light what is near and go out with the part |
| Three-Point Lighting; Rim Light; Bounce Card / Fill Light | Key shows form, fill opens the dark side, rim parts figure from ground | Rim on everything looks fake. Check: the figure reads in a gray picture | part: key, fill and a fixed soft box |
| Physically Based Light Units (Lux, Lumens, Candela) | Sun in lux, sky in cd/m², lamps in candela or lumens. 1000 cd gives 1000 lux at 1 m [D] | Lamps tuned against a wrong sun must all be redone. Check: set sun and exposure first, then lamps | no |
| Sky Light; Skylight Occlusion; HDRI Environment Lighting; Image-Based Lighting (IBL); Spherical Harmonics (SH) Lighting; Irradiance Volumes; Light Probes | Light from all around, from a picture of the sky or stored points | Shade under a roof is as bright as outside; the sun is in the picture and in a lamp, twice. Check: a gray ball indoors, in shade and in sun | part: the sky lights and reflects; no shade under roofs, no sky photos |
| Bent Normals | The direction a point is least blocked, baked, for better sky light in folds | Stale after a shape change. Check: bake again after each edit | no |

## Bounced light
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Global Illumination (GI); Multi-Bounce Indirect Light; Color Bleeding | Light that bounces, so shade is not black and a red wall tints the floor | Flat even fill instead. Check: the tint is strongest next to the colored wall | no |
| Baked GI; Lightmaps; Light Portals | Stored light for places that never change. Portals help a bake find windows | Moving things do not match; overlapping second UVs smear. Check: walk a character through light and shade | engine |
| Real-time GI; Lumen-style Hybrid GI; Radiance Cache; DDGI (Dynamic Diffuse Global Illumination); Surfel GI; Voxel GI (VXGI); Screen-Space GI (SSGI) | Bounce that follows moving lights. They differ in where light is stored: probes, patches, blocks or the screen | Lags after a sudden change; screen-only kinds lose light at the picture edge. Check: switch a lamp off and count frames until dark; turn the camera | engine |
| Light Leaking Prevention | No light through walls and corners | Walls thinner than the engine's minimum; probes inside walls. Check: bright sun outside, dark closed room, look along each corner | engine |
| Clustered Forward / Deferred Lighting; Tiled Lighting | Sorts lamps by screen block so many can be used. Deferred suits many lights; forward suits VR, glass and MSAA | Large lamp ranges overlap everywhere. Check: the light overlap view | engine |
| Many-Light Sampling; ReSTIR; MegaLights-style Stochastic Lighting | Many shadowed lamps at a nearly fixed cost by picking samples and cleaning the noise | Grain and smear where many strong lamps meet one spot; lamps inside walls waste samples. In 5.9 it needs hardware ray tracing and water is not supported. Check: many lamps on one spot while the camera moves, no grain or trails | engine |

## Shadows
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Shadow Maps; PCF Soft Shadows; Shadow Bias / Slope Bias | The basic cast shadow, a softened edge, and the offset that stops a surface shading itself | Too little bias: stripes. Too much: feet float. Check: low light along a flat floor, then look at the feet | yes, one light |
| PCSS (Percentage-Closer Soft Shadows) | Sharp at the contact, softer with distance | Noise in wide edges. Check: a pole's shadow | no |
| Cascaded Shadow Maps (CSM); Cascade Blending | Several maps, fine near and coarse far | A visible line that moves with the camera. Check: walk forward and watch the ground | engine |
| Virtual Shadow Maps | Very fine shadows that are kept until something moves. Moving lights, wind by vertex offset and non-Nanite meshes force new drawing | Cost jumps in a windy forest. Check: the cached page view; limit wind by distance | engine |
| Contact Shadows; Screen-Space Shadows; Capsule Shadows | Small shadows where things touch, or cheap soft ones under characters | Halo beside the figure, or gaps behind it. Check: crop the feet; ground below is darker than beside | no |
| Distance Field Shadows; Ray-Traced Shadows | Far or physically soft shadows | Bent and animated things are missing in the field. Check: the character has a shadow too | engine |
| Cloud Shadows | Slow patches of shade that give a field scale and life | Too fast, or not matching the sky. Check: clouds and shade move the same way | no |

## Occlusion
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Ambient Occlusion (AO); Baked AO; Distance Field AO; Ray-Traced AO (RTAO) | Darkens corners that see little sky | Used on sunlit faces it looks dirty. Check: only shade gets darker | part: inside each material picture only |
| SSAO; HBAO+; GTAO; Horizon-Based Occlusion | The same, worked out from the screen; the horizon kinds are closer to real | Dark halo around a figure in front of a far wall. Check: a figure against the sky | no |
| Specular Occlusion; Micro-Shadowing | Stops folds and nostrils from shining | Bright edge inside a closed fold. Check: inside of the mouth and collar in a bright room | part: horizon fade only |

## Reflections
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Fresnel; Specular Highlights; Glossy Reflections | Everything reflects more at a glancing angle; roughness spreads the shine | One shine for all materials. Check: turn the light; cloth, skin and metal answer differently | yes |
| Specular Anti-Aliasing | Stops sparkle on fine bumps far away | Crawling white dots. Check: move the camera slowly, 10 m away | yes |
| Reflection Probes; Reflection Captures; Box-Projected / Parallax-Corrected Cubemaps | Stored surroundings, corrected to the room's shape | A probe per building, not per room, puts sky in a cellar. Check: a mirror ball in every room | part: one fixed room |
| Screen-Space Reflections (SSR); Hi-Z SSR; Stochastic SSR | Reflects what is on screen, cheaply | Holes at the edge of the picture. Check: tilt the camera down at a wet floor | engine |
| Planar Reflections | A true mirror for one flat surface, by drawing the scene twice | Used for more than one. Check: frame time with and without | engine |
| Ray-Traced Reflections; Hybrid Reflections (SSR + RT Fallback) | Off-screen things appear too | The simplified ray scene lacks detail. Check: a character next to polished metal | engine |

## Ray and path tracing
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Hardware Ray Tracing; Ray Queries / Inline Ray Tracing; BVH (Bounding Volume Hierarchy); TLAS / BLAS | The graphics card finds what a ray hits, through a tree per mesh (BLAS) inside a tree of the scene (TLAS) | Trees of bending characters and leaves are rebuilt every frame. Check: count animated meshes in the ray scene | engine |
| RT Global Illumination (RTGI); RT Reflections; RT Shadows; RT Translucency; RT Caustics | Choose the one effect the scene lives on, not all | Budget gone with no visible gain. Check: switch each off; if nobody notices, leave it off | engine |
| Path Tracing; Importance Sampling; Blue Noise Sampling | The reference picture. Good sampling aims rays at light; blue noise hides grain | A noisy reference teaches wrong light. Check: two random seeds agree within 3% | engine |
| Denoising; SVGF / Temporal Denoiser; NRD-style Denoising | Cleans few rays by reusing neighbors and past frames | Smear behind moving things, boiling in corners. Check: record motion at full speed, never a still | engine |
