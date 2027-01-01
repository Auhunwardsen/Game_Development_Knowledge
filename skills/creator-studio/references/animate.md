# Animate
For any body. People also need [human motion](human-motion.md).

1. Write the action as beats with real durations. The action sets the frame count, never the reverse.
2. Pose what carries the weight first, then the trunk, then limbs and tips. Get key poses approved.
3. Move weight before a foot lifts or a limb pushes. Keep the body's centre over its support unless it falls or steps.
4. **Momentum:** speed carries on. A swing passes its end and is braked; a runner needs steps to stop. In the air only gravity changes the path.
5. **Inertia:** heavier parts start, turn and stop later. Hair, cloth and straps lag, then settle.
6. **Blending:** join clips by matching pose *and* speed, over .15 to .3 s [S], in the same step phase, with planted feet locked. Let urgent moves cut in, and fade out the leftover speed.
7. Move hands, feet and tips on arcs.

## Fails if
- A planted foot slides more than 1 cm.
- Every joint starts or stops on the same frame.
- Speed drops to zero at a key that is not a hold, or jumps between two frames.
- An elbow or knee flips, or a tip's path has a corner that no contact explains.
- A heavy part stops dead, or a clip change pops or slides.
- It looks weightless at full speed from the side.

## In the Studio
- Use the "Flowing" curve. "Cubic Smooth" stops at **every** key, so moves stutter. [T]
- Use "Weight & Flow" to add momentum and lag, and "Curves" and the spacing trail to find hitches.
- Captured motion from flat video is a guess at depth. Fix contacts and limits by hand.
