import io, json, re

s = io.open("Game_Knowledge_Studio_V24.html", encoding="utf-8").read()
d = json.loads(re.search(r"const STUDIO = (\{[^\n]+\});", s).group(1))
for k in ["clips", "models", "audio", "sprites", "levels"]:
    for it in d.get(k, []):
        print(k, "| file:", it.get("file"), "| path:", it.get("path"))
print(
    "pair",
    d.get("animation_preview_pair"),
    "wsid",
    d.get("workspace_id"),
    "init",
    d.get("initial_room"),
)
