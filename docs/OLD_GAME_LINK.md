# Old game link

Only for games that were set up with `gdk.py setup` or `attach_game.py` and still point to a folder on one PC. New games use [the one command](../COMMANDS.md#give-a-game-the-brain).

## Leave the old link

A game that was set up with `gdk.py setup` points to a folder on one PC. First run `python brain.py` in it. Then remove the link: `git config --local --remove-section gameknowledge`, `git config --local --unset alias.gdk`, delete the line with `milestone_hook.py` from `.git/hooks/post-commit`, and delete `.gdk_link.json` (its settings are now in `GAME.md`) and the `gdk-*` files in `.agents`, `.claude`, `.codex`, `.gemini` and `.github`. In `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `.github/copilot-instructions.md`, delete the text that says "Use the trusted hub". In the old folder on the PC, take the game's line out of `projects.json`; that folder no longer reads or changes a game that has `.brain/`. Look through the old `GDK_INBOX.md` and move good lessons to `LESSONS.md`.

## Set up

Keep a trusted Git checkout of the harness outside your game. Git and Python 3.11+ are required. The example assumes the checkout is named `Game_Development_Knowledge` next to your game. Use `python3` or `py -3` where appropriate. Start in the **game repository root**.

```sh
python "../Game_Development_Knowledge/gdk.py" setup
```

Add `--init-git` for a new game outside any existing repository, `--scaffold` to generate a starter engine `.gitignore` and `STYLE_GUIDE.md` if missing, and `--profile <name>` to bind an optional hub profile. You can also run setup from the hub with `--project-dir "../My Game"`. Once attached, run `git gdk recommend "<task>"` for zero-install free tool recommendations, `git gdk doctor` to audit project wiring, and `git gdk sync` (or `python gdk.py sync-all` from the hub) to refresh managed `gdk-*` agent/skill pointers after pulling hub updates. Each teammate runs setup once after cloning. Repeat with the new path if the hub moves. The game and hub must remain independent Git repositories.

## What setup changes

- The game gets a portable `.gdk_link.json`, local Git alias and post-commit hook, and an ignored `GDK_INBOX.md`. Adding `--scaffold` also generates engine-specific `.gitignore` exclusions (`Intermediate/`, `Saved/`, `.godot/`, `[Ll]ibrary/`, etc.), `Content/` + `Config/` folders on UE5, and a starter `STYLE_GUIDE.md` pre-filled with a non-restrictive `style_profile` if missing. Machine paths stay in local Git metadata and the ignored hub registry. Task records live under the worktree's Git metadata. They are private to this checkout and do not travel with commits.
- The installer creates missing instructions, skill pointers and worker definitions (`gdk-*`) for shared `.agents/`, Claude, Codex, Gemini and GitHub (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`). Review new files before committing them. Existing root instructions are always preserved; running `git gdk sync` (or `gdk.py setup --refresh-agents`, or `python gdk.py sync-all --prune-missing` from the hub) updates only the managed `gdk-*` pointer files when the hub upgrades. Use `--no-agents` to omit the extra platform files.
- Restart your coding client to discover local definitions. Native discovery and delegation depend on client support and settings. The catalog and commands also work directly. Curator permissions remain separate from game development.
- Setup detects Unreal 5 from a single `.uproject` (including local Unreal `{GUID}` values mapped in `harness/local-private/engine_versions.json`), Unity from `ProjectSettings/ProjectVersion.txt`, Godot from the version in `project.godot` features, and custom engines from a root `gdk-engine.json` with a string `version`. Supply `--version` only when metadata is missing or an Unreal GUID is unmapped. Select `--engine ue5|unity|godot|custom` for mixed projects.
- Creative settings start unspecified. Fill in missing details with, for example, `git gdk setup --style 2d --genre platformer --perspective side --implementation GDScript --profile <optional_profile>`. Styles are `2d`, `hd2d`, `3d` and `voxel`. Existing choices are protected. Review any deliberate changes in the game link before reattaching.

Several games can share one checkout of this repository. Keep using the same one for updates, because its private list of games finds their inboxes. To move to another, keep the old one, transfer reviewed commits through Git and run setup again for each game. A ZIP is a snapshot and cannot sync. Keep drive letters, editor locations (`harness/local-private/tool_paths.json`), custom Unreal GUIDs (`harness/local-private/engine_versions.json`) and private project names in untracked local files.

Keep `GDK_INBOX.md` ignored: a tracked inbox blocks reattachment and intake. The post-commit hook puts private reports in the game's Git folder and never promotes lessons. Read a task's knowledge with `python -B harness/context.py "task" --project-dir PATH`.

