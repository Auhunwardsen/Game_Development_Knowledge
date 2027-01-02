# Two-step learning
**Step 1, knowledge.** The skill tree, sources, concepts, drills and exams say what is true about making games.
**Step 2, harness.** An agent gets the right part of that knowledge, makes something, is graded strictly, and only lessons that prove themselves are kept.

```
pull -> pick a task -> context pack -> agent makes a file -> separate grader -> pass or fail
 ^                                                                                 |
 +---- push <- all checks <- gate <- test the lesson with and without it <- lesson from the failure
```

| File | Job |
|---|---|
| `sync.py` | `start` selects the newer descendant of `main` and `learned/latest` after fetching; `review` pushes only a clean `curator/*` branch for PR review; `finish` runs all checks, merges newer work, re-checks and pushes. Failing work never moves `learned/latest`. |
| `context.py` | Finds the few concepts, lessons, references and matching verified tools a task needs. |
| `toolbox.json`, `tool_registry.py` | Single Source of Truth for **88** verified free/free-tier engines, plugins, addons, CLIs, starter kits and Fab/Megascans asset sources, with `license`, `install_hint` and zero-install task recommendations (`recommend()`). |
| `doctor.py` | Audits knowledge reachability, profiles and attached game wiring (`--project-dir`), and provides task-scoped `READY` vs optional `RECOMMEND` tool guidance via `--recommend "<task>"` (`auto_install: false`). |
| `training_guard.py` | Code-enforced licensing guardrail blocking MetaHuman, ActorCore and other `NO-AI-TRAINING` or `UE-Only` assets from dataset ingestion and model training (`docs/METAHUMAN_AND_DIGITAL_HUMANS.md`). |
| `project_setup.py` | Turnkey spoke-game detection (including local Unreal `{GUID}` mappings in `local-private/engine_versions.json`), `--scaffold` starter hygiene, and managed `gdk-*` multi-agent pointer sync. |
| `loop.py`, `tasks.json` | Hands out random briefs, grades one submission per brief, logs it in `attempts.jsonl`. |
| `learn_phrases.py`, `phrases.json` | Everyday wording: stored requests and a word list, tested on sealed requests. |
| `learn_said_as.py`, `said_as.json` | Everyday words stored with each skill (`said_as` in concepts.json), tested the same way. |
| `compare.py`, `experiments/` | Matched agent trials with a plan saved first. |
| `playbook.json` | One small entry per lesson, each tied to the failure it came from. |
| `profiles/`, `ontologies/` | Numbers per genre and per kind of part, each with a status and a source. Read by `tools/resolve_spec.py`; most are starting points, not measured. |
| `schemas/` | The form of an asset record, a reference record and a reference brief: dimensions in meters, references, must-have and must-avoid traits. |
| `critic_rubrics.json` | Questions for a reviewer in 8 disciplines. No review has been run. |
| `craft_baseline.json` | How 14 finished CC0 props are built, as ranges. Layer B: what is usual, never a limit. Made by `datasets/extract_blender.py --cc0 14`, which keeps no prop on disk. |
| `evidence.py` | Adds, lists and groups short notes from real runs; finds lessons to prune. |
| `ablate.py` | Builds the same briefs with and without each lesson. |
| `gate.py` | The arithmetic that decides. |
| `evidence.jsonl`, `verify.py` | Two kinds of rows: exam rounds (`code`: seed, fingerprint, outcome, with replay) and run notes (`source`). Rows are only added. |

## Training data
`datasets/` holds at least 10,000 checked examples, with at least 500 in each of the 18 tree branches, and must grow by 2% or more on every run. Tests fail otherwise.
- **Where they come from:** official manuals and code with open licenses, at pinned versions (`sources.json`, credits in `NOTICE.md`). A question is the source's own sentence with the answer's name hidden, or an exact default value. No example is written by a model.
- **Python packages** can be a source too (`pip:` in `sources.json`): `fetch` downloads and unpacks them, and the docstrings are read without running anything. `audit` names every source that is not downloaded, because its examples were not checked.
- **Grow:** `build.py fetch SRC --newest`, `extract_blender.py`, `build.py grow SRC`, `build.py audit SRC 400`, then `learn_reference.py --write`. A session that may not read other Git repositories uses `fetch SRC --newest --packages`. When it prints SOON EMPTY, add a new openly licensed source for that branch.
- **Used for:** the official references in each context pack, the reference finder, and `quiz.py`, which is graded by exact match.
- **Benchmarks** (`benchmarks.json`) stay sealed. GameDevBench has 333 tasks made from tutorial videos and graded by hidden scripts. Its authors zip the tasks so answers do not leak; do not open them for training.
- **Videos:** `datasets/video_queue.json`. Only a transcript, slides or article that was read counts.

