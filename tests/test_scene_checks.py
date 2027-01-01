"""Scene checks must see a fault on any rig or prop, and stay quiet on a sound one."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")

CASES = r"""
const C = require(process.argv[1]);
const box = (x, y, z, w, h, d) => { const p = []; for (const a of [-1, 1]) for (const b of [-1, 1]) for (const c of [-1, 1]) p.push(x + a*w/2, y + b*h/2, z + c*d/2);
  return { pos: new Float32Array(p), idx: [0,1,3, 0,3,2, 4,6,7, 4,7,5, 0,4,5, 0,5,1, 2,3,7, 2,7,6, 0,2,6, 0,6,4, 1,5,7, 1,7,3] }; };
const mul = (a, b) => { const o = Array(16).fill(0); for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) o[c*4+r] += a[k*4+r] * b[c*4+k]; return o; };
const loc = (t, e) => { const [x, y, z] = e.map(v => v * Math.PI / 180), c = Math.cos, s = Math.sin;
  const X = [1,0,0,0, 0,c(x),s(x),0, 0,-s(x),c(x),0, 0,0,0,1], Y = [c(y),0,-s(y),0, 0,1,0,0, s(y),0,c(y),0, 0,0,0,1], Z = [c(z),s(z),0,0, -s(z),c(z),0,0, 0,0,1,0, 0,0,0,1];
  const m = mul(Y, mul(X, Z)); m[12] = t[0]; m[13] = t[1]; m[14] = t[2]; return m; };
// pose(bone, frame) gives local angles. k is the size of the whole thing, so every case also runs tiny and huge.
function scene(k, bones, parts, pose = () => [0,0,0], more = {}) {
  const bs = bones.map(([id, parent, rest]) => ({ id, parent, rest: rest.map(v => v * k), len: 0.1 * k }));
  const world = f => { const w = {}; for (const b of bs) { const m = loc(b.rest, pose(b.id, f)); w[b.id] = b.parent ? mul(w[b.parent], m) : m; } return w; };
  return { fps: 60, totalFrames: 20, interp: 'spline', bones: bs, events: {}, keyframes: {}, audioCues: [], vfx: [], pinned: [], world, rest: () => { const w = {}; for (const b of bs) { const m = loc(b.rest, [0,0,0]); w[b.id] = b.parent ? mul(w[b.parent], m) : m; } return w; },
    parts: parts.map(([name, bone, b, free], i) => ({ id: 'p' + i, name, bone, group: 'g', free: !!free, skinned: false, ...box(...b.map(v => v * k)) })), ...more }; }
