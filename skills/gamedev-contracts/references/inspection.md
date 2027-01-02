---
name: contract-inspection
description: Inspect a finished model from every side, in every light and at every distance.
---

# Inspection
Finds faults that one view, one light or one distance hides. Use on any model before it is shown. Not for motion: use the motion sheet.

## Inputs
- Exported model, reference pictures
- Game camera distance and field of view

## Steps
1. Run `node tools/check_360.js SCENE OUT_FOLDER`. Add what it may miss: straight down, low angle, and the exact game camera.
2. Look into soles, collars, sleeves and under hems. Inside faces show as stripes.
3. Lay front, side, back and three-quarter views over the reference. Fill one black: it must still be recognizable.
4. View it in grey, then as wireframe, then each texture channel alone.
5. Light it four ways: soft studio, hard sun, dim room, night with a rim light.
6. Move the camera from 1 m to 50 m, or to the game's farthest view. Look for shimmer, popping and lost shape. Detail levels need a gap between the switch-in and switch-out distance, so they do not flicker.
7. Open the UV sets. Same order on every asset: 0 material, 1 lightmap, 2 detail. Move mirrored halves out of the 0 to 1 square before baking normals. [D] ([Autodesk](https://help.autodesk.com/cloudhelp/2017/ENU/MayaLT/files/GUID-A8BE0CCD-C144-4822-853E-EDA45FE392BD.htm))

## Output
Labelled picture sheet and a fault list with the view that shows each.

## Constraints
- A fault seen in only one light or at one distance is still a fault.
- Skip distances the game camera never reaches, and say so.
- A moving part must not carry baked shadow from its neighbour.
