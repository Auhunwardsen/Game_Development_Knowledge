# Saved workflows

Ways of working that gave a good result, kept so the next agent can repeat them. Read the one that fits before you start.

**Save one only when** a person said the result was good, or it clearly passed both a look by eye and a measured check. Update the recipe that is already here instead of adding a similar one. Each needs: what it is for, steps, settings, proof, limits. Keep it under 250 words, and keep media and private project details out. Basic rules stay in the `creator-studio` skill cards.

## 1. Bright circle check
**For:** finding faults in any model, pose or clip that finished materials, one camera or a measured check hide.

**Steps**
1. Give every mesh one flat, bright color, with touching meshes in strongly contrasting colors. Color the inside of a surface differently, such as black and white stripes.
2. Take pictures in a full circle at rest, at the contact, and at the poses that differ most.
3. Take a second, close circle of each hand, the head, and every place where two parts meet.
4. Look at each picture. Write down each fault with its frame and side.
5. Fix the cause. Where you can, add a measured check so the fault cannot come back unseen.
6. Repeat until a full circle shows nothing new. Then look at the real materials at full speed.

**Settings:** 8 views, 12 for a close look. Run the full check separately, because changed colors can confuse its look test. `node tools/check_360.js SCENE OUT_FOLDER` picks the poses, makes the pictures and reports clipping, bagging cloth and hair that stands up. Run it after every change to body, clothes or motion. `node tools/turnaround.js SCENE OUT.png --frames=0,24 --focus=hand_R` looks close.

**Proof:** it found four faults on a finished archer that 49 checks had passed, inside-out blades on five starter models, and, in rough tests, a bell swinging through its post, hands at the face and a torn armpit. Later it showed a braid standing on end that the new check had passed.

**Limits:** it does not show timing, weight or style.

## 2. Body part matched to photos
**For:** a hand, foot, face or limb that looks lumpy, too long or not joined to the body.

**Steps**
1. Find a photo of the part in a neutral pose, and published body measurements. Turn the sizes into shares of body height or of the part itself.
2. Build the part as one surface, nearly straight and slightly spread. Turn it to its resting pose afterwards.
3. Render it alone, from the photo's side, next to the photo.
4. Measure the same sizes, and how far the skin rises above a straight line over each bone.
5. Fix the biggest difference first, render and measure again. Repeat until no difference stands out.
6. Only then put it back in the scene. Check joint limits, contact and clipping on every frame.
7. Show the old version, the new version and the photo together.

**Settings:** same view, same size and plain light for both pictures. Change one thing per round.

**Proof:** the owner had said a hand had "a bump" and was "kind of long". After this workflow the verdict was "a lot better".

**Limits:** one photo shows one person. Use measured averages for the sizes and the photo for the shape.
