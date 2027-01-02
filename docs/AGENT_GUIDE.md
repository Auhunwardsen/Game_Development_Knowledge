# Agent guide
The details behind [AGENTS.md](../AGENTS.md). These are rules too. Read only the part your task needs.

## Versions
- For an attached game, honor its pinned engine and tool versions, and report the version you actually tested.
- For hub work use the newest stable release of every tool, unless a known bug makes it unusable for the job; then use the newest one that works and write down the bug. No previews or betas.
- **Hub Unreal reference target: 5.9.** Give answers for 5.9, name the version when a fact comes from an older one, and never call an Unreal result tested without a 5.9 run.
- Details: [GAME_CREATION_TOOLCHAIN.md](GAME_CREATION_TOOLCHAIN.md).

## Strictness
Strictness is the user's choice, passed as `--mode` to `tools/resolve_spec.py` and `exams/run.py --file` (`exams/modes.py`).

| Mode | What blocks |
|---|---|
| `shipping` (default) | every check |
| `vertical_slice` | what `prototype` blocks, plus engine breakers: normals, color space, open meshes, rigs, sample rate, clipping, memory |
| `engine_gate` | Tier 1 only: engine, safety, save, authority and determinism failures. Tier 2 craft checks become `WARN` |
| `craft_advisory` | nothing from Tier 2; it only logs craft results |
| `prototype` | unreadable files, crashes and scale mix-ups of about 100 times |

- A `"style_profile"` (`"stylized"`, `"npr_cel"`, `"retro_lowpoly"`, `"pixel_hd2d"` or `"arcade_custom"`) turns Tier 2 photoreal and genre taste checks into `OVERRIDE`. It never waives Tier 1 engine, safety, scale or determinism checks.
- A `creative_override` names one check and a reason, and only the user may ask for it.
- `shape_craft` is the one craft check that `shipping` scores; in the other modes it only warns.

## Skill check
- `python3 tools/skill_gate.py new AUDIT.json` starts an audit, which stays with the game.
- Small task: `--only` and the tree branches it touches. Milestone: all skills. ("Tree branch" means a skill-tree category; "Git branch" a saved line of changes.)
- Each skill needs evidence and a check that can be repeated, or a reason why it does not apply.
- `python3 tools/standards.py "TASK"` prints the standard rows that fit and the titles of the rest, so nobody reads all three files. The audit still judges every row.
- While building, `--mode engine_gate` reports Tier 2 creative standards as `advisory`. `shipping` requires all verdicts.
- Environments, assets, shaders and scenes also load [the technical artist role](../agents/specialists/technical-artist.md) and add `--only standard`. All game work follows [the production standard](PRODUCTION_STANDARD.md). An attack or ability follows [its whole chain](ATTACK_COHESION.md).
- Every full audit ends by naming a technical aspect the standard lacks, or saying where it looked. Hub work adds it to the standard's additions; game work writes it in the inbox.

## Starting programs
- Never open and close a program per check. `exams/app_guard.py` (`toolbox.sh` uses it) keeps one Blender for the whole run.
- Without windows: `--background` (Blender), `--headless` (Godot), `-batchmode -nographics` (Unity), `-nullrhi` with `UnrealEditor-Cmd` (Unreal).
- Set everything that needs a restart before the first start. `python3 exams/mcp_client.py` is the read-only connection check.

## Profiles and rule layers
| Layer | Where | Holds |
|---|---|---|
| A, hard | `exams/grade_*.py` | only what breaks an engine, crashes, clips, bursts memory or contradicts the project's own story and data. Never taste |
| B, craft | `harness/playbook.json`, `harness/profiles/`, `harness/critic_rubrics.json`, `harness/craft_baseline.json` | how things are usually built: modifier order, mesh or normal map, bevel habits, unlit base color, varied roughness, packed maps. Advice |
| C, look | the asset's own reference pack and `creative_override` | bevel sharpness, relief depth, colors, wear and texture of this one asset. Never averaged into A or B |

- Never write a genre, art style, camera perspective or plugin workflow (such as HD-2D, PaperZD or an RPG system) into AGENTS.md or a global `exams/grade_*.py`. A grader takes such choices from the brief or spec.
- One profile per game, `harness/profiles/<project_name>.json`: genre, 2.5D or 3D, sprites or meshes, target plugins, style overrides. Values the resolver knows go under `rules`; the rest goes in a `project` block, which agents read directly.
- Its `default_mode` applies when `resolve_spec.py` gets no `--mode`. Pass the spec's `grading_mode` on to `exams/run.py --file`.
- Changing style means changing the profile, never the harness. Setting up a profile when the user starts a game is project setup, not a retrain run. Workers propose profile changes; they do not write to `harness/`.
- This repository is public: story and other unannounced details stay in a brief inside the game's own project.

