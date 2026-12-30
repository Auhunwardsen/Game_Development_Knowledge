import json, tempfile, sys
from pathlib import Path

sys.path.insert(0, "tools")
from gdk_studio import apply_studio_patch

with tempfile.TemporaryDirectory() as d:
    root = Path(d) / "proj"
    root.mkdir()
    clip = root / "trace.json"
    clip.write_text(json.dumps({"fps": 24, "frames": [{}, {}, {}], "events": {}}))
    patch = root / "patch.json"
    patch.write_text(
        json.dumps(
            {
                "project": "proj",
                "clips": {"trace.json": {"keys": {"object_y": {"0": 0.5, "2": 1.5}}}},
            }
        )
    )
    res = apply_studio_patch(patch, root)
    out = json.loads(clip.read_text())
    print("ok", res.get("ok"), "keys", out.get("keys"))
    assert res.get("ok") and out["keys"]["object_y"] == {"0": 0.5, "2": 1.5}
    # broken twin: out-of-range frame rejected
    patch.write_text(
        json.dumps(
            {
                "project": "proj",
                "clips": {"trace.json": {"keys": {"object_y": {"9": 1}}}},
            }
        )
    )
    try:
        apply_studio_patch(patch, root)
        print("ERROR: bad frame accepted")
    except Exception as e:
        print("rejected bad frame:", type(e).__name__)
    # unknown track rejected
    patch.write_text(
        json.dumps(
            {"project": "proj", "clips": {"trace.json": {"keys": {"bogus": {"0": 1}}}}}
        )
    )
    try:
        apply_studio_patch(patch, root)
        print("ERROR: bad track accepted")
    except Exception as e:
        print("rejected bad track:", type(e).__name__)
