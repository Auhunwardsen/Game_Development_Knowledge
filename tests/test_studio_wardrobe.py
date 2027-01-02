"""The clothes tool: every garment fits a plain figure, sits outside the skin, hides what it covers and lets a skirt swing clear of the legs."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

CASES = r"""
const W = require(process.argv[1] + '/wardrobe.js'), out = [], say = (n, ok) => out.push([n, !!ok]);
// A figure of round limbs, one part per bone, arms held out a little.
const B = [['pelvis', null, [0, .95, 0]], ['chest', 'pelvis', [0, .3, 0]], ['neck', 'chest', [0, .23, 0]], ['head', 'neck', [0, .1, 0]]];
for (const [S, s] of [['L', 1], ['R', -1]]) B.push(['arm_' + S, 'chest', [s * .18, .17, 0]], ['forearm_' + S, 'arm_' + S, [s * .19, -.2, 0]], ['hand_' + S, 'forearm_' + S, [s * .17, -.18, 0]], ['thigh_' + S, 'pelvis', [s * .09, -.03, 0]], ['shin_' + S, 'thigh_' + S, [0, -.42, 0]], ['foot_' + S, 'shin_' + S, [0, -.42, 0]]);
const person = wide => { const bones = B.map(([id, parent, rest]) => ({ id, parent, rest })), rest = {}; for (const b of bones) { const p = b.parent ? rest[b.parent].slice(12, 15) : [0, 0, 0]; rest[b.id] = [1,0,0,0, 0,1,0,0, 0,0,1,0, ...p.map((v, i) => v + b.rest[i]), 1]; }
  const at = b => rest[b].slice(12, 15), tube = (bone, a, b, ra, rb, fx = 1) => { const pos = [], idx = [], n = 20, m = 16, d = b.map((v, i) => v - a[i]), L = Math.hypot(...d), u = d.map(v => v / L), t = Math.abs(u[1]) > .9 ? [1, 0, 0] : [0, 1, 0], c = (p, q) => [p[1]*q[2]-p[2]*q[1], p[2]*q[0]-p[0]*q[2], p[0]*q[1]-p[1]*q[0]]; let e = c(t, u); const el = Math.hypot(...e); e = e.map(v => v / el); const f = c(u, e);
    for (let j = 0; j <= m; j++) { const th = j / m * Math.PI, along = (1 - Math.cos(th)) / 2, r = (ra + (rb - ra) * along) * Math.max(.02, Math.sin(th) ** .5); for (let i = 0; i < n; i++) { const g = i / n * 2 * Math.PI, x = Math.cos(g) * r * fx, y = Math.sin(g) * r; pos.push(...a.map((v, k) => v + u[k] * (along * (L + ra + rb) - ra) + e[k] * x + f[k] * y)); } }
    for (let j = 0; j < m; j++) for (let i = 0; i < n; i++) { const p = j * n + i, q = j * n + (i + 1) % n; idx.push(p, q, q + n, p, q + n, p + n); } const N = pos.length / 3; return { pos, idx, bones: [bone], j: new Array(N * 4).fill(0), w: Array.from({ length: N * 4 }, (_, i) => i % 4 ? 0 : 1) }; };
  const P = [tube('pelvis', at('pelvis'), [0, 1.12, 0], .13 * wide, .13 * wide, 1.15), tube('chest', [0, 1.1, 0], [0, 1.38, 0], .13 * wide, .13, 1.2), tube('neck', at('neck'), at('head'), .055, .055), tube('head', [0, 1.62, 0], [0, 1.7, 0], .09, .09)];
  for (const S of ['L', 'R']) P.push(tube('arm_' + S, at('arm_' + S), at('forearm_' + S), .05, .042), tube('forearm_' + S, at('forearm_' + S), at('hand_' + S), .042, .03), tube('hand_' + S, at('hand_' + S), at('hand_' + S).map((v, i) => v + [S === 'L' ? .07 : -.07, -.07, 0][i]), .03, .025), tube('thigh_' + S, at('thigh_' + S), at('shin_' + S), .08, .06), tube('shin_' + S, at('shin_' + S), at('foot_' + S), .055, .04), tube('foot_' + S, at('foot_' + S), at('foot_' + S).map((v, i) => v + [0, -.03, .1][i]), .04, .035));
  return { bones, rest, parts: P }; };
