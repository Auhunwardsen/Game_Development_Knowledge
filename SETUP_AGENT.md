# Set up a new PC or coding agent
From a fresh `git clone` or `git pull` to a working setup. Replace `<PATH_TO_REPO>` with the full path of this folder, written with `/`. Run commands from this folder unless a step says otherwise.

## 1. What loads by itself
Most agents load `AGENTS.md` directly. One-line pointer files cover the tools that look for `CLAUDE.md`, `GEMINI.md`, `.github/copilot-instructions.md` or `.aider.conf.yml`. For any other tool, ask it to read `AGENTS.md` first.

## 2. Make it available from your game folders

**For a game, run one command in its folder: [give a game the brain](COMMANDS.md#give-a-game-the-brain).** It copies everything into the game, so any agent or cloud session that opens the game has it, and this folder does not need to be on that machine. Steps 3 and below are then optional.

The older [linked setup](COMMANDS.md#the-old-linked-setup) still works for games that use it. Run `python "../Game_Development_Knowledge/gdk.py" setup` (add `--init-git --scaffold` for a brand-new folder outside Git) from the game. Later, `git gdk sync` inside any game (or `python gdk.py sync-all --prune-missing` from the hub) refreshes managed `gdk-*` pointers after hub updates. Skip to step 4 after attaching. For all projects on one machine use [the global installer](README.md#global-cross-agent-setup) or the manual alternative below.

Open your agent's global instruction file: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` or `~/.gemini/GEMINI.md`. If it has no `## Game Development Harness` section, add these five lines **at the bottom**. Never replace what is already there.
```markdown
## Game Development Harness
Only for game development, 2D, 3D or asset pipelines (UE, Blender, Godot, Unity), or when explicitly invoked. Never overrides other skills or rules.
Read `<PATH_TO_REPO>/AGENTS.md` first; pick skills from its sibling `skills/` folder only when a task needs them.
From that root, load craft knowledge on demand with `harness/context.py` and `harness/playbook.json`.
Project choices live in `harness/profiles/<project>.json`; without a profile use the generic rules.
```

## 3. Link the skills (optional)
One line links every skill in `skills/` into your agent's skills folder, here `~/.claude/skills`. Change that path for another agent. Existing skills are kept; do not copy skills into game folders. macOS, Linux or WSL:
```bash
mkdir -p ~/.claude/skills && for s in "<PATH_TO_REPO>"/skills/*/; do d=~/.claude/skills/$(basename "$s"); [ -e "$d" ] || ln -s "${s%/}" "$d"; done
```
Windows, in PowerShell (junctions, no administrator rights needed). Do not use the line above in Git Bash: `ln -s` makes copies there.
```powershell
$d="$HOME/.claude/skills"; New-Item -ItemType Directory -Force $d | Out-Null; Get-ChildItem "<PATH_TO_REPO>/skills" -Directory | Where-Object { -not (Test-Path "$d/$($_.Name)") } | ForEach-Object { New-Item -ItemType Junction -Path "$d/$($_.Name)" -Target $_.FullName }
```
`skills/`, `agents/roles/` and `agents/specialists/` are plain Markdown. Any agent can use them, and they are loaded on demand, never all at once. New roles start from `agents/specialists/ROLE_TEMPLATE.md`.

## 4. Check the programs on this PC (and get zero-install task recommendations)
```
python3 local_pc/check_local_env.py --profile 3d-rpg
python3 harness/doctor.py --recommend "character locomotion terrain audio"
```
Both commands only inspect your machine — nothing is ever downloaded or auto-installed. Local custom directories (`UE_ROOT`, `UE_SAMPLES_DIR`, `FAB_LIBRARY_DIR`, `GODOT_BIN`, `GODOT_ADDONS_DIR`, `BLENDER_ADDONS_DIR`, `STEAM_AUDIO_SDK_DIR`, `ASSET_VAULT`, etc.) go in untracked `harness/local-private/tool_paths.json`, and local Unreal `{GUID}` mappings go in `harness/local-private/engine_versions.json` (e.g. `{"<GUID>": "5.9"}`). On Windows, use `python` if `python3` is not found.

## 5. Connect one editor over MCP
Copy **one** entry from `mcp.example.json` into the MCP settings of your **game project**, not of this repository, and fill in the `<...>` parts. Keep only one heavy MCP server active per session: Unreal or Blender, not both. Editor add-ons, Codex and Gemini formats, and other engines are in `local_pc/README.md`. Never commit tokens or personal paths.

## 6. Ten-second check
Start a fresh session in a game folder and ask:
> Using the Game Development Harness, name its three rule layers, the grading modes (including the non-restrictive engine gate and style profiles), and where one game's choices are stored.

Expected: A hard, B craft, C look; `shipping` default (plus `engine_gate`, `craft_advisory`, `vertical_slice`, `prototype`, and `style_profile` presets `photoreal`, `stylized`, `npr_cel`, `retro_lowpoly`, `pixel_hd2d`, `arcade_custom`); `harness/profiles/<project>.json` (and `.gdk_link.json` in attached games). If the agent cannot answer, check the path in step 2.

## Post-Game Brain Upgrade

After a milestone or game, run this from a curator branch with AGENT_ROLE set to retrain-curator.

    python3 harness/brain_upgrade.py --project <profile-or-project-directory>

Omit --project for all hub notes. Tag evidence.py add with --domain and --project-profile. A directory adds structured evidence.jsonl, harness/evidence.jsonl and retrain_candidates.jsonl logs. Use the evidence note fields with kind real_failure or false_positive_grader. Mark only transferable local failures with "reusable": true. Leave private details in the game. Use status rejected or stale to exclude a record.

Two distinct assets or incident_id values with the same domain, kind and normalized root_cause qualify. Use seen for an aggregate count. --min-strikes raises the threshold. --force repeats the gate without lowering it. Unchanged inputs return UP_TO_DATE. Changed retrieval tasks trigger context.py --learn.

Review pending_candidates.json by scope and domain. Match the IDs to the local output before proposing a lesson. Keep raw notes private. No candidate grants approval or promotes itself.

## Visual review

Run python3 tools/gate.py --approval visual_approval.json --asset <asset> --asset STYLE_GUIDE.md <nine ordered PNG paths>. Use --expected for another view count. Keep the package in the project. After viewing those exact files, a human records {"status":"approved","human":true,"reviewer":"<name>","asset_hash":"<printed SHA-256>"} in the project. Review the saved files with the same command. Replacing any input invalidates the record. The record is a human attestation and does not authenticate the author.

## Skill retrieval and diagnostics

Run from the repository root with Python 3.12 and the exam dependencies.

    python3 harness/context.py "combat sprite camera lighting" --profile hd2d_rpg --deep
    python3 harness/doctor.py --verify-skills --json
    python3 harness/brain_upgrade.py --project hd2d_rpg --project-dir /path/to/game --json

The context pack prints short rules and module pointers. With --deep each selected ID includes its exact module, reference and available domain paths relative to this checkout. Open only the paths needed for the current task. The summary budget applies to when and do in the playbook.

The doctor queries concept titles, lesson triggers and reference names or fact questions. The last uses the source branch recorded by the dataset filename. The report lists misses by ID. These are retrieval probes, not evidence that a skill works on new tasks. The live check regenerates fixtures and grades the positive and negative cases. The paired evidence check recomputes the exact probability and reconciles aggregate counts. It does not repeat the original ablation.

A private game may include doctor_queries.json with profile, directories, plugins, style_terms and queries. Each query has prompt, must_include and must_not_include. Approval records need an artifact path or ordered images and assets arrays relative to the game, plus asset_hash. Keep the original files and human record in the game. Engine GUIDs need a local version mapping. Unknown versions are blocked. The doctor returns nonzero for failures or blocked checks. Review diagnostics before accepting any queued rule.

For cloud review of an explicitly requested curator change, use sync.py review on a clean, committed curator branch. This pushes only the review branch. The usual finish workflow remains required for promotion.
