# Props and forces
For anything held or moved. To fight with it, add [weapons](weapons.md).

1. Size the prop to the body and the move it must make.
2. Place the grip first, solve the arm to it, then close the fingers. A second hand gets its own grip target.
3. A held object follows the hand. On release it keeps its place and speed for that frame, then physics moves it.
4. Work out speed from force or energy, not from the frames left. If real speed is unreadable, slow time and say so.
5. The body braces before the force, and recoils or settles after.

## By kind
- **Heavy:** hands lead, the heavy end trails, passes its stop, then settles.
- **Thrown or shot:** leaves from the hand or barrel, along the push.
- **Rope, chain, strap:** fixed length, hangs by weight, wraps around the body.
- **Spring or bow:** gives back no more than the pull stored.
- **Magic:** one rule for its force, always kept.

## Bow, a worked example
The pull bends the limbs; both string ends stay tied. The elbow travels back in line with the arrow, bent about 155 degrees at full draw, the bow arm 5 to 10. [D] ([archers measured](https://www.mdpi.com/2076-3417/15/2/879)) Fingers relax, and the string drives the arrow for under 16 ms, one frame at 60 fps. [D] ([measured](https://arxiv.org/pdf/2402.12389)) The bow jumps forward; the string hand goes back past the neck.

## Fails if
- A hand leaves its grip by more than 2 cm, or the object jumps on pickup or release.
- String, chain or rope changes length.
- Unpowered flight does not follow one arc under one gravity.
- Anything passes through the body or cloth.
