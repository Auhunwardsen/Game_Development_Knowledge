import io, json, re

s = io.open("Game_Knowledge_Studio_V24.html", encoding="utf-8").read()
d = json.loads(re.search(r"const STUDIO = (\{[^\n]+\});", s).group(1))
c = d["clips"][0]
print("clip keys", list(c.keys()))
print("has frames", "frames" in c, "len", len(c.get("frames", [])))
print("has report", "report" in c, list(c.get("report", {}).keys())[:10])
r = c.get("report", {})
print(
    "fps",
    r.get("fps"),
    "styles",
    r.get("motion_style"),
    "frame0 keys",
    list((c.get("frames") or [{}])[0].keys())[:12],
)
