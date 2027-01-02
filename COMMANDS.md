# Game Development Knowledge commands

Use Python 3.11 or later. The maintenance sections below use PowerShell. Start in the game for setup and in the hub for maintenance. Run each section separately. See the [master blueprint](docs/MASTER_BLUEPRINT.md) for responsibilities and review policy.

## Give a game the brain

One command, in the game's own folder. The first time, in PowerShell:

```powershell
irm https://raw.githubusercontent.com/Auhunwardsen/Game_Development_Knowledge/main/brain.py -OutFile brain.py; python brain.py
```

Mac or Linux: `curl -fsSLO https://raw.githubusercontent.com/Auhunwardsen/Game_Development_Knowledge/main/brain.py && python3 brain.py`. After that it is always `python brain.py`, or tell any agent in the game "run brain.py". It needs Python 3.11 or newer; the finish check also needs Git.

- **Into the game:** the newest skills, rules, checks and tools go into `.brain/`, about 9 MB of text. `AGENTS.md` gets one marked part that tells every agent how to use them, and `CLAUDE.md` and `GEMINI.md` point to it. Commit these files, so that an agent that only has the game's repository has everything.
- **The game's own files:** `GAME.md` (engine, style, characters, decisions), `HANDOFF.md` and `LESSONS.md` are made once and never overwritten. Old versions of edited files in `.brain/`, and of an edited `brain.py`, are kept in `brain_edits/`.
- **Back to the brain:** agents write general lessons in `LESSONS.md`. Each run shows the new ones and asks. After a yes, only those lines go into a pull request here, as `lessons/inbox/<id>.md`, or into a filled-in GitHub page when the `gh` tool is missing. An agent shows you `python brain.py lessons` and, after your yes, sends exactly that text with the code printed under it; if anything changed since, nothing is sent. Names listed in `GAME.md`, file paths and links are refused, but no filter understands a story, so read the text before the yes: this repository is public.
- **No link:** no submodule, remote, shared folder or list of games. `harness/game_copy.json` is the list of what gets copied.
- **Inside the game** run tools from the copy, such as `python .brain/harness/context.py "task" --project-dir .` and `python .brain/gdk.py task "request" --maker NAME`. Where a guide says `git gdk`, use `python .brain/gdk.py`.

