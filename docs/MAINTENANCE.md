# Repository maintenance
The Git remote is the only current copy. `learned/latest` holds the newest knowledge that passed every check; `main` changes only through a reviewed pull request.

- Before adding anything from outside, check paths, source rights, real files and evidence (`harness/training_guard.py` blocks MetaHuman, ActorCore, `UE-Only` and `NO-AI-TRAINING` sources from dataset ingestion). No restricted raw data, secrets or unrelated files.
- Keep folder names stable by category and batch. Keep original reports, and never count the same item twice. Mark uncertain claims unverified.
- Merge by fast-forward or reviewed merge. Never force-push, rewrite history or overwrite someone else's work. Stop on a conflict and report it.
- The tree version only goes up. Its targets never shrink, and the last old version stays in `training/suite/history/`, with `tree-v3.json`, which a test uses. Git keeps the others.
- The repository is public. Anything pushed is published, so check rights first (README, Scope and rights).
- Report changed files, commit, test status and blockers. A run that changed nothing makes no copies, only a log entry.

## Retraining session
The contract, with all targets and limits, is [agents/roles/retrain-curator.md](../agents/roles/retrain-curator.md). If anything here differs, that file wins.
Use `harness/sync.py start` for step 1 and `harness/sync.py finish` for step 7. After the exams, run step 2 of the learning loop in harness/README.md, and grow harness/datasets by at least 2%.
1. Fetch. Start from `learned/latest`. Create `research/YYYY-MM-DD-am` or `-pm`.
2. Run the tests (`python3 tools/run_test_group.py all` or `tier0`..`tier3` across the 16 domain suites), `tools/audit_repository.py`, `harness/verify.py`, `harness/doctor.py` and `suite_gate.py`. Fix any regression before adding anything.
3. Update every branch, every session. Run `python3 tools/concepts.py` and take at least 2 skills due in each of the 18 branches and 60 or more in total, giving the extra ones to the branches with the most missing. For each, write a short concept and a test in training/suite/concepts.json. Use `verified` only with an inspected source or a check that ran; otherwise use `draft`. Re-check drafts and the oldest entries once none are missing. Then research 3 or 4 branches in depth, least-covered first. Prefer peer-reviewed or university research, then official standards and documentation, then preprints. Community reports never settle a rule alone. Record `evidence_tier`, `finding` and `applied` for each source actually opened, and add it to docs/SCIENTIFIC_EVIDENCE.md. Mark rules that newer or stronger evidence contradicts. New skills get a concept at once. Finish with `python3 tools/concepts.py --write`.
   Sources: add at least 50 new inspected ones per session, spread across at least 10 branches and mixing papers, official documentation, open source, and conference or expo talks. Re-check at least 10 of the oldest and update them. Any batch with a training report must hold 50 or more inspected sources, or a `shortfall.md` saying why; tests enforce this. A shortfall means the retrained model is not adopted.
4. Test findings where possible. `lab/run_lab.sh APPS_DIR` installs Blender and Godot and runs every engine check (without GitHub, run `lab/godot_from_ubuntu.sh APPS_DIR` first), `lab/capture_checks.py lab/report_capture.json` tests recordings and stems, `lab/scene_checks.py lab/report_scene.json` tests scene, text and sound rules on simulated cases, and `lab/app_checks.py` checks other real programs (setup at its top), and `lab/stress.py lab/report_stress.json` repeats five multi-step jobs the right and the wrong way; `lab/asset_checks.py lab/report_assets.json` needs only Blender: it makes real files and measures them; add a check for each new rule. Then run the hands-on exams (exams/README.md) on new briefs and refresh docs/LEARNING_SCOPE.md. Follow the plateau rule in the curator role; training/suite/batches/0005/train.py is the pattern. Retrain a small external model only with a real held-out test, simple baselines and a held-out behavior style. Report failures.
5. If the work reveals a skill that no node covers, add it: a new child with a testable `scope`, at least 1,000 sessions and 10,000 references, `target_sessions_minimum` raised to match, tree version + 1, the old tree copied to `history/`, and `python3 tools/package_skills.py --sync` run. Every new leaf also needs the five fields listed in the curator role. Never add nodes only to raise counts.
6. Update the domain document and skill that the finding affects. Refresh the generated tree page with `python3 tools/package_skills.py --sync`.
7. Re-run step 2 and commit. Push the new branch. If all checks pass and something verified was learned, also fast-forward `learned/latest` to it. Never force push, push to `main`, delete branches or change visibility. Add an entry to docs/RUN_LOG.md and push on every rerun, even when little changed.
8. If a skill, domain document, evidence file or example changed, run `python3 tools/package_skills.py OUTPUT_DIR` and deliver only `game-development-suite.skill`. An installed skill does not update from Git; the owner saves the new package.

## Curator intake and review

Use a dedicated curator shell in a clean hub. Choose a fresh branch name. Collection refreshes the private queue and preserves game inboxes. Review every candidate for scope and rights.

```powershell
$env:AGENT_ROLE = "retrain-curator"
python harness/sync.py start curator/lesson-review
python harvest_lessons.py
```

After writing and independently checking the paired tests described in the [studio charter](STUDIO_CHARTER.md#how-lessons-reach-the-next-game), supply the real candidate ID, reviewed rule and test class.

```powershell
python harvest_lessons.py --promote "$Id" --rule "$Rule" --suite "$Suite"
git diff
python tools/run_test_group.py full
python harness/doctor.py
```

Commit only reviewed hub files. With explicit publishing authorization, the curator runs `python harness/sync.py review` to push the clean curator branch for a PR. The separate [retraining workflow](../agents/roles/retrain-curator.md) uses `finish "commit message"` and can advance learned/latest. Never push directly to main.
