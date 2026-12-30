"""Rebuild the standalone Studio V25 HTML from the V24 embedded payload.

The V24 file stores extracted previews rather than the original source files. This
script stages a small temporary project from the V25-contract clip data (frames,
events, fps) and runs gdk_studio.py on it, so the demo clip survives the upgrade while
the workspace identity stays the V24 one. Model/audio/sprite previews are not rebuilt
because the V24 payload does not carry their original source bytes.
"""

from __future__ import annotations

import io
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
V24 = ROOT / "Game_Knowledge_Studio_V24.html"
OUT = ROOT / "Game_Knowledge_Studio_V25.html"
CLIP_FIELDS = (
    "frames",
    "events",
    "fps",
    "schema",
    "source",
    "license",
    "parts",
    "sfx_frame",
    "target_radius",
    "ground",
    "looping",
    "part_layers",
    "thumbs",
)


def rebuild(src: Path = V24, out: Path = OUT) -> dict:
    s = io.open(src, encoding="utf-8").read()
    payload = json.loads(re.search(r"const STUDIO = (\{[^\n]+\});", s).group(1))
    with tempfile.TemporaryDirectory() as td:
        proj = Path(td) / "v24_demo"
        proj.mkdir()
        clips = []
        for c in payload.get("clips", []):
            p = proj / c["file"]
            data = {k: v for k, v in c.items() if k in CLIP_FIELDS}
            data["schema"] = pop_schema(c)
            data["fps"] = c.get("fps") or (c.get("report") or {}).get("fps") or 12.0
            data["height"] = c.get("height") or 1.0
            p.write_text(json.dumps(data, default=str), encoding="utf-8")
            clips.append(str(p))
        args = [
            sys.executable,
            str(ROOT / "tools" / "gdk_studio.py"),
            "--project-dir",
            str(proj),
            "--out",
            str(out),
            "--studio",
            "anim",
            "--workspace-id",
            payload.get("workspace_id", ""),
        ]
        if clips:
            args += ["--clip"] + clips
        r = subprocess.run(args, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-600:])
    return {
        "ok": True,
        "out": str(out),
        "clips": len(clips),
        "workspace_id": payload.get("workspace_id", ""),
    }


def pop_schema(clip: dict) -> str:
    return clip.get("schema") or (
        "gdk-action-trace/1" if clip.get("frames") else "gdk-action-trace/1"
    )


def verify(path: Path = OUT) -> dict:
    s = io.open(path, encoding='utf-8').read()
    ids = re.findall(r'id="([A-Za-z0-9_]+)"', s)
    dupes = sorted({x for x in ids if ids.count(x) > 1})
    return {
        'bytes': len(s),
        'ids': len(ids),
        'duplicate_ids': dupes,
        'keyframe_editor': 'id="kfEditor"' in s,
        'rig_panel': 'id="rigPanel"' in s,
        'workspace_shell': 'GDKWorkspaceShell' in s and 'ws-room' in s,
        'asset_sources': 'GDKAssetSources' in s,
        'rooms_ws': sorted(set(re.findall(r'id="(room-[a-z]+)"[^>]*class="[^"]*ws-room', s))),
    }


if __name__ == "__main__":
    print(json.dumps({'built': rebuild(), 'verified': verify()}, indent=2))
