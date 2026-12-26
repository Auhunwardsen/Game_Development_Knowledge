# Shooter asset pack
A rifle, a grenade, a truck and five sounds, built by script to stress the weapon, throwable and vehicle steps. The finished files are in `exams/golden/fps_slice`. The shapes are simple originals: test pieces, not finished art.

```sh
APPS_DIR=~/labapps python3 lab/fps_slice/make_pack.py OUT            # build; add --install to replace the golden files
APPS_DIR=~/labapps python3 exams/grade_fps_slice.py [FOLDER] --tools # grade; --tools also runs Blender, Godot, the glTF validator, FFmpeg and SoX
python3 exams/make_fps_twins.py OUT                                 # 26 broken copies, each must fail the check named for it
```

## Bring it into Godot
Copy the files and `godot/fps_slice_post_import.gd` into the project, choose the script under Import > Import Script for each `.glb`, and import again. In build scripts, delete `.godot` after changing import settings: Godot once kept the old import in our tests. Godot alone draws the collision hulls and all detail levels, and renames and loops clips that end in `Cycle`. Turn on looping for the engine sound in its own import settings.

## Bring it into Unreal
Not run here: `SKIPPED (UE_ROOT not available)`. Expect to
- have the barrel and the truck front on +X, since glTF +Z becomes Unreal +X;
- turn on Flip Green Channel for the normal maps, which are +Y;
- build collision in a Physics Asset: as far as we know, `UCX_` hulls are read for static meshes only;
- check that sockets arrive; if they come in as bones or are dropped, add them by hand from the values in the file.

## Known limits
- The truck has 1.6 px/cm at 2048. Production needs tiling materials or several texture sets.
- The rifle has one magazine bone, so the swap happens while the magazine is out of view.
- Detail levels are rebuilt with fewer sides and parts, not reduced with Decimate; all three share one texture layout.
- Sounds are synthetic. Meters say they are clean, not that they sound convincing.
- One author wrote the maker and the grader; they share no code.
