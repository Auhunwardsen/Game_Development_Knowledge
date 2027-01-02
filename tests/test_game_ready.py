"""Game-ready models: lighter levels keep shape and paint, collision covers the part, bent joints stay thick."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

CASES = r"""
const G = require(process.argv[1]), R = {};
// A tube along X from 0 to len with closed ends; the paint seam runs along one side as two copies of each point.
const tube = (len, r, rows, sides, wave = 0) => { const pos = [], uv = [], idx = []; for (let i = 0; i <= rows; i++) for (let k = 0; k <= sides; k++) { const a = (k % sides) / sides * 2 * Math.PI, q = r * (1 + wave * Math.sin(i * 0.9)); pos.push(len * i / rows, Math.cos(a) * q, Math.sin(a) * q); uv.push(k / sides, i / rows); }
  for (let i = 0; i < rows; i++) for (let k = 0; k < sides; k++) { const p = i * (sides + 1) + k, q = p + sides + 1; idx.push(p, p + 1, q + 1, p, q + 1, q); } for (const [row, flip] of [[0, 1], [rows, 0]]) { const c = pos.length / 3; pos.push(len * row / rows, 0, 0); uv.push(0.5, row / rows); for (let k = 0; k < sides; k++) { const p = row * (sides + 1) + k; flip ? idx.push(c, p + 1, p) : idx.push(c, p, p + 1); } } return { pos: new Float32Array(pos), uv: new Float32Array(uv), idx }; };
