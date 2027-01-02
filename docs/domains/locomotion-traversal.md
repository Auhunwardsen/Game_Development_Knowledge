# Locomotion and traversal
Covers walking, running, stopping, turning, jumping, stairs, slopes and climbing. Primary category: `locomotion-traversal`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "locomotion walk run foot planting"`

Bones, IK, blending, retargeting, ragdoll or skinning: [skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md).

## Rules and budgets
- A planted foot drifts under 1 cm at the authored ground speed: play the clip, add speed x time, measure after import. [T] (measured on the lab walk by [lab.gd](../../lab/godot/lab.gd))
- In-place foot speed during contact stays within 6% of the travel speed. [T] (exam threshold)
- Loop seam is under 2 mm between first and last pose, over a whole number of frames per cycle. [T] (measured on the lab walk by [lab.gd](../../lab/godot/lab.gd))
- A walk raises the hips 2 times per cycle by 1 to 6 cm, with 0 airborne frames. [T] (exam threshold)
- Arms oppose legs: hand-to-foot forward correlation under -0.7. [T] (exam threshold)
- A jog has at least 3 airborne frames at 60 fps; sprint ground contact is under 0.75 of jog, with 3 degrees more lean. [T] (exam threshold)
- A jump crouches at least 8 cm, flies at 8.3 to 11.3 m/s2 and dips at least 6 cm on landing. [T] (exam threshold)
- Move jumps with the average of old and new velocity: it lands within 1 mm of exact, while naive 30 Hz steps reached 1.19 m against 1.28 m. [T] ([lab report](../../lab/report_jolt.json))
- Treat height or speed threshold foot contacts as a draft; a learned detector did better. [D] ([UnderPressure](https://arxiv.org/abs/2208.04598))
- Blend walk and run over 0.15 to 0.3 s with both clips at the same cycle phase. [S]
- Set the hips from the lower foot on stairs. Climbing one 15 cm step at a time bends the hip about 30 and the knee 41 degrees; two at a time about 51 and 52 (20 young men, going up only). [D] ([0009](../../training/suite/batches/0009/README.md))
- Scale hip travel by hip height when a clip moves to another body, or planted feet slide. [T] ([0009](../../training/suite/batches/0009/README.md))
- Tilt the foot to a plane fitted through about 15 rays under the sole; one ray at the ankle was right in 1 case of 9 on small bumps. [T] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
- Root motion versus in place is one decision per clip. Moving both the root and the capsule doubles the speed. [S]
- Godot: `AnimationMixer.root_motion_track` names the bone track; code applies the motion to the body. Forward is -Z, while glTF characters face +Z. [S]
- Unreal (cm, Z up, +X): enable root motion on each sequence or montage, set Root Motion Mode, and animate a real root bone. [D] ([root motion](https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine))
- Unity (m, Y up, +Z): check `Apply Root Motion` on the Animator and the clip's bake-into-pose settings. [S]
- BVH has no unit field, so record units and up axis beside the file. FBX often imports 100 times off; glTF is always meters. [S]

## Common failures
- Feet skate -> playback speed differs from ground speed -> scale play rate or stride to speed.
- Hitch once per cycle -> duplicated end frame or fractional cycle -> export N+1 keys for N-frame period and play N.
- Character snaps back each loop -> root motion treated as in place -> extract it or remove root travel.
- Knees pop on stairs -> IK reaches full extension -> lower the pelvis first and keep 1 to 2 degrees of bend.
- Turn slides sideways -> no weight shift -> plant the outside foot and lower before turning.

## Checks
Tier A: `biped/feet_do_not_slide`, `biped/loops_close`, `biped/walk_hips_rise_twice`, `biped/arms_oppose_legs`, `biped/jog_has_flight`, `biped/sprint_shorter_contact_more_lean`, `biped/jump_follows_gravity`, `runtime/feet_stay_planted_in_engine` (under 3 cm), `mocap/loop_closes`, `mocap/root_motion_continuous`, `mocap/foot_slide`.
Build with `BPY_PYTHON exams/make_animations.py /tmp/loco/1 1`, grade with `python3 exams/run.py /tmp/loco animations`. Engine: [run_lab.sh](../../lab/run_lab.sh) or `python3 exams/run.py --tier b`.

- **[T]** Stop clip: travel = speed x speed / (2 x braking) - speed x step time / 2, because the controller slows down before it moves. Without the last part exported clips ended about 5 cm off (`lab/asset_checks.py`).
- **[T]** Crawl: opposite hand and knee move together, so the two supports form a diagonal under the body.
- Climbing: hand and opposite foot as a pair, long arms, push from the legs, about 3 s a rung. People on ladders had three holds only 42 to 77% of the time. [D] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [rigs](creatures-character-rigs.md), [stunts](cinematic-stunts.md), [environments](environments-architecture-terrain.md), [NPC navigation](npc-ai-navigation.md). Needed: requested speed, surface normal, step height, capsule size, leg length.

## Limits
Tested in Godot 4.8 on flat ground only. Stairs, slopes, climbing and turning have no exam. Unreal and Unity are untested.
