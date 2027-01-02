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
  grass_cards: [(() => { const s = scene(k, two, [chest[0], ['Chip','lid',[1.8,-0.9,0,0.1,0.1,0.1]]], () => [0,0,0], { world: f => { const w = scene(k, two, chest).world(f); w.lid[13] += k * (1 - f / 20); return w; } });
    const q = x => [x,0,-1, x,0,1, x,0.9,1, x,0.9,-1].map(v => v * k); s.parts.push({ id: 'grass', name: 'Grass', bone: '', group: 'world', free: false, skinned: false, pos: new Float32Array([...q(1.2), ...q(1.8)]), idx: [0,1,2, 0,2,3, 4,5,6, 4,6,7] }); return s; })(), [], ['clipping']],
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
  // Two joints snap open: one scene stops dead, the other swings a little past and comes back.
  const snap = settle => scene(1, [['base',null,[0,1,0]], ['a','base',[0.3,0,0]], ['b','a',[0.3,0,0]]], [['A','a',[0,0,0,0.3,0.1,0.1]], ['B','b',[0,0,0,0.3,0.1,0.1]]], (id, f) => { if (id === 'base') return [0,0,0]; const t = f - 20; return [0, t <= 0 ? 0 : t < 4 ? 15 * t : 60 + (settle ? 6 * Math.sin((t - 4) * Math.PI / 8) * Math.exp(-(t - 4) / 40) : 0), 0]; }, { fps: 120, totalFrames: 80 });
  say('a dead stop is caught', (await C.run(snap(false))).issues.some(i => i.code === 'no_settle')); say('an overshoot is not called a dead stop', !(await C.run(snap(true))).issues.some(i => i.code === 'no_settle'));
  // A bow: the hand lets go at frame 20 and only twitches, the arrow leaves and the bow limb snaps to a stop. Thrown, the arrow moves with the hand.
  const shot = thrown => { const s = make(1, same), w = s.world, arm = (id, f) => pose(f)[id], pose = f => swing(f < 20 ? 0 : Math.min(thrown ? 40 : 3, (f - 20) * (thrown ? 10 : 0.5)));
    s.bones = [['base',null,[0,1,0]], ['low','base',[0.3,0,0]], ['mid','low',[0.3,0,0]], ['hand_R','mid',[0.3,0,0]], ['arrow',null,[0,0,0]]].map(([id,parent,rest]) => ({ id, parent, rest, len: 0.3 }));
    const body = scene(1, [['base',null,[0,1,0]], ['low','base',[0.3,0,0]], ['mid','low',[0.3,0,0]], ['hand_R','mid',[0.3,0,0]]], [['A','low',[0,0,0,0.3,0.1,0.1]], ['B','mid',[0,0,0,0.3,0.1,0.1]], ['C','hand_R',[0,0,0,0.1,0.1,0.1]]], (id, f) => id === 'base' ? [0,0,0] : [0, arm({ low:'low', mid:'mid', hand_R:'tip' }[id], f).ry, 0], { totalFrames: 60 });
    const at0 = body.world(0).hand_R, arrow = f => { const m = at0.slice(), h = body.world(Math.min(f, 24)).hand_R; if (thrown) { m[12] = h[12]; m[13] = h[13]; m[14] = h[14]; } else m[12] += Math.max(0, f - 20); return m; }, both = f => ({ ...body.world(f), arrow: arrow(f) });
    return { ...body, bones: body.bones.concat([{ id: 'arrow', parent: null, rest: [0.9,1,0], len: 0.3 }]), rest: () => ({ ...body.rest(), arrow: at0 }), world: both, parts: body.parts.concat([{ ...body.parts[2], id: 'arrow', name: 'Arrow', bone: 'arrow', free: true }]) }; };
  const loosed = shot(false), thrown = shot(true), W = s => Array.from({ length: s.totalFrames + 1 }, (_, f) => s.world(f));
  say('a string letting go is a release', M.releases(loosed, W(loosed)).length === 1); say('a throw is not a release', M.releases(thrown, W(thrown)).length === 0);
  say('a release is not a swing', !(await codes(loosed)).includes('no_momentum')); say('a stiff throw still is', (await codes(thrown)).includes('no_momentum'));
  for (const k of [0.05, 1, 12]) { const s = make(k, same), a = await codes(s); say('same-moment swing is caught x' + k, a.includes('no_momentum')); say('rigid charm is caught x' + k, a.includes('no_inertia'));
    const l = M.lead(s, 0.08), l2 = make(k, l.keyframes), d = M.drag(l2, 0.8), b = await codes(make(k, d.keyframes)); say('tools cure both x' + k, !b.includes('no_momentum') && !b.includes('no_inertia')); say('the tip keeps its frames x' + k, l.keyframes[30].tip.ry === 40);
    say('a second press adds nothing x' + k, M.lead(l2, 0.08).moved.length === 0); say('loose part stays finite x' + k, Object.values(d.keyframes).every(p => !p.charm || [p.charm.rx, p.charm.ry, p.charm.rz].every(v => Number.isFinite(v) && Math.abs(v) < 400))); }
  const cutKeys = { 0: swing(0), 29: swing(5), 30: swing(70), 60: swing(60) }, cut = make(1, cutKeys), fixed = M.blend(cut, 30, 10); say('a cut is caught', (await codes(cut)).includes('no_blend')); say('blend removes the cut', fixed.jump > 50 && !(await codes(make(1, fixed.keyframes))).includes('no_blend')); say('blend ends on the next move', Math.abs(make(1, fixed.keyframes).pose(45).tip.ry - cut.pose(45).tip.ry) < 0.5);
  // A loose part keyed along with its body moves, but does not drag; one that turns against the body first does.
  const loose = (amp, late) => { const kf = {}; for (let f = 0; f <= 60; f += 2) { const body = g => 40 * Math.sin(Math.max(0, g) / 60 * 2 * Math.PI); kf[f] = { low: { ry: body(f) }, charm: { ry: late ? body(f - late) - body(f) : amp * body(f) } }; } return make(1, kf); };
  say('a loose part in step with its body is caught', (await codes(loose(1))).includes('no_inertia')); say('at double the turn too', (await codes(loose(2))).includes('no_inertia')); say('a part that trails passes', !(await codes(loose(0, 6))).includes('no_inertia'));
  // One joint is enough, turning or sliding; a quick but eased move is not a cut; a turn past 180 degrees never spins back.
  const solo = (kf, slide) => { const s = make(1, kf), re = { base: 'base', low: 'arm_L', mid: 'forearm_L', tip: 'hand_L', end: 'end', charm: 'charm' }, w0 = s.world; s.bones = s.bones.map(b => ({ ...b, id: re[b.id], parent: b.parent && re[b.parent], loose: false })); s.parts = s.parts.map(p => ({ ...p, bone: re[p.bone] })); const ren = w => Object.fromEntries(Object.entries(w).map(([k, v]) => [re[k] || k, v.slice()])), r0 = s.rest; s.rest = () => ren(r0()); s.world = f => { const w = ren(w0(f)); if (slide && f >= 30) for (const k of ['arm_L','forearm_L','hand_L','end']) w[k][13] += slide; return w; }; const p0 = s.pose; s.pose = f => ren2(p0(f)); const ren2 = o => Object.fromEntries(Object.entries(o).map(([k, v]) => [re[k], v])); return s; };
  const one = (a, b) => ({ 0: { mid: { ry: 0 } }, 29: { mid: { ry: a } }, [b]: { mid: { ry: 70 } }, 60: { mid: { ry: 70 } } });
  say('one joint that cuts is caught', (await codes(solo(one(2, 30)))).includes('no_blend')); say('one joint that moves fast but eased passes', !(await codes(solo(one(2, 38)))).includes('no_blend'));
  say('a joint that jumps to another place is caught', (await codes(solo({ 0: { mid: { ry: 0 } }, 60: { mid: { ry: 5 } } }, 0.4))).includes('no_blend'));
  const wrap = a => ((a + 180) % 360 + 360) % 360 - 180, turn = (jump, when) => { const kf = {}; for (let f = 0; f <= 40; f++) kf[f] = { a: { rx: 0, ry: wrap(150 + 2 * f + (f >= when ? jump : 0)), rz: 0, tx: 0, ty: 0, tz: 0 } }; return { totalFrames: 40, fps: 30, bones: [{ id: 'a' }], keyframes: kf, pose: f => ({ a: { ...kf[f].a } }) }; };
  for (const [jump, when] of [[0, 14], [0, 15], [0, 16], [0, 17], [25, 20], [25, 15], [-25, 20], [-25, 15], [-25, 16]]) { const t = turn(jump, when).keyframes, k = M.blend(turn(jump, when), when, 8).keyframes, y = Object.values(k).map(p => p.a.ry); say(`a turn past 180 never spins, jump ${jump} at ${when}`, y.length === 41 && (jump ? y.slice(when - 1, when + 9).every((v, i, a) => !i || Math.abs(v - a[i - 1]) < 12) : y.every((v, i) => v === t[i].a.ry)) && Math.abs(wrap(y[40] - t[40].a.ry)) < 0.01); }
  // Real-world properties: one material decides weight, sound and look on any part.
  const R = require(process.argv[1].replace('scene_checks', 'real_world')), prop = (mat, more = {}, sc = {}) => { const s = scene(1, [['root',null,[0,1,0]], ['hand_R','root',[0.3,0,0]]], [['Body','root',[0,0,0,0.3,2,0.3]], ['Prop','hand_R',[0.1,0,0,0.3,0.2,0.2]]], sc.pose, { totalFrames: 30, cueRing: () => sc.ring ?? 0.1, audioCues: sc.cues || [] }); s.bones[1].loose = false; Object.assign(s.parts[1], { material: mat, metallic: R.MATERIALS[mat].metallic }, more); if (sc.world) { const w = s.world; s.world = f => sc.world(w(f), f); } return s; };
  const mass = (m, solid = 1) => R.body({ ...box(0,0,0,1,1,1), material: m, solid }).mass; say('a cubic metre of steel weighs 7850 kg', Math.abs(mass('steel') - 7850) < 1); say('hollow is lighter', Math.abs(mass('bronze', 0.1) - 880) < 1);
  say('wool that looks like metal is caught', (await codes(prop('wool', { metallic: 1 }))).includes('look_mismatch')); const cue = [{ sound: 'x', bone: 'hand_R', frame: 3 }];
  say('bronze that sounds dead is caught', (await codes(prop('bronze', {}, { cues: cue, ring: 0.02 }))).includes('sound_mismatch')); say('wood that rings is caught', (await codes(prop('wood', {}, { cues: cue, ring: 0.9 }))).includes('sound_mismatch')); say('fitting sound passes', !(await codes(prop('bronze', {}, { cues: cue, ring: 0.5 }))).includes('sound_mismatch'));
  const fling = (id, f) => id === 'root' ? [0, f < 10 ? 0 : Math.min(150, (f - 10) ** 2 * 1.2), 0] : [0,0,0]; say('a flung steel block is caught', (await codes(prop('steel', {}, { pose: fling }))).includes('weightless')); say('the same swing with wool passes', !(await codes(prop('wool', { solid: 0.2 }, { pose: fling }))).includes('weightless'));
  const fall = g => (w, f) => { const t = f / 60; w.hand_R = w.hand_R.slice(); w.hand_R[13] = 3 - g * t * t / 2; return w; }; say('a part that floats down is caught', (await codes(prop('stone', { free: true }, { world: fall(3) }))).includes('wrong_fall')); say('real gravity passes', !(await codes(prop('stone', { free: true }, { world: fall(9.81) }))).includes('wrong_fall'));
  const lean = v => (w, f) => { const k = Math.min(1, f / 15) * v; w.hand_R = w.hand_R.slice(); w.hand_R[12] += k; return w; }; say('weight outside the feet is caught', (await codes(prop('gold', {}, { world: lean(1.2) }))).includes('off_balance')); say('standing still passes', !(await codes(prop('wood'))).includes('off_balance'));
  // Tipping over: caught when it ends on the ground, a fault when the body stays hanging in its lean.
  const tip = most => { const turn = f => Math.min(most, 90 * (f / 36) ** 2), s = prop('wood', {}, { pose: (id, f) => id === 'root' ? [turn(f), 0, 0] : [0,0,0], world: (w, f) => { const a = turn(f) * Math.PI / 180; for (const b in w) { w[b] = w[b].slice(); w[b][13] += Math.cos(a) + 0.15 * Math.sin(a) - 1; w[b][14] += Math.sin(a); } return w; } }); s.totalFrames = 70; return s; };
  say('a fall that lands passes', !(await codes(tip(90))).includes('off_balance')); say('a frozen lean is caught', (await codes(tip(35))).includes('off_balance'));
  // A part kept deep under the floor until it is needed is not on stage: it neither clips nor pops.
  const turned = (id, f) => id === 'lid' && f > 9 ? [0,120,0] : [0,0,0], parked = shown => scene(1, two, [chest[0], ['Spare','lid',[0,-0.5,0,1,0.12,1]]], turned, { world: f => { const w = scene(1, two, chest, turned).world(f); if (!shown) w.lid[13] -= 6; return w; } });
  say('a parked part is no pop', !(await codes(parked(false))).some(c => c === 'motion_pop' || c === 'clipping')); say('the same jump on stage is', (await codes(parked(true))).includes('motion_pop'));
  const inside = prop('wood'); inside.parts[1].idx = inside.parts[1].idx.slice(); [inside.parts[1].idx[0], inside.parts[1].idx[1]] = [inside.parts[1].idx[1], inside.parts[1].idx[0]]; say('a flipped face is caught', (await codes(inside)).includes('mesh_faces')); say('a sound box passes', !(await codes(prop('wood'))).some(c => /^mesh/.test(c)));
  const voice = (m, d = 0.3) => { const x = R.hit({ ...box(0,0,0,d,d,d), material: m }, 48000).samples; let e = 0, h = 0, top = 0, end = 0; for (const v of x) top = Math.max(top, Math.abs(v)); for (let f = 50; f < 12000; f *= 1.03) { let c = 0, q = 0; for (let i = 0; i < Math.min(4800, x.length); i++) { c += x[i] * Math.cos(6.28319 * f * i / 48000); q += x[i] * Math.sin(6.28319 * f * i / 48000); } const w = (c*c + q*q) * f; e += w; h += w * Math.log2(f); } x.forEach((v, i) => { if (Math.abs(v) > top / 10) end = i; }); return { hz: 2 ** (h / e), ms: end / 48, top, last: Math.abs(x.at(-1)) }; };
  const [fl, wo, st, me] = ['flesh', 'wood', 'stone', 'steel'].map(m => voice(m)); say('flesh, wood, stone and steel sit in the pitch range of real hits, in that order', fl.hz > 100 && wo.hz > fl.hz * 1.5 && st.hz > wo.hz * 1.5 && me.hz > st.hz * 1.5 && me.hz < 5500); say('two takes differ a little', (() => { const p = { ...box(0,0,0,0.3,0.3,0.3), material: 'stone' }, a = R.hit(p, 48000, -3, 1).samples, b = R.hit(p, 48000, -3, 2).samples; return a.some((v, i) => Math.abs(v - b[i]) > 0.05); })()); say('steel rings on, the others die', me.ms > 3 * Math.max(fl.ms, wo.ms, st.ms)); say('every hit is under the peak limit and ends without a click', Object.keys(R.MATERIALS).every(m => { const q = voice(m); return q.top <= 0.88 && q.last < 0.001; }));
  say('a bigger bell is lower and rings longer', voice('bronze', 1).hz < voice('bronze', 0.1).hz && voice('bronze', 1).ms > voice('bronze', 0.1).ms);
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

    def test_words_are_short_and_point_to_real_checks(self):
        ui = ROOT / "tools/studio_ui"
        words = json.loads((ui / "words.json").read_text(encoding="utf-8"))
        tabs = json.loads((ui / "tab_contract.json").read_text(encoding="utf-8"))["tabs"]
        code = "".join((ui / n).read_text(encoding="utf-8") for n in ("scene_checks.js", "motion_feel.js", "real_world.js", "shape.js"))
        self.assertEqual(set(tabs), {t for w in words for t in w["tabs"]})
        for w in words:
            with self.subTest(w["word"]):
                self.assertLessEqual(len(w["means"].split()), 22)
                for name in re.findall(r"\b[a-z]+_[a-z_]+\b", w["where"]):
                    self.assertIn(f"'{name}'", code)


