# Game Development Knowledge
A portable game development harness for people and AI agents working on 2D and 3D games: a tested skill tree, 28 topic guides, 10-discipline AAA pipelines, hands-on exams, working examples, and a loop that keeps improving them. Any person or AI agent can use it.

For procedural character work, see the [updated IK/FK pipeline](docs/RIG_PIPELINE.md) for role handoffs, rig intake and verification, and [MetaHuman and digital humans](docs/METAHUMAN_AND_DIGITAL_HUMANS.md) for UE 5.6–5.9 digital humans, Mutable anti-clipping, licensing guardrails and CC0 cross-engine alternatives.

See the [production pipeline](docs/PRODUCTION_PIPELINE.md) for coordinator planning, department handoffs and independent integration review, the [10-discipline AAA baseline pipelines](docs/AAA_DISCIPLINE_PIPELINES.md) for free-toolchain production workflows and non-restrictive Tier 1/Tier 2 gates, and the [integration contract](docs/INTEGRATION_CONTRACT.md) for single-source-of-truth coordinates, units, normal maps and ORM packing.

## Start in your game

Keep the harness in a separate Git checkout. With Git and Python 3.11+ installed, run these commands from your game repository if the harness is in a sibling folder.

```sh
python "../Game_Development_Knowledge/gdk.py" setup
git gdk catalog
git gdk recommend "Implement a buffered jump"
git gdk doctor
git gdk task "Implement a buffered jump" --maker gameplay-builder
```

