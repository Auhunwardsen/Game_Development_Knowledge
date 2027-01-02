# Look
1. Judge shape in plain grey under one light before painting.
2. Build values first, then colour. Keep painted light and shadow out of base colour for lit materials.
3. Give each material its own roughness, and vary it where hands, dirt and wear would.
4. Use one clear main light, a weaker fill, and a rim only to lift the figure from the background.
5. Start an effect at the exact point that makes it, move it the way the force goes, and end it. Shape carries the meaning; colour supports it.
6. For sprites, keep one pixel size, one palette and nearest filtering. Keep the pivot on the same spot in every frame.

## Fails if
- The character does not stand out in a grey version of the game view.
- Two different materials look the same under a moving light.
- Base colour holds pure black or pure white, or roughness is one flat number.
- An effect floats off its source, hides the action, or flashes more than 3 times in a second.
- Two surfaces flicker where they meet.

## In the Studio
- Real Surfaces casts sun and moon shadows; so do the two strongest flames. Look under Noon, Sunset and Night in Light and lens, and in its Gray view.
- Look at 100% game size, not only zoomed in.
