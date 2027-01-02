"""Real surfaces, strand hair and the look all the way around: maps are complete, hair grows on any shape, clipping and bagging cloth is found."""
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


AROUND = r"""
const L = require(process.argv[1] + '/look_around.js'), out = [], say = (name, ok) => out.push([name, !!ok]);
const at = (x, y, z) => { const m = new Float32Array(16); m[0] = m[5] = m[10] = m[15] = 1; m[12] = x; m[13] = y; m[14] = z; return m; };
const tube = (r, y0, y1, n = 32, k = 24) => { const pos = [], idx = []; for (let i = 0; i <= k; i++) for (let j = 0; j < n; j++) pos.push(Math.cos(j / n * 2 * Math.PI) * r, y0 + (y1 - y0) * i / k, Math.sin(j / n * 2 * Math.PI) * r);
  for (let i = 0; i < k; i++) for (let j = 0; j < n; j++) { const a = i * n + j, b = i * n + (j + 1) % n; idx.push(a, a + n, b, b, a + n, b + n); } return { pos: new Float32Array(pos), idx }; };
const bones = [{ id: 'hip', parent: null, rest: [0, 0, 0] }, { id: 'waist', parent: 'hip', rest: [0, .6, 0] }, { id: 'neck', parent: 'waist', rest: [0, .6, 0] }, { id: 'end', parent: 'neck', rest: [0, .5, 0] }];
const world = bag => { const hip = at(0, 0, 0); hip[3] = bag; return { hip, waist: at(0, .6, 0), neck: at(0, 1.2, 0), end: at(0, 1.7, 0) }; }, worlds = [world(0), world(1)];
const shirt = (name, r, move) => { const t = tube(r, .2, 1.1); return { id: name, name, material: 'wool', bone: 'hip', skinned: true, skinBones: ['hip', 'waist'], ...t, worldPos: w => t.pos.map((v, i) => v + move(w.hip[3], i, t.pos)) }; }, still = () => 0;
const go = (parts, opts) => L.run(parts, worlds, bones, { angles: 6, size: 300, frames: [0, 1], ...opts });
(async () => {
  const inner = shirt('Shirt', .15, still), belt = { id: 'Belt', name: 'Belt', material: 'leather', bone: 'hip', ...tube(.17, .55, .65) };
  const clean = await go([inner, belt]); say('layers that lie over each other are clean', L.lines(clean).length === 0 && clean.pictures === 12);
  const slipped = shirt('Coat', .17, (bag, i) => bag && i % 3 === 0 ? .06 : 0), cut = await go([inner, slipped]);
  say('a layer that slides through another is found', cut.cuts.length === 1 && cut.cuts[0].frame === 1 && cut.cuts[0].deep > .005);
  say('parts that are meant to touch are left out', (await go([inner, slipped], { fine: [['Coat', 'Shirt']] })).cuts.length === 0);
  const stuck = shirt('Coat', .17, (bag, i) => i % 3 === 0 ? -.035 : 0), always = await go([inner, stuck]);
  say('a layer that always sits inside another is found', always.cuts.length === 1 && always.cuts[0].always && /every pose/.test(L.lines(always)[0].text)); say('unless it is meant to', L.lines(await go([inner, stuck], { fine: [['Coat', 'Shirt']] })).length === 0);
  const puffed = await go([shirt('Shirt', .15, (bag, i, p) => i % 3 === 0 && p[i] > .05 ? .15 : 0)]); say('cloth that is puffed in every pose is found', puffed.balloons[0].puffed && /puffed in every pose/.test(L.lines(puffed)[0].text));
  const wing = shirt('Shirt', .15, (bag, i, p) => bag && i % 3 === 0 && p[i] > .05 ? .15 : 0), air = await go([wing]);
  say('cloth that swings away from the body is found', air.balloons[0].bad && air.balloons[0].frame === 1); say('cloth that stays close holds no air', !clean.balloons.some(b => b.bad));
  say('no cloth, no pictures', (await go([{ ...belt, material: 'steel' }])).pictures === 0);
  const hang = [{ id: 'head', parent: null, rest: [0, 0, 0] }, ...[1, 2, 3].map(i => ({ id: 'b' + i, parent: i > 1 ? 'b' + (i - 1) : 'head', rest: [0, -.1, 0] }))], hair = [1, 2, 3].map(i => ({ id: 'h' + i, name: 'Braid ' + i, material: 'hair', bone: 'b' + i }));
  const pose = d => Object.fromEntries(hang.map((b, i) => [b.id, at(0, d * i * .1, 0)])), film = up => Array.from({ length: 30 }, (_, f) => pose(f >= 10 && f < 10 + up ? 1 : -1));
  say('a braid that stands up is found', L.raised(hair, film(12), hang, 30).length === 1); say('a braid that flicks up for a moment is fine', L.raised(hair, film(3), hang, 30).length === 0);
  say('an arm may be raised', L.raised(hair.map(p => ({ ...p, material: 'flesh' })), film(12), hang, 30).length === 0);
  const film2 = Array.from({ length: 50 }, (_, f) => ({ a: at(0, 0, 0), b: at(0, 1, 0) })); film2[37].b[0] = film2[37].b[5] = -1; say('the most different pose is looked at', L.poses(film2, [{ id: 'a' }, { id: 'b' }], 2).includes(37));
  console.log(JSON.stringify(out));
})();
"""


@unittest.skipUnless(NODE, "node is not available")
class SurfaceTests(unittest.TestCase):
    def test_maps_and_strands(self):
        r = subprocess.run([NODE, "-e", CASES, str(UI)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        for name, ok in json.loads(r.stdout):
            with self.subTest(name):
                self.assertTrue(ok)

    def test_look_all_around(self):
        r = subprocess.run([NODE, "-e", AROUND, str(UI)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        results = json.loads(r.stdout)
        self.assertEqual(len(results), 13)
        for name, ok in results:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_built_page_holds_the_current_modules(self):
        page = (ROOT / "Creator_Studio.html").read_text(encoding="utf-8")
        self.assertNotIn("/*__SURFACES__*/", page)
        for name in ("GDKSurfaceMaps", "GDKStrands", "GDKSurfaceView", "GDKLookAround"):
            self.assertIn(f"const {name} =", page)


if __name__ == "__main__":
    unittest.main()
