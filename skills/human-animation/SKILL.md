---
name: human-animation
description: Create, edit, retarget, validate, and export realistic original 3D human character animation for games, cinematics, Blender, Unreal Engine, BVH, FBX, glTF, or skeletal rigs. Use for natural gait, running, idle, physical reactions, hand/object contact, body language, facial movement, motion capture, text-to-motion, motion matching, procedural animation and animation realism review.
---

# Natural Human Animation

Produce actual editable animation assets when asked, not merely descriptions. Use the most reliable available source of motion: authorized mocap/video, a licensed model, an existing user-provided rig/clip, or original procedural/keyframed motion. Do not recreate protected game-specific assets. Never claim to have trained a model or captured movement when only procedural synthesis or research was performed.

## Workflow

1. Establish action, intent, character proportions, props/terrain, duration, frame rate, loop or one-shot, coordinate axes, units, target rig and output format. Infer sensible defaults for a prototype; state them. Preserve existing rig and workflow.
2. Read [movement principles](references/movement.md) for motion breakdowns and [sources](references/sources.md) for research, tools and rights. Read [production and validation](references/production.md) when generating files, integrating a model or retargeting. For advanced actions, read [complex motion](references/complex-motion.md); use its measured real-reference profiles and [machine-readable reference summaries](references/complex-profiles.json). For iterative motion learning and unseen actions, read [learning and transfer](references/learning-and-transfer.md), the current [1,000-fit learning expansion](references/sweep-learning.md), the saved [latest evaluation](references/sweep-summary.json), and use the trained local [motion prior](references/motion-prior.json) only as a short-horizon optional proposal. For advanced multi-contact, full-body planning and unseen movements, read [AI motion engine specification](references/ai-motion-engine.md). Treat the full solver architecture as design guidance, not implemented code. Use official docs for current APIs.
3. Break action into anticipation, initiation, contact/support, follow-through and recovery. Plan root trajectory and support/contact anchors before limbs. Solve feet/hands with IK, constrain joint angles, align gaze/head and add subtle secondary motion. Maintain bone lengths and avoid uniform sinusoidal motion across body parts.
4. For source capture, retain raw data, confidence and provenance; normalize axes/scale, fill short gaps, smooth without destroying impacts, solve inverse kinematics, retarget and correct contact. Use a multiview capture when practical. Use consented footage and authorized motion assets only.
5. Generate candidate clips using appropriate tools. For no external models or captures, use Blender Python, procedural analytic IK and hand-authored curves. For a baseline only, run:
   ```bash
   python scripts/generate_walk.py /absolute/path/walk.bvh --cycles 3 --fps 60
   ```
   This produces a simplified original walking skeleton and JSON diagnostics, not a trained or photoreal human animation. For an unseen multi-phase manipulation prototype run `python scripts/generate_lift.py /absolute/path/lift.bvh --fps 60`; it demonstrates contact-aware phase composition with two-hand targets, and generates an imaginary prop center track. Refine with reference footage, more anatomical DOFs, character-specific rig and review. Never label a numerical check alone as evidence of human realism.
6. Analyze authorized BVH references with `python scripts/analyze_bvh.py reference.bvh descriptors.json --scale-to-m 1 --up Y --source "source/author"` (NumPy required); set scale and axis from source, and compare action windows, joint speeds and contact candidates rather than copying global averages. The included six motion-capture profiles were actually downloaded and analyzed; retrieve original files via the recorded source URLs when needed. Validate with FK/contact checks, joint limits, timing, root speed, continuity, foot sliding, penetrations, and visual playback from front/side/three-quarter views. Review each contact and transitions at normal speed and slow motion. For loops check seam pose and velocity; for root-motion distinguish cumulative translation from in-place cycles.
7. Deliver the actual artifact (e.g. .blend, BVH, FBX, glTF) plus brief diagnostics and visual preview when feasible. Clearly distinguish prototype vs production-ready, tested vs untested engine import, and measured issues vs subjective review.

## Import checks that caught real faults

After exporting to an engine, measure rather than assume: bone count, at most 4 influences per vertex with weights summing to 1, loop seam under 2 mm, planted-foot drift under 1 cm at the authored ground speed, and constant bone lengths. Threshold-based foot contact labels are a draft; learned contact detection is more robust in published work. For Blender to Unreal, confirm there is no extra root bone at scale 100.

## Source and learning guardrails

- A skill is persistent procedural knowledge, not a modification of the assistant's underlying weights. No background training is implied. For user-authorized model training, document data, weights, consent, license, compute, held-out evaluation and reproducibility.
- Open source code is not a blanket grant over weights, training data, sample clips or meshes. Track separate permissions and exclude unknown/research-only assets from commercial training and shipment unless licensed. Prefer original procedural work or user-owned recordings. Never scrape a database against its terms.
- Use new sources to improve the workflow on an explicit skill-update request; record concrete changed practices and tested results. The active learned predictor has actual trained weights selected after a 1,000-configuration sweep over 25 recordings (15 train, 5 validation, 5 test), but limited data; use mechanics/IK for unfamiliar actions, and select against baselines using held-out reference clips and visual review. Never rely on the learned prior alone for long animation generation. Do not self-modify without user authorization.

- The subsequent million-update experiment actually ran 1,000,000 single-window readout SGD steps and 10,000 contact-proxy post steps on 25 training captures, with eight newly acquired validation/test recordings; neither stage improved validation. Keep the original active prior. See [experiment evidence](references/mega-training-report.json) and [reference catalog metadata](references/mega-catalog-summary.json). Do not mistake index entries for downloaded motion recordings or optimization steps for independent model retraining.

## Finding rules and reporting back
Run `python3 tools/concepts.py --brief "WORDS"` in the repository for the matching rules and tests. End with a `Retrain candidates` block (`agents/ROUTING.md`). Growing the skill tree, reference quotas and model retraining belong to `agents/roles/retrain-curator.md`; this work never counts as a completed training session and never changes an assistant's own weights.
