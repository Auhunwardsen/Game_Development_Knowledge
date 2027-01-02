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

## 3. Film first, then measured motion
**For:** anything that moves or works: a person, an animal, a weapon, a vehicle.

**Steps**
1. Find two or three films of the real thing with a plain side view. Skip AI-made slow motion.
2. Look at about twenty moments in order. Write down what starts first, what trails, what touches, how long each part takes, and the range of speeds. Keep the notes and the link, never the pictures.
3. For people, drive the body with a free recording, such as the CMU motion capture database. Scale it to the leg length, and plant the feet again.
4. Simulate what hangs or rolls: cloth, chains, springs. Do not key it by hand.
5. Write each note as a rule under `mechanics` and run `node tools/check_mechanics.js SCENE`.
6. Run the bright circle check. Look at the whole sheet, also when the check passes.

**Settings:** solve cloth 6 and springs 40 times per frame at 60 fps.

**Proof:** on thirteen mock-ups the rules found a car whose inner and outer wheels were swapped, a hand 5 cm off the grip and sliding hind feet, none of them noticed by eye. The circle sheet found torn sleeves and a coat that stayed up after a crouch.

**Limits:** recorded wrists and fingers are poor; set grips separately. A recording fits people of a similar build best.

## 4. Dress a figure by measuring it
**For:** clothes on any two-legged body, in layers, without hand fitting.

**Steps**
1. Finish body and motion first. Arms in the rest pose stand away from the sides.
2. Studio, Material, Clothes: inner layer first, then the next. Each is cut to what is already worn.
3. Set fit, length, sleeve, neckline and flare by the kind of garment. Loose work clothes need more fit than a vest.
4. After every change of the motion press `Swing again`, or skirts and hems keep the old swing.
5. Test four poses: widest step, arms overhead, a full spin, deepest bend. Use the heaviest body too.
6. Run the bright circle check and look at each fault picture.

**Settings:** fit .8 cm for a vest, 1.6 for a shirt, 2 for leather.

**Proof:** nine garments on six bodies, seen from eight sides. It found a skirt thrown over the waist, trouser legs grown together, hips pushed out like a shelf, and a weave that repeated as a visible check.

**Limits:** two-legged figures only. Only skirts and the hem of a shirt swing. Put all clothes on first, then press `Hold hands clear of the clothes`.
