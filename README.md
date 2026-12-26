# Game Development Knowledge
An open, vendor-neutral knowledge base for making 3D games: a tested skill tree, 26 topic guides, hands-on exams, working examples, and a loop that keeps improving them. Any person or AI agent can use it.

## For people
| You want | Go to |
|---|---|
| The topics | [docs/INDEX.md](docs/INDEX.md) |
| The skill tree | [docs/FULL_SKILL_TREE.md](docs/FULL_SKILL_TREE.md), with a rule and a test for each skill in [docs/CONCEPTS.md](docs/CONCEPTS.md) |
| What is tested and what is not | [docs/LEARNING_SCOPE.md](docs/LEARNING_SCOPE.md) |
| Research behind the rules | [docs/SCIENTIFIC_EVIDENCE.md](docs/SCIENTIFIC_EVIDENCE.md) |
| Working examples | `lab/godot/`, `lab/blender/` |
| Tools and how they connect | [docs/GAME_CREATION_TOOLCHAIN.md](docs/GAME_CREATION_TOOLCHAIN.md) |
| What changed, run by run | [docs/RUN_LOG.md](docs/RUN_LOG.md) |

`main` is the reviewed version. `learned/latest` is the newest one that passed every check.

**What this is not.** The topic guides are engineering guidance, not finished game systems. "Verified" means a source was read or a check passed under stated conditions. "Draft" means nobody has checked it yet. Exams use small assets made by our own scripts. Nothing here changes the weights of any AI model. Engine checks run in Godot; Unreal checks are skipped unless Unreal is installed.

## For any AI agent
1. Read [AGENTS.md](AGENTS.md), then pick one role in [agents/ROUTING.md](agents/ROUTING.md).
2. Ask for only what you need: `python3 tools/concepts.py --brief "vehicles"` or `python3 tools/search_knowledge.py "physics timestep"`.
3. Check your result: `python3 exams/run.py --tier a`, then `--tier b` for the tools you have. Missing tools are reported as `SKIPPED`.

Needs Python 3.11 or later with NumPy, SciPy and Pillow, plus FFmpeg. Blender, Godot, Unreal and the other tools are optional.

## Worker roles
| Role | Work |
|---|---|
| [game-specialist](agents/roles/game-specialist.md) | gameplay, physics, AI, multiplayer, levels, UI, story, performance |
| [asset-toolchain](agents/roles/asset-toolchain.md) | models, textures, shaders, sound, export and import |
| [human-animation](agents/roles/human-animation.md) | motion, rigs, BVH |
| [qa-grader](agents/roles/qa-grader.md) | read-only checking |

Workers never push or change the learning record. They end with `Retrain candidates`, which the curator uses.

## Retraining loop (curator only)
[retrain-curator](agents/roles/retrain-curator.md) runs it: pull, learn from failures and new sources, test, record, push. Its numbers and limits are in that file. Background: [training suite](training/suite/README.md), [harness](harness/README.md), [exams](exams/README.md), [maintenance](docs/MAINTENANCE.md).

To start a run, give an agent this:
> Act as agents/roles/retrain-curator.md. Start with python3 harness/sync.py start retrain/batch-next. Ingest all Retrain candidates from recent worker runs, target the shallowest branches in docs/LEARNING_SCOPE.md, satisfy all numerical contracts, regenerate docs/FULL_SKILL_TREE.md and sync mirrors if tree.json changed, pass all gates and ablations with zero regressions, run one final 3-agent release audit, log to docs/RUN_LOG.md, and push via python3 harness/sync.py finish.

## Scope and rights
- **This repository is public.** Anyone can read it.
- **No license has been chosen for the original work here** (guides, scripts, examples, synthetic assets). Until the owner adds a `LICENSE` file, normal copyright applies: being able to read it is not permission to reuse it.
- **Third-party text keeps its own license.** `harness/datasets/items/` quotes short passages from open-source projects, credited with license links in [harness/datasets/NOTICE.md](harness/datasets/NOTICE.md). GPL, LGPL and Creative Commons terms still apply to those passages.
- **Research sources** in `training/suite/ledger.json` and `docs/SCIENTIFIC_EVIDENCE.md` are links with short findings in our own words. The works belong to their authors.
- **Motion data.** No raw recordings are included. The HumanML3D index is a list of file names from [its official repository](https://github.com/EricGuo5513/HumanML3D), not motion. Derived results credit HOLD and G1 Moves (CC BY 4.0) in [training/human-motion/README.md](training/human-motion/README.md).
- **Training on a source and redistributing it are separate permissions.** Neither follows from a page being public. See [docs/RESEARCH_AND_TRAINING.md](docs/RESEARCH_AND_TRAINING.md).
- Never commit secrets, personal data, or recordings of people without consent.