SHAPE = r"""
const S = require(process.argv[1]), out = {};
// A finger of three bones inside one skin. bump: height of the lump as a share of the finger's radius.
function finger(k, bump, where) {
  const R = 0.009 * k, L = 0.04 * k, bones = [['root', null, [0,1,0]], ['hand', 'root', [0,0,0]], ['f1', 'hand', [L,0,0]], ['f2', 'f1', [L,0,0]], ['f3', 'f2', [L,0,0]], ['f4', 'f3', [L,0,0]]].map(([id, parent, rest]) => ({ id, parent, rest }));
  const rest = {}, by = {}; for (const b of bones) { by[b.id] = b; const p = b.parent ? rest[b.parent] : Array(16).fill(0), m = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1]; for (let i = 0; i < 3; i++) m[12+i] = (p[12+i] || 0) + b.rest[i]; rest[b.id] = m; }
  const pos = [], idx = [], n = 160, m = 24; for (let i = 0; i <= n; i++) for (let j = 0; j < m; j++) { const x = 5 * L * i / n, a = j / m * 2 * Math.PI, r = R * (1 + bump * Math.max(0, Math.cos(a)) * Math.exp(-(((x - where * L) / (0.6 * R)) ** 2))); pos.push(x, r * Math.cos(a), r * Math.sin(a)); }
  for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i*m+j, b = i*m+(j+1)%m; idx.push(a, b, a+m, b, b+m, a+m); }
  const said = []; S.check({ bones, parts: [{ id: 'p', name: 'Skin', bone: 'hand', skinned: true, pos: new Float32Array(pos), idx }] }, rest, (t, code) => said.push(code), false); return said; }
for (const k of [0.1, 1, 40]) { out['smooth ' + k] = finger(k, 0, 2); out['gentle ' + k] = finger(k, 0.08, 2.5); out['mid bone ' + k] = finger(k, 0.5, 2.5); out['on a joint ' + k] = finger(k, 0.5, 2); }
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "needs node")
class Shape(unittest.TestCase):
    def test_lumps_are_found_at_any_size_and_smooth_skin_is_left_alone(self):
        run = subprocess.run([NODE, "-e", SHAPE, str(ROOT / "tools/studio_ui/shape.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-500:])
        for name, said in json.loads(run.stdout).items():
            with self.subTest(name):
                self.assertEqual(said, ["skin_lump"] if name.startswith(("mid", "on")) else [])

GROUND = r"""
const ui = process.argv[1] + '/', R = require(ui + 'real_world.js'), V = require(ui + 'motion_curves.js'), out = {}, T = (x, y, z) => [1,0,0,0, 0,1,0,0, 0,0,1,0, x,y,z,1];
const box = (w, h, d, x = 0, y = 0, z = 0) => { const p = []; for (const c of [-.5, .5]) for (const b of [-.5, .5]) for (const a of [-.5, .5]) p.push(a*w + x, b*h + y, c*d + z); return { pos: Float32Array.from(p), idx: [0,2,1, 1,2,3, 4,5,6, 5,7,6, 0,1,4, 1,5,4, 2,6,3, 3,6,7, 0,4,2, 2,4,6, 1,3,5, 3,7,5] }; };
// A torso and one foot that move as told. skin: both are one bending surface. things: what stands around.
function go(k, hips, foot, { skin = false, things = [] } = {}) { const F = 60, S = v => T(...v.map(x => x * k)), world = f => ({ hips: S(hips(f)), foot_L: S(foot(f)) }), bones = [{ id: 'hips' }, { id: 'foot_L' }], said = [];
  const mk = (id, bone, b) => { const p = { id, name: id, bone, group: 'body', material: 'flesh', solid: 1, ...b }; p.pos = p.pos.map(v => v * k); if (skin) { p.skinned = true; p.lead = () => bone; p.worldPos = w => p.pos.map((v, i) => v + w[bone][12 + i % 3]); } return p; };
  const parts = [mk('torso', 'hips', box(.3, .5, .2)), mk('foot', 'foot_L', box(.3, .1, .3)), ...things.map(([id, b]) => ({ id, name: id, bone: '', group: id, material: 'wood', solid: 1, ...b, pos: b.pos.map(v => v * k) }))];
  const sc = { fps: 30, totalFrames: F, bones, events: {}, keyframes: {}, audioCues: [], vfx: [], pinned: [], world, rest: () => world(0), parts }; R.check(sc, Array.from({ length: F + 1 }, (_, f) => world(f)), (t, code, text) => { if (/foot_slides|hangs_in_air|off_balance/.test(code)) said.push(code + (/hovers/.test(text) ? ' hovers' : '')); }, 1.7 * k); return said; }
