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

## Concepts apply to every agent and sub-agent
"Tree branch" means a skill-tree category; "Git branch" means a saved line of changes. The concept record is training/suite/concepts.json, readable as docs/CONCEPTS.md.

1. Before working on a skill, read its recorded concepts: `python3 tools/concepts.py --brief "vehicles"`, using words from the skill, category or tree branch. Do not load the whole record.
2. Apply verified concepts and run their tests on the work. Treat drafts as unchecked: test them or say they are unchecked. If a concept does not fit the user's engine or project, say why.
3. Sub-agents start with no knowledge of this repository. Whoever starts one must paste the `--brief` output for its task into its instructions, along with the engine, file limits and rule 4. If several sub-agents work at once, give each its own tree branch and its own files.
4. A sub-agent reports which concepts it applied, what passed or failed, and anything new it found with its source. It does not edit the tree, ledger or concept record, and does not push. The lead agent checks the report, records it and pushes.
5. Start sub-agents only when the user or the task's own instructions ask for them.
6. Assistant memory holds a pointer to this record, not a copy, so it cannot go stale. Always read the newest `learned/latest`.
7. A new skill is not added until it is learned: give it a concept, a testable scope and, where possible, a source or check in the same commit. Tests fail otherwise, and `learned/latest` must not move. Re-check it in a later session, and update any older concept it changes.
8. References always move forward. Every session, and every retraining, adds at least 50 new inspected sources: papers, official documentation, open source projects, conference and expo talks, and videos with readable text. It also re-checks at least 10 of the oldest ones and updates changed versions, setting `last_checked`. A page with no usable finding, or a recording nobody watched, stays a lead and does not count. Never pad the number; report a shortfall and its reason.
9. Every skill in the tree must have a concept and a test. Tests fail if one is missing. After full coverage, the work is turning drafts into verified entries with sources and checks, and correcting old ones.
10. Train to the plateau, not to a fixed count. Double the updates per run until a doubling improves validation by less than 0.5%, then add seeds until two batches in a row improve by less than 0.2%. Report the curve. When a plateau is real, more runs are waste: change the data, inputs, model or question instead, and say so. Never choose anything using test data.
11. Push to Git on every rerun, without exception: the new Git branch always, and `learned/latest` when all checks pass. A run that changed nothing still records its date, results and next target in docs/RUN_LOG.md and pushes that.
12. Keep growing the tree. Every rerun looks for skills the tree does not cover yet, in every tree branch, and adds the real ones with a concept, a test and a testable scope. If a rerun finds none, the run log says where it looked. Never add near-duplicates or empty names to raise the count.
