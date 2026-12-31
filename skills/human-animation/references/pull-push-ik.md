# Full-skeleton IK/FK pull and push chains

**Principal Technical Animator and Rigging Architect** is a specialty of human-animation. Use this contract for reach, ledges, two-hand grips, recoil, slopes, crouching and impacts. Return the five sections below for the actual rig. Parameters are starting values. Do not claim a production result from a math fixture.

**Project intake before edits**

| Required input | Record |
|---|---|
| Engine or DCC | Actual tool, version, available native solvers, frame rate, units, axes and target hardware |
| Skeleton | Standard or custom, root motion owner, pelvis, ordered spine and clavicle names, limb segments, local bend and twist axes, twist children, sockets, scale and joint limits |
| Primary use cases | Which contacts are fixed, which follow an object, priority during conflicts, release events and allowed error |
| Existing setup | Graph order, locomotion, montages, retargeting, existing IK, recoil, physics, contact curves and evaluation space |

Use known project facts. Ask for missing inputs together. Stop before rig edits if any required mapping is uncertain. Work on a reversible layer or duplicate graph. Preserve originals, skeleton hierarchy, joint orientation, rest pose, skinning and clips. Never reparent or rewrite a working blueprint. Measure the bypass pose first. If IK is already baked into the only available pose, request a pre-IK tap or a clean FK source.

## 1. Rig evaluation pipeline

1. Evaluate locomotion, retargeting, authored additives and montages once. Cache FK local and component transforms **F**, component-to-world **C**, root frame **R**, segment lengths, curves, stable external targets and root motion. Use transforms at the same evaluation time. A master layer weight of zero returns F exactly.
2. Capture rising-edge contacts from F before applying offsets. Transform all goals into the current solve frame. Compute compression and reach requests from F plus explicit input offsets. Carry forward only lock transforms, curve state, filter state and previous root-local bend directions. Never cache solved deform transforms as next frame's input.
3. Apply the bounded core push to the pelvis control once. Keep root motion untouched. Solve shared pull together for all limbs with the pelvis as the body root. Pin mandatory contacts ahead of optional reaches. Allocate trunk and clavicle rotation without changing local bone translations.
4. Finalize each active limb once with a nonstretch two-bone solve from the corrected shoulder or hip. Use a single final orientation owner for each contact. Where a native body solver also moves limbs, use its result as an intermediate pose, then replace only the residual limb error. Do not add its entire correction twice.
5. Apply twist and skin correctives, then cloth, prop and other secondary physics. Keep rigid grip targets upstream of all simulated motion. A simulated prop cannot drive the same hand that drives the prop. Return local rotation deltas relative to F, or blend the complete corrected pose once. Never add absolute transforms as deltas.

**Native graph choices** — implement only the confirmed target. Verify node and property names against the installed version. These are integration recipes, not tested engine assets.

- **Unreal 5 Control Rig.** In a duplicate AnimGraph use Save Cached Pose before the procedural branch, Use Cached Pose → Control Rig → existing secondary pass → Output Pose. In Forward Solve read Current Global transforms before any Set Transform, cache them in variables, and convert external world targets with From World. Rig global is component space. Set Transform on pelvis with Propagate to Children. Use Full Body IK with pelvis root, Start Solve from Input Pose enabled, Root Behavior Free, no stretch, 8 initial iterations, hands and feet as effectors. Set Pull Chain Alpha to zero when explicit body goals provide pull. Feed trunk goals as preferred input rotations and constrain pelvis motion. Use Basic IK per active limb with mapped primary and secondary axes and pole location. Restore contact rotations and distribute twist last. Use the engine's own FullBodyIK plugin if available. If absent, use the bounded rotation approach below. Convert meters to centimeters once at the boundary.
- **Unity Animation Rigging.** Animator → RigBuilder layers ordered core Multi-Position Constraint (maintain offset), sequential Multi-Aim Constraints on spine and clavicles with mapped axes, Two Bone IK Constraints with Target and Hint, Twist Correction, then secondary dynamics. Use a preceding animation job to snapshot the input stream and compute controls in the same evaluation. Avoid reading last frame's Animator bones in Update. If constraining a moving prop, evaluate the independent prop driver first. Leave scale unchanged.
- **Godot 4 with SkeletonModifier3D.** After AnimationTree, use one modifier on Skeleton3D. In its modification callback cache get_bone_global_pose values, convert world goals with the skeleton's affine inverse, solve body and limbs in memory, then write parent-relative pose rotations and pelvis position. Apply modifier influence only once. Put secondary modifiers later in child order. For versions lacking this API confirm an equivalent post-animation hook before editing.
- **Blender.** In a duplicate rig use separate input and solver armatures with matching rest transforms. Read the evaluated input rig only. On solver controls apply pelvis location, ordered trunk aims and clavicle aims. Use IK constraints with Chain Length 2, Stretch off, explicit Pole Target and calibrated Pole Angle. Follow with end Copy Rotation and local twist controls on a separate output layer. Use independent targets outside the solved hierarchy. Blender may evaluate IK after ordinary constraints, so keep output twist on the downstream rig. Never drive the input rig from the solver.
- **Custom or unavailable native FBIK.** Use the numerical steps below and a single forward pass through the trunk. Apply the incremental goal at each parent by rotating its child vector toward the displaced child position using shortest-arc FromTo, clamp in the authored joint frame and propagate once. Translate only the pelvis. Use at most two bounded refinement passes inside one evaluation against immutable goals. No graph feedback.