## Manual attachment without the Git alias

Use a trusted harness checkout outside the game. Use a separate Git repository for each game. From the hub, run the following with your own project path and settings. Use `python` or `py -3` in place of `python3` where appropriate.

```sh
python3 -B harness/context.py --catalog
python3 -B attach_game.py --project-dir "../My Game" --engine godot --version 4.4 --style 2d --genre platformer --perspective side --implementation GDScript --roles gameplay
```

Choose an engine (`godot`, `unity`, `ue5`, `custom`) and style (`2d`, `hd2d`, `3d`, `voxel`) from [the studio settings](../harness/studio.json). Use the game's actual version. Profiles are optional. Attachment registers a local Git hook and hub location, protects the private inbox and creates missing instructions. If the game already has AGENTS.md, keep it and add the lookup below to your own agent instructions. No global install is needed.

From the **game root**, check that the hub points to your trusted checkout before running its scripts.

```sh
# macOS or Linux
hub="$(git config --local --get gameknowledge.hub)"
printf '%s\n' "$hub"
python3 -B "$hub/harness/context.py" --catalog
python3 -B "$hub/harness/context.py" "test jump controls" --project-dir . --roles ui qa
```

```powershell
# Windows
$Hub = git config --local --get gameknowledge.hub
$Hub
python -B "$Hub/harness/context.py" --catalog
python -B "$Hub/harness/context.py" "test jump controls" --project-dir . --roles ui qa
```

Paths in the catalog are relative to the hub. Follow `agents/ROUTING.md` and load only relevant skill files. The catalog lists instructions available to your agent. It does not launch agents or grant permissions. Omit `--roles` to use the game's defaults. One or two overrides apply only to this lookup.

Share the reviewed `.gdk_link.json`, instructions and ignore rule with teammates. Each teammate runs `python3 -B attach_game.py --project-dir "../My Game"` from their own hub after cloning. Repeat after moving the hub. Keep local Git configuration, inbox and registry private.

## Locate the hub

```powershell
$Hub = (git rev-parse --show-toplevel)
$Game = (Resolve-Path (Read-Host "Existing game directory")).Path
git status -sb
git remote -v
git -C "$Game" status -sb
```

For an already attached game, start in its root instead and resolve the hub from local Git configuration.

```powershell
$Game = (git rev-parse --show-toplevel)
$Hub = git config --local --get gameknowledge.hub
if (!$Hub -or !(Test-Path "$Hub/attach_game.py")) { throw "Locate the hub checkout and reattach" }
Set-Location -LiteralPath $Hub
```

## New game only

Create the project in the intended engine first. Initialize an independent repository and set up the engine's ignore rules before staging files. Keep legacy separate Git metadata intact.

```powershell
git -C "$Game" init -b main
git -C "$Game" lfs install --local
git -C "$Game" lfs track "*.uasset" "*.umap" "*.png" "*.wav" "*.fbx" "*.glb"
```

## Attach from the hub

Review the example and substitute actual project values before use. Consult [studio.json](../harness/studio.json) for one or two role IDs. Engines are ue5, godot, unity and custom. Styles are 2d, hd2d, 3d and voxel. Add an optional `--profile` matching a hub profile. The command installs a hook, updates local Git configuration and the private registry, protects the inbox and creates missing files.

```powershell
python attach_game.py --project-dir "$Game" --engine ue5 --version 5.9 --style hd2d --genre RPG --perspective "side view" --implementation Paper2D --roles technical-art
git -C "$Game" check-ignore -v GDK_INBOX.md
git -C "$Game" status --short
git -C "$Game" remote -v
```

Review the game files and stage intended paths individually, including .gdk_link.json and .gitignore. Configure the game's own remote and obtain authorization before publishing. After cloning or moving the hub, reattach with `python attach_game.py --project-dir "$Game"`. If the game moved, also supply `--moved-from "$OldGame"` once the old registered directory is gone.

## Inbox migration

If `git -C "$Game" ls-files -- GDK_INBOX.md` lists the inbox, preserve a private backup before migrating. Resolve staged edits first. Run from the hub.

```powershell
git -C "$Game" rm --cached -- GDK_INBOX.md
if ($LASTEXITCODE) { throw "Review inbox index changes" }
python attach_game.py --project-dir "$Game"
git -C "$Game" check-ignore -v GDK_INBOX.md
git -C "$Game" diff --cached --stat
```

Review and stage the ignore rule with the index deletion. Commit both together in the game. This keeps local content and leaves earlier history intact. Other checkouts should back up their inbox before pulling the deletion and reattach afterward.
