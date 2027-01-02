# Loose parts
For chains, ropes, straps, cloth, capes, hair, fur, bells and anything that hangs.

1. Finish the body first. Loose parts only answer it.
2. Fix where each one is attached, and check that point in every pose.
3. Choose the method: key a hero part, use damped springs on a few bones for small ones, simulate only what needs it.
4. Order: the root follows the body, each next piece starts later, the tip whips, then all settle.
5. Collide with simple capsules on the body, a little larger than the skin.

## By kind
- **Chain, rope:** constant length, slack hangs in a curve, a pull makes it straight. Links turn against each other and never stretch. Wrapped turns lie on the surface, offset by their own thickness.
- **Cloth:** light cloth trails and folds; heavy cloth swings late and stops soon. Tight clothes copy the body's weights, 4 to 8 mm outside the skin. [T]
- **Clothes:** choose type, fit, length and sleeves first. Loose cloth gathers at belt and cuff, never bagging under the arm. Belt and waistband share a bone.
- **Hair, fur:** moves in clumps, stiff at the root, loose at the tip.
- **Hanging weight:** swings as a pendulum. Longer is slower, whatever it weighs. A clapper lags inside its bell.

Spring start: 8 to 16 rad/s, 45 to 70% of critical damping, stepped at 240 Hz or more. [T]

## Fails if
- Anything enters the body, the floor or itself, also in the fastest move.
- A chain changes length, or a wrapped rope cuts into the arm.
- Parts move before the body, in step with it, or keep swinging forever.
- It bursts or jitters at 30 fps, after a teleport, or at a clip change.