## 2. Pull chain — effector to core

For each arm use shoulder, elbow and wrist pivots. For each leg use hip, knee and ankle. Convert socket targets to joint targets by removing the constant joint-to-socket offset first. Ignore intermediate twist helpers when measuring pivot distances. Use a rigid frame and one unit system. Reject zero-length segments and resolve nonuniform scale before solving.

Let a and b be cached segment lengths, L = a + b, B the cached base, P the requested push and T the target. Define smooth(u) = t²(3−2t), t = clamp(u,0,1).

```text
v = T − (B + P)
d = length(v)
r = d / L
activation = smooth((r − 0.85) / 0.10)
D = alpha × activation × clamp(d − 0.85 L, 0, 0.20 L) × safeUnit(v)
```

Use zero for safeUnit(0). The request starts at 85% and reaches full activation at 95%. Average nonzero requests for the pelvis, and arm requests separately for the trunk. Opposing requests cancel shared motion. Keep each clavicle's own request. Never sum two identical reaches into double travel. Legs recruit the pelvis only. Stable feet outrank optional hand reaches. Clamp the combined pelvis offset to the feasible contact region described below.

| Control | Incremental pull share | Rotation resistance 0–1 | Relative mass m | Frequency ω per second | Damping c |
|---|---:|---:|---:|---:|---:|
| Pelvis | 0.15 | 0.85 | 8 | 12 | 192 |
| Lower spine | 0.15 | 0.70 | 4 | 15 | 120 |
| Chest | 0.30 | 0.50 | 3 | 18 | 108 |
| Clavicle per side | 0.40 | 0.25 | 1 | 22 | 44 |
| Upper arm or thigh | 0 | 0.15 | 2 | 24 | 96 |
| Forearm or shin | 0 | 0.05 | 1 | 26 | 52 |

The shares describe incremental target displacement, never bone scaling. Split the spine shares across available joints by rest length. With no clavicle, assign its share to the chest only within approved limits. Start with extra lumbar rotation capped at 6°, chest at 12°, clavicle at 18°, pelvis translation at 8% of leg length for pull. Respect tighter rig limits. Resistance is a normalized stiffness suggestion for native body solvers. The other columns define an alternative control spring with k = mω² and c = 2mω. Do not enter these as native solver mass multipliers. Filter soft offsets only. Use the exact spring update in the companion script. Never filter the hard lock itself.

## 3. Push chain — core to planted limbs

At authored plant start freeze the full world transform W = C × F_tip. Keep W constant during static stance. For moving supports or grips cache A = inverse(supportWorld) × W once and evaluate W = supportWorld_now × A. If the grip specifies a socket offset use that authored transform instead. Each frame use T = inverse(C_now) × W. Retain lock orientation. Release only after blend-out. Clear locks and filters on teleport, rig rebind, time reversal or lost support.

