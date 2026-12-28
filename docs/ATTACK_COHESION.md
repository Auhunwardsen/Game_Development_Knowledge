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

## Check frame by frame
1. Export the positions for each frame and run `python3 tools/attack_chain.py CLIP.json`. It names the broken link and frame.
2. Make a strip with frames before and after release and contact, at the size the player sees. Mark source, object and target.
3. Look at the strip: can someone who does not know the move point to where it starts, where it leaves, and where it lands?
4. Play it at full speed with sound, then with the camera moving. Repeat at 30 and 120 fps and from the other side.
5. Interrupt it before release, in flight and at contact.

The limits in the tool (3% of body height, 35 ms, 60 degrees) are starting values chosen here, not research results. Passing means the chain is unbroken. It does not mean the move is good.

Related skills: `attachment-points`, `fictional-equip-and-holster`, `windup-and-recovery`, `virtual-effects-synchronization`, `interruption`.