In this repository a lesson that arrived is an untested draft. `harvest_lessons.py` puts it in the private queue, and it reaches other games only after a curator promotes it with a paired test ([studio charter](docs/STUDIO_CHARTER.md#attachment-and-review)).

### Leave the old link

A game that was set up with `gdk.py setup` points to a folder on one PC. First run `python brain.py` in it. Then remove the link: `git config --local --remove-section gameknowledge`, `git config --local --unset alias.gdk`, delete the line with `milestone_hook.py` from `.git/hooks/post-commit`, and delete `.gdk_link.json` (its settings are now in `GAME.md`) and the `gdk-*` files in `.agents`, `.claude`, `.codex`, `.gemini` and `.github`. In `AGENTS.md`, `CLAUDE.md`, `GEMINI.md` and `.github/copilot-instructions.md`, delete the text that says "Use the trusted hub". In the old folder on the PC, take the game's line out of `projects.json`; that folder no longer reads or changes a game that has `.brain/`. Look through the old `GDK_INBOX.md` and move good lessons to `LESSONS.md`.

## The old linked setup

Only for games that still use it. New games use [the one command](#give-a-game-the-brain).

Keep a trusted Git checkout of the harness outside your game. Git and Python 3.11+ are required. The example assumes the checkout is named `Game_Development_Knowledge` next to your game. Use `python3` or `py -3` where appropriate. Start in the **game repository root**.

```sh
python "../Game_Development_Knowledge/gdk.py" setup
```

Add `--init-git` for a new game outside any existing repository, `--scaffold` to generate a starter engine `.gitignore` and `STYLE_GUIDE.md` if missing, and `--profile <name>` to bind an optional hub profile. You can also run setup from the hub with `--project-dir "../My Game"`. Once attached, run `git gdk recommend "<task>"` for zero-install free tool recommendations, `git gdk doctor` to audit project wiring, and `git gdk sync` (or `python gdk.py sync-all` from the hub) to refresh managed `gdk-*` agent/skill pointers after pulling hub updates. Each teammate runs setup once after cloning. Repeat with the new path if the hub moves. The game and hub must remain independent Git repositories.

### What setup changes

- The game gets a portable `.gdk_link.json`, local Git alias and post-commit hook, and an ignored `GDK_INBOX.md`. Adding `--scaffold` also generates engine-specific `.gitignore` exclusions (`Intermediate/`, `Saved/`, `.godot/`, `[Ll]ibrary/`, etc.), `Content/` + `Config/` folders on UE5, and a starter `STYLE_GUIDE.md` pre-filled with a non-restrictive `style_profile` if missing. Machine paths stay in local Git metadata and the ignored hub registry. Task records live under the worktree's Git metadata. They are private to this checkout and do not travel with commits.
- The installer creates missing instructions, skill pointers and worker definitions (`gdk-*`) for shared `.agents/`, Claude, Codex, Gemini and GitHub (`CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md`). Review new files before committing them. Existing root instructions are always preserved; running `git gdk sync` (or `gdk.py setup --refresh-agents`, or `python gdk.py sync-all --prune-missing` from the hub) updates only the managed `gdk-*` pointer files when the hub upgrades. Use `--no-agents` to omit the extra platform files.
- Restart your coding client to discover local definitions. Native discovery and delegation depend on client support and settings. The catalog and commands also work directly. Curator permissions remain separate from game development.
- Setup detects Unreal 5 from a single `.uproject` (including local Unreal `{GUID}` values mapped in `harness/local-private/engine_versions.json`), Unity from `ProjectSettings/ProjectVersion.txt`, Godot from the version in `project.godot` features, and custom engines from a root `gdk-engine.json` with a string `version`. Supply `--version` only when metadata is missing or an Unreal GUID is unmapped. Select `--engine ue5|unity|godot|custom` for mixed projects.
- Creative settings start unspecified. Fill in missing details with, for example, `git gdk setup --style 2d --genre platformer --perspective side --implementation GDScript --profile <optional_profile>`. Styles are `2d`, `hd2d`, `3d` and `voxel`. Existing choices are protected. Review any deliberate changes in the game link before reattaching.

### Preview the team

Use `git gdk plan "Create a two-handed sword attack"` for a read-only preview. The [production pipeline](docs/PRODUCTION_PIPELINE.md) explains the handoffs. A task saves its plan. When it spans departments, include `--integration "observed success and cancellation results"` with the review command below.

### Choose a target and start work

```sh
git gdk brief "Implement a buffered jump"
git gdk catalog
git gdk recommend "Implement a buffered jump"
git gdk doctor
git gdk sync
git gdk hardware
git gdk hardware --fps 60 --vram-mib 4096 --ram-mib 8192 --workers 4
git gdk task "Implement a buffered jump" --maker gameplay-builder --compact
```

### Minimum-token progressive disclosure & fast asset/action preflight

To keep context and token usage minimal across any model or coding client, use one briefing per task: `harness/context.py "<task>"` in full, or `git gdk brief "<task>"` as a short dispatch when the rules are already known (`< 150 tokens`: project metadata, `STYLE_GUIDE.md` SHA-8 digest + palette swatches, top 3 skills, top 3 free tools, and verification command) and validate work in one pass using `--compact` delta output (full telemetry, 4-panel PNG proofs, and interactive HTML scrubbers are written to disk without flooding stdout):

```sh
git gdk locate "bell" --compact
git gdk inspect ArtSource/Audio/S_Hit.wav --sync-clip trace.json --sync-event contact --autofix S_Hit_tuned.wav --plot S_Hit_card.png --compact
git gdk inspect ArtSource/Models/hero.glb --compact
git gdk rig ArtSource/Models/hero.glb
git gdk inspect ArtSource/Textures/T_Hero_N.png --kind normal --compact
git gdk studio --out Creator_Studio.html   # the one current Studio, with this game's models
git gdk creator --classify humanoid_biped --leg-anatomy unguligrade --topology-style modular --software ue5 --compact
git gdk creator --scaffold centaur --topology-style modular --out centaur.gdk_creator.json --compact
git gdk creator --compile centaur.gdk_creator.json --out-dir proofs --validate --compact
git gdk creator --ingest-image concept.png --image-mode relief_3d --bind-bone weapon_R --out-dir proofs --validate --compact
git gdk creator --ingest-video ref_frames --target-rig fighter --out-dir proofs --validate --compact
git gdk creator --ingest-audio raw_hit.wav --bind-bone weapon_R --trigger-frame 47 --out-dir proofs --validate --compact
git gdk creator --fetch-url "https://example.com/ref.png" --ingest-image fetched_asset --image-mode inflated_3d --out-dir proofs --validate --compact
git gdk studio --apply-patch studio_patch.json --compact
git gdk forensics --scaffold projectile_spawn --motion-style stepped_hd2d_anime --out trace.json --compact
git gdk forensics trace.json --autofix trace_fixed.json --html trace_scrubber.html --compact
git gdk silhouette render.png --visual-style pixel_hd2d --forbid-black-outline --outline-hex "#1B2540" --accent "#F07A24" --glb model.glb --proof-out proof.png --compact
git gdk contact-sheet model.glb model_channels.png --px 320 --samples 24
git gdk preflight --name Hero_Cast --out-dir proofs --render render.png --glb model.glb --frames-dir frames --clip trace.json --audio S_Cast.wav --sync-event release --compact
```

The numbers are example targets. The first hardware command only reports host measurements. VRAM detection uses NVIDIA's optional `nvidia-smi`. Unavailable readings are unknown. Only explicit limits are saved to `gdk-budget.json`. These limits check delivery evidence. They do not reconfigure the engine or operating system.

Use a distinct maker identifier for each responsible person or agent. Task routing uses keywords to choose up to two specialties, falling back to the game defaults. Review the printed guides, recommended skill scope and task ID. Override with `--roles gameplay physics` or `--only PATH OTHER_PATH` for all affected skill branches. The default scope is the strongest matching skill. Use `--milestone` for a full audit. Run a new task if the scope, link or budget changes. Check the plan with the owner before editing.

### Handle a missing skill

No matching concept creates a private gap record and blocks completion. Matching is a heuristic. Use `--gap` on a task when a plausible result misses the actual requirement. Inspect it with `git gdk gap ID`. Never submit raw project details.

- For a false alarm use `git gdk gap ID --dismiss EXISTING_SKILL_PATH` with an existing skill ID without the `game-dev/` prefix.
- For a genuine gap use `git gdk gap ID --rule "Check the reusable observed behavior here"`. Only the sanitized candidate enters the game's inbox. Review the text for private information first. The [curator workflow](docs/STUDIO_CHARTER.md#attachment-and-review) requires evidence and regression tests before promotion. Start a new task once the updated harness covers it.

### Independent QA and completion

Review the game changes, commit the intended files with authorization and use a clean game checkout. Keep the reviewer on the same checkout as the task. Replace ID, SKILL_PATH and the sample evidence with actual values. Use the command below for each verdict or fill in the displayed private audit using the [skill gate format](tools/skill_gate.py).

```sh
git gdk show ID
git gdk grade ID SKILL_PATH --verdict pass --reviewer qa-tester --evidence "Measured jump height matched the approved spec" --check "Run the jump fixture at both frame rates"
git gdk review ID --reviewer qa-tester --evidence "All scoped tests passed on the reviewed revision" --check "Replay the recorded regression suite"
git gdk finish ID
```

Use `fail` for a failed check or `no` with a specific reason for an inapplicable skill. A full audit also requires `new_aspects`. Visual work and milestones require a confirmed style, explicit VRAM budget and [approved motion evidence](docs/STUDIO_CHARTER.md#motion-evidence). Target measurements go in each telemetry sample as `fps` and `ram_mib` when configured. The existing `vram_gb` field uses 1024 MiB per unit. The worker limit checks the C++ build log.

Only a successful `git gdk finish ID` means finished. The command checks the shipping skill gate, independent reviewer record and current Git revision. A changed audit or commit invalidates review. Local attestations cannot authenticate the reviewer or prove the check ran. Keep the actual test output and obtain a real second review. Ordinary Git commits remain available throughout development.

For procedural character work, see the [updated IK/FK pipeline](docs/RIG_PIPELINE.md) for role handoffs, rig intake and verification.

## Manual attachment without the Git alias


Use a trusted harness checkout outside the game. Use a separate Git repository for each game. From the hub, run the following with your own project path and settings. Use `python` or `py -3` in place of `python3` where appropriate.

```sh
python3 -B harness/context.py --catalog
python3 -B attach_game.py --project-dir "../My Game" --engine godot --version 4.4 --style 2d --genre platformer --perspective side --implementation GDScript --roles gameplay
```

Choose an engine (`godot`, `unity`, `ue5`, `custom`) and style (`2d`, `hd2d`, `3d`, `voxel`) from [the studio settings](harness/studio.json). Use the game's actual version. Profiles are optional. Attachment registers a local Git hook and hub location, protects the private inbox and creates missing instructions. If the game already has AGENTS.md, keep it and add the lookup below to your own agent instructions. No global install is needed.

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

## Game work, creative profiles and 4-tier verification

```powershell
python -B harness/context.py "describe the task" --project-dir "$Game"
python -B harness/doctor.py --recommend "describe the task" --project-dir "$Game"
python -B harness/doctor.py --project-dir "$Game"
python -B gdk.py sync-all --prune-missing
python -B tools/run_test_group.py quick   # while working: only the tests that use your changed files
python -B tools/run_test_group.py full    # once before a merge: every test in parallel + gate scripts (same as tier1)
python -B tools/run_test_group.py tier3   # full with GDK_DEEP_FUZZ=1 (long)
python -B tools/run_test_group.py map     # Linux with strace: record again which files each test uses
python harness/milestone_hook.py --project-dir "$Game" --mode milestone
python exams/studio/grade_delivery.py --project-dir "$Game"
python harness/milestone_hook.py --project-dir "$Game" --mode final
```

When generating or grading asset specs via `tools/resolve_spec.py` or `exams/run.py --file`, pass `--mode engine_gate` (blocks only Tier 1 engine/safety/determinism invariants) or set `"style_profile"` (`"photoreal"`, `"stylized"`, `"npr_cel"`, `"retro_lowpoly"`, `"pixel_hd2d"`, `"arcade_custom"`) so stylized art, flat/cel shading, and custom physics/gravity are never restricted by photoreal defaults. Use the milestone and final commands at their respective stages. Record approval only after human review. See [delivery evidence](docs/STUDIO_CHARTER.md) and [10-discipline AAA pipelines](docs/AAA_DISCIPLINE_PIPELINES.md).

## When no skill covers the task

Check the context pack and `COMMANDS.md` first. If nothing recorded says how to do it, write the gap down **before** changing anything: one `NEW under <parent path>` entry in the report's `Retrain candidates` block, or one scoped line in the game's ignored `GDK_INBOX.md`.

```text
- [engine:ue5] Import changed scale -> Check units before accepting the mesh
```

`source: observed only` is enough; no research is required. Never improvise an unfamiliar fix without leaving that candidate, and never loosen or downgrade a concept, grader or asset that already passes. The curator later turns inbox lines into verified rules with `harvest_lessons.py` -> `--promote`.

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
python tools/run_test_group.py full
python harness/doctor.py
```

Commit only reviewed hub files. With explicit publishing authorization, the curator runs `python harness/sync.py review` to push the clean curator branch for a PR. The separate [retraining workflow](agents/roles/retrain-curator.md) uses `finish "commit message"` and can advance learned/latest. Never push directly to main.

### Motion capture, audio and asset file tools

```bash
python tools/motion_extract.py INPUT --out clip.json --source SOURCE --license LICENSE --rights-confirmed
python tools/audio_foley_trial.py LOCAL_PCM_WAV
python tools/studio_delivery.py prop.glb prop.gltf          # also glTF to GLB, WAV to FLAC, PNG to WebP
python tools/studio_preflight.py inspect asset.glb          # also WAV
python tools/studio_preflight.py repair-obj source.obj cleaned.obj
python tools/studio_preflight.py batch jobs.json
python tools/studio_native_render.py asset.glb preview.png --size 384
python -m unittest discover -s tests -p 'test_studio*.py' -v
```

The converter rejects existing destination files, unsupported/external buffer formats, alpha loss to JPEG, and invalid output. It returns a hash-linked REVIEW evidence object rather than shipping approval. Batch jobs: `{"schema":"gdk-batch/1","jobs":[{"source":"asset.glb","output":"converted.gltf"}]}`. Relative names only, sequential bounded work, no overwrite. For skeleton import, repair and audit see `docs/SKELETAL_ALIGNMENT.md`. Notes for older Studio versions are in the [archive](archive/README.md).

### Creator Studio
```sh
python tools/build_creator_studio.py --generate-creator --out Creator_Studio.html
python tools/build_creator_studio.py --generate-creator --claude-page --out page/index.html  # as a page in the Claude app; declare its downloads capability
python tools/build_creator_studio.py --project-dir PATH_TO_GAME --out PATH_TO_GAME/Creator_Studio.html
python -m unittest tests.test_creator_dashboard tests.test_studio_v25
node tools/check_studio_wiring.js studio/modules/regular_workspace.html
node tools/validate_rig_export.js
node tools/check_creator_tabs.js Creator_Studio.html   # one real job per tab and a full check of every starter and the four-legged walk, about 35 s, needs the playwright package
node tools/turnaround.js scene.gdk_creator.json sheet.png --frames=0,24,31   # every part in its own bright color, pictures in a full circle, one sheet; also takes .glb, .obj or a starter name
node tools/turnaround.js scene.gdk_creator.json hand.png --focus=hand_R       # close look at a bone, part or actor; --angles=12, --real for true materials, --focus=all for the whole scene
node tools/check_creator_tabs.js --write-starters       # after a starter changes: saves the page's starters for --scaffold
node tools/browser_smoke.js studio/modules/regular_workspace.html --interact
```
Creator Studio is the single dashboard. Its shared navigation groups the GDK Creator
model/image/rig/VFX/sprite/audio/export tools and the regular Studio animation/model/audio/
sprite/lighting/exchange/GUI/mocap/narrative/level rooms. Workspace implementations live
under `studio/modules/`; build outputs are standalone offline HTML files.

Each tab has one `point` and one `limit` line in `tools/studio_ui/tab_contract.json`, shown at the
top of the tab. The build fails when a tab has none, and a test fails when a tab has no job in
`tools/check_creator_tabs.js`. `tools/studio_ui/scene_checks.js` measures loose parts, clipping,
joints, stops, jumps, momentum, inertia, blends, ground contact and cues on any rig or prop. Mark an arrow, flame or other part
that should fly as **Free part**. Skeleton Rig has **Weight & Flow** (`motion_feel.js`): the body
leads the hand, loose parts trail and settle, and one move blends into the next. 
`real_world.js` holds one material per part (**Made of** in Scene Builder): weight, swing, impact sound
and metal look come from it, and the check warns when they disagree, when a body would fall over, when
feet skate, when a loop jumps or when a free part does not fall like real gravity. `words.json` is the
word list behind the **Words** button.

A clean result is not a judgement of style, weight or appeal.
