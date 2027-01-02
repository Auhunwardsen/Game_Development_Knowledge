---
name: rig-cleanup
description: Inspect and repair an imported, generated or automatic rig, such as one from Meshy.
---

# Rig cleanup
Finds and repairs faults in a rig someone or something else made, and learns from it. Use on any downloaded, generated or automatic rig. Not for a rig with approved clips: copy it first.

## Inputs
- `.glb` with skin
- License and source
- Target skeleton and engine

## Steps
1. Run `python3 tools/inspect_rig.py FILE.glb`.
2. Fix in this order: unweighted points, weight sums, influences, root, scale, names, left and right pairs.
3. Re-weight hands, fingers, armpits and clothing helpers by hand. Automatic rigs miss these.
4. Add twist helpers if the forearm pinches.
5. Run the inspector again, then the bend and twist pictures.
6. Compare joint places and weights with your own rig. Record only the lesson and delete the download.

## Output
Inspector result before and after, pictures, one lesson per real difference.

## Constraints
- Meshy rigs only textured two-legged characters with clear limbs, facing +Z, at most 300,000 faces. [D] ([Meshy](https://docs.meshy.ai/en/api/rigging)) Rig creatures by hand.
- Ask before spending credits. Never ship or train on generated models here: reference only.
- A clean inspector result is not a good rig. Look at the bends.
