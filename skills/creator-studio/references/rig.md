# Rig
1. Put joints at the real centres of rotation, inside the mesh.
2. Point one axis down every bone, the same on both sides.
3. Give arms a clavicle and shoulder blade. Past the first 30 degrees of raising an arm, the blade adds about 1 degree for every 2 at the shoulder. [D] ([rhythm](https://www.physio-pedia.com/Scapulohumeral_Rhythm))
4. Elbows, knees and machine hinges turn one way. Aim them with a pole target; do not rotate them sideways.
5. Turn the palm with the forearm, not the wrist. Spread twist over helpers, such as 25, 50 and 76% of the hand's. [T]
6. Use at most 4 bones per vertex, weights adding to 1, smooth only near joints.

## Human limits in degrees [D] ([ranges](https://clik.dva.gov.au/book/export/html/78034))
| Joint | Range |
|---|---|
| Elbow, knee | 0 to 150, never backward; elbow 155 at full draw |
| Forearm | 80 each way |
| Wrist | 60 back, 70 forward, 20 thumb side, 30 little finger side |
| Shoulder | 150 up, 40 back |
| Neck | 45 bend, 80 turn |
| Ankle | 20 up, 40 down |

For other creatures take limits from film of the nearest animal; for machines, from the part itself.

## Fails if
- Any frame passes a limit.
- Bending an elbow, knee or shoulder to its limit pinches, gaps or thins the limb.
- A bone changes length during a clip.

## In the Studio
- The full check warns about joint limits on every frame.
- On stock T-pose arms the elbow bends on Y; X only spins it.
- One part per bone shows every joint. Use one skinned mesh per limb: `obj.skin = {bones, j, w}`, without `mirrorX`. Look at it in the Skin Weights view.
