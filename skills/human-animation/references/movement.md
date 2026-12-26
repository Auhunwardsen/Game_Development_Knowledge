# Movement design

## Physical and perceptual constraints
Use a skeletal hierarchy with stable local transforms and bone lengths. Apply anatomically plausible, character-specific joint range/axes rather than universal hard-coded angles. Balance comes from center-of-mass dynamics relative to support, not from forcing the pelvis directly above feet during all movements. In dynamic gait the COM may move beyond support. Momentum and inertia govern acceleration and recovery; planted contacts should not skate. Character shape, footwear, speed, surface and load change gait. Distinguish intentional stylization from artifacts. 
- Plan root position, orientation, acceleration and support contacts before pose splines. Use smooth derivatives except at physically meaningful impacts.
- Use FK for orientation/expressivity and IK for contact constraints; two-bone IK has a bend-plane/pole ambiguity, so stabilize poles and handle near-full extension.
- Add counterrotation of shoulders/pelvis, elbow flex, hand relaxation and head stabilization with plausible phase offsets and limited amplitude. Avoid identical phase across all joints.
- Layer breathing and weight shifts subtly; do not randomize every frame. Prefer seeded low-frequency coherent variation.
- Gaze can precede head direction, then trunk orientation. Blinks, saccades and gestures depend on context; do not infer personality or emotions from isolated gestures as fact.

## Action breakdowns
Walk: heel/foot contact, weight acceptance, midstance, push-off, swing, next contact. At comfortable speed use overlapping double-support periods; faster gait changes timing. Root moves forward; anchor world foot contact, roll foot heel-to-toe with contact-aware rotation, clear ground during swing. Contralateral arm swing and torso rotation help natural appearance. Walking on slope/stairs requires height and collision queries and different step targets, not just pelvis tilt.
Run: shorter ground contact, possible flight interval, greater limb recovery and impact damping. Preserve forward momentum and acceleration; do not simply accelerate a walk.
Turn/start/stop: anticipate movement with gaze and weight redistribution, pivot around supporting foot, choose steps consistent with target direction; blend trajectory, not only pose.
Idle: distribute weight, occasional posture changes, breathing and subtle gaze. Avoid constant rhythmic swaying or repeated identical fidgets.
Sit/stand: move COM toward support before lift, account for seat height, knee bend, pelvis lowering, contact and hand assistance as appropriate. Keep feet anchored and avoid intersection with seat.
Reach/grasp: identify object transform, wrist orientation, approach and hand pre-shape. Move shoulder/scapula and trunk as reach distance increases. Establish finger contacts, then attach object to hand while preserving world transform. For bimanual action use shared object constraint and separate hand targets; avoid switching ownership mid-frame.
Lift/carry: establish grip before load; coordinate core, hips, knees and arm tension; change speed and recovery based on mass/lever arm. Avoid claiming clinical ergonomics accuracy.
Stumble/recover: perturb root velocity, find reachable recovery foot placement, counterbalance with arms/trunk, settle; transition to ragdoll only when appropriate.
Conversational gesture: plan preparation, stroke (aligned with emphasized meaning/prosody), hold, retraction; permit co-speech beats and pauses, gaze turns, hand asymmetry. Avoid exaggerated gestures on every syllable.
Facial motion: use rig-specific action-unit or blendshape mappings, separate jaw/lips, lids and gaze, preserve asymmetric timing and coarticulation. Use visemes aligned to actual audio if provided. Do not assign one blendshape to one emotion or treat AU scores as a reliable emotional diagnosis.

## Motion synthesis choices
Motion matching: search normalized pose/history/trajectory/contact features, penalize mismatch and rapid switching, blend with inertialization; preserve support. Learned matching can reduce database memory but needs quality data and validation.
Generative motion: condition on intent, trajectory, contact constraints, skeleton and context; generate multiple candidates offline; project contacts and limits, visually select. Verify weight licensing independently.
Physics-based imitation: simulator plus reference poses and velocities; reward tracking, balance, contact, energy and task outcomes; use domain variation, test recovery. A simulated policy is not automatically suitable for real-time game rig deployment.

## Findings added 2026-12-25
- Object handling: plan the body first, then correct hands and fingers onto the object in a second pass.
- Two performers: animate both together from shared key poses.
- Smooth tracks forward and backward in time. One-way smoothing makes contacts late.
- Judge realism with several measures plus viewers; no single number was enough in a 48-person study.
- Sources are in docs/SCIENTIFIC_EVIDENCE.md under Rigging and animation.

## Findings added 2026-12-25, evening
- Carrying a heavy pack at a steady speed leaves step length alone and raises the time with both feet down from about 29 to 38%. One-handed loads add sideways sway (8 and 19 people).
- Aim each eye at the target separately; one shared direction looks past near objects.
- Set the hips from the lower foot on stairs. Climbing one 15 cm step at a time bends the hip about 30 and the knee 41 degrees; two at a time about 51 and 52 (20 young men, going up only).
- Scale hip travel by hip height when a clip moves to another body, or planted feet slide.