const up = (a, b) => f => [0, a + b * Math.min(1, f / 10), 0], back = y => f => [-.5 * Math.min(1, f / 20), y, 0], still = f => [0, .05, 0], chair = ['chair', box(.5, .3, .5, -.5, .2, 0)], far = ['chair', box(.5, .3, .5, -.5, .2, 3)], step = ['step', box(4, .4, 2, 0, .2, 0)];
for (const k of [0.1, 1, 20]) { const put = (n, v) => out[n + ' x' + k] = v;
  for (const skin of [false, true]) { put('skates ' + skin, go(k, f => [f * .01, 1, 0], f => [f * .01, .05, 0], { skin })); put('stands ' + skin, go(k, f => [0, 1, 0], still, { skin })); put('sits ' + skin, go(k, back(.6), still, { skin, things: [chair] })); }
  put('sits on air', go(k, back(.6), still)); put('chair moved away', go(k, back(.6), still, { things: [far] })); put('hovers over chair', go(k, back(.66), still, { things: [chair] }));
  put('steps up on a step', go(k, up(1, .4), up(.05, .4), { things: [step] })); put('steps up on nothing', go(k, up(1, .4), up(.05, .4))); put('skates on a step', go(k, f => [f * .01, 1.4, 0], f => [f * .01, .45, 0], { things: [step] })); }
