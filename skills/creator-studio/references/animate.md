# Animate
1. Write the action as beats with real durations. Set the frame count from the action, never squeeze the action into a count.
2. Pose the body first: feet, pelvis, ribs, then shoulder blade, arm, hand. Get key poses approved.
3. Move weight before a foot lifts or an arm pushes. The body's centre stays over the feet unless it is falling or stepping.
4. Start from what pushes. On legs: hips lead, chest follows, then arm, hand, object. Eyes go before the head. Parts also stop at different times.
5. Move hands, feet and tips on arcs. Gravity alone moves a body in the air.
6. Let hair, cloth and straps arrive late and settle after the body.

## Fails if
- A planted foot slides more than 1 cm.
- Every joint starts or stops on the same frame.
- Speed drops to zero at a key that is not a hold, or jumps between two frames.
- An elbow or knee flips, or a tip's path has a corner that no contact explains.
- It looks weightless at full speed from the side.

## In the Studio
- "Cubic Smooth" eases to a stop at **every** key, so a move with keys in the middle stutters. Choose "Flowing" (`spline`). Without it, bake one key per frame with "Linear". [T]
- Captured motion from flat video is a guess at depth. Fix contacts and limits by hand.
