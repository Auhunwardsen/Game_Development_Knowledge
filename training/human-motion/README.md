# Human Animation Mega Learning Kit
Exported 2026-12-25. Separate from any other project. Designed for AI assistants and local animation pipelines.

## Verified scope
- Downloaded official HumanML3D index: 14,616 clip entries / 11,715 distinct source motion paths / 18 dataset collection labels. Index metadata only: not 14,616 individually downloaded motions or papers. All catalog entries remain rights-gated and were not used for optimization.
- 33 actual captured human BVH recordings used for the numerical experiment, with license, attribution and SHA-256: 25 training, 4 new validation, 4 new test. These include 8 new downloads, with no claim of actor-independent splits.
- 25,298 available training windows; 19,200 balanced sampled windows. One million actual single-example readout updates, plus 10,000 actual post-tuning updates. These are iterative optimizer steps with a frozen feature extractor, not one million full-model fine-tunes or independent retrainings. No ChatGPT foundation-model weights changed.
- Test normalized combined mean position/displacement error of selected prior: 0.0401454 leg lengths; constant velocity 0.0583215 (about 31.2% less). Original previous prior equal within float32 rounding. Best new nonzero checkpoint validation 0.0289912 versus original 0.0269433 (lower is better). Post candidate increased quiet-foot proxy error and was rejected. Selection kept the previous prior; there was no demonstrated improvement from this experiment.
- Physical contact, rotations, expressions, realistic multi-step movement and engine integration are not validated by this metric. Eight new captures are from HOLD, unlike the heterogeneous training set. This is not a universal human-motion model.
- Earlier 1,000-fit sweep evidence included for continuity, counted separately from this experiment.

## Start here
1. Read mechanics/AI-MOTION-ENGINE.md, then mechanics/learning-and-transfer.md and complex-motion.md. These explain a proposed planning, physics, tracking, IK, retargeting and learning architecture including unseen actions.
2. Review references/catalog-notes.md and recording-manifest.json before using sources. Raw BVHs aren't bundled; the manifest is sufficient to obtain and verify them where accessible.
3. models/starting-prior.json is the exact prior preserved as the recommended default. models/selected-prior.json is the evaluated serialized equivalent selected at step zero; final-step-prior.json and post-candidate-prior.json are experimental and not recommended.
4. Read evaluation/training-report.json for checkpoint metrics, per-recording baseline comparisons, and actual counts. training-run.log is the recorded execution output.
5. Run the included scripts locally. Requirements: Python 3.10+, NumPy, GCC-compatible shared-library toolchain; Linux or WSL recommended. The older sweep script also requires scikit-learn. No GPU required for this compact readout experiment. 
   Linux/WSL from this folder:
   python -m pip install numpy
   python training/fetch_recordings.py ./recordings
   OPENBLAS_NUM_THREADS=1 python training/train_megaprior.py --data ./recordings --out ./rerun
   For Windows, use WSL for the optimizer; inference requires NumPy only.
6. Use the prior as an optional 0.2-second soft pose proposal: python ../../skills/human-animation/scripts/learn_motion_prior.py forecast models/starting-prior.json path/to/clip.bvh forecast.json --scale-to-m 1 --up Z
7. For editable basic animation prototypes, generate_walk.py and generate_lift.py are in `skills/human-animation/scripts/`, the only maintained copy of the shared scripts. They are procedural and do not use the million-step model directly. Run with --help. Their output is not a production character or evidence of human realism.

## Limits and next step
Bigger catalogs and repeated optimization alone do not add new information or guarantee more natural animation; fresh rights-cleared data, richer model architecture and independent subject/action evaluation matter. A genuinely million-run full-model training campaign would require an external compute infrastructure, documented datasets, budgets, orchestration and evaluation. The mechanics specification defines what to implement next; it does not pretend the complete physics/animation system is already built. Future model training should include joint rotations, verified contact/force and object trajectories, and validated runtime synthesis.

Attribution: HOLD (RAI Institute and Boston Dynamics) and G1 Moves (Experiential Technologies) capture data, CC BY 4.0; see the manifest for exact source URLs and original license text. The trained readout is a derived numerical model, not redistributed source animation. HumanML3D index attribution: Eric Guo et al., official repository https://github.com/EricGuo5513/HumanML3D. Underlying datasets retain respective rights. Do not interpret this package as a commercial license to those materials.
