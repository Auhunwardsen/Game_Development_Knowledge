# 3D Modeling, Rigging Taxonomy & Multi-Step Choreography

In 3D modeling, rigging, and real-time game engines, character and creature rigs are classified by **limb count, posture, foot mechanics, and deformation topology** rather than species alone—so a stylized upright fox uses a humanoid biped rig, while a realistic dog uses a horizontal quadruped rig.

This page names body plans. How to drive, blend and skin the skeleton: [Skeletal rigging](../skills/skeletal-rigging/SKILL.md).

This reference defines the 3-axis classification built into `tools/gdk_creator.py` (`git gdk creator`) and **GDK Creator Studio**.

## 1. Axis 1 — Classification by Leg & Foot Anatomy (IK/FK & Retargeting)

Even within two-legged models, leg joint arrangement governs how an IK/FK chain bends and whether standard humanoid animations can retarget cleanly without knee/ankle inversion:

| Leg & Foot Anatomy | Kinematic Joint Chain | Ground Contact & IK Solver Rule | Common Use Cases |
| :--- | :--- | :--- | :--- |
| **Plantigrade** | `thigh -> shin -> foot -> toe` | Entire foot (heel to toes) rests flat on the ground; standard 2-bone limb IK (`+Z` knee pole) with heel/ball/toe roll pivot. Direct 1:1 humanoid retargeting. | Humans, apes, upright bears, soldiers, standard game mannequins. |
| **Digitigrade** | `thigh -> shin -> hock -> digit_pad` | Walks on the toes (`digit_pad`) with the anatomical heel (`hock`) elevated high off the ground, creating a "reverse-knee" silhouette. Requires a 3-bone dog-leg/spring IK chain (`+Z` true knee pole, `-Z` elevated hock hinge). | Theropod dinosaurs, birds, werewolves, AT-ST walker mechs, anthropomorphic beasts. |
| **Unguligrade** | `thigh -> shin -> hock -> fetlock -> hoof` | Walks on modified toe/hoof tips with an elevated hock **plus** an explicit `fetlock` suspension pivot joint directly above `hoof` so landing weight compresses the fetlock without sinking the hoof wall into the floor. | Fauns, satyrs, minotaurs, horses, stags, centaurs, hooved humanoids. |

## 2. Axis 2 — Classification by Overall Body Plan (7 Primary Rig Archetypes)

When authoring armatures or configuring auto-riggers (Blender Rigify, Unreal Engine Control Rig / IK Rig, Unity Avatar / Animation Rigging, Godot 4 `Skeleton3D`), models map to seven primary body plans:

| Rig Archetype | GDK Preset(s) | Limb & Spine Setup | Common Use Cases |
| :--- | :--- | :--- | :--- |
| **Humanoid Biped** | `fighter` (28), `digitigrade_biped` (28), `unguligrade_biped` (31), `mage` (29), `boss` (28) | Vertical spine (`pelvis -> spine_1 -> spine_2 -> chest -> neck -> head`), 2 clavicles/arms, 2 legs (plantigrade, digitigrade, or unguligrade), optional cloth/weapon chains. | People, soldiers, stylized/anime heroes, werewolves, minotaurs, upright cartoon animals. |
| **Avian / Winged** | `drake` (30) | 2 digitigrade taloned legs + 2 4-joint folding wings (`wing_sh -> wing_elb -> wing_wr -> wing_tip`) + counterbalance tail. | Birds, harpies, winged gargoyles, wyverns, dragons. |
| **Quadruped** | `wolf` (27) | Horizontal segmented spine, 4 weight-bearing legs (`scapula` forelimbs + digitigrade/unguligrade hindlimbs), neck, jaw, and 3-bone tail. | Dogs, wolves, horses, cats, bears, four-legged monsters. |
| **Multi-Limbed (Hexapod / Octopod)** | `hexapod` (25) | Horizontal segmented thorax/chassis with 6 or 8 radially spaced 3-joint legs (`coxa -> femur -> tibia`) + mandibles or dorsal mount. | Insects, spiders, crabs, clockwork automatons, multi-legged mechs. |
| **Serpentine / Tentacle** | `serpentine` (17) | Long continuous spline-driven spine (`seg_1..seg_10 -> head -> jaw` + `hood_L/R` + `rattle`) with traveling-wave phase propagation and no limbs. | Snakes, cobras, worms, fish, eels, tentacles, sea creatures. |
| **Hybrid / Centauroid** | `centaur` (36) | Humanoid upper torso, clavicles, shield, and weapon arms (`human_waist -> chest -> arms`) fused atop a 4-legged unguligrade equine lower body (`pelvis -> eq_spine -> eq_chest`). | Centaurs, nagas, driders, multi-limbed bosses. |
| **Mechanical / Hard-Surface** | `mech_walker` (22) | Rigid sub-meshes parented directly to single/dual-axis mechanical pivots (`yaw_ring -> turret_pitch -> recoil` barrels + digitigrade walker struts) with zero organic skin squash. | Mechs, androids, turrets, articulated robotics. |

