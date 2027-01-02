# Game terms
The user's list of 345 game terms, 2027-01-02. Each row says what the term is for, what goes wrong with a check, and whether Creator Studio can show it. Open one sheet, not all six.

| Sheet | Terms |
|---|---|
| [Light](light.md) | light, shadows, occlusion, reflections, ray tracing |
| [Surfaces](surfaces.md) | materials, weather on surfaces, geometry, detail levels |
| [World](world.md) | sky, fog, water, plants, world building |
| [Picture](picture.md) | tone, exposure, lens, color, edge smoothing, upscaling |
| [Motion](motion.md) | characters, effects, physics, game feel, sound |
| [Speed](speed.md) | frame budget, draw calls, memory, shader hitches |

**Studio column.** `yes`: works there now. `part`: a simpler or fixed version; the row says what. `no`: a game maker would expect it there, and it is missing. `engine`: a setting of the game engine, judge it there. The column was read from the code on 2027-01-02; update it in the change that adds the feature. What to build first: [Studio gaps](studio-gaps.md).

**Evidence.** **[D]** is documented in a source linked at the top of the sheet. The rest is working knowledge, a starting point that nobody has measured here. Unreal facts are from the 5.9 pages. For a tested rule run `python3 tools/concepts.py --brief "words"`; that rule wins over a row here.

**Do not** use a term because it is on the list. Each effect costs time and attention: add it when the picture needs it, and look at the picture without it.
