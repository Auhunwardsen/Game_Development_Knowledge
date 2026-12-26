# Fictional fighting choreography
Covers staged, non-contact exchanges between characters for the camera. Primary category: `fictional-fighting-choreography`. Evidence tags: **[T]** tested here, **[D]** documented (linked), **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "staged fight choreography anticipation"`

## Rules and budgets
- Animate both performers together from shared key poses in one scene on one timeline. [D] ([in-betweening study](https://arxiv.org/html/2510.00314v1))
- The reaction starts within 2 frames of the contact beat. [S]
- Keep a 5 to 15 cm gap between bodies and hide it with the camera angle; 0 frames of mesh overlap. [S]
- Hold strong key poses 3 to 8 frames at 60 fps before and after fast moves. [S]
- Reactions travel through the body: head, chest, then hips, 2 to 4 frames apart. [S]
- Vary rhythm: beat spacing changes by at least 30% somewhere in every 4 beats. [S]
- Each exchange ends within 0.3 s of blend of a ready stance, so exchanges chain. [S]
- Planted feet drift under 1 cm and a looped exchange closes within 2 mm for both performers. [T] ([batch 0003](../../training/suite/batches/0003/README.md), single rigs)

## Across engines
- Author both actors relative to one shared origin and store each start offset and facing. Separate origins drift apart on import. [S]
- Forward differs: Godot -Z, Unreal +X (Z up, cm), Unity +Z (left-handed), glTF +Z. A wrong turn or mirror swaps who stands where. [S]
- Start both clips on the same tick and use one time source; independent state machines slip by frames. [S]
- Root motion on two actors accumulates error. Snap to the shared origin at the start of each exchange. [S]
- In Blender, export each armature as its own clip over the same frame range; check FBX root scale 100. [S]

## Common failures
- Reaction looks early or late -> clips trimmed differently -> same frame range and a shared contact marker.
- Arms cross through a torso -> retarget to other proportions -> recheck gaps per character pair.
- Move reads as nothing -> performer between camera and contact -> restage for the chosen view.
- Metronome feel -> equal beats -> add pauses and quick bursts.
- Gap visible on a free camera -> staged for one angle -> limit the camera or close the gap with IK.

## Checks
No exam measures two performers. Tier A checks that cover one rig at a time: `biped/loops_close`, `biped/knees_bend_forward`, `mocap/root_motion_continuous`, `mocap/foot_slide`, `runtime/effect_matches_pose_at_any_speed`.
Grade one rig with `python3 exams/run.py --file KIND FILE BRIEF.json`; review the pair by eye from the game camera and a side view.

## Workflow and links
[Human animation skill](../../skills/human-animation/SKILL.md), [integration contract](../INTEGRATION_CONTRACT.md), [game combat](fictional-game-combat-animation.md), [cameras](lighting-camera-cinematics.md), [emotes](expressive-emotes.md). Needed: both rigs and heights, camera path, contact markers, interruption rule.

## Limits
Safety: visual choreography for games only. No real-world attack or training instructions. Pair spacing, sync and readability are untested here.
