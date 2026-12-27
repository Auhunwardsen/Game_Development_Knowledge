# The same servers as `codex mcp add` commands
The commands are for Windows. A server added this way is **on** at once, so the unattended loop could reach a live editor. Before you start the loop, set `enabled = false` in `~/.codex/config.toml` or remove it with `codex mcp remove NAME`.

```
codex mcp add blender --env DISABLE_TELEMETRY=true -- cmd /c uvx mcp-for-blender@2.7.0
codex mcp add unity-coplay --env DISABLE_TELEMETRY=true -- cmd /c uvx --from mcpforunityserver==10.3.0 mcp-for-unity --transport stdio
codex mcp add unity-official -- "C:/Users/YOUR_NAME/.unity/relay/relay_win.exe" --mcp
codex mcp add godot --env GODOT_PATH=C:/PATH/TO/Godot.exe -- cmd /c npx -y @coding-solo/godot-mcp@0.1.1
```

In Git Bash write `cmd //c`, because it turns `/c` into a path. On Linux or macOS leave out `cmd /c`.

For servers with a web address the Codex documentation shows this form. It was not run here; if it fails, use the `.toml` files.

```
codex mcp add unity-coplay-http --url http://localhost:8080/mcp
codex mcp add unreal --url http://127.0.0.1:8000/mcp
```
