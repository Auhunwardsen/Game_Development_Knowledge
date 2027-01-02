# Picture terms
How to read the columns: [README](README.md). Source: [color grading and the filmic tone curve](https://dev.epicgames.com/documentation/en-us/unreal-engine/color-grading-and-the-filmic-tonemapper-in-unreal-engine).

Order: fix light, then exposure, then tone curve, then color, then lens effects. A later step never repairs an earlier one.

## Tone and color
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| HDR Rendering; Tone Mapping; Filmic Tone Curve; ACES; AgX | Light is computed without a limit, then squeezed into the screen. ACES is punchy and is Unreal's base curve [D]; AgX keeps very bright colors from turning neon | Two curves on top of each other, one in the texture tool and one in the engine. Check: a gray and color chart in both | part: filmic curve that keeps hue under a sky; the studio look keeps its old one |
| Auto-Exposure / Eye Adaptation; EV100 Exposure; Local Exposure | How bright the camera sees. One step is double the light. Local exposure holds sky and cave in one picture | Pumping in a fight; night turned into day. Check: fix it in fights, set a lowest and highest value elsewhere | part: Brightness by hand and by hour; it never adapts alone |
| Color Grading; LUTs; White Balance | Mood, and matching scenes. Grade before the tone curve; a LUT is fixed to one kind of display [D] | Grading hides a light mistake. Check: skin, grass and white still look right | no |

## Lens
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| Physical Camera (Aperture, Shutter, ISO); Cine Camera; Focal Length / Sensor Size | Short lens: wide, near, dramatic. Long lens: flat, calm, good for faces | A face shot at 20 mm looks swollen. Check: portraits at 50 to 100 mm on full frame | part: lens length and aperture; no shutter |
| Depth of Field (DoF); Bokeh | Parts the subject from its surroundings in menus and cutscenes | Blurs what the player must see; halo around hair. Check: off while the player has control | part: sharp at the view center; round blur |
| Motion Blur; Per-Object Motion Blur | Joins fast frames; per object keeps the background sharp | Hides the hit frame, makes some players sick. Check: its own slider down to zero | no |
| Bloom; Lens Flare; Anamorphic Flare | Shows that something is brighter than the screen can | White faces glow. Check: only flames, sun and magic pass the limit | part: Glow slider; no flares |
| Vignette; Film Grain; Chromatic Aberration; Lens Distortion; Sharpening | A light touch of film. Sharpen last | Stacked until text blurs and edges show color. Check: switch off one at a time; interface stays clean | no |
| Camera Shake | Weight of a hit. Short, mostly turning, dies fast | Hides the next warning. Check: slider to zero; no more than the hit deserves | no |

## Clean edges and upscaling
| Terms | For | Goes wrong, and the check | Studio |
|---|---|---|---|
| TAA (Temporal Anti-Aliasing); TSR (Temporal Super Resolution); Temporal Reprojection; Jitter; Motion Vectors | Reuses past frames. Each thing must report its motion | Ghosts behind sprites, leaves and effects that report no motion. Check: fast side step past a fence | engine |
| DLSS; FSR; XeSS; Dynamic Resolution | Draws smaller, rebuilds larger. Set texture detail for the output size | Thin strings and hair flicker. Check: bow string and braid at the lowest setting | engine |
| MSAA; FXAA; SMAA | No past frames, so no ghosts. MSAA smooths mesh edges; the other two smooth the finished picture | FXAA blurs text and pixel art. Check: interface is drawn afterwards | part: the browser's own MSAA |
| Frame Generation | Adds in-between pictures. Motion looks smoother, controls do not get faster | Used to rescue 30 fps in a fight. Check: press-to-reaction time, not fps | engine |