// Curves: hips that brake from 4 to 0 m/s in a second, a knee held at a right angle, and a clip on the spot.
const bones = [['pelvis', null], ['thigh_L', 'pelvis'], ['shin_L', 'thigh_L'], ['foot_L', 'shin_L']].map(([id, parent]) => ({ id, parent })), run = (z, events) => V.curves({ fps: 60, totalFrames: 60, bones, events, rest: () => w(0, 0), world: f => w(z(f / 60), f) }), w = z => ({ pelvis: T(0, 1, z), thigh_L: T(0, 1, z), shin_L: T(0, .5, z), foot_L: T(0, .5, z - .5) });
const stop = run(t => 4 * t - 2 * t * t, {}), spot = run(() => 0, { inPlace: true, groundSpeed: 3 }); out.curves = [stop.speed[30], stop.brake, stop.knees[0].bend[10], spot.speed[20]].map(v => Math.round(v * 10) / 10);
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(NODE, "needs node")
class Ground(unittest.TestCase):
    """Floors, steps and seats hold a body up; a skin that skates is seen; the speed curve reads true."""
    WANT = {"skates": ["foot_slides"], "stands": [], "sits": [], "sits on air": ["off_balance"], "chair moved away": ["off_balance"],
            "hovers over chair": ["off_balance hovers"], "steps up on a step": [], "steps up on nothing": ["hangs_in_air"], "skates on a step": ["foot_slides"]}

    def test_support_sliding_and_curves_at_any_size(self):
        run = subprocess.run([NODE, "-e", GROUND, str(ROOT / "tools/studio_ui")], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr[-800:])
        got = json.loads(run.stdout)
        self.assertEqual(got.pop("curves"), [2, -4, 90, 3])
        for name, said in got.items():
            with self.subTest(name):
                self.assertEqual(said, self.WANT[re.sub(r"( true| false)? x[\d.]+$", "", name)])



if __name__ == "__main__":
    unittest.main()