const weights = (m, bones, at) => { const n = m.pos.length / 3, j = new Uint16Array(n * 4), w = new Float32Array(n * 4); for (let i = 0; i < n; i++) { const t = Math.max(0, Math.min(1, (m.pos[i*3] - at) / 0.12 + 0.5)); j[i*4+1] = 1; w[i*4] = 1 - t; w[i*4+1] = t; } return { bones, j, w }; };
const arm = tube(0.6, 0.05, 40, 24, 0.05); arm.skin = weights(arm, ['upperarm_L', 'forearm_L'], 0.3);
const made = G.levels([{ name: 'Arm', ...arm }], { count: 4 }); R.tris = made.report.map(l => l.triangles); R.error = made.report.map(l => l.error); R.from = made.report.map(l => l.from);
const light = made.parts[0].at(-1); let smear = 0, sum = 0; for (let t = 0; t < light.idx.length; t += 3) { const X = [0, 1, 2].map(k => light.pos[light.idx[t+k] * 3]); if (Math.max(...X) - Math.min(...X) < 1e-6) continue; /* the flat ends have no seam */ const u = [0, 1, 2].map(k => light.uv[light.idx[t+k] * 2]); smear = Math.max(smear, Math.max(...u) - Math.min(...u)); } for (let i = 0; i < light.skin.w.length; i += 4) sum = Math.max(sum, Math.abs(1 - [0, 1, 2, 3].reduce((a, k) => a + light.skin.w[i+k], 0))); R.smear = smear; R.weights = sum;
R.outline = G.outline(arm, light); R.cutOff = G.outline(arm, tube(0.45, 0.05, 40, 24)); R.same = G.outline(arm, arm);
// Points no triangle uses, such as skin hidden under cloth, must not count as a fault.
const extra = { ...arm, pos: new Float32Array([...arm.pos, 9, 9, 9]) }; R.unused = G.apart(extra, { ...light });
R.shrunk = G.apart(arm, { ...light, pos: light.pos.map((v, i) => i % 3 ? v * 0.5 : v) });
// Cloth: a thin double wall. The back must never come through the front.
const wall = (() => { const o = tube(0.5, 0.2, 30, 60), i = tube(0.5, 0.197, 30, 60), n = 31 * 61, pos = [...o.pos.slice(0, n * 3), ...i.pos.slice(0, n * 3)], a = o.idx.slice(0, 30 * 60 * 6), idx = [...a]; for (let t = 0; t < a.length; t += 3) idx.push(a[t] + n, a[t+2] + n, a[t+1] + n); for (let k = 0; k < 60; k++) { idx.push(k, n + k, n + k + 1, k, n + k + 1, k + 1); const p = 30 * 61 + k; idx.push(p, p + 1, n + p + 1, p, n + p + 1, n + p); } return { name: 'Sleeve', pos: new Float32Array(pos), idx }; })();
{ const L = G.levels([wall], { count: 3 }); R.wallTris = L.report.map(l => l.triangles); const m = L.parts[0].at(-1); let low = 1e9; for (let t = 0; t < m.idx.length; t += 3) { const c = m.idx.slice(t, t + 3).map(i => [m.pos[i*3], m.pos[i*3+1], m.pos[i*3+2]]), r = c.map(p => Math.hypot(p[1], p[2])); if (Math.min(...r) < 0.1985) continue; low = Math.min(low, Math.hypot((c[0][1]+c[1][1]+c[2][1])/3, (c[0][2]+c[1][2]+c[2][2])/3)); } R.wallLow = low; }
const thin = { name: 'Ring', ...tube(0.01, 0.2, 2, 16) }; R.small = G.levels([thin], { count: 3 }).parts[0].map(m => m.idx.length / 3);
// Collision
const S = [...Array(400)].map((_, i) => { const y = 1 - 2 * (i + .5) / 400, r = Math.sqrt(1 - y*y), a = i * 2.4; return [Math.cos(a) * r, y * 2, Math.sin(a) * r]; }), h = G.hull(S, 32), E = new Map(); for (let t = 0; t < h.idx.length; t += 3) for (let k = 0; k < 3; k++) { const a = h.idx[t+k], b = h.idx[t+(k+1)%3], e = Math.min(a, b) + ':' + Math.max(a, b); E.set(e, (E.get(e) || 0) + 1); }
R.hullClosed = [...E.values()].every(c => c === 2); R.hullPoints = h.pos.length / 3; R.hullFull = h.volume / (4 / 3 * Math.PI * 2);
const id = x => [1,0,0,0, 0,1,0,0, 0,0,1,0, x,0,0,1], bones = [{ id: 'upperarm_L', parent: null }, { id: 'forearm_L', parent: 'upperarm_L' }, { id: 'index_L', parent: 'forearm_L' }], part = { name: 'Arm', pos: arm.pos, idx: arm.idx, bones: arm.skin.bones, j: arm.skin.j, w: arm.skin.w }, caps = G.shapes([part], bones, { upperarm_L: id(0), forearm_L: id(0.3), index_L: id(0.6) });
R.caps = caps.map(c => c.bone); R.fit = G.fit([part], caps).covered; R.hulls = G.shapes([part], [], {}).map(c => c.kind);
// Bends
R.benders = G.benders([{ id: 'chest', parent: null }, { id: 'upperarm_L', parent: 'chest' }, { id: 'forearm_L', parent: 'upperarm_L' }, { id: 'forearm_twist_L', parent: 'forearm_L' }, { id: 'hand_L', parent: 'forearm_L' }]).map(b => b.bone);
const more = G.addHelper(arm.skin, 'forearm_L', { child: new Set(['forearm_L']), above: new Set(['upperarm_L']) }, 'forearm_L_half'), K = more.skin || more; R.helperBones = K.bones; let bad = 0; for (let i = 0; i < K.w.length; i += 4) bad = Math.max(bad, Math.abs(1 - K.w[i] - K.w[i+1] - K.w[i+2] - K.w[i+3])); R.helperWeights = bad;
R.roots = G.roots([{ id: 'a', parent: null }, { id: 'b', parent: 'a' }, { id: 'c', parent: null }]).length;
console.log(JSON.stringify(R));
"""


@unittest.skipUnless(NODE, "SKIPPED (node not available)")
class GameReadyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        run = subprocess.run([NODE, "-e", CASES, str(ROOT / "tools/studio_ui/game_ready.js")], capture_output=True, text=True, timeout=60)
        assert run.returncode == 0, run.stderr[-1500:]
        cls.r = json.loads(run.stdout)

    def test_every_level_is_lighter_and_keeps_the_shape(self):
        t = self.r["tris"]
        for a, b in zip(t, t[1:]):
            self.assertLess(b, a * 0.62)
            self.assertGreater(b, a * 0.3)
        self.assertGreater(self.r["outline"], 0.93)
        self.assertEqual(self.r["same"], 1)
        self.assertLess(self.r["cutOff"], 0.9, "a shortened part must be noticed")
        self.assertEqual(self.r["from"], sorted(self.r["from"]))

    def test_paint_and_weights_survive(self):
        self.assertLess(self.r["smear"], 0.6, "a triangle crosses the paint seam")
        self.assertLess(self.r["weights"], 1e-5)

    def test_measured_error_is_real(self):
        self.assertLess(self.r["unused"], 0.02, "unused points counted as a fault")
        self.assertGreater(self.r["shrunk"], 0.02)

    def test_the_back_of_cloth_stays_behind_the_front(self):
        self.assertLess(self.r["wallTris"][2], self.r["wallTris"][0] * 0.4)
        self.assertGreater(self.r["wallLow"], 0.197)

    def test_small_parts_stop_before_they_fall_apart(self):
        self.assertTrue(all(n >= 100 or i == 0 for i, n in enumerate(self.r["small"])))

    def test_collision_is_closed_and_covers(self):
        self.assertTrue(self.r["hullClosed"])
        self.assertLessEqual(self.r["hullPoints"], 32)
        self.assertGreater(self.r["hullFull"], 0.75)
        self.assertEqual(self.r["caps"], ["upperarm_L", "forearm_L"])
        self.assertGreater(self.r["fit"], 0.9)
        self.assertEqual(self.r["hulls"], ["hull"])

    def test_bend_helpers_only_where_a_limb_folds(self):
        self.assertEqual(self.r["benders"], ["upperarm_L", "forearm_L"])
        self.assertIn("forearm_L_half", self.r["helperBones"])
        self.assertLess(self.r["helperWeights"], 1e-4)

    def test_loose_roots_are_counted(self):
        self.assertEqual(self.r["roots"], 2)


if __name__ == "__main__":
    unittest.main()
