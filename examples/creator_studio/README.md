# Creator Studio practice pieces
Scripts that build practice scenes for `Creator_Studio.html`. They are drafts for testing the Studio and the [skill cards](../../skills/creator-studio/SKILL.md), not finished assets and not part of any game. Built scenes, videos and sounds are not stored here: they are large and the scripts make them again. Write output outside this folder or delete it afterwards.

## archer
A practice archer (v3.6) who lights, draws and shoots a flaming arrow into a tree: 120 fps, 793 frames. Needs Python with numpy and scipy, and takes about a minute.

Run inside `archer/`:
1. Sound: save these three CC0 recordings in one folder as `bow-string-thwang.mp3` ([542559](https://freesound.org/people/matthewHoldenSound/sounds/542559/)), `arrow-impact.mp3` ([205938](https://freesound.org/people/Twisted_Euphoria/sounds/205938/)) and `wood-crack.mp3` ([351422](https://freesound.org/people/Diramus/sounds/351422/)). Then run `python3 mix.py SOUND_FOLDER OUT/mix_v3.wav`.
2. `python3 build.py && python3 build_archer_v3.py scene_base.json OUT/archer.gdk_creator.json`. The sound file must be next to the output.
3. Checks: `check_archer_v3.py SCENE 1`, `shape_check.py SCENE`, `motion.py SCENE`, `node studio_check.js SCENE`, and `node ../../../tools/check_360.js SCENE OUT_FOLDER`.

Other clothes: set `LOOK` before the build, such as `LOOK='{"fit":0.018,"sleeve":"long","hem":-0.125,"pleat":0.9}'` for a loose shirt. `fit` is extra room in meters, `hem` the skirt length below the hips; `sleeve` is none, short or long. A draft: knee and ankle lengths still touch the bow.

Open: the last skill audit had 59 passes, 25 fails and 30 items that need another reviewer. The fails are mostly engine preparation, a mouth that cannot move, and a dark face while aiming. It was not tried in Unreal.

`canon.json` is the generic 468-point face mesh from Google's MediaPipe face landmarker, Apache License 2.0, read out with `canon.py` and resized in `face.py`. License text: https://www.apache.org/licenses/LICENSE-2.0

## card_tests
Rough pieces built from the skill cards: 1 hammer blow, 2 swinging bell, 3 giant's step, 4 change into a wolf, 5 spell cast, 6 materials, 7 export. `lib.js`, `human.js` and `wolf.js` are the shared kit.

Run inside `card_tests/`: `node t2_bell.js` writes `t2.json`. Piece 4 takes about three minutes, the others less than one. `node run.js t2.json SHOTS 960x720 film2.json check` takes pictures and runs the Studio check. `bash film.sh t2.json film2.json t2.mp4` makes a video. Piece 7 exports the hammer scene, after `run.js` has run once: `node t7.js t1.json`.

Open: lumpy glove wrists, inward faces on the right glove and on many stages of the wolf change, and a shirt that cuts 3 cm into the trousers.
