---
name: multimodal-modeling
description: Learn from authorized multimodal references and create, reconstruct, edit, inspect, validate and export original 3D geometry, image-referenced models, video-based reconstruction and motion, sound effects, and audio processing/spatial audio. Use for Blender/game assets, photogrammetry, multi-view reconstruction, mocap and audio workflows, research-intensive modeling, reference acquisition, and reproducible external-model training.
---

# Multimodal Modeling

Basics first: read the matching one-page cards named in `skills/creator-studio/SKILL.md` before starting. A model that will bend or move: `skills/skeletal-rigging/SKILL.md`.

"References" means code, assets, datasets, research, documentation, images, video, audio and recordings. Separate metadata, inspected content, downloaded verified files and authorized training material: public availability is not a license. Use facts and techniques for original outputs, not protected expression. Personal recordings need authorization, consent and suitable retention.

## Workflow
1. Fix the deliverable, target engine or DCC, format, axes, units, sample rate, reference access, license and quality goal. Keep the existing creative pipeline. Ask for missing source media.
2. Use [domain mechanics](references/mechanics.md) for direct 3D, image-referenced, video-based, sound-effect and audio-processing work. Use the human-animation skill for human motion and game-development-systems for runtime integration.
3. For source research follow the [source and rights policy](references/reference-policy.md): record source ID, author, hash or edition, modality, inspection scope, license and training and redistribution approval; deduplicate.
4. Deliver editable originals and measured checks. Label estimated or inferred shape and motion; never invent unseen views.
5. For music use the host's original-music tool (say so if none) and respect an established user workflow. Never reproduce or fetch protected music or rebuild protected game assets; edit only supplied, authorized audio.
6. Grade, then fix: run the matching checks, fix only the failures, grade again, at most 3 tries; then report what still fails with values. Never loosen a limit.
7. External model training: separate datasets and holdouts per modality; [training plan](references/training-plan.json) and `python scripts/reference_gate.py ledger.json` check declared coverage (bookkeeping, not proof of quality or rights). Compare baseline, fine-tuned and post-tuned on validation, never tune on the final test, keep earlier checkpoints, and report completed fits apart from optimizer updates.
8. Keep private raw inputs out of shared repositories. Never claim training between scheduled tasks or changes to foundation weights.

## Rules with numbers
Tags: **[T]** tested in this repository, **[D]** documented, **[S]** starting point, not checked.
1. Photo scans: each surface in at least 3 photos, textured, even light, high overlap; 3 known camera positions set true scale. [D]
2. Apply scale (1, 1, 1) before export; meters inside the pipeline. [T]
3. Compare sorted geometry, not file hashes: 1 model came out with the same triangles in another order. [T]
4. Aim for few large UV pieces; artists preferred about 20 over 57 in 81% of choices. [D]
5. A 2048 BC7 texture with mips is about 5.3 MiB; RGBA8 is about 21.3 MiB. [S]
6. Audio: state sample rate (48 kHz default) and channel layout; true peak at or below -1 dBTP. [S]
7. At most 4 bone influences per vertex for game export. [S]
8. Monocular video gives no metric depth: take 1 measured length and mark inferred parts. [S]

## Mesh gate and coordinate baseline
Reject a prop unless it is a closed solid with no zero-area faces, applied scale, UVs in range and no faces above 4 sides (terrain may stay open at its border). Follow the canonical coordinate, normal-map (`+Y` vs `-Y`) and linear ORM packing contract in `docs/INTEGRATION_CONTRACT.md`, converting once and verifying one known metric dimension after import.

## Exam checks
`python3 exams/run.py --file KIND FILE BRIEF.json`, `--tier b` for engine and tool runs (SKIPPED is not a pass).
- Meshes: `prop/closed_and_clean`, `prop/normals_outward`, `prop/uv_coverage`, `prop/meters_y_up`, `vase/side_outline_matches` (image reference).
- Textures: `material/tiles_without_seam`, `texture_set/normal_y_direction`, `texture_set/orm_packing`.
- Motion from video or mocap: `mocap/hierarchy_complete`, `mocap/loop_closes`, `mocap/foot_slide`.
- Audio: `sfx/true_peak`, `sfx/loudness_range`, `sfx/no_dc_offset`, `loop/no_click`, `mix/loudness_on_target`.

## Finding rules and reporting back
Run `python3 tools/concepts.py --brief "WORDS"` in the repository for the matching rules and tests. End with a `Retrain candidates` block (`agents/ROUTING.md`). Growing the skill tree, reference quotas and model retraining belong to `agents/roles/retrain-curator.md`; this work never counts as a completed training session and never changes an assistant's own weights.
