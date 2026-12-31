# Research, validation and external-model training

## Acquisition
Use canonical URLs, source versions, content type, author, access conditions, copyright and permitted training/distribution separately. Track inspection levels: indexed lead, opened text, reviewed video, downloaded validated data, approved training input. Never admit EULA-restricted digital human assets (such as MetaHuman `.dna` rigs, meshes, textures or Animator captures, or ActorCore sample characters) or viral AGPL `MB-Lab` meshes into training datasets or statistical mesh extraction (`harness/training_guard.py`; see `docs/METAHUMAN_AND_DIGITAL_HUMANS.md`). No fake source counts: publisher URLs, mirrors and clips from common source sequences require lineage and deduplication. For game surveys freeze date/metric on each cohort; choose up to 200 single-player-led and 200 multiplayer-led ranked titles, avoid claiming global rankings, record overlap, high-level system coverage, and explain gaps. Study general mechanics, not copied art, characters, levels or interfaces. Record why each new category is warranted; version registry and retain previous totals.

## Production acceptance
A valid asset is distinct in task/semantic purpose and actual usable artifact, not copied or trivial parameter-only variations. Verify checksums, syntax, geometry, rig, inputs, reproducibility and applicable outcomes. Separate numerical, visual, engine import and training approval. Review each prototype for source rights, collision/contact, animation/physical plausibility, performance and accessibility as applicable; unperformed tests are marked not tested. For cross-domain integration use one primary category ID and link dependencies. Do not count duplicates across labs or waves.

## Wave gate
For wave 1-3 require 5,000 new approved items in every active category; wave >=4 requires 500 new approved per category. Require 10,000 new canonical reference records per wave (not necessarily all trainable). Current taxonomy 26 -> 130,000 items and requested 130,000 distinct fit experiments per initial wave; 390,000 cumulative across three. Actual evidence is far below that. Before training inspect ledger and source artifacts, verify source rights, independent held-out real data, compatible labels/features and enough variation. No automatic training on mixed 3D assets, audio and code together. Continue bounded batches; no work between scheduled runs.

## Domain models
Animation: pose/contact-conditioned forecasting or generation, skeleton and temporal normalization, held-out actors/actions, contact drift, joint angles, jerk, pose error, visual playback.
Vehicles/physics: input-conditioned trajectory and constraints, environment/vehicle splits, compare analytic integrator, stability and contact. Game-only simulation.
Geometry/materials: shape family/source splits, topology and retrieval/generation metrics, test engine loading, UV and shading consistency.
Procedural levels: seed/biome/family split, playable reachability, objective completion, performance, novelty.
NPC/network/system code: scenario and workload splits, independent functional tests, regressions, latency and state convergence. Sometimes rule-based code and test suites are more useful than a trained model; explain when training is inappropriate.
Audio/VFX: source and content rights, event timing, spatial/visual quality, clipping, pool/budget tests. Do not train using music without authorization.

## Experiment integrity
Record dataset version, split policy, objective, model and hyperparameters, seed, optimizer, hardware, walltime, step count, independent fit count, code revision, metrics, and failure reason. 1M optimizer updates does not mean 1M independent retrainings. Do not repeat ineffective tuning on identical samples to satisfy arbitrary counts. Compare against simple baselines, select by validation, reserve test evidence, measure uncertainty; deploy only proven improvements. Keep previous weights on regression. The current human-motion selected prior survived further optimization; the initial experiment's readout was not a foundation model and did not demonstrate new improvement.

## Model- and agent-readable contribution
Each knowledge claim indicates status (design guidance, documented, measured, validated, rejected); include source, conditions, applicability, failure modes, test procedure, implementation artifact, related categories. Extract concise reusable agent instructions into SKILL.md, put heavyweight evidence in references, code in scripts, schema in JSON. Preserve versioned historical outcomes and evidence instead of overwriting failed experiments.
