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
| `sync.py` | `start` pulls the newest `learned/latest`; `finish` runs all checks, merges newer work, re-checks and pushes. Failing work never moves `learned/latest`. |
| `context.py` | Finds the few concepts and lessons a task needs. |
| `loop.py`, `tasks.json` | Hands out random briefs, grades one submission per brief, logs it in `attempts.jsonl`. |
| `playbook.json` | One small entry per lesson, each tied to the failure it came from. |
| `ablate.py` | Builds the same briefs with and without each lesson. |
| `gate.py` | The arithmetic that decides. |
| `evidence.jsonl`, `verify.py` | Seed, code fingerprint and outcome of each exam brief, with replay. |

## Pass or fail
1. One failed check fails the task. There are no partial passes and no retries on the same brief.
2. The maker never grades itself, and does not see the grader or its limits.
3. A lesson or harness change is adopted only if nothing that passed before fails, on seen and unseen briefs, and the unseen gain has under a 5% chance of being luck (exact paired test).
4. Results count only for the exact code that produced them. Any change to a maker or grader needs a new round.
5. A streak says only what it can: 8 passes show a true rate of at least 69%, 59 show 95%.
6. A sealed test is used once. After that, write new tasks.

## Where it stands
- Lessons: see `playbook.json`. In the first test on 40 briefs, 5 were adopted. 3 stayed candidates: they fixed every failure, but failures were too rare to rule out luck.
- Finding context: `retrieval.json`. A right concept was in the first 8 for 17 of 28 sealed requests. Learning field weights did not help and was refused. Misses are mostly everyday words that the concepts do not use. Goal: 90%.
- Agents with and without the context pack: not measured yet. `loop.py report` compares them once both have attempts. Until then nobody may claim that the pack makes agents better.

Based on published work listed under Research and model training in docs/SCIENTIFIC_EVIDENCE.md. Most are preprints, and one is an industry article.
