# Hands-on exams
Concepts are checked on finished files, not on descriptions. A maker builds an asset from a random brief. A separate grader opens only the exported file and measures it. Each exam also grades broken twins: copies with one planted fault, which must fail the check meant for that fault.

| Area | What is made | Read from |
|---|---|---|
| Modeling | hinged door, modular wall kit, vase from front and side references with three detail levels | `.glb` |
| Animation | walk, jog, sprint, jump, stand up, look, grab; dog gaits; fish swim; robot arm | `.glb` |
| Audio | impact, footstep takes, looping music, dialogue mix, distance and panning, voice lines | `.wav`, `.srt` |
| Effects and textures | explosion sheet, danger and safe markers, tiling material | `.png` |
| Combined video | walk with footstep sound over a moving floor; warning, blast and delayed sound | pixels and sound of `.mp4` |
| Release pack | a shippable package with textures, sounds, texts and credits | `.zip` |
| Production plan | a table of tasks, people, builds, reserve and cuts | `.csv` |
| Runtime | effect cleanup, effects on animation events, door, wall kit, planted feet | played in Godot |
| Recognition | naming nine movements from video, and from one picture | `.mp4` |

Run all: `lab/run_lab.sh APPS_DIR`, then `exams/run_all.sh APPS_DIR WORK_DIR FIRST_SEED COUNT` with seeds not used before (see training/suite/exams.json).
Grade your own asset: `python3 exams/run.py --file door my_door.glb brief.json`. The grader expects the part names used in `make_models.py`, such as `Door`, `Frame` and `Socket_Hand_Out`; copy the brief layout from that maker.
Recognition: make clips with `make_animations.py OUT SEED good`, then `python3 exams/recognize.py CLIPS --write`. For a blind test use `--blind OUT N`, write answers, then `--score KEY ANSWERS`. Do not open the key first.

`map.json` links each check to concepts. `proves` can make a concept verified; `partly_tests` only records the link. A concept that later fails its exam goes back to draft by itself.

Rules
- When an answer fails, fix the asset or prove the measurement wrong. Do not loosen a limit to get a pass.
- Every new check needs a broken twin before it can prove a concept.
- Look at the pictures too (`preview.py`). The first round passed with a control bone showing through the floor.

Limits: assets are simple and synthetic, made by our own scripts, and the same author wrote makers and graders. Passing shows the technique works to a stated tolerance. It does not show that a player will like the result. Voices are buzz tones, not speech. Recognition covers nine clean, single-character movements. Nothing here has run in Unreal.
