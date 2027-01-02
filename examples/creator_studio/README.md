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

## variations
Thirteen moving mock-ups on one shared body: T-shirt, sweatshirt, dress and plate armor; a two-handed sword, a sword with round shield and Tidebreaker, a war pick made from a ship's anchor; heavy, strong, lean and old men; a walking grizzly; a small car on four springs. Each scene carries a `mechanics` list for [the mechanics check](../../tools/check_mechanics.js).

Before the first run:
1. Recorded motion: put these clips of the [CMU Graphics Lab Motion Capture Database](http://mocap.cs.cmu.edu/) (free for all uses) in `mocap/` or in the folder named by `MOCAP`: 02_07, 02_09, 05_02, 07_12, 09_01, 17_05, 17_08, 20_06. BVH copies: `https://raw.githubusercontent.com/una-dinosauria/cmu-mocap/master/data/002/02_07.bvh` and so on.
2. Heads: build the archer above, then `python3 head_kit.py ARCHER.gdk_creator.json` writes `headkit.json`. Do not commit either.

Then `node sword.js`, `node shield.js`, `node tidebreaker.js`, `node bear.js`, `node car.js` (about a minute, the body is a fine grid), or `node clothes.js tee OUT.json heavy 17_08 250 600 '#5b7a4a'`. Pictures and video: `run.js` and `film.sh` in `card_tests/`; `follow` in a shot list moves the camera with the body.

`cloth.js` cuts a garment from the body with a rolled edge and simulates hems and skirts; `mocap.js` puts a recording on the body; `people.js` holds the body types.

Open: the man's face is still the archer's face reshaped, shirts and coats are still reported as loose cloth, cloth shows 2 to 4 cm through the armor plates at the thighs, elbows and knees, the armored hand passes through the hip plate, the dress shows skin at the armhole with the arms up, the shield arm and blade brush the coat in two poses, and one hind foot of the bear slides at 8 cm/s in the first steps. No interior or opening doors in the car.

### People and clothes

`python3 face_kit.py average|heavy|strong|lean|old .` in `variations/` grows a man's head and writes `headkit_NAME.json`, which `heads.js` uses when it is there. No real person is copied. `node clothes.js bare OUT.json heavy` builds a man in trousers and boots, ready to dress. In the Studio: Material, Clothes, pick a garment, set the sliders, `Put it on`. `node dress_in_studio.js OUT_FOLDER SCENE.json '[{"kind":"tunic"}]' '[{"n":"a","f":0,"yaw":0.5}]'` does the same and takes pictures; `SAVE=FILE` keeps the scene.

Shirt hems are moving cloth: thighs and seat push them, raised arms lift them, and a hand presses them in. `Hold hands clear of the clothes` (`creatorScene.clearHands()`) turns the arms out at the shoulder, 7 to 16 degrees here, so hands pass outside the cloth; hands that hold something stay. A top over a tunic or skirt moves with that cloth. Open: the lower edge of a shirt still shows a soft ridge where the moving part begins, one speck of skin can show in the dress during the spin, and `check_360.js` still calls wide cuts a balloon and a sleeve that rests on a jerkin a cut of 2 to 3 cm, so look at its pictures. Box-built starters keep showing corners at the shoulders. The strong man's foot slides in his first frames. On the armor, padding and plate are listed as meant to touch, so judge those by eye.
