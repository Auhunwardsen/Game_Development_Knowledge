---
name: human-animation
description: Create, edit, retarget, validate, and export realistic original 3D human character animation for games, cinematics, Blender, Unreal Engine, BVH, FBX, glTF, or skeletal rigs. Use for IK/FK pull and push chains, FBIK, pole vectors, planted contacts, twist correction, natural gait, running, idle, physical reactions, hand/object contact, body language, facial movement, motion capture, text-to-motion, motion matching, procedural animation and animation realism review.
---

# Natural Human Animation

Basics first: read the matching one-page cards named in `skills/creator-studio/SKILL.md` before starting.

The skeleton itself, control type, blending method, retargeting and skinning: `skills/skeletal-rigging/SKILL.md`.

Deliver editable animation assets, not descriptions. Use the best authorized source: mocap or video with consent, a licensed model, the user's rig or clip, or original keyframed or procedural motion. Never copy protected game assets. Never claim training or capture when you only synthesized or researched.

Evidence tags: **[T]** tested here (batch or exam threshold), **[D]** documented, **[S]** starting point, not checked.

## Principal Technical Animator and Rigging Architect
For full-body IK/FK, planted contacts, core compression or procedural reach, follow [the pull and push pipeline](references/pull-push-ik.md). Collect the four project inputs first. Preserve the base pose and deliver the five sections in that guide. [S]

For UE 5.6–5.9 in-engine MetaHuman Creator, MetaHuman Animator, Live Link Face (`ULiveLinkBasicRole`), `.dna` / `DNACalib` / Blender DNA workflows, `Mutable` anti-clipping wardrobe assembly, `LODSync` budgets, no-AI-training rules, and CC0 cross-engine humans (`MPFB2`, `CharMorph Vitruvian`), read `docs/METAHUMAN_AND_DIGITAL_HUMANS.md` in the repository. [D]

## Rules
1. Before posing, fix action, proportions, props, duration, fps (30 or 60), loop or one-shot, axes, units, rig and format. State defaults. Keep the existing rig. [S]
2. Skin: at most 4 influences per vertex, weights sum to 1, 0 unweighted vertices, constant bone lengths. [T] (batch 0003 in `training/suite/batches/`)
3. Loops: seam under 2 mm over a whole number of frames per cycle. [T] (batch 0003)
4. Planted feet: drift under 1 cm at the authored ground speed, measured after engine import. [T] (batch 0003)
5. Grabs: after contact the hand stays within 2 cm of the grip; the object never jumps. [T] (exam)
6. Jumps: crouch 8 cm or more, fly at 8.3 to 11.3 m/s2, absorb 6 cm or more. [T] (exam)
7. Looks: eyes, then head, then chest. Standing up: chest leans 0.1 s or more before the hips rise. [T] (exam)
8. Blend between clips over 0.15 to 0.3 s, matching phase and locking planted feet. [S]
9. Treat speed or height threshold contact labels as drafts. [D] ([UnderPressure](https://arxiv.org/abs/2208.04598))

## Skeletal import and retargeting traps
- Canonical engine coordinates, units and Blender `0.01` FBX scale rules live in `docs/INTEGRATION_CONTRACT.md`.
- Godot: glTF characters face `+Z`, so yaw the model child `180` degrees once to align with `-Z` forward.
- Unreal: root motion requires a root bone at origin (`scale 1`) and per-clip enabling.
- BVH stores neither units nor up axis: record both in sidecar metadata before retargeting.
- Author either root motion or in-place per clip, never both. Re-solve hand and foot IK after retargeting.
- Stop clips travel `speed * speed / (2 * braking) - speed * step_time / 2`, or the feet slide at the stop.

## Workflow
1. Run `python3 tools/concepts.py --brief "WORDS"` for the rules and tests that match the action.
2. Read [movement principles](references/movement.md) and [sources](references/sources.md). For files, models or retargeting read [production and validation](references/production.md). For advanced actions read [complex motion](references/complex-motion.md) and its [measured profiles](references/complex-profiles.json); for unseen actions [learning and transfer](references/learning-and-transfer.md), the [sweep notes](references/sweep-learning.md) and [latest evaluation](references/sweep-summary.json). The [motion prior](references/motion-prior.json) is only an optional short-horizon proposal. The [motion engine specification](references/ai-motion-engine.md) is design guidance, not code.
3. Phase the action: anticipation, initiation, support, follow-through, recovery. Plan root and contacts before limbs, then IK, joint limits, gaze and secondary motion.
4. For captures keep raw data and provenance, normalize axes and scale, fill short gaps, smooth without flattening impacts, retarget, fix contacts.
5. Baselines (simplified skeletons, not realistic animation):
   ```bash
   python scripts/generate_walk.py /absolute/path/walk.bvh --cycles 3 --fps 60
   python scripts/generate_lift.py /absolute/path/lift.bvh --fps 60
   python scripts/analyze_bvh.py reference.bvh descriptors.json --scale-to-m 1 --up Y --source "source/author"
   ```
   The last needs NumPy; take scale and up axis from the source. The six included profiles come from recordings at the listed source URLs.
6. Review from front, side and three-quarter views at normal and slow speed. Numbers alone never prove realism.
7. Deliver the file (.blend, BVH, FBX or glTF), diagnostics and a preview when possible. Say prototype or production, and which engine imports were tested.

## Grade, then fix
Exam checks that apply: `biped/feet_do_not_slide`, `biped/loops_close`, `biped/knees_bend_forward`, `biped/object_follows_hand`, `biped/jump_follows_gravity`, `biped/rises_after_leaning`, `biped/eyes_then_head_then_chest`, `biped/control_bones_hidden`, `mocap/hierarchy_complete`, `mocap/loop_closes`, `mocap/root_motion_continuous`, `mocap/foot_slide`.
Grade one file from the repository root: `python3 exams/run.py --file KIND FILE BRIEF.json`. Fix the first failing cause, then grade again. Stop after 3 tries and report the failing values. Do not loosen a limit to pass.

## Learning and rights
- A skill is written procedure; it does not change model weights. Model training needs the user's authorization and records of data, consent, license, compute and held-out results.
- Code licenses do not cover weights, data or sample clips. Keep unknown or research-only assets out of shipped work. Never scrape against a site's terms.
- The active motion prior was picked from a 1,000-configuration sweep on 25 recordings (15 train, 5 validation, 5 test). A later run of 1,000,000 SGD steps plus 10,000 contact steps did not improve validation, so it stays: see the [experiment report](references/mega-training-report.json) and [catalog](references/mega-catalog-summary.json). Index entries are not downloads. Use mechanics and IK for unfamiliar actions, never the prior alone for long clips.

## Finding rules and reporting back
Run `python3 tools/concepts.py --brief "WORDS"` in the repository for the matching rules and tests. End with a `Retrain candidates` block (`agents/ROUTING.md`). Growing the skill tree, reference quotas and model retraining belong to `agents/roles/retrain-curator.md`; this work never counts as a completed training session and never changes an assistant's own weights.
