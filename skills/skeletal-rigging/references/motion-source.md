---
name: rig-motion-source
description: Choose keyframes, motion capture, ragdoll or active ragdoll for a movement.
---

# Motion source: keys, capture, physics
Decides where movement comes from. Use before making a clip, a fall or a hit reaction. Not for hanging cloth, hair or chains: see `skills/creator-studio/references/loose-parts.md`.

## Inputs
- Action and its beats
- Consent or license for any recording
- For physics: body shapes, masses, joint limits

## Steps
1. Use **keyframes** for stylized or exact timing: pose the key frames, then shape the in-betweens.
2. Use **motion capture** for natural human movement, from markers, a suit or video. Map it to the skeleton, then repair contacts and limits.
3. Use a **ragdoll** when no clip should lead: falls, impacts, dangling props.
4. Use an **active ragdoll** when the body should keep its pose yet react to hits.
5. In Unreal, start physics at the hit bone, raise its blend weight, return it to 0, then stop simulating. [D] ([Epic](https://dev.epicgames.com/documentation/en-us/unreal-engine/physics-driven-animation-in-unreal-engine))
6. Check the clip against the `animate` card.

## Output
Source per action, recording license, physics blend times, contacts repaired.

## Constraints
- Ragdoll explodes: pose starts inside geometry or past a joint limit. Fix the overlap first.
- Depth from flat video is a guess. Fix contacts by hand.
- Active ragdoll strength and damping: `[TBD]`, tune per character.
