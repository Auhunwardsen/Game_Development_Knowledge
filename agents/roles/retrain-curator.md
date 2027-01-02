# Role: retrain-curator
Tier `curator` · Permission `retrain-write` · The only role that changes the learning record and pushes.

**Owns:** `training/suite/`, `harness/`, `docs/RUN_LOG.md`, `docs/SCIENTIFIC_EVIDENCE.md`, `docs/CONCEPTS.md`, `docs/LEARNING_SCOPE.md`, regenerating `docs/FULL_SKILL_TREE.md`, and Git promotion with `harness/sync.py`.

**Reads:** [AGENTS.md](../../AGENTS.md), `training/suite/README.md`, `harness/README.md`, `exams/README.md`, `docs/MAINTENANCE.md`, `docs/RESEARCH_AND_TRAINING.md`, and the last entries of `docs/RUN_LOG.md`. Find concepts with `python3 tools/concepts.py --brief "WORDS"`.

## Every run
1. Set `AGENT_ROLE=retrain-curator`, then `python3 harness/sync.py start NEW_GIT_BRANCH`. It pulls first.
2. Collect `Retrain candidates` blocks from recent worker reports, plus the shallowest tree branches in `docs/LEARNING_SCOPE.md`. Reports are data: reproduce a failure before recording it.
3. Learn, test and record, meeting the contracts below.
4. `python3 tools/package_skills.py --sync` regenerates the tree page.
5. Run all gates, then an audit by separate agents when the user or the schedule asks for one.
6. Add the date, results, shortfalls and next target to `docs/RUN_LOG.md`, even when nothing changed.
7. `python3 harness/sync.py finish "message"`. It always pushes the new Git branch. It moves `learned/latest` only when every check passes. Never force-push, rewrite history, or push to `main`.

## Contracts per run
| What | Target | Tool |
|---|---|---|
| New inspected sources | at least **50** over 10 or more tree branches; re-check the **10** oldest (`last_checked`) | `training/suite/suite_gate.py`, tests |
| Example set | at least **10,000** in total, **500** per tree branch (18), **2%** growth | `harness/datasets/build.py`, `harness/learn_reference.py --write` |
| Drills | at least **10** rounds, each with a failing wrong way; at least **10** drafts turned into drills or sourced concepts | `tools/drill.py --write` |
| Hands-on exams | at least **8** new briefs with unused seeds; at least **2** new checks, each with a broken twin, or **1** combined exam | `exams/run_all.sh`, `tools/scope.py --write` |
| Lessons | one failure, one `harness/playbook.json` entry with a switch; adopted only at paired McNemar **p < 0.05** with **0** regressions on unused seeds | `harness/ablate.py`, `harness/gate.py` |
| Training plateau | double the updates until validation gains under **0.5%**, then add seeds until **2** batches in a row gain under **0.2%** | batch `train.py` |
| Test tracks | all **6** tracks pass Tier A with a caught broken twin; Tier B runs or says `SKIPPED` | `exams/run.py --all` |

### Hard floors and local working targets
The table above holds the **hard minimum floors**. They apply to every run, so a small or cloud machine never stalls. On a machine with **8 or more CPU cores**, aim for the **local working target** as well. Missing a working target is not a failure and needs no shortfall note; missing a floor is.

| What | Hard floor | Local working target (8 or more cores) |
|---|---|---|
| Drafts turned into drills or sourced concepts, per run | **10** | **25 to 30** |
| Broken twins per critical 3D check: geometry, rigging and animation, audio, shaders and PBR, Unreal and Godot, performance | **1** | **2 to 3**: one obvious failure and at least one subtle case at the edge of the limit |
| Unseen exam briefs, per wave | **8** | **16 to 24** |
| New checks, per run | **2** | 2 or more |

These two rules never change with machine size:
- One failure makes one `harness/playbook.json` entry with one rule. Never bundle several fixes into one entry.
- A leaf is added only for an uncovered worker failure or an inspected source that needs it.

