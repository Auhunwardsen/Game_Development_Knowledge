# Look-dev proof

`python3 lab/lookdev/proof.py OUT` takes the golden grenade and truck, resolves a request for each with `tools/resolve_spec.py`, bakes new materials with `tools/material_library.py`, grades the results with `exams/grade_lookdev.py` and draws a six-panel sheet with `tools/contact_sheet.py`. It needs Blender 5.3 as a Python module or a program (see `exams/toolbox.py`); without it the script prints SKIPPED and exits 3. `exams/golden` is never changed.

Written to `OUT/grenade` and `OUT/truck`: `request.json`, `resolved_spec.json`, the `.glb`, `T_*_BC`, `T_*_ORM`, `T_*_N` and `T_*_MaskMap` (Unity, linear data) and `report.json`; next to them `sheet_grenade.png` and `sheet_truck.png`.

| Slot | Parts |
|---|---|
| grenade body (painted) | cast body, yellow band |
| grenade fuse (metal) | fuse, lever, pin |
| truck hull (painted) | body panels |
| truck trim (painted) | arches, bumpers, rails, rims, bolts |
| truck tires (tire) | tires and tread |
| truck glass (glass) | windows, lamps |

Yellow band, rims, lamps and dark coated parts keep a color of their own inside their slot. The upper part of each headlight sits behind the grille guard; it is not a texture fault.

Passing means that the numbers in the maps fit the spec. It does not mean that the asset looks good, that wear sits in the right places, or that an engine draws it the same way: look at the sheets, then at the asset in the engine. At 1024 px the truck has 0.8 texels per cm, so its grain is about 6 cm wide; use 2048 px or more for close views.

The last run is kept here: [grenade](sheet_grenade.jpg), [truck](sheet_truck.jpg), `report_grenade.json`, `report_truck.json`.
