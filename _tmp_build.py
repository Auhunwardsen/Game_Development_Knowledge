import io, json, re, subprocess, tempfile, shutil
from pathlib import Path

src = Path("Game_Knowledge_Studio_V24.html")
s = io.open(src, encoding="utf-8").read()
payload = json.loads(re.search(r"const STUDIO = (\{[^\n]+\});", s).group(1))
ports = {}
import base64

# Extract and materialize the embedded assets into a temp project directory
td = Path(tempfile.mkdtemp())
proj = td / "demo_project"
proj.mkdir()
clips, glbs, wavs, sprites, levels = [], [], [], [], []
for c in payload.get("clips", []):
    p = proj / c["file"]
    p.write_text(
        json.dumps(
            {
                k: v
                for k, v in c.items()
                if k
                in (
                    "frames",
                    "events",
                    "fps",
                    "schema",
                    "source",
                    "license",
                    "parts",
                    "report",
                    "sfx_frame",
                    "target_radius",
                    "ground",
                    "looping",
                    "part_layers",
                    "thumbs",
                )
            },
            default=str,
        ),
        encoding="utf-8",
    )
    clips.append(p)
for m in payload.get("models", []):
    # glb data uri or bytes?
    key = "data_uri" if "data_uri" in m else ("glb" if "glb" in m else None)
    print("model keys", list(m.keys())[:8], key)
    break
for a in payload.get("audio", []):
    print("audio keys", list(a.keys())[:8])
    break
for sp in payload.get("sprites", []):
    print("sprite keys", list(sp.keys())[:8])
    break
print("temp", td)
