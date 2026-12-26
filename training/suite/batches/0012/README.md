# Batch 0012: cloud 3D sprint 1 (2026-12-26)
Requested by the user: four areas, only programs that run on a small machine without a graphics card, no lesson sweeps.

- **15 drafts became verified skills; an independent check later sent 5 back** (state variants, attachment points, joint limits, root motion, terrain seams), because their drills could not fail. Mesh and export: state variants, attachment points, Blender export scale, format validation. Rigging and motion: joint limits, root motion, capture cleanup, feet on slopes. Engine rules: Godot names, Godot import check, import settings, Blender FBX scale. Budgets: foliage tiles, terrain seams, performance regression.
- **New exam `mesh3d`:** 9 checks (UV overlap, gap and density; skin binding and loop seam; Godot names and applied scale; LOD switch error and triangle saving) with 20 broken twins, at least one obvious and one subtle for each check.
- **8 real-program checks** with Blender, Godot and the glTF validator.
- **9 new drills**, 140 in total; 5 were removed again in batch 0013.
- **Round, seeds 921-928:** 187 checks, 1,496 of 1,496 passed, 1,800 of 1,800 broken twins caught.

## What was learned
- The glTF validator reports 0 errors for a model in centimeters, inside out, with collapsed UVs or with a hole.
- Godot 4.8 `--import` returns exit code 0 with a broken file.
- Blender's default FBX export gives the armature scale 100.
- Godot draws `UCX_` meshes as normal ones.

## Corrected on the way
- Capture cleanup: the first drill put the marker gap over a landing and failed in 41 of 1,500 cases. The rule now says such a gap cannot be filled by a curve.
- Feet on slopes: bumps of 5 mm went over 5 degrees in 3 of 1,500 cases. The rule now covers bumps up to 4 mm.
- Foliage: near the field's edge almost nothing is in view, so the limit there is a tenth of the field.
- Two of our own measurements were wrong first: a looping clip wraps its last frame to the first, and Godot misses a settings change within the same second.

## Limits
Drills are small simulations. Unreal was not run, so the FBX rule covers the file only. No draw calls were measured on a graphics card.
