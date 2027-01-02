# What Creator Studio should learn next
Ranked from the 92 terms marked `no` and 134 marked `part` on 2027-01-02. First come gaps that make work look wrong in the Studio, or hide a fault until the game engine. Nothing here is approved: show a mock-up, get a yes, then build one at a time. Mark an item done here and in the sheet's Studio column.

| # | Add | Why it ranks here | Done when | State |
|---|---|---|---|---|
| 1 | **Light and lens.** Hour of the day (sun height, color, sky), fog, lamps and flames that light their surroundings, exposure, lens length, blur behind the subject, glow, gray view | Every asset is now judged under one fixed photo studio. A flame lights nothing, and a dusk scene gets noon light | One scene shows noon, sunset, rain and night. A flame lights a hand beside it and the light goes when it is hidden. The hero reads in gray in all four | built as a draft, waits for the user's eye. Left: the Lighting tab |
| 2 | **Weather and wear.** Wet, snow, mud, dust, edge wear and moss as sliders on any model | One model gives many looks: after rain, after a fight, old and worn | Snow only on top, mud from below, wear only on edges, and metal darkens less than cloth when wet. Kept after reload and in the .glb | built as a draft, waits for the user's eye. Left: snow does not slide off a moving arm, the .glb shows worn edges only on fine meshes |
| 3 | **Game feel.** Camera shake and follow, push-back, squash, ten hits in a row, each with its own switch | A hit can only be judged together with its camera. Hit stop is there already | Each part can be muted alone. The same result at 30 and 120 fps. Shake goes to zero | mock-up made, waits for a yes |
| 4 | **Game readiness.** Detail levels, triangle and material counts, texture memory, collision shapes | Problems now show up only after import | A model goes out with three detail levels and the outline holds at each switch | open, also in the handoff |
| 5 | **Faces that act.** Brows, lids, lips and gaze as sliders and keys | Only the jaw moves. Strain, pain and fear cannot be shown | Three feelings are named right with the sound off. Shapes survive export | mock-up made, waits for a yes |
| 6 | **Wind, plants and water.** One wind for grass, leaves, cloth and sparks; a simple wave and ripple surface | Places look frozen | One wind setting turns everything. Trunk feet stay still. No wave crest loops over | mock-up made, waits for a yes |
| 7 | **Sound in space.** Left, right and behind, walls, echo by room, steps by ground | Sounds are judged dry and in the middle | Eyes closed, a listener points at the source, and tells cellar from field | mock-up made, waits for a yes |
| 8 | **Breaking.** Cracks, splinters and chips that follow the material | Made by hand for each scene today | Wood splinters, stone chips. No piece moves before the hit frame | mock-up made, waits for a yes |

## Leave to the engine
Bounced light, ray tracing, upscaling, streaming, culling and shader preparation (89 terms marked `engine`). A copy in the Studio would look different from the game and mislead. Judge them in the engine, with the check in each row.

## Found on the way
- The Lighting tab has its own simple picture and does not change the light in the main view. Still to be joined with Light and lens.

## How the mock-ups were made
The Studio's own shader, with its fixed light, sky and surface values swapped in a scratch copy, on the practice archer. Sky, blur and glow were added to the finished picture. They show the look, not the speed.
