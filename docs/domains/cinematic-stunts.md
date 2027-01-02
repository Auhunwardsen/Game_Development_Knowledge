# Stunt animation
Covers staged vaults, falls, impacts and recoveries for games and cinematics. Primary category: `cinematic-stunts`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "cinematic stunt takeoff landing"`

Bones, IK, blending, retargeting, ragdoll or skinning: [skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md).

## Rules and budgets
- Takeoff, flight and landing form one path of the body center; airborne height fits a parabola with 8.3 to 11.3 m/s2 downward. [T] (exam threshold)
- Flight time matches height: about 0.45 s up and down for a 0.25 m rise, 0.64 s for 0.5 m (t = 2 x sqrt(2h/9.81)). [S]
- Crouch at least 8 cm before takeoff and absorb at least 6 cm on landing. [T] (exam threshold)
- A planted hand or foot drifts under 1 cm while it carries weight; only walking feet were measured. [S]
- Bone lengths stay constant within 1 mm through contact and IK. [S]
- A fall lands in sequence over 3 or more frames (for example hip, back, shoulder), never all at once. [S]
- Recovery is about as long as the fall or longer: find support, lift the chest, then rise. [S]
- Blend from a ragdoll back to animation over 0.2 to 0.4 s from a matched pose, within joint limits. [S]

## Across engines
- Gravity defaults differ in units: 9.8 m/s2 in Godot and about 9.81 in Unity, 980 cm/s2 in Unreal. A clip must match the game's value, not Earth's, if the game changes it. [S]
- For root-driven stunts keep the root path in the clip; for physics-driven ones, export in place and let the capsule fly. Never both. [S]
- Unreal needs a root bone with motion data and root motion enabled per asset. [D] ([root motion](https://dev.epicgames.com/documentation/en-us/unreal-engine/root-motion-in-unreal-engine))
- Ledge height and grab points convert with the axes: Y up (Godot, Unity, glTF), Z up (Unreal). [S]
- glTF keeps meters; after FBX export check the root for scale 100 before trusting distances. [S]

## Common failures
- Floaty jump -> evenly spaced keys in the air -> fit height to gravity.
- Stiff landing -> no knee and hip give -> add the dip and follow-through.
- Character snaps through a ledge -> one clip for all heights -> warp the root to the measured ledge, or pick by height range.
- Ragdoll explodes on blend -> pose starts inside geometry or past limits -> resolve overlap first.
- Camera hides the contact -> staged for one view -> review from 3 views.

## Checks
Tier A: `biped/jump_follows_gravity`, `biped/jump_crouches_first`, `biped/landing_absorbs`, `biped/knees_bend_forward`, `mocap/root_motion_continuous`, `mocap/foot_slide`, `replay/fixed_step_independent`.
Build with `BPY_PYTHON exams/make_animations.py /tmp/stunt/1 1`, grade with `python3 exams/run.py /tmp/stunt animations`. Engine runs: `python3 exams/run.py --tier b`.

- **[T]** Fall in order: feet, knees, hip, side, shoulder, 50 to 90 ms apart, each thump starting with its contact. Landing on one frame gives one hard hit and one sound.

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [locomotion](locomotion-traversal.md), [physics](physics-destruction.md), [cameras](lighting-camera-cinematics.md), [environments](environments-architecture-terrain.md). Needed: support geometry, surface normal, body proxy, game gravity, camera path.

## Limits
Game animation only: it gives no real stunt, injury or force advice. Do not copy a recorded stunt. Vaults, falls and ragdoll recovery have no exam.
