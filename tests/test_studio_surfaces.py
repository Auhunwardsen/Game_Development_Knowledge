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
  say('gloved fingers may point up', L.raised(hair, film(12), [{ id: 'hand_X', parent: null, rest: [0, 0, 0] }, ...hang.map((b, i) => i ? b : { ...b, parent: 'hand_X' })], 30).length === 0);
  say('an arm may be raised', L.raised(hair.map(p => ({ ...p, material: 'flesh' })), film(12), hang, 30).length === 0);
  const film2 = Array.from({ length: 50 }, (_, f) => ({ a: at(0, 0, 0), b: at(0, 1, 0) })); film2[37].b[0] = film2[37].b[5] = -1; say('the most different pose is looked at', L.poses(film2, [{ id: 'a' }, { id: 'b' }], 2).includes(37));
  console.log(JSON.stringify(out));
})();
"""


MECHANICS = r"""
const C = require(process.argv[1] + '/../check_mechanics.js'), out = [], say = (n, ok) => out.push([n, !!ok]), fps = 60, D = 180 / Math.PI;
const bone = (id, parent, rest) => ({ id, parent, rest, len: .1 }), scene = (bones, n, pose, mechanics) => ({ fps, totalFrames: n, bones, mechanics, keyframes: Object.fromEntries(Array.from({ length: n + 1 }, (_, f) => [f, pose(f / fps, f)])) });
const faults = s => C.check(s)[0].faults.map(f => f.text).join(' | ');
// A wheel that rolls 1 m/s, then one that spins too fast and one that floats.
const wheels = Object.fromEntries(['FL', 'FR', 'RL', 'RR'].map(k => [k, { hub: 'h' + k, spin: 'w' + k }])), car = (gain, up) => scene([bone('car', null, [0, .3, 0]), ...Object.keys(wheels).flatMap((k, i) => [bone('h' + k, null, [i % 2 ? -.7 : .7, .3, i < 2 ? 1.2 : -1.2]), bone('w' + k, 'h' + k, [0, 0, 0])])], 60, t => Object.fromEntries([['car', { tz: t }], ...Object.keys(wheels).flatMap(k => [['h' + k, { tz: t, ty: up }], ['w' + k, { rx: t / .3 * D * gain }]])]), [{ kind: 'car', body: 'car', cg: [0, .5, 0], radius: .3, wheelbase: 2.4, track: 1.4, wheels, rollPerG: [2, 8] }]);
say('a rolling wheel passes', !faults(car(1, 0))); say('a wheel that spins too fast is found', /too much or too little/.test(faults(car(1.2, 0)))); say('a floating wheel is found', /off the road/.test(faults(car(1, .05))));
// Two hands on a staff; then one hand drifts away.
const grip = drift => scene([bone('staff', null, [0, 1, 0]), bone('hand', 'staff', [0, 0, .3])], 30, t => ({ staff: { rx: 90 * t }, hand: { ty: drift * t } }), [{ kind: 'grip', weapon: 'staff', hand: 'hand' }]);
say('a held grip passes', !faults(grip(0))); say('a hand that leaves the grip is found', /leaves the handle/.test(faults(grip(.2))));
// A swing; the same swing at a crawl; and a tip that only slides along with the hand.
const swing = (k, turnIt) => scene([bone('hand', null, [0, 1, 0]), bone('sword', 'hand', [0, 0, 0])], 60, t => { const u = Math.min(1, Math.max(0, (t - .2) / .5)), a = u * u * (3 - 2 * u); return { hand: turnIt ? { rx: a * 170 * k } : { tz: a * 4 * k } } }, [{ kind: 'swing', weapon: 'sword', tip: [0, 2, 0], hand: 'hand', tipSpeed: [5, 20] }]);
say('a real swing passes', !faults(swing(1, true))); say('a swing that is too slow is found', /filmed range/.test(faults(swing(.3, true)))); say('a push is not a swing', /pushed and not swung/.test(faults(swing(1, false))));
// Four feet, one stride a second: right order, wrong order, sliding feet.
const gait = (ph, slip = 0) => scene(Object.keys(ph).map((k, i) => bone(k, null, [i, .05, 0])), 180, t => Object.fromEntries(Object.entries(ph).map(([k, p]) => { const c = t - p + 4, n = Math.floor(c), u = c - n, q = Math.max(0, (u - .65) / .35), m = q * q * (3 - 2 * q); return [k, { tz: n + m + (u < .65 ? slip * u : slip * .65 * (1 - m)), ty: .1 * Math.sin(Math.PI * q) }] })), [{ kind: 'gait', feet: { hl: 'hl', fl: 'fl', hr: 'hr', fr: 'fr' }, order: ['hl', 'fl', 'hr', 'fr'], duty: [.5, .8] }]);
say('a lateral walk passes', !faults(gait({ hl: 0, fl: .25, hr: .5, fr: .75 }))); say('the wrong order is found', /wrong order/.test(faults(gait({ hl: 0, fr: .25, hr: .5, fl: .75 })))); say('sliding feet are found', /slides at/.test(faults(gait({ hl: 0, fl: .25, hr: .5, fr: .75 }, .3))));
// A chain of two links, whole and stretched.
const chain = s => scene([bone('hook', null, [0, 2, 0]), bone('a', null, [0, 2, 0]), bone('b', null, [0, 1.9, 0])], 30, t => ({ b: { ty: -s * t } }), [{ kind: 'chain', links: ['a', 'b'], length: .1, anchor: { bone: 'hook', at: [0, 2, 0] } }]);
say('a chain passes', !faults(chain(0))); say('a stretched link is found', /stretches/.test(faults(chain(.1))));
// A shield in front of the chest, then turned away.
const shield = a => scene([bone('chest', null, [0, 1.3, 0]), bone('hand', null, [0, 1.3, .5]), bone('shield', 'hand', [0, 0, 0])], 10, () => ({ hand: { ry: a } }), [{ kind: 'shield', shield: 'shield', center: [0, 1.3, .5], face: [0, 0, 1], body: 'chest', hand: 'hand', radius: .4 }]);
say('a shield toward the opponent passes', !faults(shield(10))); say('a shield turned away is found', /away from the opponent/.test(faults(shield(70))));
// A ring of cloth under turning hips: as one board, then a tenth of a second late.
const skirt = lag => { const ids = Array.from({ length: 8 }, (_, i) => ['r' + i, 'e' + i]), pos = i => [Math.sin(i * Math.PI / 4), 0, Math.cos(i * Math.PI / 4)], yaw = t => { const u = Math.min(1, Math.max(0, t / 1.2)); return 360 * u * u * (3 - 2 * u) }; return scene([bone('hips', null, [0, 1, 0]), bone('late', null, [0, 1, 0]), ...ids.flatMap(([r, e], i) => [bone(r, 'late', pos(i)), bone(e, r, [0, -.5, 0])])], 100, t => ({ hips: { ry: yaw(t) }, late: { ry: yaw(t - lag) } }), [{ kind: 'skirt', columns: ids, body: 'hips' }]) };
say('a hem that trails passes', !faults(skirt(.1))); say('a skirt like a board is found', /as if it were a board/.test(faults(skirt(0))));
say('an unknown kind is a fault, not a pass', /unknown kind/.test(faults(scene([bone('a', null, [0, 0, 0])], 1, () => ({}), [{ kind: 'nonsense' }]))));
say('no rules means nothing was checked', C.check(scene([bone('a', null, [0, 0, 0])], 1, () => ({}), undefined)).length === 0);
// The same turns as the Studio: yaw, then pitch, then roll.
const E = C.read(scene([bone('a', null, [0, 0, 0])], 0, () => ({ a: { rx: 30, ry: 50 } }))).frames[0].a.R; say('turns are read in the order the Studio uses', Math.abs(E[1][2] + Math.sin(30 / D)) < 1e-9 && Math.abs(E[0][2] - Math.sin(50 / D) * Math.cos(30 / D)) < 1e-9);
console.log(JSON.stringify(out));
"""


LIGHT = r"""
const G = require(process.argv[1] + '/light_mood.js'), out = [], say = (name, ok) => out.push([name, !!ok]), at = (mood, more) => G.place({ mood, ...more }), warm = c => c[0] / Math.max(c[2], 1e-6);
say('the photo studio has no place', at('studio') === null && G.place({}) === null && G.place(undefined) === null);
const noon = at('noon'), sunset = at('sunset'), night = at('night'), gray = at('overcast');
say('sunset light is warmer than noon', warm(sunset.key) > 3 * warm(noon.key)); say('moonlight is blue and weak', warm(night.key) < 1 && G.lum(night.key) < .1 * G.lum(noon.key)); say('noon sun is high, sunset sun is low', noon.keyDir[1] > .8 && sunset.keyDir[1] < .15 && sunset.keyDir[1] > 0);
say('the sun in the sky is where the light comes from', [noon, sunset, night].every(p => p.keyDir.every((v, k) => Math.abs(v - p.discDir[k]) < 1e-9))); say('clouds soften and dim the sun', gray.soft > 5 && G.lum(gray.key) < .1 * G.lum(noon.key)); say('stars only at night', night.stars > .9 && !noon.stars && !sunset.stars);
say('the night camera opens', night.exposure > 5 * noon.exposure); say('one more stop is twice the light', Math.abs(at('noon', { exposure: 1 }).exposure / noon.exposure - 2) < 1e-9);
let last = null, jump = 0; for (let h = 0; h <= 24; h += .01) { const p = at('noon', { hour: h }), v = [...p.top, ...p.horizon].map(x => x * p.exposure); if (![...v, ...p.key, ...p.keyDir].every(Number.isFinite)) jump = 9; if (last) jump = Math.max(jump, ...v.map((x, i) => Math.abs(x - last[i]))); last = v; } say('the sky changes smoothly through a day', jump < .05);
const box = (x, r, y = 1) => ({ lo: [x - r, y - r, -r], hi: [x + r, y + r, r] }), flame = (x, r, y) => ({ id: x, color: [1, .4, .1], glow: 1, box: box(x, r, y) });
say('a shrunk flame gives no light', G.lamps([flame(0, .0001)]).length === 0); say('a flame parked under the ground gives no light', G.lamps([flame(0, .1, -7)]).length === 0); say('tongues of one flame are one lamp', G.lamps([flame(0, .06), flame(.05, .05)]).length === 1); say('at most four lamps', G.lamps([0, 2, 4, 6, 8, 10].map(x => flame(x, .1))).length === 4);
say('the lamp by the subject wins', G.lamps([0, 20, 40, 60, 80].map(x => flame(x, x ? .12 : .1)), 1, [0, 1, 0])[0].at[0] === 0); const one = G.lamps([flame(3, .1)])[0]; say('a lamp is where the flame is', Math.abs(one.at[0] - 3) < 1e-9 && one.light[0] > one.light[2]);
say('a painted flame gives its own color', (c => c[0] === 1 && c[2] < .4)(G.glowColor([1, 1, 1], [255, 140, 20, 255, 0, 0, 255, 0])));
say('the plain lens is the old one', G.view({ mm: 31 }).fov === 42 * Math.PI / 180 && G.view(null).stay === 1); const v = G.view({ mm: 85 }); say('a long lens keeps the subject its size', Math.abs(Math.tan(v.fov / 2) * v.stay - Math.tan(21 * Math.PI / 180)) < 1e-9 && v.stay > 2);
say('blur needs an open lens and grows with it', G.spot({ stop: 0 }, 3) === 0 && G.spot({ mm: 85, stop: 1.2 }, 3) > G.spot({ mm: 85, stop: 4 }, 3) && G.spot({ mm: 85, stop: 2 }, 3) > G.spot({ mm: 31, stop: 2 }, 3));
const bad = G.clean({ mood: 'x', hour: 'NaN', cloud: 9, exposure: null }), c = G.cleanLens({ mm: 9999, stop: 3.3, glow: -1, gray: 'yes' }); say('wrong values in a file are made safe', bad.mood === 'studio' && bad.hour === 12.5 && bad.cloud === 1 && bad.exposure === 0 && c.mm === 200 && c.stop === 0 && c.glow === 0 && c.gray === false);
console.log(JSON.stringify(out));
"""


WEAR = r"""
const W = require(process.argv[1] + '/wear.js'), out = [], say = (name, ok) => out.push([name, !!ok]), P = [], I = [], quad = (...c) => { const s = P.length / 3; c.forEach(v => P.push(...v)); I.push(s, s+1, s+2, s, s+2, s+3); };
quad([0,0,1],[1,0,1],[1,1,1],[0,1,1]); quad([1,0,0],[0,0,0],[0,1,0],[1,1,0]); quad([1,0,1],[1,0,0],[1,1,0],[1,1,1]); quad([0,0,0],[0,0,1],[0,1,1],[0,1,0]); quad([0,1,1],[1,1,1],[1,1,0],[0,1,0]); quad([0,0,0],[1,0,0],[1,0,1],[0,0,1]);
const e = W.edges(P, I), cell = (x, y, z) => e.grid.px[((Math.floor(z / 8) * 40 + y) * e.grid.w + (z % 8) * 40 + x) * 4] / 255 * e.reach;
say('a box has twelve worn edges and no hollow', e.sharp === 12 && e.hollow === 0); say('on the edge the distance is nothing', cell(0, 0, 20) === 0); say('the middle of a face is far from any edge', cell(20, 20, 39) > e.wide * 4);
say('turned inside out the edges are hollows', W.edges(P, I.slice().reverse()).hollow === 12);
const fold = W.edges([0,0,0, 1,0,0, 0,0,1, 0,-1,0], [0,1,2, 0,2,3]), soft = W.edges([0,0,0, 1,0,0, 0,0,1, 0,-1,0], [0,1,2, 0,2,3], true); say('a fold in cloth is no edge, its rim is', soft.sharp === fold.sharp - (fold.sharp === 5 ? 1 : 0) && soft.sharp === 4);
const set = (s, n, more, mat = 'wool') => { let c = { cover: 0, dark: 0, snow: 0, mud: 0, wet: 0, moss: 0, worn: 0, dust: 0 }; const N = 300; for (let i = 0; i < N; i++) { const q = [(i * .137) % 1, (i * .071) % 1, (i * .213) % 1], r = W.at({ p: q, n, q, h: 1, ...more }, W.clean(s), W.look({ material: mat })); for (const k in c) c[k] += r[k] / N; } return c; }, up = [0,1,0], side = [1,0,0], down = [0,-1,0];
say('snow lies on top', set({ snow: .7 }, up).snow > .9); say('not on sides', set({ snow: .7 }, side).snow < .03); say('not below', set({ snow: 1 }, down).snow === 0); say('not under a roof', set({ snow: 1 }, up, { open: 0 }).snow === 0);
const wool = set({ wet: 1 }, up).dark, steel = set({ wet: 1 }, up, {}, 'steel').dark; say('wet wool loses about half', wool > .45 && wool < .65); say('wet steel does not go dark', steel > .9); say('under a roof it stays dry', Math.abs(set({ wet: 1 }, up, { open: 0 }).dark - 1) < 1e-6);
const mud = h => set({ mud: .65 }, side, { h }).mud; say('mud thins out with height', mud(.05) > mud(.3) && mud(.3) > mud(.6) && mud(.05) > .95); say('no mud on the chest', mud(1.2) === 0);
const worn = d => set({ worn: .6 }, side, { edge: [d, 1] }, 'bronze').worn; say('worn only at the edge', worn(0) > .5 && worn(.05) === 0); say('rain washes dust off', set({ dust: 1, wet: 1 }, up).dust < set({ dust: 1 }, up).dust * .2); say('moss grows on stone, not on steel', set({ moss: 1 }, up, {}, 'stone').moss > .3 && set({ moss: 1 }, up, {}, 'steel').moss === 0);
say('bad numbers are made safe', JSON.stringify(W.clean({ wet: 'x', snow: 9, mud: -2, fall: 'frogs' })) === JSON.stringify({ wet: 0, snow: 1, mud: 0, dust: 0, worn: 0, moss: 0, fall: 'none' })); const own = W.of({ mud: 1, wet: .5 }, { mud: 0 }); say('a part can differ from its scene', own.mud === 0 && own.wet === .5);
say('falling rain brings clouds, the studio stays', W.sky({ mood: 'noon', cloud: 0, fog: 0 }, { ...W.NONE, wet: 1, fall: 'rain' }).cloud > .9 && W.sky({ mood: 'studio', cloud: 0 }, { ...W.NONE, fall: 'rain' }).cloud === 0);
console.log(JSON.stringify(out));
"""

GRASS = r"""
const G = require(process.argv[1] + '/surface_grass.js'), out = [], say = (name, ok) => out.push([name, !!ok]);
const flat = { pos: [-2,1,-2, 2,1,-2, 2,1,2, -2,1,2], idx: [0,2,1, 0,3,2], uv: [0,0, 1,0, 1,1, 0,1] }, h = G.grow(flat, { height: .2 }), n = h.pos.length / 3, roots = []; for (let i = 0; i < n; i += 7) roots.push(h.pos[i*3], h.pos[i*3+1]);
say('grass grows and is whole', h.blades > 500 && h.pos.every(Number.isFinite) && h.uv.length === n * 2 && h.idx.every(i => i < n)); say('roots stand in the ground', roots.filter((v, i) => i % 2).every(y => Math.abs(y - .994) < 1e-6)); say('blades are about as tall as asked', (t => t > 1.15 && t < 1.36)(Math.max(...h.pos.filter((v, i) => i % 3 === 1))));
say('the same seed gives the same field', JSON.stringify(G.grow(flat, { height: .2 }).pos) === JSON.stringify(h.pos)); say('never more blades than allowed', G.grow(flat, { amount: 1, most: 300 }).blades <= 300); say('none on a wall', G.grow({ pos: [0,0,0, 0,2,0, 0,2,2], idx: [0,1,2] }, {}) === null);
const rgba = []; for (let x = 0; x < 64; x++) rgba.push(...(x % 8 < 4 ? [150, 110, 70, 255] : [70, 120, 60, 255])); const p = G.grow({ ...flat, picture: { w: 8, h: 8, rgba } }, { height: .2 }); let path = 0, all = 0; for (let i = 0; i < p.pos.length; i += 21) { all++; if (p.pos[i] < -.1) path++; } say('a path stays nearly bare', path / all < .12);
say('grass stays around the view', (q => { const g = G.grow({ pos: q.pos.map(v => v * 20), idx: q.idx }, { around: [0, 0, 0], reach: 5 }); return g.pos.every((v, i) => i % 3 === 1 || Math.abs(v) < 5.6); })(flat)); const pic = G.picture('#5f8a3c'); say('roots are darker than tips', pic.rgba[1] < pic.rgba[(pic.h - 1) * pic.w * 4 + 1] * .7);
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

    def test_look_all_around(self):
        r = subprocess.run([NODE, "-e", AROUND, str(UI)], capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stderr[-1500:])
        results = json.loads(r.stdout)
        self.assertEqual(len(results), 14)
        for name, ok in results:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_mechanics_check_tells_working_things_from_broken_ones(self):
        r = subprocess.run([NODE, "-e", MECHANICS, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        cases = json.loads(r.stdout)
        self.assertGreater(len(cases), 18)
        for name, ok in cases:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_weather_and_wear(self):
        r = subprocess.run([NODE, "-e", WEAR, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        cases = json.loads(r.stdout)
        self.assertEqual(len(cases), 20)
        for name, ok in cases:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_grass(self):
        r = subprocess.run([NODE, "-e", GRASS, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        cases = json.loads(r.stdout)
        self.assertEqual(len(cases), 9)
        for name, ok in cases:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_light_and_lens(self):
        r = subprocess.run([NODE, "-e", LIGHT, str(UI)], capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0, r.stderr[-800:])
        cases = json.loads(r.stdout)
        self.assertEqual(len(cases), 21)
        for name, ok in cases:
            with self.subTest(name):
                self.assertTrue(ok)

    def test_built_page_holds_the_current_modules(self):
        page = (ROOT / "Creator_Studio.html").read_text(encoding="utf-8")
        self.assertNotIn("/*__SURFACES__*/", page)
        self.assertNotIn("/*__LIGHT__*/", page)
        for name in ("GDKSurfaceMaps", "GDKStrands", "GDKSurfaceView", "GDKLightMood", "GDKWear", "GDKGrass", "GDKLensView", "GDKLookAround"):
            self.assertIn(f"const {name} =", page)


if __name__ == "__main__":
    unittest.main()
