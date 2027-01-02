"""Bending skin and the flowing key curve in Creator Studio."""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import gdk_creator  # noqa: E402

SOURCE = (ROOT / "tools" / "gdk_creator.py").read_text(encoding="utf-8")
KEYS = {0: 0.0, 10: 20.0, 20: 50.0, 30: 50.0, 40: 10.0}


def block(name):
    start = SOURCE.index(f"  function {name}(")
    return SOURCE[start:SOURCE.index("\n  }\n", start) + 5]


def scene(interp):
    return {"bones": [{"id": "a", "parent": None, "rest": [0, 0, 0], "len": 1}], "interp": interp,
            "keyframes": {str(k): {"a": {"rx": v}} for k, v in KEYS.items()}}


def rx(interp, f):
    return gdk_creator._sample_project_pose(scene(interp), f)[0]["a"]["rx"]


def run_js(code):
    out = subprocess.run([shutil.which("node"), "-e", code], capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class FlowingCurve(unittest.TestCase):
    def test_motion_does_not_stop_at_a_key_it_passes_through(self):
        for interp, moving in (("cubic", False), ("spline", True)):
            speed = (rx(interp, 11) - rx(interp, 9)) / 2
            self.assertEqual(speed > 1.5, moving, f"{interp} {speed}")

    def test_holds_and_keys_are_exact_and_never_overshoot(self):
        values = [rx("spline", f) for f in range(41)]
        for frame, value in KEYS.items():
            self.assertAlmostEqual(values[frame], value, places=6)
        self.assertEqual({round(v, 6) for v in values[20:31]}, {50.0})
        self.assertTrue(0 <= min(values) and max(values) <= 50.0 + 1e-9)

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_page_and_python_give_the_same_curve(self):
        keys = {k: {"a": {"rx": v}} for k, v in KEYS.items()}
        got = run_js(f"const STATE={{keyframes:{json.dumps(keys)}}};{block('splineChannel')}"
                     f"const b={list(KEYS)},o=[];for(let f=0;f<40;f++){{const i=Math.floor(f/10);o.push(splineChannel(b,i,'a','rx',(f-b[i])/10))}}console.log(JSON.stringify(o))")
        for frame, value in enumerate(got):
            self.assertAlmostEqual(value, rx("spline", frame), places=6)


@unittest.skipUnless(shutil.which("node"), "needs node")
class BendingSkin(unittest.TestCase):
    def test_vertices_follow_their_weighted_bones(self):
        names = ["restWorldOf", "isSkinned", "bindSpacePositions", "deformSkinned"]
        helpers = ["m4FromTRS", "m4TransformPoint", "eulerDegToQuat", "computeMeshNormals"]
        code = "".join(block(n) for n in helpers + names)
        out = run_js("const DEG=Math.PI/180;" + code + """
const STATE={bones:[{id:'up',parent:null,rest:[0,0,0]},{id:'low',parent:'up',rest:[1,0,0]}]};
const g={pos:new Float32Array([0,0,0, 2,0,0, 1,0,0]),uv:new Float32Array(6),idx:[0,1,2]};
const o={bone:'up',pos:[0,0,0],rot:[0,0,0],scale:[1,1,1],skin:{bones:['up','low'],j:[0,0,0,0, 1,0,0,0, 0,1,0,0],w:[1,0,0,0, 1,0,0,0, .5,.5,0,0]}};
const bone={up:m4FromTRS([0,0,0],eulerDegToQuat(0,0,0),[1,1,1]),low:m4FromTRS([1,0,0],eulerDegToQuat(0,0,90),[1,1,1])};
const v=deformSkinned(o,g,bone);
console.log(JSON.stringify({on:isSkinned(o,g),mirror:isSkinned({...o,mirrorX:true},g),missing:isSkinned({...o,skin:{...o.skin,bones:['up','gone']}},g),p:[0,1,2].map(i=>Array.from(v.slice(i*8,i*8+3)))}))""")
        self.assertEqual((out["on"], out["mirror"], out["missing"]), (True, False, False))
        for got, want in zip(out["p"], ([0, 0, 0], [1, 1, 0], [1, 0, 0])):
            for a, b in zip(got, want):
                self.assertAlmostEqual(a, b, places=5)


class GameFileExport(unittest.TestCase):
    def test_exported_weights_and_normals_are_valid(self):
        """Weights add up to 1, a zero weight names bone 0, and no normal has length zero."""
        start = SOURCE.index("    const unitNormals = nrm =>")
        code = SOURCE[start:SOURCE.index("    /* Weather and wear in the file:", start)]
        out = run_js(code + "const s = cleanSkin({ j: [3,2,5,7, 4,4,4,4], w: [0.5,0.499,0,0, 0,0,0,0] });"
                     "console.log(JSON.stringify({ j: [...s.j], w: [...s.w], n: [...unitNormals([0,0,0, 1,0,0])] }))")
        self.assertEqual(out["j"], [3, 2, 0, 0, 4, 0, 0, 0])
        self.assertAlmostEqual(sum(out["w"][:4]), 1, places=6)
        self.assertEqual(out["w"][4:], [1, 0, 0, 0])
        self.assertEqual(out["n"], [0, 1, 0, 1, 0, 0])


if __name__ == "__main__":
    unittest.main()