Drive P from authored crouch, terrain height or gameplay impact, never a solved foot. For flexion φ measured from straight, reach(φ) = √(a²+b²+2ab cos φ). Start with limits 2° to 155° only where anatomically suitable. For each mandatory contact require reach(max flex) ≤ distance(base, target) ≤ reach(min flex). Test the proposed core offset against all plants. If the previous requested offset is feasible but the new one is not, bisect their segment six times, retaining a feasible candidate. If no feasible candidate exists, preserve bone lengths, show residual error and request a compensating step or regrip. Never silently move the saved lock.

Derive a signed bend hint from cached FK knee or elbow minus the nearest point on the base-tip axis. Store it in root or pelvis coordinates. Use the calibrated rest direction near straight poses. Transform the hint and previous local bend into the current solve frame, never use fixed world forward. With corrected base H and aim n = safeUnit(T−H), project hint h onto the plane perpendicular to n.

```text
p = h − n dot(h,n)
if length(p) < 0.0001: project previous bend, then a least-aligned basis
if dot(p, previousProjected) < 0: negate p
p = normalize(p)
polePosition = H + p × L
d = clamp(length(T−H), reach(max flex), reach(min flex))
x = (a² − b² + d²) / (2d)
joint = H + n × x + p × sqrt(max(0, a² − x²))
tip = H + n × d
```

For coincident targets use cached base-to-tip direction, then cached upper segment. Apply the shortest swing from cached bone axes to solved segments using the mapped rest offsets. Never assume a universal knee or elbow axis. Clamp to local anatomical limits and remeasure contact error after twist.

## 4. Smooth IK/FK blending and safeguards

Use a marker or normalized contact curve with latch ≥0.65 and release ≤0.35. Capture before ramp-in and keep the target through ramp-out. For elapsed time t since the state changed, use alpha = startAlpha + (goalAlpha − startAlpha) × smooth(t/duration). Use 0.08 s in, 0.12 s out. On reversal restart from the current value. Align the end of ramp-in with full stance. During the full hold alpha is exactly 1. No exponential tail on contact weight.

Use shortest-arc quaternion interpolation with hemisphere correction from the body-carried FK pose to the solved rotations, once per limb. The pull request already contains alpha. Never multiply the whole branch by that same curve again. Split incremental axial twist by normalized rest lengths, for example 0.6 and 0.4 on two helpers. Extract twist by normalizing the quaternion scalar and the vector part projected on the mapped local axis. Use identity at a singularity. Preserve the parent swing and compensate at the end if helpers are in series. Skip absent helpers. Disable unused limb work, profile the worst simultaneous contacts, and reduce soft iterations before sacrificing locks.

## 5. Independent verification and debug checklist

Overlay cached and solved axes, targets, poles, contact state, reach ratio, joint limits, error and solver time. Record the worst frame at 30, 60 and 120 Hz from front, side and three-quarter views. Use the project's stricter limits when present. Starting checks are ≤5 mm planted drift, ≤1° lock rotation error, ≤0.1% segment length change and no new mesh penetration. Flag visible discontinuities and any unplanned pole sign reversal. Inspect the actual skinned mesh in motion.

1. **Extreme reach.** Ramp one hand from 70% to 120% reach, then oppose it with the other. Check smooth recruitment, spine limits, clavicle asymmetry and reported unreachable residuals.
2. **Crouch to sprint.** With both feet planted, rapidly lower and release the pelvis. Interrupt the release halfway. Check knee clearance, foot drift, continuous alpha and correct swing release.
3. **180° turn.** Rotate root and pelvis through a half turn near extension, pause and reverse. Check elbows and knees in root coordinates, including a near-collinear pole. Release or step at physical limits.
4. **Slope and moving support.** Plant one foot on a slope and one on a moving platform. Check sole orientation, support-relative drift, ankle clipping, support removal and teleport reset.
5. **Dual grip and impact.** Apply recoil, torso impact and secondary motion together. Check grip spacing, wrist twist, shoulder volume, cloth clearance and frame cost. Disable the layer and compare against original FK. Evaluate twice from identical inputs and state to detect feedback.

Run `python scripts/pull_push_ik.py` from the human-animation skill directory for a position-only crouch check. It exposes body targets, analytic limb geometry, lock state and damping for independent fixtures. It does not evaluate a native graph, skinning, joint orientation, cloth or performance. Attach the actual evidence to the game audit. Report missing engine or character checks as UNCHECKED.