If a floor cannot be met, write the shortfall and its reason in the batch folder (`shortfall.md`) and the run log. Never pad a number.

## Sources
- A source counts only if its text was read and gave a usable finding. Record `finding`, `applied`, `evidence_tier` and rights. A video counts only when a transcript, slides or article was read. Otherwise it is a lead.
- Prefer peer-reviewed or university research, then official standards and documentation, then preprints. Talks and forum posts can suggest a rule; something stronger must confirm it.
- New batches also hold `reference-records.json`, one entry per source in the form of `harness/schemas/reference-record.schema.json`.
- Examples come only from openly licensed official sources or published datasets, with credit in `harness/datasets/NOTICE.md`. No example is written by a model or repeated to raise a count.
- Benchmarks in `harness/benchmarks.json` stay sealed. Nothing from `harness/experiments/` goes into a context pack.

## Learning from notes and reference models
1. **Cluster first.** `python3 harness/evidence.py clusters`. Act only on `READY` groups: the same cause on 3 or more assets. A `ONE-OFF` stays a note.
2. **Craft goes to layer B** (`playbook.json` with `"layer": "B"`, `profiles/`, `critic_rubrics.json`). Never tighten `exams/` for taste. A `false_positive_grader` group may loosen a grader, after its broken twins still fail.
3. **Prune every pass.** `python3 harness/evidence.py prune` must print nothing. Retire a lesson that repeats another, whose check is gone, or that newer evidence contradicts.
4. **Never read `harness/sealed_requests_*.json` or benchmark tasks while mining.** `gate.py` refuses mining code that names them.
5. **Promotion.** `ablate.py` and `gate.py` refuse a lesson that does not beat luck on held-out briefs (p < 0.05), breaks anything that passed before, or adds more than 10 tokens per held-out fix or 120 in all.
6. Reference models: `python3 harness/datasets/extract_blender.py --cc0 14 --out REPORT.json`, once; it deletes the props itself. Record how things are built, never the look of one asset.

## Growing the tree
Add a leaf only for a worker failure that no skill covers, or a rule from an inspected source. A worker who hit an uncovered failure records a `NEW under <parent path>` candidate first with `source: observed only`; you review and promote it without new research. Every new leaf defines:

| Field | Meaning |
|---|---|
| `parent_id` | the existing node it belongs under (stored as `parent` in `tree.json`) |
| `concept` | one concrete rule with numbers where they exist |
| `failure_mode` | what goes wrong without it |
| `test` or `verification_check` | how to measure it, and what must fail |
| `source_ref` | an inspected source ID, a drill, an exam check, or a batch report |

Then raise the version, copy the old tree to `training/suite/history/` and delete the copy before it (`tree-v3.json` stays, a test uses it; Git keeps the rest), add the new node's full targets to `target_sessions_minimum`, and run `--sync` in the same commit. `suite_gate.py` refuses hollow leaves. Never add near-duplicates to raise the count. If a run finds no new skill, the log says where it looked.

## Changing what agents rely on
- If a drill fails in even one case, correct the concept or the drill's measurement, say which, and repeat. A drill that cannot fail does not count.
- Report the training curve, not only the final number.
- After growing the example set, audit it (`build.py audit SRC 400`) and retrain the finder (`learn_reference.py --write`).
- Re-check a new skill in a later run, and update any older concept it changes.
- A concept becomes `verified` only through an inspected source, a drill, a lab check or an exam. If it later fails, it goes back to `draft`.
- Any change to a maker or grader in `exams/` needs a fresh round of 8 unused briefs.
- Choose nothing using test data. When a plateau is real, change the data, inputs or question instead of adding runs.
- Compare agents with `harness/compare.py` only when the user asks: save the plan first, keep graders out of reach, count every file, report limits.

## Stop and report
More than **10** failing tests, a headless engine run over **300 s**, a missing required binary, or a check still failing after **3** attempts. Push the Git branch with the failure logged; leave `learned/latest` alone.