## Sub-agents
- Paste in its role file, the `context.py` output for its task, the engine and its file limits.
- Agents working at the same time get separate files.
- A read-only role reports its handoff lines to whoever started it.

## Game setup and milestones
- Once per game, and again for updates: `python brain.py` in the game's folder ([give a game the brain](../COMMANDS.md#give-a-game-the-brain)). The next two lines are only for games on the old link.
- Once per game: `python3 gdk.py setup --project-dir <path>`; add `--init-git --scaffold` for a brand-new project. `attach_game.py` does a minimal link. `python3 tools/handoff.py new DIR` starts the game's handoff.
- After hub updates: `git gdk sync` in the game, or `python3 gdk.py sync-all --prune-missing` from the hub, refreshes the managed `gdk-*` pointers. `git gdk doctor` and `git gdk recommend "<task>"` work inside attached games.
- When checking off a milestone or completing a final or release task, always run `python3 harness/milestone_hook.py --project-dir <path> --mode <milestone|final>` before reporting completion. Releases use `final`.
- Name any queued retrain summary or blocked check in the final message. Never promote automatically.

## Adding things
- **Evidence.** Game workers write scoped, reusable findings only in `GDK_INBOX.md`. The curator harvests reviewed ones in a separate hub task. Keep logs and private paths out of shared evidence. Synthetic exam fixtures are isolated QA data, never game art.
- **One entry per finding.** Write a finding once, in the file that uses it, with the check that proves it. Anywhere else, link to it. A number that a check and a guide both state goes in `shared_numbers.json`.
- **Records** go in files named `asset-records.json` or `reference-records.json` and must match `harness/schemas/`. IDs stay stable: category ID from `research/category-registry.json`; asset ID = category + batch + unique name; reference ID = source + exact edition; experiment ID = area + hash of its settings. `python3 tools/package_skills.py --sync` regenerates the tree page.
- **Roles and skills** load on demand, never all at once. The five core roles are in `agents/roles/`; extra specialists in `agents/specialists/*.md` follow the same precedence and permission rules. When a bottleneck, quality gap or multi-step workflow keeps coming back, propose a role or skill with a name and a one-line benefit. Create it from `agents/specialists/ROLE_TEMPLATE.md` or the [skill template](SKILL_TEMPLATE.md) only once the user approves. Keep them plain Markdown, so any agent can use them. New PC or agent: [SETUP_AGENT.md](../SETUP_AGENT.md).
- **Tools** that solve a real problem go in the game inbox as scoped `toolbox_candidate` entries. Curators register reviewed ones with `tools/register_tool.py` and a JSON object. `doctor.py --recommend` splits tools already installed from optional free ones; add `--project-dir` when attached, and name the `license` and `install_hint`. Pipelines per discipline: [AAA pipelines](AAA_DISCIPLINE_PIPELINES.md).
- **Pointers stay thin.** AGENTS.md and `.claude/agents/*.md` only say where to look. Craft knowledge lives in `harness/` and is read when needed.
- **The record** is `training/suite/concepts.json`, readable as `docs/CONCEPTS.md`. Assistant memory holds a pointer to it, not a copy. Use the newer descendant of `main` and `learned/latest` through `harness/sync.py start`.
- **Merges.** After a merge run `git fetch`, then `python3 tools/merge_check.py COMMIT` with the last approved commit. It says whether that commit, or its content, reached `main`.
- **Commits.** `quick` runs the tests that use the changed files. `full` runs every test in parallel plus the audit, verify and gate scripts, and includes `tier2`. `tier3` is the long fuzz run. Optional: `git config core.hooksPath .githooks`.

## Studies
Check sizes first (`1k` at most), download to a temporary folder, keep only the anonymous JSON statistics, and delete the files at the end, also after an error. Never keep reference models or textures on disk. `python3 harness/datasets/extract_blender.py --cc0 COUNT --out REPORT.json` does all of this. During development, delete raw `.fbx` and `.glb` downloads once imported or baked to sprites.
