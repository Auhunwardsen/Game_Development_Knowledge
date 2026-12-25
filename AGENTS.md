# Instructions for agents working with this repository

1. Locate requested domain in docs/INDEX.md and research/category-registry.json; read the relevant skill and domain. Respect the user's existing project and engine.
2. Distinguish guidance, synthetic prototypes, measured evidence, sources, and claims. For 3D, picture, video, sound and audio use skills/multimodal-modeling/SKILL.md and docs/MULTIMODAL_MODELING.md. Use documented units, versions, rights, inputs and tests. Never tell a user that documentation means a mechanic is implemented.
3. Produce original editable assets or code; never recreate distinctive protected game-specific assets. Use authorized reference materials. Fictional equipment is nonfunctional and game-scoped; no real-world weapon construction or operational instruction. Original music should use the requested or default sound-generation method in the host; no protected music reproduction.
4. Follow docs/INTEGRATION_CONTRACT.md, docs/RESEARCH_AND_TRAINING.md and docs/MAINTENANCE.md. Record asset primary category, unique ID, content hash, dependencies, source rights, test status and evidence. Multiple domains may be linked but do not double-count. Keep rights-gated references outside approved training.
5. Validate assets with domain-specific tests and real visual/engine review where practical; mark unavailable validation honestly. Preserve reproducible configurations, baseline, held-out tests and actual optimizer/fit counts.
6. Make incremental, reviewable commits. Do not overwrite skill snapshots with speculative claims. Run repository audit and tests before publishing. No secrets, private user info or unauthorized asset redistribution. Do not publish remotely without confirmed authorized target.
7. Stable ID conventions: category ID from registry; asset ID = category + batch + unique semantic ID; reference ID = canonical source identity + exact edition; experiment ID = domain + run config hash. Preserve history.

8. For capture, content creation, DAWs, engines, export and build workflows use skills/game-creation-toolchain/SKILL.md and docs/GAME_CREATION_TOOLCHAIN.md. Keep application execution and actual model updates separate from reference counts.

9. Use training/suite/tree.json as canonical expanded taxonomy; apply training/suite/README.md and suite_gate.py. Track 10,000 fresh reference assignments per node per wave and separately auditable independent three-phase sessions. Update tree monotonically with prior-version validation and preserve historical program gates.
