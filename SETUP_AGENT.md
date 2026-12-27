# Set up a new PC or coding agent
From a fresh `git clone` or `git pull` to a working setup. Replace `<PATH_TO_REPO>` with the full path of this folder, written with `/`. Run commands from this folder unless a step says otherwise.

## 1. What loads by itself
An agent started in this folder reads `AGENTS.md`. Agents that look for `CLAUDE.md` get the same rules, because that file only contains `@AGENTS.md`.

## 2. Make it available from your game folders
Open your agent's global instruction file: `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` or `~/.gemini/GEMINI.md`. If it has no `## Game Development Harness` section, add these five lines **at the bottom**. Never replace what is already there.
```markdown
## Game Development Harness
Only for game development, 3D or asset pipelines (UE, Blender, Godot, Unity), or when explicitly invoked. Never overrides other skills or rules.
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
`skills/`, `roles/` and `agents/roles/` are plain Markdown. Any agent can use them, and they are loaded on demand, never all at once. New roles start from `roles/ROLE_TEMPLATE.md`.

## 4. Check the programs on this PC
```
python3 local_pc/check_local_env.py --profile 3d-rpg
```
It looks for Unreal Engine, Blender, Python and the other tools, installs nothing and opens nothing. For a program in an unusual folder set `UNREAL_PATH` or `BLENDER_PATH` to its program file first. On Windows, use `python` if `python3` is not found.

## 5. Connect one editor over MCP
Copy **one** entry from `mcp.example.json` into the MCP settings of your **game project**, not of this repository, and fill in the `<...>` parts. Keep only one heavy MCP server active per session: Unreal or Blender, not both. Editor add-ons, Codex and Gemini formats, and other engines are in `local_pc/README.md`. Never commit tokens or personal paths.

## 6. Ten-second check
Start a fresh session in a game folder and ask:
> Using the Game Development Harness, name its three rule layers, the default grading mode, and where one game's choices are stored.

Expected: A hard, B craft, C look; `shipping`, unless the game's profile sets `default_mode`; `harness/profiles/<project>.json`. If the agent cannot answer, check the path in step 2.
