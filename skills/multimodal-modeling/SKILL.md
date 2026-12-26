---
name: multimodal-modeling
description: Learn from authorized multimodal references and create, reconstruct, edit, inspect, validate and export original 3D geometry, image-referenced models, video-based reconstruction and motion, sound effects, and audio processing/spatial audio. Use for Blender/game assets, photogrammetry, multi-view reconstruction, mocap and audio workflows, research-intensive modeling, reference acquisition, and reproducible external-model training.
---

# Multimodal Modeling

Interpret "references" broadly: open-source code/assets/datasets, research, technical documentation, images, diagrams, video, animation, audio, recordings, examples and other relevant evidence. Distinguish metadata, inspected content, downloaded verified files and authorized training material. Public availability is not a license. Reference facts, generic techniques and original outputs rather than protected expressive elements. Use user-provided personal recordings only with authorization, consent, and appropriate privacy retention.

## Workflow
1. Specify the deliverable, target engine/DCC, format, axes/units, scene or audio sample rate, reference access, license, and quality goal. Preserve the existing creative pipeline. Ask for missing source media when needed.
2. Use [domain mechanics](references/mechanics.md) for five specialties: direct 3D modeling; image-referenced modeling; video-based modeling and temporal reconstruction; sound-effect/acoustic modeling; audio processing/spatial/audio production. Use the human-animation skill for human skeletal motion and game-development-systems for runtime integration. 
3. For source research, consult [source and rights policy](references/reference-policy.md). Record canonical source ID, author, edition/hash, source family, modality, inspection scope, license, training approval and redistribution approval. Deduplicate segments and editions by source and content.
4. Prefer practical editable artifacts, original geometry/textures/audio, tested procedures, and measured evaluation. Use source-derived observations as constraints, not invention of missing views or unseen motion. Clearly label estimated/inferred shape and motion.
5. Use an original-music tool available in the host by default (if none exists, say so) and respect user workflow where an alternative is established; never reproduce protected music or fetch it externally. For audio editing, use authorized supplied material only. Study non-reproducing concepts from protected media (e.g. general soundscape, mix, staging, geometry principles) without reconstructing protected game assets or distinctive music.
6. For external model training, maintain separate modality-appropriate datasets and independent holdouts; use [training plan](references/training-plan.json) and `python scripts/reference_gate.py ledger.json` to check declared reference coverage before training. This is a bookkeeping gate, not proof of quality or rights. Validate actual files and training permission independently, preserve earlier checkpoints if evaluation degrades, and report completed fits separately from optimizer updates. Fine-tune with controlled learning rate, data balance, ablation and early stopping. Post-tune on domain-specific quality constraints, never the final test; compare baseline, fine-tuned and post-tuned candidates before promoting. Report quality, convergence, failures and actual steps.
7. Save reusable evidence and verified mechanics in appropriate personal skills and the Game Development Knowledge Repository. Keep personal/private raw inputs out of shared repositories unless explicitly authorized. Never claim ongoing training between scheduled tasks, or that this skill alters the assistant's foundation weights.

## Mesh gate before export

Reject a prop unless it is a closed solid with no zero-area faces, applied scale, UVs in range and no faces above 4 sides. Terrain may be open at its border. After import, confirm size in meters, tangents, normal map and glTF channels (roughness green, metallic blue).

## Finding rules and reporting back
Run `python3 tools/concepts.py --brief "WORDS"` in the repository for the matching rules and tests. End with a `Retrain candidates` block (`agents/ROUTING.md`). Growing the skill tree, reference quotas and model retraining belong to `agents/roles/retrain-curator.md`; this work never counts as a completed training session and never changes an assistant's own weights.
