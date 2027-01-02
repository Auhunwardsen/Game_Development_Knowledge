# Game Development Knowledge
A portable game development harness for people and AI agents working on 2D and 3D games: a tested skill tree, 28 topic guides, 10-discipline AAA pipelines, hands-on exams, working examples, and a loop that keeps improving them. Any person or AI agent can use it.

For procedural character work, see the [updated IK/FK pipeline](docs/RIG_PIPELINE.md) for role handoffs, rig intake and verification, and [MetaHuman and digital humans](docs/METAHUMAN_AND_DIGITAL_HUMANS.md) for UE 5.6–5.9 digital humans, Mutable anti-clipping, licensing guardrails and CC0 cross-engine alternatives.

See the [studio charter](docs/STUDIO_CHARTER.md) for the production cycle, department handoffs and independent review, the [10-discipline AAA baseline pipelines](docs/AAA_DISCIPLINE_PIPELINES.md) for free-toolchain production workflows and non-restrictive Tier 1/Tier 2 gates, and the [integration contract](docs/INTEGRATION_CONTRACT.md) for single-source-of-truth coordinates, units, normal maps and ORM packing.

## Start in your game

Each game is its own project in its own repository. Open the game's folder and run one command. In PowerShell:

```powershell
irm https://raw.githubusercontent.com/Auhunwardsen/Game_Development_Knowledge/main/brain.py -OutFile brain.py; python brain.py
```

It copies the newest skills, rules, checks and tools into the game and tells every agent there how to use them. Later, `python brain.py` brings in what is new and offers the game's own general lessons back, after a yes. The two projects are never linked, and no game files come here. See [give a game the brain](COMMANDS.md#give-a-game-the-brain) for Mac, Linux and details. Only report a task complete when `python .brain/gdk.py finish ID` succeeds.

For optional machine-wide setup see [SETUP_AGENT.md](SETUP_AGENT.md).

Use the [command reference](COMMANDS.md) to give a game the brain and verify delivery.

## For people
| You want | Go to |
|---|---|
| The topics | [docs/INDEX.md](docs/INDEX.md) |
| 10-discipline AAA pipelines & free tools | [docs/AAA_DISCIPLINE_PIPELINES.md](docs/AAA_DISCIPLINE_PIPELINES.md) |
| MetaHuman 5.6–5.9 & CC0 digital humans | [docs/METAHUMAN_AND_DIGITAL_HUMANS.md](docs/METAHUMAN_AND_DIGITAL_HUMANS.md) |
| Coordinates, units, normal maps & ORM | [docs/INTEGRATION_CONTRACT.md](docs/INTEGRATION_CONTRACT.md) |
| The skill tree | [docs/FULL_SKILL_TREE.md](docs/FULL_SKILL_TREE.md), with a rule and a test for each skill in [docs/CONCEPTS.md](docs/CONCEPTS.md) |
| What is tested and what is not | [docs/LEARNING_SCOPE.md](docs/LEARNING_SCOPE.md) |
| Research behind the rules | [docs/SCIENTIFIC_EVIDENCE.md](docs/SCIENTIFIC_EVIDENCE.md) |
| Working examples | `lab/godot/`, `lab/blender/` |
| Tools and how they connect | [docs/GAME_CREATION_TOOLCHAIN.md](docs/GAME_CREATION_TOOLCHAIN.md) |
| What changed, run by run | [docs/RUN_LOG.md](docs/RUN_LOG.md) |

`main` is the reviewed version. `learned/latest` tracks curator promotions and can lag behind reviewed changes.

**What this is not.** The topic guides are engineering guidance, not finished game systems. "Verified" means a source was read or a check passed under stated conditions. "Draft" means nobody has checked it yet. Exams use small assets made by our own scripts. Nothing here changes the weights of any AI model, and tool discovery never auto-downloads or auto-installs programs. Engine checks run in Godot. Files are checked for Unreal conventions, but nothing has run in the Unreal editor.

## What is where
| Folder | Holds | Copied into games |
|---|---|---|
| `agents/` | Roles, and who does what | Yes |
| `skills/` | Short cards and how-to guides | Yes |
| `docs/` | Standards, guides and game terms | Most |
| `exams/` | Graders, with good and broken test samples | Without the samples |
| `harness/` | Task briefing, project settings, record forms | Most |
| `tools/` | Commands and the parts of Creator Studio | Yes |
| `studio/` | One finished page that Creator Studio is built from | Yes |
| `research/` | Research sheets and source lists | Yes |
| `training/` | How the skills were learned | Three files |
| `lab/` | Trials in Blender, Godot and Unreal | No |
| `examples/` | Creator Studio practice work | No |
| `lessons/` | Lessons that games sent back | No |
| `tests/` | Tests of this repository | No |
| `local_pc/`, `skills-combined/` | PC setup, and the one-file skill package | No |

