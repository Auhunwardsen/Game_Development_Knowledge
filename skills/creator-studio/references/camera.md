# Camera
1. Decide what the player must see in this moment: the threat, the target, or the result. Frame that and nothing else.
2. Choose one home view where every fighter and warning reads. Always come back to it.
3. Move only for a reason, and start from the action: ease in with the wind-up, arrive by the hit, rest on the result.
4. Keep the horizon level and stay on one side of the action, so left stays left.
5. Follow with damping that does not depend on frame rate: `1 - exp(-speed * time)`. [T]
6. Leave space in the direction of movement or aim.
7. Sell a hit with a short pause of a few frames and a small push along the force. Save the strongest move for the biggest moment.

## Comfort
No whip-pans, forced spins or sudden zooms. Shake is small, short and fades out. Give shake, flashes and motion blur their own sliders down to zero.

## Fails if
- A warning, contact or target is off screen, hidden or behind the interface.
- The camera enters a wall or a body, or a prop crosses the view.
- It is still moving when the player must react.
- It jumps at the start, at the end or on interruption.
- Every attack uses the same move.
- It behaves differently at 30 and 120 fps.