const edges = m => { const c = new Map(); for (let t = 0; t < m.idx.length; t += 3) for (let k = 0; k < 3; k++) { const a = m.idx[t + k], b = m.idx[t + (k + 1) % 3], q = a < b ? a + ',' + b : b + ',' + a; c.set(q, (c.get(q) || 0) + 1); } return [...c.values()].filter(v => v === 1).length / c.size; };
for (const wide of [1, 1.35]) { const body = person(wide); for (const kind of wide > 1 ? ['tunic', 'trousers'] : Object.keys(W.KINDS)) { const g = W.make(body, { kind }), n = `${kind} on a ${wide > 1 ? 'wide' : 'plain'} figure`; say(n + ' is made', !g.error && g.mesh.idx.length > 3000); if (g.error) continue; const c = g.mesh.pos.length / 3;
  say(n + ' has whole numbers', g.mesh.pos.every(Number.isFinite) && g.mesh.idx.every(i => i < c) && g.skin.w.length === c * 4); let w = 0; for (let i = 0; i < c; i++) w = Math.max(w, Math.abs(g.skin.w[i*4] + g.skin.w[i*4+1] + g.skin.w[i*4+2] + g.skin.w[i*4+3] - 1)); say(n + ' has weights that add up', w < .002); say(n + ' is a closed cloth', edges(g.mesh) < .01);
  say(n + ' names real bones', g.skin.bones.every(b => body.bones.some(x => x.id === b) || b.startsWith('skirt_'))); if (kind !== 'skirt') say(n + ' hides skin', g.hide.some(h => h.gone > 50)); } }
