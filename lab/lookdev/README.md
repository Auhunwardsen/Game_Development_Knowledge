# Look-dev proof

`python3 lab/lookdev/proof.py OUT` takes the golden grenade and truck, and a copy of the truck shrunk to 15 cm. For each it resolves a request with `tools/resolve_spec.py`, bakes new materials with `tools/material_library.py`, grades the result with `exams/grade_lookdev.py` and draws a sheet with `tools/contact_sheet.py`. It needs Blender 5.3 as a Python module or a program (see `exams/toolbox.py`); without it the script prints SKIPPED and exits 3. `exams/golden` is never changed.

Written to `OUT/grenade`, `OUT/truck` and `OUT/toy`: `request.json`, `resolved_spec.json`, the `.glb`, `T_*_BC`, `T_*_ORM`, `T_*_N` and `T_*_MaskMap` (Unity, linear data) and `report.json`; next to them the sheets.

`proof.py OUT --masks` bakes the truck twelve times at 512 px: each direction of dirt on and off with the same seed, then with the masks turned upside down, sideways and inside out. What a mask adds must follow height, upward faces or cavities; the turned masks must fail. Result: `OUT/masks/masks.json`.

| Slot | Parts |
|---|---|
| grenade body (painted cast iron) | cast body, yellow band |
| grenade fuse (metal) | fuse, lever, pin |
| truck hull (painted) | body panels |
| truck trim (painted) | arches, bumpers, rails, rims, bolts |
| truck tires (tire) | tires and tread |
| truck glass (glass) | windows, lamps |
| toy, all slots (molded plastic) | the same parts in toy colors |

Sizes are meters, not a share of the model. At 2048 px the truck has 1.6 texels per cm, so only layers of 6 cm and wider are in its textures. Scratches, chips, paint grain and worn edges are finer; `scale.detail_handoff` in the report lists them for a tiling detail texture or an edge mask in the engine. The bump has real heights (0.2 mm on 6 cm waves, up to 0.05 mm on the cast skin of the grenade), all starting points. At 1024 px such a flat relief fails `normal_has_detail` on the truck; that is why the truck uses 2048 px.

Yellow band, rims, lamps and dark coated parts keep a color of their own inside their slot. The upper part of each headlight sits behind the grille guard; it is not a texture fault.

Passing means that the numbers in the maps fit the spec. It does not mean that the asset looks good, that wear sits in the right places, or that an engine draws it the same way: look at the sheets, then at the asset in the engine.

The last run is kept here: [grenade](sheet_grenade.jpg), [truck](sheet_truck.jpg), [toy](sheet_toy.jpg), the reports next to them and `report_masks.json`.
