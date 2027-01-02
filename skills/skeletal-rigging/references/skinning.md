---
name: rig-skinning
description: Choose linear or dual quaternion skinning, and keep volume at bends and twists.
---

# Skinning: LBS or DQS
Decides how the mesh follows the bones. Use when binding a mesh or when a limb pinches, thins or bulges. Not for rigid machine parts: bind each to one bone at weight 1.

## Inputs
- Mesh with edge loops at each joint, and its skeleton
- Engine and its influence limit
- Joint limits, from the rig card

## Steps
1. Start with **linear blend skinning (LBS)**: the fast standard, each point follows a weighted average of nearby bones.
2. Block in solid weights, then smooth only near joints.
3. Spread forearm and shoulder twist over helper bones. LBS alone collapses like a candy wrapper.
4. Use **dual quaternion skinning (DQS)** when twist still thins the limb and the engine supports it.
5. Add corrective shapes at elbows, knees and hips if a bend still looks wrong.
6. Judge the exported file in the engine's own method, not the modeling tool's preview.

## Output
Method, helper bones, influences per point, pictures at full bend and full twist.

## Constraints
- At most 4 joints per point (up to 8 only where the engine is shown to keep them), weights adding to 1, no unweighted points.
- DQS cannot scale or shear bones. [D] ([Kavan](https://users.cs.utah.edu/~ladislav/kavan07skinning/kavan07skinning.pdf)) Keep LBS for squash and stretch.
- Unreal: treat DQS as unavailable until tested in the project. Users report it only as a sample deformer, with faults. ([forum](https://forums.unrealengine.com/t/dual-quaternion-support/144831?page=2))
