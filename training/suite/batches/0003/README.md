# Batch 0003: engine lab and movement-prediction retraining

Session: 2026-12-25 deep run. Tools actually run in the cloud: Blender 5.3.1, Godot 4.8 (checksum verified), FFmpeg. 21 new sources inspected as extracted summaries, 4 leads could not be read.

## Engine lab
`lab/run_lab.sh APPS_DIR` rebuilds the assets and runs 18 checks on Jolt and Godot Physics. Both reports show no failures. Faults found and fixed on the way: rover creep on slopes, an unreachable menu button, a navigation floor facing down, navigation queries made before the map updated, and wheel meshes that could not export tangents. Findings are in the domain documents.

## Retraining
`OPENBLAS_NUM_THREADS=1 python3 train.py OUT ROUND RUNS`. The task is predicting a remote player 50-250 ms ahead from 5 noisy snapshots. All movement is simulated by our own code. Each run has pre-training, fine-tuning and post-tuning with chained checkpoints. The winner is chosen on validation data only.

| Position error (m) | Straight line | Ridge regression | Trained model |
|---|---|---|---|
| Round 1 (64 runs), walking | 0.261 | 0.217 | 0.199 |
| Round 1, vehicles never seen | 0.125 | 0.218 | 1.265 FAILED |
| Round 2 (160 runs), walking | 0.262 | 0.228 | 0.204 |
| Round 2, vehicles | 0.124 | 0.100 | 0.077 |
| Round 2, skating never seen | 0.123 | 0.109 | 0.110 |

Round 2 added vehicles to training and used new test seeds. On the unseen style it beats a straight line by about 11% but only ties ridge regression.

What the phases did: pre-training did not help. A control with no pre-training and 8,000 task updates beat 2,500 + 4,000 updates in both rounds, though it also had more task updates. Round 1 post-tuning on hard cases made all 64 runs worse. Round 2 low-rate polishing improved all 160 runs slightly.

224 runs and 1,792,000 optimizer updates, plus 256,000 control updates. None are credited as formal sessions because the 10,000-source gate for that skill is not met.

## Limits
Simulated movement, not real players or real networks. Flat ground only. Godot tests ran without a display except one screenshot. Nothing here was tested in Unreal.
