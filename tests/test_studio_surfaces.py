"""Real surfaces and strand hair: maps are complete and repeatable, strips are sound, and hair grows on any shape."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
UI = ROOT / "tools" / "studio_ui"
NODE = shutil.which("node")

CASES = r"""
const M = require(process.argv[1] + '/surface_maps.js'), S = require(process.argv[1] + '/surface_strands.js'), W = require(process.argv[1] + '/real_world.js');
const out = [], say = (name, ok) => out.push([name, !!ok]), len = (a, i) => Math.hypot(a[i], a[i+1], a[i+2]);
for (const k of ['steel', 'bark', 'glass']) say(k + ' has a tile size', M.names.includes(k) && M.LOOK[k].tile > 0);
say('an unknown material falls back to a plain surface', M.kind('nothing like this') === 'plain');
// A ball with its normals, 0.1 m across.
const ball = (n = 24) => { const pos = [], nrm = [], idx = []; for (let i = 0; i <= n; i++) for (let j = 0; j <= n; j++) { const a = i / n * Math.PI, b = j / n * 2 * Math.PI, q = [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)]; nrm.push(...q); pos.push(...q.map(v => v * .1)); }
  for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const a = i * (n + 1) + j, c = a + n + 1; idx.push(a, a + 1, c, a + 1, c + 1, c); } return { pos, nrm, idx }; };
const host = ball();
for (const style of Object.keys(S.STYLES)) { const h = S.grow(host, { style, most: 400 }), again = S.grow(host, { style, most: 400 }), pts = h.pos.length / 3; let inside = 0; for (let i = 0; i < h.pos.length; i += 3) if (len(h.pos, i) < .096) inside++;
  say(style + ' is whole', pts > 100 && h.uv.length === pts * 2 && h.root.length > 0 && h.idx.every(i => i < pts) && h.pos.every(Number.isFinite));
  say(style + ' grows the same twice', JSON.stringify(h.pos) === JSON.stringify(again.pos)); say(style + ' stays out of the head', inside / pts < .03); say(style + ' names a wisp and a layer', h.uv.every((v, i) => i % 2 ? v >= 0 && v <= 1 : v >= 0 && v < 16)); }
say('no shape, no hair', S.grow({ pos: [], nrm: [], idx: [] }, {}) === null);
const b = S.boxUv(host.pos, host.nrm, host.idx, .05, 1); let bad = 0; for (let i = 0; i < b.tan.length; i += 4) if (Math.abs(len(b.tan, i) - 1) > 1e-3 || Math.abs(Math.abs(b.tan[i+3]) - 1) > 1e-6) bad++;
say('exported points carry a unit tangent', b.tan.length === b.count * 4 && !bad); say('exported faces are all kept', b.idx.length === host.idx.length && b.idx.every(i => i < b.count));
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "node is not available")
class SurfaceTests(unittest.TestCase):
    def test_maps_and_strands(self):
        r = subprocess.run([NODE, "-e", CASES, str(UI)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        for name, ok in json.loads(r.stdout):
            with self.subTest(name):
                self.assertTrue(ok)

    def test_built_page_holds_the_current_modules(self):
        page = (ROOT / "Creator_Studio.html").read_text(encoding="utf-8")
        self.assertNotIn("/*__SURFACES__*/", page)
        for name in ("GDKSurfaceMaps", "GDKStrands", "GDKSurfaceView"):
            self.assertIn(f"const {name} =", page)


if __name__ == "__main__":
    unittest.main()