const arm = [['root', null, [0,1,0]], ['upperarm_L', 'root', [0.1,0.3,0]], ['forearm_L', 'upperarm_L', [0.28,0,0]], ['hand_L', 'forearm_L', [0.25,0,0]]];
const armParts = [['Body','root',[0,0,0,0.3,0.9,0.3]], ['Upper','upperarm_L',[0.14,0,0,0.3,0.1,0.1]], ['Fore','forearm_L',[0.13,0,0,0.26,0.08,0.08]], ['Hand','hand_L',[0.04,0,0,0.1,0.07,0.07]]];
const turn = (bone, axis, deg) => (id, f) => { const e = [0,0,0]; if (id === bone) e[axis] = deg * f / 20; return e; };
const two = [['root', null, [0,0.5,0]], ['lid', 'root', [0,0.5,0]]];
const chest = [['Box','root',[0,0,0,1,1,1]], ['Lid','lid',[0,0.05,0,1,0.12,1]]];
const keyed = v => Object.fromEntries(v.map(([f, a]) => [f, { lid: { rx: a, ry: 0, rz: 0 } }]));
const cases = k => ({
  sound_prop: [scene(k, two, chest), [], ['loose_part', 'clipping', 'below_ground']],
  loose_lid: [scene(k, two, [chest[0], ['Lid','lid',[0,0.5,0,1,0.12,1]]]), ['loose_part']],
  loose_but_free: [scene(k, two, [chest[0], ['Arrow','lid',[0,0.5,0,1,0.12,1], true]]), [], ['loose_part']],
  sinks: [scene(k, two, chest, () => [0,0,0], { world: f => { const s = scene(k, two, chest).world(f); for (const b in s) s[b][13] -= 0.3 * k * f / 20; return s; } }), ['below_ground']],
  sound_arm: [scene(k, arm, armParts, turn('forearm_L', 1, -60)), [], ['loose_part', 'joint_backward', 'joint_sideways', 'joint_overfold', 'twist_not_bend']],
  arm_backward: [scene(k, arm, armParts, turn('forearm_L', 1, 60)), ['joint_backward']],
  arm_only_twists: [scene(k, arm, armParts, turn('forearm_L', 0, 90)), ['twist_not_bend']],
  cue_lost: [scene(k, two, chest, undefined, { audioCues: [{ sound: 'hit', bone: 'gone', frame: 3 }], vfx: [{ name: 'Dust', bone: 'lid', startFrame: 99, endFrame: 120 }] }), ['cue_without_bone', 'cue_after_end']],
  pops: [scene(k, two, chest, (id, f) => id === 'lid' && f > 9 ? [0,120,0] : [0,0,0]), ['motion_pop']],
});
(async () => { const out = [];
  for (const k of [0.05, 1, 12]) for (const [name, [s, want, no]] of Object.entries(cases(k))) { const got = [...new Set((await C.run(s, { everyFrame: true })).issues.map(i => i.code))];
    out.push({ name: name + ' x' + k, missed: want.filter(c => !got.includes(c)), wrong: (no || []).filter(c => got.includes(c)) }); }
  // Momentum, inertia and blending on a machine-plain rig of three links and a hanging charm.
  const M = require(process.argv[1].replace('scene_checks', 'motion_feel')), links = [['base',null,[0,1,0]], ['low','base',[0,0.2,0]], ['mid','low',[0.3,0,0]], ['tip','mid',[0.3,0,0]], ['end','tip',[0.3,0,0]], ['charm','low',[0,0.1,-0.2]]];
  const bits = links.map(([n]) => [n.toUpperCase(), n, [0.05,0,0,0.3,0.1,0.1]]), sm = t => { t = Math.max(0, Math.min(1, t)); return t*t*(3-2*t); };
  const make = (k, kf) => { const pose = f => { const o = {}; for (const [id] of links) { const ks = Object.keys(kf).map(Number).filter(q => kf[q][id]).sort((a, b) => a - b), e = { rx: 0, ry: 0, rz: 0, ty: 0, tz: 0 }; if (ks.length) { let a = ks[0], b = ks.at(-1); for (const q of ks) { if (q <= f) a = q; } b = ks.find(q => q >= f) ?? b; if (f < a) b = a; const t = a === b ? 0 : sm((f - a) / (b - a)); for (const c in e) e[c] = (kf[a][id][c]||0) * (1-t) + (kf[b][id][c]||0) * t; } o[id] = e; } return o; };
    const s = scene(k, links, bits, (id, f) => { const e = pose(f)[id]; return [e.rx, e.ry, e.rz]; }, { totalFrames: 60, keyframes: kf }); s.bones.forEach(b => { b.loose = b.id === 'charm'; }); s.pose = pose; return s; };
  const swing = ry => Object.fromEntries(['low','mid','tip'].map(n => [n, { rx: 0, ry, rz: 0 }])), same = { 0: swing(0), 20: swing(-20), 30: swing(40), 60: swing(0) };
  const codes = async s => (await C.run(s)).issues.map(i => i.code), say = (name, ok) => out.push({ name, missed: ok ? [] : ['failed'], wrong: [] });
  for (const k of [0.05, 1, 12]) { const s = make(k, same), a = await codes(s); say('same-moment swing is caught x' + k, a.includes('no_momentum')); say('rigid charm is caught x' + k, a.includes('no_inertia'));
    const l = M.lead(s, 0.08), l2 = make(k, l.keyframes), d = M.drag(l2, 0.8), b = await codes(make(k, d.keyframes)); say('tools cure both x' + k, !b.includes('no_momentum') && !b.includes('no_inertia')); say('the tip keeps its frames x' + k, l.keyframes[30].tip.ry === 40);
    say('a second press adds nothing x' + k, M.lead(l2, 0.08).moved.length === 0); say('loose part stays finite x' + k, Object.values(d.keyframes).every(p => !p.charm || [p.charm.rx, p.charm.ry, p.charm.rz].every(v => Number.isFinite(v) && Math.abs(v) < 400))); }
  const cutKeys = { 0: swing(0), 29: swing(5), 30: swing(70), 60: swing(60) }, cut = make(1, cutKeys), fixed = M.blend(cut, 30, 10); say('a cut is caught', (await codes(cut)).includes('no_blend')); say('blend removes the cut', fixed.jump > 50 && !(await codes(make(1, fixed.keyframes))).includes('no_blend')); say('blend ends on the next move', Math.abs(make(1, fixed.keyframes).pose(45).tip.ry - cut.pose(45).tip.ry) < 0.5);
  const gap = scene(1, two, [chest[0], ['Lid','lid',[0,0.13,0,1,0.12,1]]]), mv = C.attachMoves(gap);
  out.push({ name: 'auto-fix closes a small gap', missed: mv.p1 && mv.p1[1] < -0.06 && mv.p1[1] > -0.2 ? [] : ['attach ' + JSON.stringify(mv)], wrong: [] });
  console.log(JSON.stringify(out)); })();
"""


@unittest.skipUnless(NODE, "Node is not installed")
class SceneChecks(unittest.TestCase):
    def test_faults_are_found_at_any_size_and_sound_models_pass(self):
        run = subprocess.run([NODE, "-e", CASES, str(ROOT / "tools/studio_ui/scene_checks.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-1500:])
        bad = [c for c in json.loads(run.stdout) if c["missed"] or c["wrong"]]
        self.assertEqual(bad, [])


class TabContract(unittest.TestCase):
    def test_every_tab_has_a_purpose_and_a_browser_check(self):
        tabs = json.loads((ROOT / "tools/studio_ui/tab_contract.json").read_text(encoding="utf-8"))["tabs"]
        checks = set(re.findall(r"^  '((?:creator|studio):\w+)':", (ROOT / "tools/check_creator_tabs.js").read_text(encoding="utf-8"), re.M))
        self.assertEqual(set(tabs), checks)
        for name, tab in tabs.items():
            self.assertTrue(tab["point"] and tab["limit"], name)


if __name__ == "__main__":
    unittest.main()
