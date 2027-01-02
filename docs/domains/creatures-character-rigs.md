# Creatures and character rigs
Covers skeletons, skin weights, creature morphology and rig export. Primary category: `creatures-character-rigs`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "creature quadruped rig skin weights"`

## Rules and budgets
- At most 4 influences per vertex, weights summing to 1.0, and 0 unweighted vertices. [T] ([export report](../../lab/godot/assets/blender_report.json))
- A looping clip closes under 2 mm. [T] (measured on the lab walk by [lab.gd](../../lab/godot/lab.gd))
- Skinned meshes are closed (0 open edges) with applied scale of 1.0 on every axis. [T] ([batch 0003](../../training/suite/batches/0003/README.md))
- A prototype biped uses 20 to 60 bones; add fingers and face bones only if a shot shows them. [S]
- Keep elbow flexion within 0 to 145 degrees and knee flexion within 0 to 150 degrees; hinge joints turn about 1 axis. [S]
- No single forearm joint takes more than 90 degrees of twist: matrix blending thins the limb, so split twist over 1 to 2 helper bones or blend rotations. [T] ([batch 0006](../../training/suite/batches/0006/README.md), small simulation)
- Add corrective shapes first at elbows, knees and hips (3 joint types). [D] ([Neural Blend Shapes](https://ar5iv.labs.arxiv.org/html/2105.02451))
- Check 100% of fingers and clothing helpers by hand after automatic rigging. [D] ([RigNet](https://arxiv.org/html/2005.00559v2))
- A quadruped walk lands LH, LF, RH, RF with starts over 0.15 cycle apart; a trot lands diagonal pairs within 6% of the cycle. [T] (exam thresholds)
- A swimmer's tail swings at least 2 times as far as its head, with later segments lagging. [T] (exam thresholds)
- In Unreal, IK solvers run in list order: limbs last, and every goal must be connected to a solver. [D] ([0009](../../training/suite/batches/0009/README.md))
- Put joint limits inside the solver; limits applied afterwards failed in about half the cases. [S] ([0012](../../training/suite/batches/0012/README.md))

## Across engines
| Topic | Godot | Unreal | Unity |
| --- | --- | --- | --- |
| Space | right-handed, Y up, m, forward -Z | left-handed, Z up, cm, forward +X | left-handed, Y up, m, forward +Z |
| Character file | glTF (.glb) | FBX (glTF via Interchange) | FBX |

- glTF characters face +Z, so in Godot they look 180 degrees away from node forward (-Z). Fix once, at the model child node. [S]
- Blender to Unreal can add a root bone at scale 100. One report fixed it by exporting centimeters and naming the armature `Armature`. [D] ([forum report](https://forums.unrealengine.com/t/blender-to-ue-5-8-extra-root-bone-at-scale-100-is-renaming-the-armature-enough/2886290.md))
- Unreal 5.8's glTF importer was reported to keep only 4 influences and drop the `JOINTS_1` set. [D] ([forum report](https://forums.unrealengine.com/t/interchange-gltf-importer-truncates-skeletal-mesh-bone-influences-to-4-per-vertex/2745391.md), unresolved there; not checked in 5.9)
- Blender bone roll sets each bone's side axes. Fix roll before animating, or copied rotations bend limbs sideways elsewhere. [S]

## Common failures
- Limb collapses into a candy wrapper -> all twist on one joint -> twist bones.
- Character is 100 times too big or small -> meters and centimeters mixed -> apply scale, reimport, measure height.
- One knee bends backward or sideways -> mirrored bone roll or no pole target -> recalculate roll, mirror-test both sides.
- Vertices left at the origin -> zero weights -> run the weight gate before export.
- Skin follows the root control -> control bone marked deforming -> turn deform off.
- Retargeted feet float -> leg length differs -> scale root height by leg length, redo foot IK.

## Checks
Tier A: `biped/control_bones_hidden`, `biped/left_right_axes_match`, `biped/knees_bend_forward`, `quadruped/walk_footfall_order`, `quadruped/trot_uses_diagonal_pairs`, `swimmer/tail_swings_more_than_head`, `swimmer/wave_travels_to_tail`, `robot/one_axis_per_joint`, `mocap/hierarchy_complete`.
Build with `BPY_PYTHON exams/make_animations.py /tmp/rig/1 1`, grade with `python3 exams/run.py /tmp/rig animations`. Engine runs: `python3 exams/run.py --tier b`. The lab is [run_lab.sh](../../lab/run_lab.sh).

- When cutting face shapes, keep open mouth, closed eyes and smile longest; below 20% strength almost none is seen (140 viewers, still pictures). [D] ([0015](../../training/suite/batches/0015/README.md))
- Fold wings to about half the span on the way up; a stiff wing leaves no lift. Hovering hummingbirds are the exception. [T] ([0015](../../training/suite/batches/0015/README.md))
- Hair: one groom, strands near, cards farther, mesh last. Store strands in random order so a farther level is the first part of the list. [T, simulated; talk] ([0016](../../training/suite/batches/0016/README.md))

## Workflow and links
[Skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md), [human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [everyday motion](everyday-human-motion.md), [locomotion](locomotion-traversal.md). Hand other areas: bone names and rest pose, height in meters, socket names, collision proxy and contact labels.

## Limits
Weight gate and imports were tested in Godot 4.8 only. Joint ranges are starting points, not measured anatomy. No protected character likenesses or copied proprietary models.
