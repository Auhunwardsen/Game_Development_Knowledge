# Animate
1. Write the action as beats with real durations. The action sets the frame count, never the reverse.
2. Pose the body first: feet, pelvis, ribs, then shoulder blade, arm, hand. Get key poses approved.
3. Move weight before a foot lifts or an arm pushes. Keep the body's centre over the feet unless it falls or steps.
4. Start from what pushes. On legs: hips lead, chest follows, then arm, hand, object. Eyes go before the head.
5. **Momentum:** speed carries on. A swing passes its end and is braked; a runner needs steps to stop. In the air only gravity changes the path.
6. **Inertia:** heavier parts start, turn and stop later. Hair, cloth and straps lag, then settle.
7. **Blending:** join clips by matching pose *and* speed, over .15 to .3 s [S], in the same step phase, with planted feet locked. Let urgent moves cut in, and fade out the leftover speed.
8. Move hands, feet and tips on arcs.

## Fails if
- A planted foot slides more than 1 cm.
- Every joint starts or stops on the same frame.
- Speed drops to zero at a key that is not a hold, or jumps between two frames.
- An elbow or knee flips, or a tip's path has a corner that no contact explains.
- A heavy part stops dead, or a clip change pops or slides.
- It looks weightless at full speed from the side.

## In the Studio
- "Cubic Smooth" eases to a stop at **every** key, so a move with keys in the middle stutters. Choose "Flowing" (`spline`). Without it, bake one key per frame with "Linear". [T]
- Captured motion from flat video is a guess at depth. Fix contacts and limits by hand.
