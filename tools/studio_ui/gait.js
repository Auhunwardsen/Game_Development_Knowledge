/* Walks, trots and runs a four-legged body on the spot, as an engine expects, and reports the speed to move it at.
   Measured on real dogs: each paw stands for 62% of the stride and a stride takes 0.74 s at about 1 m/s (Kano 2016,
   PMC5015230); legs land 20 degrees ahead of the hip and leave 25 behind it (PMC10360120); the front foot lands 15% of
   a stride after the hind foot on its side (Griffin, SICB). Hooves use the even 25% of most walking mammals.
   Trot and run: footfall lags, time on the ground and stride length against speed from Maes 2008 (five Malinois, 0.61 m at
   the withers): trot duty 0.635 - 0.203 ln u, stride 0.498 + 0.286 u; rotary gallop duty 0.453 - 0.102 ln u, stride
   0.380 + 0.346 u, second fore foot 21% after the first, hind feet 18% apart, 76% from fore to hind on one side.
   Bigger bodies step slower, by the square root of leg length. How far the body, head and hips sway is judged by eye.
   Nothing here knows a wolf from a horse: legs come from GDKLegPlant.legs, joints from the rig. */
const GDKGait = (() => {
  'use strict';
  const Feel = typeof GDKMotionFeel !== 'undefined' ? GDKMotionFeel : require('./motion_feel.js'), Plant = typeof GDKLegPlant !== 'undefined' ? GDKLegPlant : require('./leg_plant.js');
  const { add, sub, mul, len, mm, mv, tr, at, turn, smooth } = Plant.math, TAU = Math.PI * 2, RAD = Math.PI / 180, ID = [[1,0,0],[0,1,0],[0,0,1]];
  const wrap = t => t - Math.floor(t), rx = a => turn([1,0,0], a), ry = a => turn([0,1,0], a), rz = a => turn([0,0,1], a);
  const AHEAD = Math.tan(20 * RAD), BEHIND = Math.tan(25 * RAD), LEG = 0.55; // LEG: hip height of the measured dogs, m
  /* One row per gait. phase: when each foot lands, as [hind L, fore L, hind R, fore R] shares of a stride. lift, roll and track are judged by eye. */
  const GAITS = {
    walk: { most: 1.4, phase: lag => [0, lag, 0.5, 0.5 + lag], lift: 0.11, roll: 1, track: [0.75, 0.8], time: p => ({ duty: 0.62, T: 0.74 / Math.pow(p, 0.4), step: (AHEAD + BEHIND) * LEG * Math.pow(p, 0.6) }) },
    trot: { most: 1.4, phase: () => [0, 0.5, 0.5, 0], lift: 0.17, roll: 1.1, track: [0.8, 1.05], time: p => { const u = 2.5 * p, duty = 0.635 - 0.203 * Math.log(u), L = 0.498 + 0.286 * u; return { duty, T: L / u, step: L * duty }; } },
    run: { most: 1.2, phase: () => [0, 0.63, 0.18, 0.42], lift: 0.24, roll: 1.2, track: [1.9, 0.9], time: p => { const u = 6 * p, duty = 0.453 - 0.102 * Math.log(u), L = 0.380 + 0.346 * u; return { duty, T: L / u, step: L * duty }; } } };

  /* The four legs, or null: hind pair on the back of the body, front pair on a bone further forward. */
  function four(scene) {
    const l = Plant.legs(scene); if (l.length !== 4) return null;
    const s = l.slice().sort((a, b) => a.spot[2] - b.spot[2]), pair = p => { const [a, b] = p.sort((x, y) => y.spot[0] - x.spot[0]); return a.spot[0] > 0 && b.spot[0] < 0 ? [a, b] : null; }, hind = pair(s.slice(0, 2)), fore = pair(s.slice(2));
    if (!hind || !fore || fore[0].spot[2] - hind[0].spot[2] < hind[0].reach * 0.5) return null; return { hind, fore }; }

  function go(scene, opts) {
    const kind = (opts && opts.gait) || 'walk', gait = GAITS[kind], set = four(scene); if (!set || !gait) return null; const pace = Math.max(0.5, Math.min(gait.most, (opts && opts.pace) || 1)), by = {}; scene.bones.forEach(b => by[b.id] = b);
    const rest = scene.rest(), P = id => at(rest[id]), path = (a, b) => { const o = []; for (let x = b; x && x !== a; x = by[x].parent) o.unshift(x); return o; };
    const body = set.hind[0].body, girdle = set.fore[0].body, spine = path(body, girdle), head = scene.bones.find(b => /(^|_)head$/.test(b.id)), neck = head && path(girdle, head.id).length && path(null, head.id).includes(girdle) ? path(girdle, head.id) : [];
    if (!path(null, girdle).includes(body)) return null;
    const hoof = set.hind[0].chain.concat(set.hind[0].below).some(id => /hoof/i.test(id)), lag = hoof ? 0.25 : 0.15;
    // Step length from leg length and the measured leg angles; time from leg length; speed follows from both.
    const hipY = l => l.restAt[0][1] - l.floor, H = (hipY(set.hind[0]) + hipY(set.fore[0])) / 2, k = H / LEG, { duty: DUTY, T: beat, step } = gait.time(pace), full = Math.min(step * k, H * (hoof ? 0.72 : 1)); let stand = full;
    const F = Math.max(8, Math.round(beat * Math.sqrt(k) * scene.fps)), T = F / scene.fps, ph = gait.phase(lag), foreLag = ph[1];
    const legs = [set.hind[0], set.fore[0], set.hind[1], set.fore[1]].map((l, n) => { // the toe the foot rolls over
      const ids = [l.chain.at(-1), ...l.below], pts = scene.parts.filter(p => ids.includes(p.bone) && !p.skinned).flatMap(p => { const m = rest[p.bone], a = []; for (let i = 0; i < p.pos.length; i += 3) a.push([0,1,2].map(r => m[r]*p.pos[i] + m[r+4]*p.pos[i+1] + m[r+8]*p.pos[i+2] + m[12+r])); return a; }).filter(v => v[1] < l.floor + 0.02 * H);
      const ankle = l.restAt.at(-1), toe = l.flat && pts.length ? [ankle[0], l.floor, Math.max(...pts.map(v => v[2]))] : null, long = pts.length ? Math.max(...pts.map(v => v[2])) - Math.min(...pts.map(v => v[2])) : 0; return { l, ph: ph[n], toe, long, hip: l.restAt[0][2], from: toe ? sub(ankle, toe) : [0,0,0], end: (toe || l.spot.map((v, i) => i === 1 ? v + l.floor : v)).map((v, i) => i === 1 ? v - l.floor : i ? v : v * (hoof ? (kind === 'run' && n % 2 === 0 ? 1.9 : 0.85) : gait.track[n % 2])) }; }); // moving feet land closer to the middle than standing ones; in a run the hind feet pass outside the front ones
    const roll = hoof ? 42 : 60 * gait.roll, lift = H * gait.lift;
    const foot = (g, t) => { // where the toe is and how far the foot has rolled, at t of the stride since landing
      const u = wrap(t - g.ph), a = g.hip + stand * AHEAD / (AHEAD + BEHIND), b = a - stand;
      if (u < DUTY) return { at: [g.end[0], g.end[1], a - stand * u / DUTY], tip: roll * 0.5 * smooth((u / DUTY - 0.78) / 0.22) * (g.toe ? 1 : 0), down: true };
      const s = (u - DUTY) / (1 - DUTY), v = -Math.min(stand / DUTY * (1 - DUTY), 1.7 * H), s2 = s * s, s3 = s2 * s; // leaves and lands at ground speed, so it never skids
      const z = (2*s3 - 3*s2 + 1) * b + (s3 - 2*s2 + s) * v + (3*s2 - 2*s3) * a + (s3 - s2) * v, y = lift * Math.sin(Math.PI * Math.pow(s, 0.8)) ** 1.1 * (1 + 0.25 * (1 - s));
      return { at: [g.end[0], g.end[1] + y, z], tip: g.toe ? roll * (s < 0.3 ? 0.5 + 0.5 * smooth(s / 0.3) : 1 - smooth((s - 0.3) / 0.6)) : 0, down: false }; };
    // A hind foot may step into the print of the front foot, never into the foot itself: a short body takes shorter steps.
    const kicks = () => { for (const [h, f] of [[legs[0], legs[1]], [legs[2], legs[3]]]) for (let i = 0; i < F * 2; i++) { const a = foot(h, i / F / 2).at, b = foot(f, i / F / 2).at; if (Math.abs(a[0] - b[0]) < H * 0.13 && a[2] > b[2] - f.long - H * 0.03 && a[2] - h.long < b[2] && Math.abs(a[1] - b[1]) < H * 0.12) return true; } return false; };
    while (kind !== 'run' && stand > full * 0.4 && kicks()) stand *= 0.97; const speed = stand / (DUTY * T), stride = speed * T;
    const c = (t, off, n) => Math.cos(TAU * (n || 1) * (t - off)), mid = DUTY / 2, far = Math.max(0.1, len(sub(P(girdle), P(body))));
    // The body. Walk: each end is highest when its standing leg is upright, like a pole vaulter. Trot: both ends sink on the
    // springy legs at mid step. Run: the back folds as the hind feet reach forward and opens as they push. The head stays calm.
    const level = neck.length && P(head.id)[2] - P(girdle)[2] > 0.6 * (P(head.id)[1] - P(girdle)[1]), bob = H * (kind === 'walk' ? 0.014 : kind === 'trot' ? 0.022 : 0.035), fold = kind === 'run' ? 10 * RAD : 0, held = scene.keyframes[0] || {}, hold = id => { const k = held[id] || {}; return [k.rx || 0, k.ry || 0, k.rz || 0].map(v => v * RAD); };
    const pose = (t, sink) => {
      const run = kind === 'run', back = run ? -bob * c(t, 0.09 + mid) : kind === 'trot' ? -bob * c(t, mid, 2) : bob * c(t, mid, 2), front = run ? -bob * c(t, 0.525 + mid) : kind === 'trot' ? -bob * c(t, mid, 2) : bob * 1.2 * c(t, foreLag + mid, 2), W = {}, R = {};
      const up = DUTY + (1 - DUTY) / 2, sway = run ? 0 : 1, bend = fold * c(t, 0.95), hip = mm(rx(-bend), mm(ry(-4.5 * RAD * sway * c(t, 0)), rz(-3 * RAD * sway * c(t, up)))), sh = mm(rx(0.7 * bend), mm(ry(-3 * RAD * sway * c(t, foreLag)), rz(-1.8 * RAD * sway * c(t, foreLag + up)))); let tilt = rx(Math.asin((back - front) / far));
      const mix = (A, B, k) => A.map((r, i) => r.map((v, j) => v + (B[i][j] - v) * k)), fix = A => { const x = mul(A[0], 1 / len(A[0])), d = A[1][0]*x[0] + A[1][1]*x[1] + A[1][2]*x[2], y0 = sub(A[1], mul(x, d)), y = mul(y0, 1 / len(y0)); return [x, y, [x[1]*y[2]-x[2]*y[1], x[2]*y[0]-x[0]*y[2], x[0]*y[1]-x[1]*y[0]]]; };
      const at0 = add(P(body), [0, back - sink, 0]), pos = { [body]: at0 }, lay = () => { W[body] = mm(tilt, hip); spine.forEach((id, i) => W[id] = mm(tilt, fix(mix(hip, sh, (i + 1) / spine.length)))); for (const id of spine) pos[id] = add(pos[by[id].parent], mv(W[by[id].parent], sub(P(id), P(by[id].parent)))); };
      lay(); for (let n = 0; n < 3 && fold; n++) { const off = pos[girdle][1] - (P(girdle)[1] + front - sink); tilt = mm(rx(Math.asin(Math.max(-0.5, Math.min(0.5, off / far)))), tilt); lay(); } // a folded back must not lift the shoulders
      const calm = run ? rx(4 * RAD * c(t, 0.6 + mid)) : mm(ry(-0.6 * RAD * c(t, foreLag + 0.1)), rx(1.6 * RAD * c(t, foreLag + mid + 0.1, 2))); // a small nod, just after the shoulders
      neck.forEach((id, i) => { const k = (i + 1) / neck.length, carry = level ? rx((i === neck.length - 1 ? 4 : 16) * RAD) : ID; W[id] = mm(fix(mix(W[girdle], calm, 0.35 + 0.65 * k)), carry); });
      R[body] = W[body]; for (const id of spine.concat(neck)) R[id] = mm(tr(W[by[id].parent]), W[id]);
      return { W, R, pos, hip: l => add(pos[l.body], mv(W[l.body], sub(l.restAt[0], P(l.body)))), dy: back - sink }; };
    const goal = (g, t, p) => { const f = foot(g, t), M = rx(f.tip * RAD), h = p.hip(g.l); let ankle = add(f.at, mv(M, g.from)); const d = sub(ankle, h), far = g.l.reach * 0.97;
      if (!f.down && len(d) > far) ankle = add(h, mul(d, far / len(d))); return { ...f, M, ankle }; }; // a swinging leg never overstretches
    // Crouch just enough that every standing leg reaches its farthest step without locking straight.
    let sink = Math.min(...legs.map(g => g.l.floor)); // the ground is at zero, wherever the model was left standing
    for (let k = 0; k < 60; k++) { let over = 0; for (let f = 0; f < F; f++) { const p = pose(f / F, sink); for (const g of legs) over = Math.max(over, len(sub(goal(g, f / F, p).ankle, p.hip(g.l))) - g.l.reach * 0.975); } if (over <= 0) break; sink += Math.max(over, H * 0.002); }
    const out = {}, was = {}, put = (f, id, M, ty) => { const e = Feel.euler(M, was[id]); was[id] = e; (out[f] = out[f] || {})[id] = { rx: +e[0].toFixed(3) || 0, ry: +e[1].toFixed(3) || 0, rz: +e[2].toFixed(3) || 0, ty: +(ty || 0).toFixed(5), tz: 0 }; };
    const last = legs.map(() => null), miss = [0, '']; const own = new Set([body, ...spine, ...neck, ...legs.flatMap(g => [...g.l.chain, ...g.l.below])]);
    for (let run = 0; run < 3; run++) for (let f = 0; f < F; f++) { const t = f / F, p = pose(t, sink); // two quiet laps let each leg settle, so the loop closes
      if (run === 2) for (const id of [body, ...spine, ...neck]) put(f, id, p.R[id], id === body ? p.dy : 0);
      legs.forEach((g, i) => { const q = goal(g, t, p), R0 = p.W[g.l.body], s = Plant.solve(g.l, p.hip(g.l), R0, q.ankle, last[i]); last[i] = s.q; if (run < 2) return;
        const d = len(sub(s.o.at(-1), q.ankle)); if (q.down && d > miss[0]) { miss[0] = d; miss[1] = g.l.chain.at(-1); }
        s.Rs.forEach((M, k) => put(f, g.l.chain[k], mm(tr(k ? s.Rs[k-1] : R0), M))); if (g.l.flat) put(f, g.l.chain.at(-1), mm(tr(s.Rs.at(-1)), q.M)); }); }
    for (const b of scene.bones) { if (own.has(b.id) || !held[b.id]) continue; // tail hangs, arms and weapons keep their carry pose
      const h = held[b.id]; out[0][b.id] = { rx: h.rx || 0, ry: h.ry || 0, rz: h.rz || 0, ...(h.tx ? { tx: h.tx } : {}), ty: h.ty || 0, tz: h.tz || 0 }; }
    for (const b of scene.bones) { const m = /^tail_(\d)$/.exec(b.id); if (!m) continue; for (let f = 0; f < F; f++) put(f, b.id, mm(rx((m[1] === '1' ? -34 : m[1] === '2' ? -12 : 4) * RAD), ry((3 + 2 * m[1]) * RAD * c(f / F, 0.12 * m[1])))); }
    for (const id of Object.keys(out[0])) { const k = out[0][id]; (out[F] = out[F] || {})[id] = { ...k }; }
    const steps = legs.map(g => ({ bone: g.l.chain.at(-1), frame: Math.round(g.ph * F) % F })).sort((a, b) => a.frame - b.frame);
    return { gait: kind, sink: +(-sink / H).toFixed(3), keyframes: out, totalFrames: F, speed: +speed.toFixed(3), stride: +stride.toFixed(3), seconds: T, duty: DUTY, lag, steps, hoof, miss: miss[0], notes: miss[0] > 0.005 ? [`${miss[1]} misses its step by ${(miss[0] * 100).toFixed(1)} cm.`] : [] }; }
  return { four, go, GAITS };
})();
if (typeof module !== 'undefined') module.exports = GDKGait;
