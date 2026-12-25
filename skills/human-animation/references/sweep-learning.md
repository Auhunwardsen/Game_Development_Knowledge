# 1,000-fit motion learning expansion — 2026-12-25

## Active model and evidence
This upgrade installs a verified, selected lightweight residual motion predictor, retaining the prior MLP as a rollback. It does not retrain ChatGPT's underlying model. The 1,000 fits are independent randomly parameterized tanh feature networks, each **newly fits output weights** by ridge regression, different reproducible seed and configuration. They are not 1,000 full neural-network fine-tunes, 1,000 human captures, or 1,000 optimization epochs of the same model.

- 25 authorized human BVH motion recordings: 286,457 source frames. Training: 15 recordings / 16,452 usable canonical 10 Hz windows; validation: five / 3,888; final held-out test: five / 4,958. The last five were not loaded for optimization or selection; squat captures were grouped in test. File-level separation only, performers may overlap.
- Source families include dance substyles, gestures, backward walking, lateral locomotion, sprint, step/reach, variable walk/jog, stretch, directional reach, push recovery, in-place turn and unstructured motion.
- Each fit balances recording samples; seeds vary hidden width, sampling count, ridge penalty, random projection feature scale, dropout, emphasis (pose/velocity/history), and residual blending. Distinct 1,000 configurations and finite scores are logged in sweep-ledger.jsonl. The best validation configurations were materialized again reproducibly; those re-fits are not counted in the 1,000.
- Validation chooses candidate 270 before the untouched test. Equal-per-recording mean combined root/joint error (leg-length units): velocity extrapolation 0.065632, previous prior 0.060420, selected prior 0.056664. 6.22% lower than previous; 13.66% lower than velocity. It fails to beat the simple baseline on both squat recordings. Do not force it for unfamiliar squat or other domains; compare procedural or matched reference candidate. This is short-horizon kinematic prediction error, not a realism score.
- Active weights: motion-prior.json. Previous trained prior: motion-prior-v1.json. Four alternative validation-ranked weights: ../assets/motion-candidates/candidate-{620,718,603,624}.json. Alternatives are not untouched-test validated and must not replace active model merely because they rank well on development validation.
- Source manifest: sweep-source-manifest.json, 25 exact URLs, hashes, axes, split, CC BY 4.0 source credit. Source licenses are also in saved weights. Large raw inputs are not included; use recorded URLs and exact hashes to reacquire them.
- Benchmark: sweep-summary.json. Training ledger: sweep-ledger.jsonl. Prior six-clip experiment is separately retained in motion-learning-evaluation.json.

## Use and repeat
Default forecast command (NumPy only, machine-independent JSON weights):
```bash
python scripts/learn_motion_prior.py forecast references/motion-prior.json input.bvh forecast.json --scale-to-m 1 --up Y
```
Always substitute correct source axis and unit scale. Provide prior observations and obtain a 0.2-second proposal. For multi-stage or unseen actions use learning-and-transfer.md and complex-motion.md to compose mechanics and task/contact constraints. Never free-run this model as a long-form pose generator. Check alternative approaches using held-out target-domain recordings and tool/visual review.
To reproduce the 1,000-fit sweep, acquire each source under its manifest relative path (check SHA256 before use). Run with a new output directory, not directly overwriting the active skill model:
```bash
python scripts/sweep_motion_prior.py references/sweep-source-manifest.json /path/to/captures references/motion-prior-v1.json /path/to/results --workers 6
```
Training is CPU-only NumPy; thread limits may speed multiprocessing. The benchmark saves every config/score, validation-ranked candidate weights and a new default only if preselected candidate beats both existing prior and extrapolation on the five final recordings. Repeated sweeps on the same test set weaken its independence; for a future upgrade add untouched new capture groups from diverse actors/actions and freeze the split before tuning. Don't promote untested models; record regressions and keep the prior.

## Cross-device use
The skill's portable scripts/weights are saved in the installed personal skill, not in this conversation's scratch files. On ChatGPT desktop/web signed into the same account and workspace, open Plugins > Skills and check Natural Human Animation is installed; invoke it by name if needed. The skill allows automatic invocation when supported. Product availability/sync and execution tools vary across ChatGPT/Codex surfaces and workspace settings. Do not claim a local PC has received the skill unless verified on that device. A separate offline local Codex environment may need the user's skill installed/imported there. The model uses NumPy, and Blender is optional for import/rendering; no GPU is required for its short-horizon inference.