## 3. Axis 3 — Classification by Mesh & Topology Build Style

Beyond skeleton hierarchy, 3D assets are structured by how their geometry is authored and deformed (`--topology-style`):

1. **Base Meshes / Mannequins (`mannequin`)**: Clean, low-to-mid-poly neutral clay bodies with explicit joint spheres in A-pose/T-pose for sculpting baselines, proportion blockouts, silhouette checks, and retargeting tests.
2. **Modular / Swappable Characters (`modular`)**: Split into separate head, torso, limb, armor/clothing, and hand-socket meshes (`weapon_R`, `offhand_L`) sharing one master skeleton so outfits and weapons swap cleanly without non-adjacent sub-mesh clipping.
3. **Subdivision / High-Poly Sculpt (`subdiv_highpoly`)**: Dense smooth quad/lathe tessellation (`2x` radial/axial edge loops and wide bevels) built for cinematic rendering, vertex sculpting, or baking tangent-space normal maps down onto game-ready low-poly meshes.

## 4. Target 3D Software & Engine Rig Mapping

Query exact engine rig rules from the CLI or inspect them live in **GDK Creator Studio -> Validate & Export**:

```sh
git gdk creator --classify humanoid_biped --leg-anatomy digitigrade --topology-style modular --software ue5
git gdk creator --classify hybrid_centauroid --software blender
git gdk creator --scaffold centaur --topology-style modular --out centaur.gdk_creator.json --compact
```

- **Unreal Engine 5.9 (Control Rig & IK Retargeter)**: Use Basic 2-Bone IK on plantigrade bipeds; switch to 3-bone FBIK / Spring-Hock chains for digitigrade and unguligrade legs; split `hybrid_centauroid` via `Layered blend per bone` at `human_waist`; weight `mechanical_hard_surface` parts `1.0` rigidly per pivot bone.
- **Blender 4.x / 5.x (Rigify & Custom Armature)**: Use `limbs.super_limb` (leg) for plantigrade, `limbs.rear_paw` / `limbs.paw` for digitigrade/unguligrade hock elevation, `Spline IK` for `serpentine`, and `Set Parent -> Bone` (with `Ctrl+A` unit scale `[1, 1, 1]`) for hard-surface mechs.
- **Unity (Avatar & Animation Rigging)**: Reserve `Humanoid` Avatar strictly for plantigrade bipeds; use `Generic` Avatar + Animation Rigging `TwoBoneIKConstraint` / `ChainIKConstraint` for digitigrade, unguligrade, avian, quadruped, multi-limbed, serpentine, and centauroid rigs (using an `AvatarMask` at `human_waist` for centaurs).
- **Godot 4.x (`Skeleton3D` & `SkeletonModifier3D`)**: Use `SkeletonProfileHumanoid` for plantigrade bipeds, `TwoBoneIK3D` / `FABRIK` + `SpringBoneSimulator3D` for creatures and cloth/tails, `AnimationTree` `Blend2` bone filtering at `human_waist` for centaurs, and `BoneAttachment3D` for rigid hard-surface pivots.

## 5. Multi-Step Choreographed Animation Sequences

Combat and creature showcase clips in `gdk_creator.py` default to an **84-frame (`3.5s @ 24 FPS`) 5-phase multi-step choreographed sequence** (with **Chain Mode** in the UI to append custom multi-stage combos up to 180 frames):

1. **Phase 1 (`F0..F16`) — Stance & Telegraph**: Weight settle, target lock, and silhouette coil before motion commits.
2. **Phase 2 (`F16..F34`) — Dash & Opener Hit (`Hit #1: F24..F28`)**: Forward advance, quick opener strike/snap, and synced opener Foley cue (`F24`).
3. **Phase 3 (`F34..F56`) — Chamber & Heavy Finisher (`Hit #2: F47..F52`)**: Deep secondary windup/rear-up into full-extension finisher impact (`F47..F52`) with 4-frame hit-stop and primary audio transient (`F47`).
4. **Phase 4 (`F56..F70`) — Recoil & Secondary Settle**: Follow-through deceleration and secondary motion damping across cloth, tails, wings, fetlocks, and recoil barrels (`Cancel Window: F68`).
5. **Phase 5 (`F70..F84`) — Disengage to Seamless Loop**: Weight recovery returning exact root/limb channels to `F0` with `0.000 m` planted foot slip and zero non-adjacent sub-mesh self-penetrations.