First results: on 3,227 held-out questions the learned finder put the right entry first 32.6% of the time against 25.6%, and in the first eight 61.1% against 54.6% (381 fixed, 171 broken). An agent answered 36 of 40 default-value questions from memory; the pack held the answer for all 40, which is not yet a proven difference (p = 0.06). Dictionary synonyms and a learned word model made results worse or no better and were refused. Since the evening of 2026-12-25 production questions come from three sources, and two more cover Unreal Engine plugins and conventions.

## Pass or fail
1. One failed check fails the task. There are no partial passes and no retries on the same brief.
2. The maker never grades itself, and does not see the grader or its limits.
3. A lesson or harness change is adopted only if nothing that passed before fails, on seen and unseen briefs, and the unseen gain has under a 5% chance of being luck (exact paired test).
   For sets of over 1,000 questions, where some answers always move, the rule is: far more fixed than broken (under a 1% chance of luck) and no tree branch measurably worse.
4. Results count only for the exact code that produced them. Any change to a maker or grader needs a new round.
5. A streak says only what it can: 8 passes show a true rate of at least 69%, 59 show 95%.
6. A sealed test is used once. After that, write new tasks.

## Where it stands
- Lessons: see `playbook.json`. In the first test on 40 briefs, 5 were adopted and 3 stayed candidates because their failures were too rare to rule out luck. With 200 more briefs one of those, `compare-takes`, was adopted, and so was a new one from the agent comparison. In the evening run lower-body-to-reach (271 to 300 of 300) and search-many-orders (587 to 600 of 600) were adopted; lift-foot-first is still unproven. On 2026-12-26 step-fits-leg was adopted (389 to 400 of 400, p = 0.016).
- Finding context, everyday wording, fourth sealed test: 15 of 40, up from 9, none lost (p = 0.016), adopted. The first version went from 9 to 23 of 40 on the third set but lost one request, so the gate refused it. All four sealed sets are used up. The goal of 90% is far away: most misses use everyday words no stored request has.
- Everyday wording, 2026-12-26: failure descriptions and a `said_as` list per skill are now searched, and results come in order of score. Right skill in the first three: 3 to 20 of 25 on `messy_requests.json`, which was used for tuning, and 5 to 19 of 25 on `sealed_requests_5.json`, opened once (14 fixed, 0 broken, p < 0.001). The starting scores already include the new skills. One author wrote both sets and the word lists, so expect less with real users. Only 57 skills have the word list.
- Everyday wording, sixth sealed set, 2026-12-26: the shipped finder had a right skill in the first eight for 26 of 40 requests, plain search for 20. A larger word list got 27 and was refused (p = 0.5). The set is used up. Most misses use words that no earlier request had, so a longer list of the same kind will not reach 90%.
- Everyday wording, seventh sealed set, evening of 2026-12-26: words stored with 455 more skills instead of one shared list. 13 to 21 of 40 in the first eight, 10 to 15 in the first three, none lost (p = 0.004), adopted. This set drew skills at random and was harder; plain search got 9. One author wrote words and requests. The set is used up. Next: requests written by real users or by someone who has not seen the words.
- Everyday wording, eighth sealed set, 2026-12-27: words for 59 more skills, and a skill that shares three word beginnings with the request takes the eighth place. 25 to 30 of 44 in the first eight, none lost (p = 0.031), adopted; the first three stayed at 12. The words were written by the author of the requests, and after them, so expect less. The set is used up.
- Exact default values over five quizzes: an agent 175 of 200 from memory, the context pack 200 of 200 (p < 0.0001). One early miss was only a rounded number, and one answer had been seen before.
- Finding context, second sealed test: 18 of 40 (`requests.json`). Two sealed sets are now used up.
- Finding context, first test: `retrieval.json`. A right concept was in the first 8 for 17 of 28 sealed requests. Learning field weights did not help and was refused. Misses are mostly everyday words that the concepts do not use. Goal: 90%.
- Agents with and without the context pack: 19 of 24 files against 10 of 24, p = 0.006, for about 11% more tokens. Read the limits in `experiments/context-1/README.md` before quoting it.

Based on published work listed under Research and model training in docs/SCIENTIFIC_EVIDENCE.md. Most are preprints, and one is an industry article.