For a brand-new folder outside Git, add `--init-git --scaffold` (`python "../Game_Development_Knowledge/gdk.py" setup --init-git --scaffold`) to auto-initialize Git, engine `.gitignore` rules, and a starter `STYLE_GUIDE.md`. Later, run `git gdk sync` inside any game (or `python gdk.py sync-all` from the hub) to refresh managed `gdk-*` agent and skill pointers whenever the hub updates. Setup detects the engine (including local Unreal GUIDs mapped in `harness/local-private/engine_versions.json`) and installs project-local instructions. Use [the project guide](COMMANDS.md#use-the-harness-in-a-game) for engine overrides, target budgets, missing skills and independent QA. Only report a task complete when `git gdk finish ID` succeeds.

For optional machine-wide setup see [SETUP_AGENT.md](SETUP_AGENT.md).

Read the [master blueprint](docs/MASTER_BLUEPRINT.md) for the production and learning workflow. Use the [command reference](COMMANDS.md) to attach a game, protect its local inbox and verify delivery.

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

## Studio V20

The nine-room Studio includes a shared Project workspace with bounded metadata recovery, asset dependencies, adaptive device quality, and native preflight. It also includes a Production Center with workspace settings, directional skeletal rotation export, an eight-cue Foley mixer, and scoped delivery evidence. The model room adds an on-demand GPU factor-material preview. Offline conversion, native rendering, performance evidence and remaining limits are documented in [Studio V20](docs/STUDIO_V20.md).

## For any AI agent
1. Read [AGENTS.md](AGENTS.md), then pick one role in [agents/ROUTING.md](agents/ROUTING.md).
2. Ask for only what you need: `python3 tools/concepts.py --brief "vehicles"`, `python3 tools/search_knowledge.py "physics timestep"`, or `python3 harness/doctor.py --recommend "<task>"` (reports installed and optional free tools from the 88-entry `harness/toolbox.json` registry with `auto_install: false`).
3. Check your result without restricting creative direction: run `python3 exams/run.py --tier a` (`--mode engine_gate` for Tier 1 hard engine/safety invariants or `--mode craft_advisory` for `style_profile`-scoped craft telemetry), `--tier b` for installed external tools, or `python3 tools/run_test_group.py tier0` (`tier0`..`tier3`) across the 16 domain suites. Missing tools are reported as `SKIPPED`.

Needs Python 3.11 or later with NumPy, SciPy and Pillow, plus FFmpeg. Blender, Godot, Unreal and the other tools are optional: `lab/run_lab.sh APPS_DIR` and `lab/install_tools.sh APPS_DIR` install most of them.

## Global Cross-Agent Setup
Installs the four skills and a short pointer to this repository for every AI coding agent on your computer, once. Needs Git and Python 3.11 or later.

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

Workers never push or change the learning record. They end with `Retrain candidates`, which the curator uses.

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

### Studio Asset Exchange

The existing Studio Hub now includes a seventh room for curated resource discovery, local multi-format imports, original-file export, raster conversion, PCM WAV export and rights-aware inventory metadata. See [Studio Asset Exchange](docs/STUDIO_EXCHANGE.md).

### Workspace v2: GUI design and motion
The Studio Hub now has a grouped sidebar, visual GUI Designer (menu/HUD/inventory/settings) and Motion Capture room. An actual CC0 video-derived feature-track sample is included; optional pose inference uses a local verified MediaPipe model. See [Workspace v2](docs/STUDIO_WORKSPACE_V2.md).

### Skeletal alignment and capture compliance (Studio V3)
Open **Motion Capture → Skeletal alignment**. Inspect original vs repaired skeleton, correct named joints, import target bone proportions, mark calibrated foot contacts, and recheck before positional glTF export. See [Skeletal alignment](docs/SKELETAL_ALIGNMENT.md) for the profile and its limitations.

### Studio visual interface (V4)
The refreshed Studio shell keeps all nine rooms, with a sticky toolbar, workspace quick search (Ctrl/Cmd+K), a collapsible navigation rail and compact/comfortable spacing. See [Studio interface V4](docs/STUDIO_INTERFACE_V4.md).

### Studio integrated asset trial (V5)
The V5 patch guard stages and validates supported edits before applying them, rejects unsafe paths and invalid parameters, and reports deferred recipe work separately. The attached trial package includes an isolated CC0-textured crate, video-feature-inspired positional motion, tuned SFX, a native Godot scene, and independent reviewer reports. See [integrated trial](docs/STUDIO_INTEGRATION_TRIAL.md).

### Contextual audio and foley matching (V6)
Sound & Mix now includes Sound-to-Event Match to reject incompatible physical actions, surfaces, modes, duration and provenance. A real CC0 crate-drag recording was measured and aligned to the V5 prop trial; human audition remains pending. See [audio match workflow and research](docs/STUDIO_AUDIO_MATCH_V6.md).

### Studio V23 — narrative and reliability candidate
Open [Game_Knowledge_Studio_V23.html](Game_Knowledge_Studio_V23.html) offline. Adds a story bible, conditional plot map, playable campaign graph, reachable-state QA, explicit local story saves, safer workspace recovery, and orientation-independent 3D fit. The prior rooms and local sample bundle remain intact. See [V23 release notes](docs/STUDIO_V23.md).

### Studio V24 — animation workstation
Open [Game_Knowledge_Studio_V24.html](Game_Knowledge_Studio_V24.html) offline. Restores horizontal workspace navigation and introduces the overview, enlarged orbit/planar motion editor, part outliner, inspector and synchronized timeline, retaining all V23 rooms. See [V24 release notes](docs/STUDIO_V24.md).

### Studio V25 — workspace shell and rig/keyframe editors
Open [Game_Knowledge_Studio_V25.html](Game_Knowledge_Studio_V25.html) offline. Every editor room shares one docked workspace; Animation adds an undoable keyframe editor with per-key easing and an engine-ready clip export, Motion Capture adds rig/bone editing plus glTF 2.0 export with rotation channels and an optional skin (validated by the official glTF validator) for Unreal Engine 5.9 and future engines, Model and Sound & Mix export tuned GLB/WAV files in the browser, Narrative adds numeric variables, and Asset Exchange records CC0/free asset sources. See [V25 release notes](docs/STUDIO_V25.md).
