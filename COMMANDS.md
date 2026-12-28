# Game Development Knowledge commands

Use PowerShell and Python 3.11 or later. Start in the hub checkout. Run each section separately. See the [master blueprint](docs/MASTER_BLUEPRINT.md) for responsibilities and review policy.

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

Review the example and substitute actual project values before use. Consult [studio.json](harness/studio.json) for one or two role IDs. Engines are ue5, godot, unity and custom. Styles are 2d, hd2d, 3d and voxel. Add an optional `--profile` matching a hub profile. The command installs a hook, updates local Git configuration and the private registry, protects the inbox and creates missing files.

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

## Game work and verification

```powershell
python -B harness/context.py "describe the task" --project-dir "$Game"
python harness/doctor.py --project-dir "$Game"
python harness/milestone_hook.py --project-dir "$Game" --mode milestone
python exams/studio/grade_delivery.py --project-dir "$Game"
python harness/milestone_hook.py --project-dir "$Game" --mode final
```

Use the milestone and final commands at their respective stages. Record approval only after human review. See [delivery evidence](docs/STUDIO_CHARTER.md).

## Curator intake and review

Use a dedicated curator shell in a clean hub. Choose a fresh branch name. Collection refreshes the private queue and preserves game inboxes. Review every candidate for scope and rights.

```powershell
$env:AGENT_ROLE = "retrain-curator"
python harness/sync.py start curator/lesson-review
python harvest_lessons.py
```

After writing and independently checking the paired tests described in the charter, supply the real candidate ID, reviewed rule and test class.

```powershell
python harvest_lessons.py --promote "$Id" --rule "$Rule" --suite "$Suite"
git diff
python -m unittest discover -s tests
python tools/audit_repository.py
python harness/verify.py
python harness/doctor.py
python harness/gate.py
```

Commit only reviewed hub files. With explicit publishing authorization, the curator runs `python harness/sync.py review` to push the clean curator branch for a PR. The separate [retraining workflow](agents/roles/retrain-curator.md) uses `finish "commit message"` and can advance learned/latest. Never push directly to main.
