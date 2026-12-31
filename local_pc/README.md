# Local PC: live editors and tools
Optional. Nothing in this repository needs live editor connections to run Tier 0/Tier 1 offline validation, and **nothing here downloads, installs, or starts anything by itself**. The Python test suite, `gdk.py` onboarding, and `harness/tool_registry.py` discovery run natively on Windows, macOS, and Linux; the live MCP server templates below were checked with an imitated Windows folder layout, **not on a real Windows PC** (no live editor server is started by automated tests).

## What is installed or recommended for my task?
```sh
python harness/doctor.py --recommend "sculpt stylized character armor and bake ORM maps"
python local_pc/check_local_env.py                    # quick workstation scan: one engine, Blender, painting, sound, CLI tools
python local_pc/check_local_env.py --profile 3d-fps   # adds optional tools; also 3d-rpg, 2d-pixel, narrative, all
```
Both commands are strictly read-only (`auto_install: false`). `harness/doctor.py --recommend "<task>"` (or `git gdk recommend "<task>"` inside an attached game) matches your task against the 88 free and free-tier tools, engine plugins, addons, and reference kits in `harness/toolbox.json`, reporting installed tools plus manual `install_hint` and license notes (`commercial`, `indie-threshold`, `non-commercial-free-tier`, `UE-EULA`).

To register local install paths or custom Unreal Engine build GUIDs on your PC without committing machine-specific paths to Git, create untracked JSON files in `harness/local-private/`:
- `harness/local-private/tool_paths.json` — e.g. `{"UE_ROOT": "G:/Epic/UE_5.9", "GODOT_BIN": "G:/Tools/Godot_v4.8.exe", "FAB_LIBRARY_DIR": "G:/FabLibrary"}` (see [GAME_CREATION_TOOLCHAIN.md](../docs/GAME_CREATION_TOOLCHAIN.md#environment-variables-and-local-workstation-paths) for all keys).
- `harness/local-private/engine_versions.json` — maps local Unreal `EngineAssociation` GUIDs to engine versions (e.g. `{"{GUID}": "5.9"}`) so `gdk.py setup` detects source/custom Unreal projects automatically.

For `winget` commands printed by `check_local_env.py`, always verify the publisher with `winget show` before installing.

## 1. MCP has two halves
The agent starts or calls a **server**, and the server talks to an **add-on inside the editor**. Both must run. Copy the part you need from `mcp_templates/`:
- Claude: merge a file from `claude/` into `.mcp.json` of your **game project**, not of this repository.
- Codex: append a file from `codex/` to `~/.codex/config.toml`, or use `codex/commands.md`. The files are off until you set `enabled = true`.

| Editor | Inside the editor | From |
|---|---|---|
| Blender | `uvx mcp-for-blender@2.7.0 install-addon`, then Edit > Preferences > Add-ons: enable `Interface: MCP for Blender`. In the 3D view press N, open its tab, start the server | [third party](https://github.com/ahujasid/blender-mcp), GPL-3.0-or-later |
| Unity, Coplay | Package Manager > Add from git URL: `https://github.com/CoplayDev/unity-mcp.git?path=/MCPForUnity#main`, then Window > MCP for Unity. Unity 2021.3 or newer. `#main` moves; a release tag is safer | [third party](https://github.com/CoplayDev/unity-mcp), MIT |
| Unity, official | Package `com.unity.ai.assistant`, Unity 6000.0 or newer, open beta. Approve the client in Edit > Project Settings > AI > Unity MCP. Cost not checked | [Unity](https://docs.unity3d.com/Packages/com.unity.ai.assistant@2.7/manual/integration/unity-mcp-get-started.html) |
| Godot | Nothing. Node.js 18 or newer; set `GODOT_PATH` to your Godot program | [third party](https://github.com/Coding-Solo/godot-mcp), MIT |
| Unreal 5.9 | Edit > Plugins: `Unreal MCP` and `All Toolsets`, restart. Experimental. Check Editor Preferences > Agentic Workflows > Model Context Protocol > Auto Start Server | [Epic](https://dev.epicgames.com/documentation/unreal-engine/unreal-mcp-in-unreal-editor) |

The templates start `uvx` and `npx` through `cmd /c`, for Windows. If `uvx` is still not found, put the full path from `where uvx` in `command` and drop `/c` and `uvx`. On Linux or macOS drop `cmd /c`.

**Safety**
- These servers can run code in your editor and change your files. Blender's can run any Python. Save and commit your project first.
- Use exactly the names and versions in the templates. Similar package names belong to other people, or to nobody yet.
- Keep the addresses on `localhost` or `127.0.0.1`. The Unreal server has no login, so any program on your PC can use it.
- Put no passwords or keys in these files.

## 2. Turn on only 1 or 2 at a time
Each server adds its tool list to every request, and each open editor takes graphics memory. Turn on what this session needs, then turn it off.

The unattended loop (`tools/run_auto_loop.sh`) must not reach live editors. For Claude it ignores all MCP servers. For Codex keep `enabled = false`; for Gemini remove the servers first. It also resets its folder after a failed run, so give it a separate one:
```
git worktree add ../gdk-loop -b my-loop
```

## 3. Bugs you find in a live editor
Write the failure into `harness/playbook.json` as **one** lesson with status `candidate`: `id`, `area`, `when` (words that describe the situation), `do` (the rule), `came_from` (what went wrong, editor and version). Never set `adopted` yourself; only the gate does. Then run `python3 tools/audit_repository.py`.

## 4. Free starter assets and licensing guardrails
Full list with license and AI-training notes for every asset type: [asset sources](../docs/ASSET_SOURCES.md), [10-discipline AAA pipelines](../docs/AAA_DISCIPLINE_PIPELINES.md), and [MetaHuman and digital humans](../docs/METAHUMAN_AND_DIGITAL_HUMANS.md).
- **Quixel Megascans & Megaplants (Fab, Nov 2026+)**: Full library free on Fab under the Fab Standard License for any engine (AI training permitted on newly claimed Fab assets; re-claim legacy Quixel Bridge downloads on Fab before cross-engine use).
- **MetaHuman (UE 5.6–5.9)**: Cross-engine runtime/render allowed under `UE-EULA` (legacy 5.0–5.5 and `City Sample` packs stay `UE-Only`), **strictly prohibited for AI/ML dataset ingestion or model training** (enforced by `harness/training_guard.py`).
- [Poly Haven](https://polyhaven.com/license): models, textures, skies. All CC0.
- [Kenney](https://kenney.nl/assets): 2D, 3D, interface, sound. CC0.
- [Quaternius](https://quaternius.com/): low-poly models. **Not all CC0**: each kit names its license, CC0 or its own QAL, which forbids reselling the kit.
- [Freesound](https://freesound.org/): sounds. **The license differs per sound**, some forbid commercial use. Filter for CC0 and note the link and license of each sound.

glTF files: the validator is a program from its [release page](https://github.com/KhronosGroup/glTF-Validator/releases). The npm package of that name is a library without a command.