const body = person(1), y = g => { let lo = 9; for (let i = 1; i < g.mesh.pos.length; i += 3) lo = Math.min(lo, g.mesh.pos[i]); return lo; }, x = g => { let hi = 0; for (let i = 0; i < g.mesh.pos.length; i += 3) hi = Math.max(hi, g.mesh.pos[i]); return hi; };
say('length makes it longer', y(W.make(body, { kind: 'skirt', length: .9 })) < y(W.make(body, { kind: 'skirt', length: .3 })) - .3); say('sleeve makes the sleeve longer', x(W.make(body, { kind: 'tshirt', sleeve: .9 })) > x(W.make(body, { kind: 'tshirt', sleeve: .2 })) + .12);
say('a sleeveless top stops at the shoulder', x(W.make(body, { kind: 'vest' })) < .24); say('a figure without legs is refused', !!W.make({ ...body, bones: body.bones.filter(b => !/thigh|shin|foot/.test(b.id)) }, { kind: 'tshirt' }).error);
// A walk with wide steps in a narrow long skirt: the cloth stays down and outside both legs.
const skirt = W.make(body, { kind: 'skirt', length: .85, flare: .5 }), J = skirt.joints, rot = (m, p, a) => { const c = Math.cos(a), s = Math.sin(a); return [1,0,0,0, 0,c,s,0, 0,-s,c,0, ...p, 1]; };
const pose = f => { const m = JSON.parse(JSON.stringify(body.rest)); for (const [S, s] of [['L', 1], ['R', -1]]) { const a = .55 * s * Math.sin(f / 30 * 2 * Math.PI), h = body.rest['thigh_' + S].slice(12, 15); for (const [b, d] of [['thigh_', 0], ['shin_', .42], ['foot_', .84]]) m[b + S] = rot(0, [h[0], h[1] - d * Math.cos(a), h[2] - d * Math.sin(a)], a); } return m; };
const pts = W.drape(skirt.strips, body, J, pose, 60, 30, 'wool'); let up = 0, inn = 0, all = 0; pts.forEach((P, f) => { const m = pose(f), L = ['L', 'R'].map(S => [m['thigh_' + S], m['shin_' + S], m['foot_' + S]].map(v => v.slice(12, 15))); for (const c of P) for (let j = 1; j < c.length; j++) { all++; if (c[j][1] > c[j-1][1]) up++; for (const l of L) for (let k = 0; k < 2; k++) { const a = l[k], b = l[k+1], d = b.map((v, i) => v - a[i]), t = Math.max(0, Math.min(1, d.reduce((s, v, i) => s + v * (c[j][i] - a[i]), 0) / d.reduce((s, v) => s + v * v, 0))); if (Math.hypot(...c[j].map((v, i) => v - a[i] - d[i] * t)) < .035) inn++; } } });
say('a skirt never folds up', up === 0); say('a skirt stays off the legs', inn / all < .005); say('a skirt moves', Math.abs(pts[10][0][2][2] - pts[25][0][2][2]) + Math.abs(pts[10][5][3][2] - pts[25][5][3][2]) > .005);
// A long shirt: a thigh that swings must push the hem, the hem keeps its shape, and raised arms pull it up and let it down again.
const shirt = W.make(body, { kind: 'jerkin', length: .34 }), deep = (q, l) => { const d = l.b.map((v, i) => v - l.a[i]), t = Math.max(0, Math.min(1, d.reduce((s, v, i) => s + v * (q[i] - l.a[i]), 0) / d.reduce((s, v) => s + v * v, 0))); return Math.hypot(...q.map((v, i) => v - l.a[i] - d[i] * t)) - (l.ra + (l.rb - l.ra) * t); };
const sp = W.drape(shirt.strips, body, J, pose, 60, 30, 'leather'), legs = W.limbs(body, J).filter(l => l.leg); let sunk = 0, far = 0; sp.forEach((P, f) => { const m = pose(f); for (const l of legs) { const S = l.leg, k = l.bone.startsWith('thigh') ? ['thigh_', 'shin_'] : ['shin_', 'foot_'], now = { ...l, a: m[k[0] + S].slice(12, 15), b: m[k[1] + S].slice(12, 15) }; for (const c of P) for (let j = 1; j < c.length; j++) sunk = Math.max(sunk, -deep(c[j], now)); } P.forEach((c, i) => c.forEach((q, j) => { far = Math.max(far, Math.hypot(...q.map((v, k) => v - shirt.strips.rest[i][j][k]))); })); });
say('a thigh does not come through a long hem', sunk < .012); say('a hem keeps near its shape', far > .01 && far < .3);
const arms = f => { const m = JSON.parse(JSON.stringify(body.rest)), a = Math.sin(Math.min(1, f / 20) * Math.PI / 2) * (f < 40 ? 1 : Math.max(0, 1 - (f - 40) / 15)); for (const [S, s] of [['L', 1], ['R', -1]]) { const p = body.rest['arm_' + S].slice(12, 15), e = body.rest['forearm_' + S].slice(12, 15).map((v, i) => v - p[i]), L = Math.hypot(...e), t = Math.atan2(e[1], Math.abs(e[0])) * (1 - a) + 1.4 * a; m['forearm_' + S].splice(12, 3, p[0] + s * L * Math.cos(t), p[1] + L * Math.sin(t), p[2]); } return m; };
const tee = W.make(body, { kind: 'tshirt' }), tp = W.drape(tee.strips, body, J, arms, 80, 30, 'wool'), low = f => tp[f].reduce((a, c) => a + c[c.length - 1][1], 0) / tp[f].length;
say('raised arms lift the hem', low(35) - low(0) > .025); say('the hem comes back down', Math.abs(low(80) - low(0)) < .01);
// Arms that hang close sink into a jerkin: clear() turns them out until hands and wrists are outside, and leaves a hand alone that holds something.
const worn = { pos: shirt.mesh.pos, idx: shirt.mesh.idx, full: shirt.mesh.idx, cloth: true, bones: shirt.skin.bones.map(b => /^skirt_/.test(b) ? 'pelvis' : b), j: shirt.skin.j, w: shirt.skin.w }, dressed = { ...body, parts: [...body.parts, worn] };
const hang = () => { const m = JSON.parse(JSON.stringify(body.rest)); for (const [S, s] of [['L', 1], ['R', -1]]) { const a = -s * .78, c = Math.cos(a), n = Math.sin(a), p = body.rest['arm_' + S].slice(12, 15); for (const b of ['arm_', 'forearm_', 'hand_']) { const v = body.rest[b + S].slice(12, 15).map((x, i) => x - p[i]); m[b + S] = [c,n,0,0, -n,c,0,0, 0,0,1,0, p[0] + v[0]*c - v[1]*n, p[1] + v[0]*n + v[1]*c, p[2], 1]; } } return m; };
const cl = W.clear(dressed, J, hang, 20, 30), held = W.clear(dressed, J, hang, 20, 30, ['L']); say('hanging hands start inside the cloth', cl.before > .01); say('hands end outside the cloth', cl.after < .006); say('the arms turn only a little', Math.hypot(...cl.turns.L[10]) > .02 && Math.hypot(...cl.turns.L[10]) < .5); say('a hand that holds something stays', held.turns.L.every(v => Math.hypot(...v) === 0) && Math.hypot(...held.turns.R[10]) > .02);
const robe = W.make(body, { kind: 'tunic', prefix: 'cloth1' }), over = W.make({ ...body, parts: [...body.parts, { pos: robe.mesh.pos, idx: robe.mesh.idx, cloth: true, bones: robe.skin.bones, j: robe.skin.j, w: robe.skin.w }] }, { kind: 'jerkin', length: .2 }); say('a jerkin over a tunic moves with the tunic', !over.error && !over.strips && over.skin.bones.some(b => b.startsWith('cloth1_')));
const sw = W.make(body, { kind: 'sweatshirt' }); let cuff = 0; for (let i = 0; i < sw.mesh.pos.length / 3; i++) if (Math.abs(sw.mesh.pos[i*3]) > .3) for (let k = 0; k < 4; k++) if (sw.skin.w[i*4+k] > .02 && sw.skin.bones[sw.skin.j[i*4+k]].startsWith('skirt_')) cuff++; say('a cuff as low as the hem is not tied to the hem', sw.strips && cuff === 0);
const T = W.turns(skirt.strips, pts, () => [[1,0,0],[0,1,0],[0,0,1]]); say('turns are given for every strip bone', T.length === 61 && T[0].length === skirt.strips.N && T[0][0].length === skirt.strips.M);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "SKIPPED (node not available)")
class WardrobeTest(unittest.TestCase):
    def test_garments(self):
        r = subprocess.run([NODE, "-e", CASES, str(ROOT / "tools" / "studio_ui")], capture_output=True, text=True, timeout=300)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        cases = json.loads(r.stdout.splitlines()[-1])
        self.assertGreater(len(cases), 60)
        for name, ok in cases:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_studio_carries_the_tool(self):
        page = (ROOT / "Creator_Studio.html").read_text(encoding="utf-8")
        for part in ("const GDKWardrobe =", 'id="btnWear"', 'id="btnWearOff"', 'id="btnWearSwing"', 'id="btnWearHands"'):
            self.assertIn(part, page)


if __name__ == "__main__":
    unittest.main()