A game's own assets never belong here. What a game gets is listed in `harness/game_copy.json`.

## For any AI agent
1. Read [AGENTS.md](AGENTS.md), then pick one role in [agents/ROUTING.md](agents/ROUTING.md).
2. Read the one-page cards for what you are making in [Creator Studio basics](skills/creator-studio/SKILL.md), then ask for only what you need: `python3 tools/concepts.py --brief "vehicles"`, `python3 tools/search_knowledge.py "physics timestep"`, or `python3 harness/doctor.py --recommend "<task>"` (reports installed and optional free tools from the 88-entry `harness/toolbox.json` registry with `auto_install: false`).
3. Check your result without restricting creative direction: run `python3 exams/run.py --tier a` (`--mode engine_gate` for Tier 1 hard engine/safety invariants or `--mode craft_advisory` for `style_profile`-scoped craft telemetry), `--tier b` for installed external tools, or `python3 tools/run_test_group.py tier0` (`tier0`..`tier3`) across the 16 domain suites. Missing tools are reported as `SKIPPED`.

Needs Python 3.11 or later with NumPy, SciPy and Pillow, plus FFmpeg. Blender, Godot, Unreal and the other tools are optional: `lab/run_lab.sh APPS_DIR` and `lab/install_tools.sh APPS_DIR` install most of them.

## Global Cross-Agent Setup
Installs the five skills and a short pointer to this repository for every AI coding agent on your computer, once. Needs Git and Python 3.11 or later.

**macOS or Linux**
```bash
# 1. Get the reviewed harness (or, in an existing clone: git switch main && git pull)
git clone --branch main https://github.com/Auhunwardsen/Game_Development_Knowledge.git ~/Game_Development_Knowledge
cd ~/Game_Development_Knowledge
# 2. Preview. This changes nothing.
python3 tools/install_global_agents.py --dry-run
# 3. Install for all agents. To choose agents, or copy instead of linking, use this line instead:
#    python3 tools/install_global_agents.py --agents claude,codex --mode copy
python3 tools/install_global_agents.py
# 4. Check: running the same command again should say "nothing to do"
python3 tools/install_global_agents.py
ls -l ~/.agents/skills ~/.claude/skills; grep -A3 "Game_Development_Knowledge:START" ~/.claude/CLAUDE.md ~/.codex/AGENTS.md ~/.gemini/GEMINI.md
```

**Windows (PowerShell).** If `python3` is not found, type `py` instead.
```powershell
# 1. Get the reviewed harness (or, in an existing clone: git switch main; git pull)
git clone --branch main https://github.com/Auhunwardsen/Game_Development_Knowledge.git "$HOME\Game_Development_Knowledge"
cd "$HOME\Game_Development_Knowledge"
# 2. Preview. This changes nothing.
python3 tools/install_global_agents.py --dry-run
# 3. Install for all agents. To choose agents, or copy instead of linking, use this line instead:
#    python3 tools/install_global_agents.py --agents claude,codex --mode copy
python3 tools/install_global_agents.py
# 4. Check: running the same command again should say "nothing to do"
python3 tools/install_global_agents.py
Get-ChildItem "$HOME\.agents\skills", "$HOME\.claude\skills"
Select-String "Game_Development_Knowledge:START" "$HOME\.claude\CLAUDE.md", "$HOME\.codex\AGENTS.md", "$HOME\.gemini\GEMINI.md"
```

| Agent | Skills go to | Pointer goes in |
|---|---|---|
| `agents` (shared) | `~/.agents/skills/` | none |
| `claude` | `~/.claude/skills/` | `~/.claude/CLAUDE.md` |
| `codex` | `~/.agents/skills/`, and `~/.codex/skills/` if it exists | `~/.codex/AGENTS.md` |
| `gemini` | `~/.gemini/skills/` | `~/.gemini/GEMINI.md` |
| `copilot` | `~/.copilot/skills/` | none |

- **Restart** or reload each agent, terminal session or editor afterwards, so it reads the new files.
- **Updating:** links follow the clone, so `git pull` is enough. In copy mode, run the same install command again after `git pull`. Keep the clone where it is; if you move it, run the installer again.
- **Windows links** need Developer Mode or an administrator window. Without them the installer says so and copies instead.
- **Your files are safe.** Only the marked block is written in instruction files. A skill of yours with the same name, or a copy you have edited, is left alone and reported.
- An agent that reads both its own folder and `~/.agents/skills/` may list a skill twice. Leave `agents` out of `--agents` to avoid it.
- The pointer makes those agents read this repository's instructions for game work, including later versions you pull.

**5. Uninstall** (same on every system): `python3 tools/install_global_agents.py --uninstall`. An instruction file that held only the block stays, empty.

