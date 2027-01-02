# Anti-clipping: layered characters, weapons, cloth and camera

Preventing mesh intersection and animation interference without touching what already works. Every section is additive: verify first, then layer. Primary categories: `creatures-character-rigs`, `interactive-props`, `physics-destruction`, `lighting-camera-cinematics`. Evidence tags: **[T]** tested here, **[S]** sensible starting point, not checked.

## Look up first
`python3 tools/concepts.py --brief "clothing offset skin weights sockets"` and `--brief "retargeting sockets"`

Bones, IK, blending, retargeting, ragdoll or skinning: [skeletal rigging skill](../../skills/skeletal-rigging/SKILL.md).

## 1. Clothing and character mesh (non-destructive)

**Compatibility check first:** does your base mesh already have the verified 4–8 mm outward offset on cloth that lies on skin, and a bend zone of at least 1.3 × limb radius × bend angle in radians (6 cm radius at 90°: 12 cm)? Check the existing character's material slots and whether the clothing mesh is skinned to the *same* skeleton or a copy. Confirm the skeleton is untouched: one bone axis mirrored left/right, root at the origin.

**Choose the least invasive approach:**
- **Shared skeleton weight transfer (recommended)** — keep the existing rig, add the clothing mesh skinned to the *same* skeleton, copy body weights, offset outward. No re-rig, no animation changes. [T] (`clothing`)
- **Alpha opacity masking** — for hair and straps that would cost too much geometry; add a masked material slot, do not alter the base mesh's existing slots.
- **Modular body swapping** — only for full outfit systems; hides base body parts, needs part-aligned seams.
- **Mutable hidden-skin culling (Unreal 5.5–5.9)** — for layered digital human wardrobes, compile modular garments through built-in `Mutable` (`CustomizableObject`) with `Remove Unseen Mesh Parts` enabled and parametric `ChaosOutfitAsset` resizing to strip occluded skin polygons and merge draw calls non-destructively (see [MetaHuman and digital humans](../METAHUMAN_AND_DIGITAL_HUMANS.md)). [D]

**Additive setup:** duplicate the clothing mesh → skin to the existing skeleton → copy weights from the body → offset 4–8 mm → paint the bend zones wider → add as a new material slot, leave existing slots alone.

**Pitfalls:** deleting the body mesh under cloth (breaks undress/loot states); rebinding the whole character to a "fixed" skeleton (invalidates every existing animation); renumbering bone names (breaks retargeting and scripts).

## 2. Weapon attachment and hand placement

**Compatibility check first:** list your existing sockets (`Weapon_R`, `Weapon_Back`, foregrip) and confirm the inventory script only reads names, not bone indices. Check the weapon mesh's pivot is at the grip, not the center.

**Required:** sockets at the grip and foregrip; the weapon pivot moved to its grip before export [T] (`pivot_on_hinge`, `hand_sockets_on_grip`).

**Additive setup:**
1. Attach to a socket, never to a bone directly, so hand animation keeps driving the pose. [T]
2. Two-handed IK: add an IK node *after* the existing anim graph output, targeted at the foregrip socket — existing clips stay untouched, the IK layer pulls the off-hand on top. Use a short blend-in (0.1–0.2 s) so transitions don't pop.
3. Upper/lower body masks: add a layer *above* the locomotion state machine; lower body keeps playing movement cycles, upper body plays aim/reload. Mask by bone branches, not by per-bone weights.

**Pitfalls:** IK chain that includes the clavicle (fights the shoulder); attachment in the animation graph's root (fights root motion); sockets named per-weapon (inventory scripts then need a lookup table).

## 3. Physics, cloth and world collisions

**Compatibility check first:** dump your current collision channel matrix before adding a channel — an existing hit-detection channel must not change its responses. Check the movement capsule's object channel and what profiles ignore it.

**Additive setup:**
1. New channels only, never edit an existing channel's defaults: `Weapon`, `CharacterCloth`, `Hitbox` as new object channels that ignore the movement capsule and each other.
2. Simplified physics asset for cloth: 2–4 capsules per limb over the body, on the `CharacterCloth` channel, collision *with* cloth only — never on the movement channel, or movement catches on door frames. [S]
3. Foot IK: add after the locomotion root; a two-ray ground probe per foot, blended by surface slope, with the ankle locked to the floor height. Blend out above ~30° slopes so the capsule stays authoritative. [S]

**Pitfalls:** a cloth capsule on the movement channel (character catches on railings); editing an existing profile to add ignores (breaks hit detection elsewhere); foot IK without a blend-out (feet stick to ledges during a jump).

## 4. Camera and environment clipping

**Compatibility check first:** record your current spring-arm length, probe radius and lag values before touching them; every change here is an additive modifier on top.

**Additive setup:**
1. Camera collision probe: keep the existing arm; add a sphere probe on a new `CameraBlocker` channel that ignores pawns and weapons, pulls the camera in only on a hit. [S]
2. Weapon pullback: a procedural blend (0.1–0.15 s in, 0.3 s out) that lowers the weapon or raises it to a shoulder pose when the probe distance drops under ~60 cm. Additive layer in the anim graph; no existing clip is edited.
3. Separate depth pass only if the pullback reads badly: render the weapon after opaque geometry with its own depth range; the last resort, because it breaks lighting consistency.

**Pitfalls:** probe on a channel that includes the pawn (camera jitters in tight corridors); pullback without a blend-out (weapon snaps on turning away from a wall); depth pass with a different exposure (weapon visibly brighter than the scene).

## Common failures (pipeline-wide)
- Cloth pokes through at a deep bend -> bend zone under limit -> widen the offset zone, re-sim, bake. [T]
- Weapon floats after a locomotion blend -> attached to a bone instead of a socket -> move to socket. [T]
- Reload breaks aiming -> reload layer replaces the whole upper body -> use a bone mask that excludes the weapon-aim spine joint.
- Feet sink on stairs -> foot IK sampled once per frame -> sample at the capsule's leading edge too.
- Camera clips through walls -> probe radius too small or wrong channel -> enlarge and re-channel.

## Checks
- `python3 exams/run.py --file cloak CHAR.glb brief.json` for hanging cloth; kind `face_cloth` for a face with cloth, `bend_limb` for bending weights, `locomotion` and `camera_rig` for foot and camera probes. None of them proves how cloth moves.
- Watch in motion from three-quarter view with camera and light variation: numbers alone do not show a poke-through.

## Workflow and links
[Character pipeline](character-pipeline.md) - [creatures and rigs](creatures-character-rigs.md) - [interactive props](interactive-props.md) - [physics and destruction](physics-destruction.md) - [lighting and camera](lighting-camera-cinematics.md) - [integration contract](../INTEGRATION_CONTRACT.md).

## Limits
No live engine run is cited on this page; engine-specific node names are [S] and must be verified in the target engine. Cloth here means skinned or baked cloth; real-time sim budgets are not covered by a recorded check yet.
