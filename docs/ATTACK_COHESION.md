# Attack and ability cohesion
One attack is one chain: it starts somewhere on the character, travels, lands and ends. The player should be able to follow it through every frame. Each link below can be right by itself while the chain is broken, so check the chain, not the parts. This applies to blades, thrown and returning weapons, projectiles, beams, summons, touch and area effects.

## Decide before animating
Write one line per link. A link without an answer is not ready to animate.

| Link | Decide | Must be true in the frames |
|---|---|---|
| 1 Origin | Which exact point: palm, fingertips, mouth, staff tip, back, ground under the foot? Why there, for this character? | The first visible frame touches that point |
| 2 Grip or draw | Where does the weapon rest, which hand takes it, what gathers in the hand? | The weapon stays in the hand; on a hand change it keeps its place in the world for that frame |
| 3 Release | On which frame does it leave, and what does the body do to send it? | It leaves from the hand on that frame, along the way the hand moves; an ability shows its push too |
| 4 Path | Straight, arc, homing, sweep, beam? How fast? | No jumps, gaps or passing through the character; the trail follows the object |
| 5 Contact | Which point touches which part of the target, on which frame? | Object and target meet on the frame where the hit counts; the target reacts away from the hit |
| 6 Return | Back to the hand, used up, or left lying? How does the body come to rest? | The end is visible, and the next move starts from this pose |
| 7 Timing | Which event drives effect, sound, camera and damage? | Each is within 35 ms of its event, and damage is never before contact |

- Aim from the camera if the game needs it, but start the visible path at the character's own point and let the two meet at the target.
- A pause on contact holds character, weapon, effect and target together, and sound keeps running.
- If the move is interrupted, every link still gets an end: weapon back or dropped, effects and loops stopped.
- Several hits: one contact and one set of cues for each. Check each hit as its own clip.
- Mirrored characters: check both directions, because sockets and sprite offsets often work in only one.
- A flat sprite has no bones. Store the source point and the grip by hand for each frame.

## Check frame by frame (Multi-Archetype & Multi-Style Forensics)
1. Start from a solved physics scaffold rather than hand-typed spline guesses: `git gdk forensics --scaffold melee_coupled|projectile_spawn|ability_aoe_beam|dash_transform --motion-style grounded_heavy|stepped_hd2d_anime|arcade_snappy|floating_zero_g --out CLIP.json --compact`.
2. Export frame sockets, capsules, feet, center of mass, and optional Blender `blender_bvh_probe()` deformed-mesh overlaps, then run `git gdk forensics CLIP.json --html CLIP_scrubber.html --compact` (or `python3 tools/attack_chain.py CLIP.json` for legacy single-chain melee). Add `--autofix FIXED.json` to repair mechanical grip, foot-slip, ballistic-float, emitter-clearance, and post-hit freeze bugs automatically, and inspect every finding's `fix_recipe`.
3. Verify visual readability and 3D mesh hygiene in one pass with `git gdk preflight --name Move --out-dir proofs --render hero.png --glb hero.glb --frames-dir frames --clip CLIP.json --compact`.
4. Look at the numbered contact sheet and 4-panel silhouette proof: can someone who does not know the move point to where it starts, where it leaves, and where it lands from pure silhouette and accent?
5. Play it at full speed with sound, then with the camera moving. Repeat at 30 and 120 fps and from the other side, and verify `cancel_trace` cleans up hitboxes and loops within 1 frame of interruption.

## The body must obey collision, gravity and weight
The seven links can all hold while the move still looks wrong: a blade cuts through the hip, a foot slides, a leap floats, a heavy sword stops like paper. So the tool checks the body too. Without the data it says `NOT CHECKED` and the move is not finished.

| Check | Fails when | Where the limit comes from |
|---|---|---|
| Solid | The held weapon, a body part, cloth, hair, the target or the floor go more than 1% of body height into each other. Every loose thing must be named, or the check does not count. The blade entering the target is allowed | Starting value. Viewers miss some shallow, short overlaps, more so between moving people ([164 people](https://stuvel.eu/files/publication/CAV1728-Perception_of_collisions_between_virtual_characters.pdf)), but a weapon crossing its own body is on screen in every use |
| Footing | A planted foot slides more than 1 cm, or leaves the floor by more than 2 cm | The same 1 cm as the other motion checks. People saw sliding of 2.1 cm, less in some views ([footskate study](https://mprazak.info/assets/sca2011.pdf)) |
| Balance | The center of mass, moved ahead by its speed, stays outside the feet for over half a second or at the end | Balance rule from `cinematic-stunts/balance`; the half second is a starting value |
| Gravity | In the air the body falls more than 25% faster or slower than the set gravity, or it is thrown up or down with over 4 g, with a foot down or not | People notice wrong gravity more on a person than on a ball, and too little more than too much ([41 people](https://www.cs.cmu.edu/~psar/papers/eg08.pdf)); 25% and 4 g are starting values |
| Weight | The weapon turns faster than a strong person could swing it, starts or stops at once, freezes for over 0.15 s after the hit, or still swings on the last frame | Swing speed falls with inertia to the power of about 0.25 to 0.28, measured on bats, rods and clubs ([Cross and Nathan](https://baseball.physics.illinois.edu/jwuk_jst_88_web.pdf)). The ceiling comes from strong baseball batters. The freeze limit leaves room for a hit pause |
| Reaction | The target moves at under half the speed the hit should give it, or under 1% of body height | Momentum of a rod hitting a free mass; the half is a starting value. If the target is too heavy to move, ring, flash or dent it instead and say so |

A style may bend these on purpose: set `gravity` or `strength` in the clip and say why in the design. Never widen them to make a bad move pass.

What the numbers cannot see, so look for it frame by frame:
- The legs and hips start the swing, the arms follow, and the tip comes last. A heavy blade trails the hands while speeding up.
- A heavy weapon takes longer to recover than to strike, passes its end point a little and then settles.
- The hit changes the motion: the weapon slows, bounces or drags, and the body feels it.
- Cloth, hair and straps arrive late and settle after the body.
- Compare with filmed reference of a person swinging something of that weight and length. Film it yourself if nothing fits.

**A pass is not approval.** It means these faults were not found. Whether the move has a theme, fits the character and looks good is judged by a person, against the approved style guide.

Limits without a source (3% of body height, 35 ms, 60 degrees) are starting values chosen here. The weapon must touch on a drawn frame, so make the lead-in a whole number of frames.

Related skills: `attachment-points`, `fictional-equip-and-holster`, `windup-and-recovery`, `virtual-effects-synchronization`, `interruption`.
