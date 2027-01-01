# Interface, exchange and export
1. Record source, author, licence and date when a file comes in, not later.
2. Apply rotation and scale, name parts plainly, and remove helpers and hidden leftovers.
3. Convert axes, units and normal maps once only. `docs/INTEGRATION_CONTRACT.md` has the table.
4. Lay out the interface by importance. Show focus, pressed, disabled and error states, and never use colour alone.
5. Save, reload and compare before exporting: textures, length, effects and sound must all still be there.
6. Check the exported file in the target engine, not the scene it came from.

## Fails if
- A 1 m cube does not arrive as 1 m, or the front faces the wrong way.
- Parts, clips, frame count or textures differ after reload or import.
- Normal maps look inverted under a moving light.
- Text has contrast under 4.5 to 1, or is cut off when 40% longer.
- It works with the mouse but not with keys or a controller.
- A file has no licence record.

## In the Studio
- "Checks clean" means no measured fault was found. It does not judge style or whether a move is good.
- Report an engine you did not test as not tested.