## Worker roles
| Role | Work |
|---|---|
| [game-specialist](agents/roles/game-specialist.md) | gameplay, physics, AI, multiplayer, levels, UI, story, performance |
| [asset-toolchain](agents/roles/asset-toolchain.md) | models, textures, shaders, sound, export and import |
| [human-animation](agents/roles/human-animation.md) | motion, rigs, BVH |
| [qa-grader](agents/roles/qa-grader.md) | read-only checking |

Workers never change the learning record, and push only their own branch for a pull request the user asked for. They end with `Retrain candidates`, which the curator uses.

## Retraining loop (curator only)
[retrain-curator](agents/roles/retrain-curator.md) runs it: pull, learn from failures and new sources, test, record, push. Its numbers and limits are in that file. Background: [training suite](training/suite/README.md), [harness](harness/README.md), [exams](exams/README.md), [maintenance](docs/MAINTENANCE.md).

To start a run, give an agent this:
> Act as agents/roles/retrain-curator.md. Start with python3 harness/sync.py start retrain/batch-next. Ingest all Retrain candidates from recent worker runs, target the shallowest branches in docs/LEARNING_SCOPE.md, satisfy all numerical contracts, regenerate docs/FULL_SKILL_TREE.md if tree.json changed, pass all gates and ablations with zero regressions, run one final 3-agent release audit, log to docs/RUN_LOG.md, and push via python3 harness/sync.py finish.

## Unattended loop
Runs up to 25 small skill tasks in a row. Each run gets a fresh agent, one random draft or shallow skill, and one read-only researcher.

```bash
git worktree add ../gdk-loop -b my-loop && cd ../gdk-loop   # its own folder, never on main
tools/run_auto_loop.sh --dry-run --runs 3               # only shows the prompts
tools/run_auto_loop.sh --agent codex --runs 25          # or claude, gemini
```

- It works in this folder on the current branch, so give it its own folder as above. It refuses `main` and uncommitted changes.
- Five kinds of task: harden a draft (30%), repair dirty files (25%), one style for three engines (20%), a new broken twin (15%), a search drill (10%). Skills from the last 10 runs are skipped, and areas that failed lately come up more often.
- After each run it checks the audit, the tests and the harness. Pass: one commit. Fail or no change: the work is saved under `refs/auto-loop/` and undone; `logs/last_failure.log` says why and how to get it back. It stops after 3 failures in a row.
- A run that changes the tests, the gates or other protected files, loses verified skills or lessons, or changes too much is refused.
- Stop after the current run: `touch logs/STOP_LOOP`. Results: `python3 tools/loop_dashboard.py`. Review: `git diff $(cat logs/session_start_sha)..HEAD --stat`.
- Limits: 12 minutes per agent, 10 per check, 180 per session. All options: `--help`.
- It never pushes. It needs Bash (on Windows: WSL or Git Bash).
- Live editors and a tool check for your PC: [local_pc/README.md](local_pc/README.md).

## Scope and rights
- **This repository is public.** Anyone can read it.
- **No license has been chosen for the original work here** (guides, scripts, examples, synthetic assets). Until the owner adds a `LICENSE` file, normal copyright applies: being able to read it is not permission to reuse it.
- **Third-party text keeps its own license.** `harness/datasets/items/` quotes short passages from open-source projects, credited with license links in [harness/datasets/NOTICE.md](harness/datasets/NOTICE.md). GPL, LGPL and Creative Commons terms still apply to those passages.
- **Research sources** in `training/suite/ledger.json` and `docs/SCIENTIFIC_EVIDENCE.md` are links with short findings in our own words. The works belong to their authors.
- **Motion data.** No raw recordings are included. The HumanML3D index is a list of file names from [its official repository](https://github.com/EricGuo5513/HumanML3D), not motion. Derived results credit HOLD and G1 Moves (CC BY 4.0) in [training/human-motion/README.md](training/human-motion/README.md).
- **Training on a source and redistributing it are separate permissions.** Neither follows from a page being public. See [docs/RESEARCH_AND_TRAINING.md](docs/RESEARCH_AND_TRAINING.md).
- Never commit secrets, personal data, or recordings of people without consent.

### Creator Studio
This is the only current Studio. Open [Creator_Studio.html](Creator_Studio.html) offline. One shared dashboard groups model creation, image capture, rigs, animation, VFX, sprites, audio, validation/export, asset exchange, GUI, motion capture, narrative and level workspaces. The GDK Creator and regular Studio engines are packaged as workspace modules under `studio/modules/` and use one shared navigation bar. See [Creator Studio build instructions](COMMANDS.md#creator-studio), [asset exchange](docs/STUDIO_EXCHANGE.md) and [skeletal alignment](docs/SKELETAL_ALIGNMENT.md).
