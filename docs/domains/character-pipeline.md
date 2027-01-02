# Character pipeline: mesh, skeleton, weights, clothing, motion

One page for the whole character process. Bipedal characters, creatures and animals follow the same skeleton pipeline; only topology and gait differ. Every rule cites the verified concept it comes from, so this page never overrides a grader — it shows where each rule applies in the order of work.

Evidence tags: **[T]** = verified concept (tested, status in `training/suite/concepts.json`), **[S]** = sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "skeleton rigging skin weights clothing quadruped"`

Bones, IK, blending, retargeting, ragdoll or skinning: [skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md).

## Rules and budgets
1. **Mesh before skeleton.** Real scale, positive baked transforms, enough edge loops at every bending joint, no tris in deform regions. A skeleton cannot fix a bad mesh. [S]
2. **One uniform skeleton pattern.** One consistent bone axis down every bone, mirrored left and right [T] (`joint-orientation`); a root bone at the origin, scale 1 [T] (`blender-to-unreal-root-scale`); names by side and part (`hand.L`, `hindarm.L`, `paw.L`) so retargeting stays possible [S]. Quadrupeds add a tail chain and a 2–3 bone neck chain for secondary motion. [S]
3. **FK/IK split.** FK for fingers, face and cloth helpers; IK for legs and arms. Bake constraint-driven channels to FK before export; engines move what is keyed. [T] (`fk-and-ik`), [T] (`constraints` concept, draft — the export-bake rule is the actionable part)
4. **Skin weights.** Block in solid, then smooth only near joints [T] (`skin-weights`); at most 4 influences per vertex [S]; review automatic rigs at arms and hands [T]. On quadrupeds blend weights across the spine chain so the torso bends as one body. [S]
5. **Clothing follows the skeleton.** Copy the body weights to cloth that lies on the skin, offset 4–8 mm outward. Bend zone at least 1.3 x limb radius x bend angle in radians (6 cm radius at 90 degrees: 12 cm), or the inside folds through itself. [T] (`clothing`). Simulated cloth must be baked to weights or shape keys before export, or the engine will not move it. [S]
6. **Motion on the same skeleton.** Retarget only between matched rest poses and scale root motion by leg length; check fingers and weight leaks after transfer [T] (`retargeting`). Quadruped gaits switch by speed: walk, trot, gallop have different footfall orders [T] (`quadruped-gait`).
7. **Engine import.** Blender scene unit scale 0.01, model in centimeters, leaf bones off for FBX export [T] (`blender-to-unreal-root-scale`). Verify sockets, scale and bone count in the engine after import. [S]

## Across engines
Units, handedness, axes and the Blender `0.01` FBX scale rule live in the [integration contract](../INTEGRATION_CONTRACT.md#coordinates-units-and-normal-maps). Character-specific runtime carriers differ as follows:

| Carrier | Godot | Unreal | Unity |
|---|---|---|---|
| Root motion | skeleton root node | root bone (enable per clip) | root transform |
| Cloth | baked to mesh or bone weights | Chaos cloth / Mutable or skinned cloth | skinned cloth or baked |

## Common failures
- Shoulder collapses when the arm raises -> not enough loops at the joint -> add loops before rigging.
- Cloth pokes through the leg at a deep bend -> bend zone under the 1.3 x radius limit -> widen the offset zone or re-sim.
- Character drifts from its animation -> rest poses or root scale differ -> fix rest pose, scale root by leg length.
- Animal walks with a humanoid gait -> humanoid retarget applied -> use a quadruped rig and gait clips.
- Clothes stay still while the body moves -> cloth weights not copied from the body -> copy body weights, offset outward.

## Checks
- Tier A: `python3 exams/run.py --file shape_craft MODEL.glb brief.json` for the mesh; kinds `skin_loop` and `bend_limb` for weights, `face_cloth`, `hair_cards` and `cloak` for the character; `python3 exams/run.py --tier a` for the suite.
- Look at a rendered picture of the posed character; numbers alone do not show a broken deform. Watch it from the front, the side and three-quarter view.

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md) - [MetaHuman and digital humans](../METAHUMAN_AND_DIGITAL_HUMANS.md) - [creatures and rigs](creatures-character-rigs.md) - [locomotion](locomotion-traversal.md) - [everyday motion](everyday-human-motion.md) - [cinematic stunts](cinematic-stunts.md) - [integration contract](../INTEGRATION_CONTRACT.md).

## Limits
Cloth here means skinned or baked cloth following the skeleton; real-time cloth simulation budgets are not covered by a recorded check yet. No live Unreal or Unity retarget run is cited on this page; engine rows are [S].
