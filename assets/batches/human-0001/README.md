# Human Animation Research Lab — batch B0001
2026-12-25. First batch of a 5,000-clip pipeline; not a final animation library. No training occurred. Twelve original editable BVH files, 30 fps, SI meters, Y-up, simplified skeleton. Each is an independently authored semantic sequence. Two each of six project categories. All pass narrow numerical checks after correcting one step's balance proxy. No visual playback or full anatomical/collision validation performed; zero training-approved assets. More complex stunts and actual stylized choreographic/game actions will require expanded rig, contact and multi-character solvers; this batch contains preparatory and reaction animations rather than elaborate combat/choreography. No human performer or copyrighted motion sequence copied. All clips are separate from the previous model experiment.

- clips/: actual BVH frames for each animation.
- batch-manifest.json: exact names, checksums, phase descriptions, metrics and status.
- generation.log: actual generated metrics.
- references/: three new source leads plus one newly acquired and numerically analyzed capture. Video pages found, no video inspected.
- tools/: generator and BVH parser; Python 3.10+ NumPy and SciPy required. Run python tools/generate_batch.py from the extracted archive.
- cumulative-checkpoint.json: authoritative counters for this batch only; future runs must merge unique saved clip IDs (not sum duplicate runs).
- SHA256SUMS.txt: integrity check. `tools/` is the exact code that made this batch and is part of it, so it stays frozen. Use `skills/human-animation/scripts/` for new work.

Training remains gated until 5,000 unique original exported and validated clips, training-approved after rights, quality and movement review. Do not equate simplified FK and contact-proxy checks with production animation realism. Future runs should improve rig anatomical limits, track center-of-mass and contact forces, use mesh collision and actual playback, and expand action composition beyond static gestures. The design quotas are goals, not evidence of completed work.
