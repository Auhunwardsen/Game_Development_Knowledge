/* A two-legged run that brakes, turns half around and runs back. Worked out from the legs, not played from stored poses.
   Measured: steps per second 0.31 v + 1.58 and time on the ground 0.78 v^-0.89 at speed v (sprinters, 3 to 10 m/s, PMC7595692);
   braking peaks near 10 m/s2, and the last foot but one stands 0.35 to 0.44 s and already takes much of the speed (review, PMC9474351).
   Seen on film (youtube kzNP0NZIiuk, one athlete from the side): the body turns sideways while it brakes, the last foot but one
   lands under it and stays, the outer foot reaches past it, the hips sink between them, the head looks back first, the outer
   foot leaves first and takes the first step. Lean follows from the push of the feet. Arm swing and hip drop are judged by eye.
   Speed changes only while a foot is down, and in the air the body falls freely. */
const GDKRunTurn = (() => {
  'use strict';
  const Feel = typeof GDKMotionFeel !== 'undefined' ? GDKMotionFeel : require('./motion_feel.js'), Plant = typeof GDKLegPlant !== 'undefined' ? GDKLegPlant : require('./leg_plant.js');
  const { add, sub, mul, len, mm, mv, tr, at, turn, smooth } = Plant.math, RAD = Math.PI / 180, G = 9.81, ID = [[1,0,0],[0,1,0],[0,0,1]];
  const rx = a => turn([1,0,0], a), ry = a => turn([0,1,0], a), clamp = (v, a, b) => Math.max(a, Math.min(b, v)), lerp = (a, b, t) => a + (b - a) * t;
  const herm = (a, va, b, vb, T, t) => { const s = clamp(t / T, 0, 1), s2 = s * s, s3 = s2 * s; return (2*s3 - 3*s2 + 1) * a + (s3 - 2*s2 + s) * T * va + (3*s2 - 2*s3) * b + (s3 - s2) * T * vb; };
  const track = keys => t => { let i = 0; while (i < keys.length - 2 && t > keys[i+1][0]) i++; const [a, x] = keys[i], [b, y] = keys[i+1]; return lerp(x, y, smooth((t - a) / (b - a))); };
  const cols = (x, y, z) => [0,1,2].map(r => [x[r], y[r], z[r]]), unit = a => mul(a, 1 / (len(a) || 1)), cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];

  // Two legs on one body, left and right. A body made as one skin lends each bone the points that follow it.
  function two(scene) {
    const rest = scene.rest(), parts = scene.parts.flatMap(p => { if (!p.skinned || !p.lead) return [p]; const v = p.worldPos(rest), by = {}; for (let i = 0; i < v.length / 3; i++) { const b = p.lead(i), m = rest[b]; if (m) (by[b] = by[b] || []).push(v[i*3] - m[12], v[i*3+1] - m[13], v[i*3+2] - m[14]); } return Object.entries(by).map(([bone, pos]) => ({ id: p.id + bone, name: p.name, bone, pos, idx: [], skinned: false, free: p.free })); });
    const s = { ...scene, parts }, l = Plant.legs(s); if (l.length !== 2 || l[0].body !== l[1].body) return null; const [L, R] = l.sort((a, b) => b.spot[0] - a.spot[0]); return L.spot[0] > 0 && R.spot[0] < 0 ? { L, R, parts } : null; }

  function go(scene, opts) {
    const set = two(scene); if (!set) return null; const by = {}; scene.bones.forEach(b => by[b.id] = b); const rest = scene.rest(), P = id => at(rest[id]), fps = scene.fps, left = !(opts && opts.side === 'right'), body = set.L.body;
    const H = (set.L.restAt[0][1] - set.L.floor + set.R.restAt[0][1] - set.R.floor) / 2, k = H / 0.9, q = Math.sqrt(k), v0 = clamp((opts && opts.speed) || 4.5, 3, 6) * q; // bigger bodies run faster and step slower
    const pathTo = id => { const o = []; for (let x = id; x && x !== body; x = by[x].parent) o.unshift(x); return o; }, head = scene.bones.find(b => /(^|_)head$/.test(b.id)), spine = head ? pathTo(head.id) : [], chest = spine.find(id => scene.bones.some(b => b.parent === id && /clavicle|^arm|shoulder/.test(b.id))) || spine.at(-1);

    // ---- when each foot is down. o: the outer foot of the turn, p: the one that stays under the body ----
    const o = left ? 'R' : 'L', p = left ? 'L' : 'R', cad = v => q / (0.31 * v / q + 1.58), down = v => 0.78 * Math.pow(Math.max(v / q, 2), -0.89) * q, C = [], push = []; let t = 0;
    const step = (foot, v, dv) => { const d = down(v); C.push({ foot, a: t, b: t + d, kind: 'run' }); if (dv) push.push([t, t + d, dv]); t += Math.max(cad(v), d + 0.05 * q); };
    step(o, v0, 0); step(p, v0, 0); step(o, v0, -0.08 * v0); step(p, v0 * 0.86, -0.20 * v0); step(o, v0 * 0.64, -0.24 * v0);
    const tp = t, to = t + 0.24 * q, end = to + 0.40 * q, last = end + 0.11 * q; C.push({ foot: p, a: tp, b: last, kind: 'under' }, { foot: o, a: to, b: end, kind: 'outer' });
    push.push([tp, to + 0.08 * q, -0.30 * v0], [to, to + 0.22 * q, -0.18 * v0], [to + 0.12 * q, end, -0.38 * v0], [end - 0.10 * q, last, -0.16 * v0]);
    t = last + 0.05 * q; step(o, v0 * 0.66, -0.17 * v0); step(p, v0 * 0.8, -0.13 * v0); step(o, v0 * 0.92, -0.09 * v0); step(p, v0, -0.04 * v0); step(o, v0, -0.03 * v0);
    const stop = C.at(-1).a, F = Math.round(stop * fps), total = F / fps;

    // ---- the path of the body: speed from the pushes, height from free fall between them ----
    const N = Math.ceil((total + 0.4) * 960), pos = new Float64Array(N + 1); let z = 0; const velocity = x => v0 + push.reduce((s, [a, b, d]) => { const u = clamp((x - a) / (b - a), 0, 1); return s + d * (u - Math.sin(2 * Math.PI * u) / (2 * Math.PI)); }, 0), force = x => push.reduce((s, [a, b, d]) => x <= a || x >= b ? s : s + d / (b - a) * (1 - Math.cos(2 * Math.PI * (x - a) / (b - a))), 0);
    for (let i = 1; i <= N; i++) { z += velocity((i - 0.5) / 960) / 960; pos[i] = z; } const cz = x => { const i = clamp(x * 960, 0, N), a = Math.floor(i); return lerp(pos[a], pos[Math.min(N, a + 1)], i - a); };
    const lean = x => { let s = 0, n = 0; for (let j = -6; j <= 6; j++) { const w = Math.exp(-j * j / 9); s += w * force(x + j * 0.02 * q); n += w; } return clamp(Math.atan(s / n / G) * 0.72, -0.62, 0.62); };
    const low = to + 0.13 * q, bouts = []; for (const c of C) { const was = bouts.at(-1); if (was && c.a < was.b) was.b = Math.max(was.b, c.b); else bouts.push({ a: c.a, b: c.b, deep: c.kind === 'under' }); }
    const stand = (opts && opts.stand) || 0.93, deep = 0.70, hLand = b => H * (b.deep ? stand - 0.05 : stand), hOff = b => H * (b.deep ? stand - 0.05 : stand + 0.012);
    bouts.forEach((b, i) => { const n = bouts[i+1], f = n ? n.a - b.b : 0.13 * q; b.vo = ((n ? hLand(n) : H * stand) - hOff(b)) / f + G * f / 2; if (n) n.vl = b.vo - G * f; }); bouts[0].vl = -G * 0.065 * q;
    const height = x => { let i = 0; while (i < bouts.length - 1 && x >= bouts[i+1].a) i++; const b = bouts[i], u = x - b.a; if (x > b.b) return hOff(b) + b.vo * (x - b.b) - G * (x - b.b) ** 2 / 2;
      return !b.deep ? herm(hLand(b), b.vl, hOff(b), b.vo, b.b - b.a, u) : x < low ? herm(hLand(b), b.vl, H * deep, 0, low - b.a, u) : herm(H * deep, 0, hOff(b), b.vo, b.b - low, x - low); };

    // ---- which way things face, in degrees of the half turn. The head goes first, then the chest, then the hips ----
    const sign = left ? 1 : -1, yaw = track([[C[4].a, 0], [tp, 28], [to, 84], [end - 0.06 * q, 146], [last + 0.10 * q, 180]]), yw = (x, ahead) => sign * yaw(x + ahead * q) * RAD, wide = track([[C[4].a, 0], [to, 1], [end, 0.75], [last + 0.3 * q, 0]]);
    const facing = { run: c => c.a < tp ? [0, 0] : [180, 180], under: () => [92, 92], outer: () => [106, 106] };
    const turnAt = cz(low + 0.06 * q), legs = { L: set.L, R: set.R }, shape = {};
    for (const s of ['L', 'R']) { const l = legs[s], ids = [l.chain.at(-1), ...l.below], ankle = l.restAt.at(-1), pts = set.parts.filter(x => ids.includes(x.bone) && !x.skinned).flatMap(x => { const m = rest[x.bone], a = []; for (let i = 0; i < x.pos.length; i += 3) a.push([m[0]*x.pos[i]+m[4]*x.pos[i+1]+m[8]*x.pos[i+2]+m[12], m[1]*x.pos[i]+m[5]*x.pos[i+1]+m[9]*x.pos[i+2]+m[13], m[2]*x.pos[i]+m[6]*x.pos[i+1]+m[10]*x.pos[i+2]+m[14]]); return a; }).filter(v => v[1] < l.floor + 0.03 * H), zs = pts.map(v => v[2] - ankle[2]), hinge = l.below.find(id => /ball|toe/.test(id) && by[id].parent === l.chain.at(-1)), up = ankle[1] - l.floor;
      // A boot in one piece cannot bend at the ball: it rolls over its tip.
      const own = set.parts.filter(x => x.bone === l.chain.at(-1) && !x.free && !x.skinned).flatMap(x => { const a = []; for (let i = 2; i < x.pos.length; i += 3) a.push(x.pos[i]); return a; }), ball = hinge && Math.max(0, ...own) < P(hinge)[2] - ankle[2] + 0.07 * H ? hinge : null;
      const front = zs.length ? Math.max(...zs) : 0, back = zs.length ? Math.min(...zs) : 0; shape[s] = { l, up, ball, heel: [0, -up, back], front: [0, -up, front], toe: [0, -up, ball ? clamp(P(ball)[2] - ankle[2] + 0.35 * (front - P(ball)[2] + ankle[2]), 0, front) : front] }; }
    for (const c of C) { const mid = (c.a + c.b) / 2, side = (c.foot === 'L' ? 1 : -1) * (c.a < tp ? 1 : -1); c.turn = facing[c.kind](c).map(v => v * sign * RAD); const reach = 0.62 * H, off = 0.66 * H; let f;
      if (c.kind === 'under') f = [0, Math.min(turnAt + 0.10 * H, cz(c.a) + 0.54 * H)]; else if (c.kind === 'outer') f = [0, turnAt + 0.66 * H]; else { f = [side * 0.045 * H, cz(mid) - Math.tan(lean(mid)) * 0.35 * H]; for (let i = 0; i < 4; i++) { f[1] = clamp(f[1], cz(c.a) - reach, cz(c.a) + reach); f[1] = clamp(f[1], cz(c.b) - off, cz(c.b) + off); } } c.spot = f; }

    // ---- one foot at one time ----
    const foot = (s, x) => { const mine = C.filter(c => c.foot === s), g = shape[s]; let c = mine.find(c => x >= c.a && x <= c.b); if (!c) return null; const u = (x - c.a) / (c.b - c.a), braking = c.kind !== 'run' ? 1 : clamp(-force(c.a + 0.3 * (c.b - c.a)) * (c.a < tp ? 1 : -1) / 6, 0, 1);
      const land = c.kind === 'under' ? 14 : c.kind === 'outer' ? 4 : 3 + 12 * braking, leave = c.kind === 'outer' ? 38 : 48, tip = (u < 0.22 ? -land * (1 - smooth(u / 0.22)) : leave * smooth((u - (c.kind === 'under' ? 0.58 : 0.5)) / 0.5)) * RAD, face = lerp(c.turn[0], c.turn[1], smooth((tip / RAD - 22) / 20)), piv = tip < 0 ? g.heel : g.toe;
      // The ball of the foot stays where it is while the heel lifts and swings round.
      const hold = add([c.spot[0], g.up, c.spot[1]], mv(ry(c.turn[0]), piv)), R = mm(ry(face), rx(tip)); return { R, tip, bend: 1, at: sub(hold, mv(R, piv)), down: true }; };
    const pelvis = x => { const a = lean(x), W = yw(x, 0), run = 7 * RAD * (1 - wide(x)) + 16 * RAD * wide(x), R = mm(rx(a * 0.55), mm(ry(W), rx(run * 0.45))); return { R, at: [0, height(x) + P(body)[1] - set.L.restAt[0][1] , cz(x) - Math.sin(a) * 0.10 * H], a, W, run }; };
    const hip = (s, B) => add(B.at, mv(B.R, sub(legs[s].restAt[0], P(body))));
    const swing = (s, x, B) => { const mine = C.filter(c => c.foot === s), i = mine.findIndex(c => c.a > x), n = mine[i], w = i < 0 ? mine.at(-1) : mine[i-1], a = w ? w.b : n.a - (cad(v0) * 2 - down(v0)), b = n ? n.a : a + cad(v0) * 2 - down(v0), T = b - a, u = (x - a) / T; 
      const g = shape[s], A = w ? foot(s, w.b) : null, Z = n ? foot(s, n.a) : null, Ba = pelvis(a), Bb = pelvis(b), ha = hip(s, Ba), hb = hip(s, Bb), dir = a < tp ? 1 : -1;
      const ra = A ? sub(A.at, ha) : [0, 0.2 * H - ha[1], -0.6 * H], rb = Z ? sub(Z.at, hb) : [0, g.up - hb[1], dir * 0.45 * H], va = -velocity(a), vb = -velocity(b), h = hip(s, B);
      const pace = Math.abs(velocity((a + b) / 2)) / q, rise = H * clamp(0.13 + 0.075 * (pace - 2), 0.10, 0.36), bump = Math.sin(Math.PI * Math.pow(u, 0.72)) ** 1.3;
      const r = [herm(ra[0], 0, rb[0], 0, T, x - a), herm(ra[1], 1.3 * H, rb[1], -1.0 * H, T, x - a) + rise * bump, herm(ra[2], va, rb[2], vb, T, x - a)];
      // The leg passes outside the standing one while the body is side on.
      const ta = A ? A.tip : 48 * RAD, tz = Z ? Z.tip : -3 * RAD, fa = w ? w.turn[1] : 0, fz = n ? n.turn[0] : sign * Math.PI, tip = u < 0.3 ? lerp(ta, 62 * RAD, smooth(u / 0.3)) : lerp(62 * RAD, tz, smooth((u - 0.3) / 0.62));
      let goal = add(h, r); const d = sub(goal, h), far = legs[s].reach * lerp(0.975, 0.999, Math.abs(2 * u - 1) ** 4); if (len(d) > far) goal = add(h, mul(d, far / len(d))); // Toes never drag: the lowest point of the tilted foot stays clear of the ground.
      const bend = u < 0.3 ? lerp(1, 0.35, smooth(u / 0.3)) : 0.35, R = mm(ry(lerp(fa, fz, smooth(u))), rx(tip)), y = v => mv(R, v)[1], front = y(g.toe) - Math.sin(Math.max(0, tip * (1 - bend))) * (g.front[2] - g.toe[2]), under = Math.min(y(g.heel), y(g.toe), front, tip < 0 ? y(g.front) : 0);
      goal[1] = Math.max(goal[1], -under + 0.035 * H * Math.sqrt(Math.max(0, Math.sin(Math.PI * u)))); return { R, tip, bend, at: goal, down: false }; };

    // ---- keys ----
    const out = {}, was = {}, put = (f, id, M, d) => { const e = Feel.euler(M, was[id]); was[id] = e; (out[f] = out[f] || {})[id] = { rx: +e[0].toFixed(3) || 0, ry: +e[1].toFixed(3) || 0, rz: +e[2].toFixed(3) || 0, ...(d && Math.abs(d[0]) > 1e-6 ? { tx: +d[0].toFixed(5) } : {}), ty: d ? +d[1].toFixed(5) : 0, tz: d ? +d[2].toFixed(5) : 0 }; };
    const prev = { L: null, R: null }, miss = [0, '', 0], raw = [], rootAt = by[body].parent ? P(by[body].parent) : [0,0,0]; let sink = Array(F + 1).fill(0);
    const plan = () => { raw.length = 0; for (let f = 0; f <= F; f++) { const x = f / fps, B = pelvis(x); B.at = add(B.at, [0, -sink[f], 0]); raw.push({ B, feet: { L: foot('L', x) || swing('L', x, B), R: foot('R', x) || swing('R', x, B) } }); } };
    // Where a standing leg cannot reach its spot, the body gives way, and the dip is spread over its neighbours so it never jerks.
    for (let n = 0; n < 8; n++) { plan(); const need = raw.map(r => Math.max(0, ...['L', 'R'].filter(s => r.feet[s].down).map(s => { const d = sub(r.feet[s].at, hip(s, r.B)), far = legs[s].reach * 0.985, flat = Math.hypot(d[0], d[2]); return flat < far ? -d[1] - Math.sqrt(far * far - flat * flat) : 0.05 * H; }))); if (Math.max(...need) < 0.001) break;
      const wide_ = Math.max(1, Math.round(fps * 0.09)); sink = sink.map((v, f) => { let m = 0; for (let g = Math.max(0, f - wide_); g <= Math.min(F, f + wide_); g++) m = Math.max(m, need[g] * smooth(1 - Math.abs(g - f) / (wide_ + 1)) ); return v + m; }); }
    plan();
    // Arms swing against the legs: read from how far each foot is ahead of the hips, so they keep time at any speed.
    const fwd = raw.map(r => { const w = r.B.W, d = sub(r.feet.L.at, r.feet.R.at); return (d[0] * Math.sin(w) + d[2] * Math.cos(w)) / H; }), soft = Math.max(1, Math.round(fps * 0.05)), beat = fwd.map((_, f) => { let s = 0, n = 0; for (let g = -soft * 2; g <= soft * 2; g++) { const w = Math.exp(-g * g / (soft * soft)); s += w * fwd[clamp(f + g, 0, F)]; n += w; } return clamp(s / n, -1.2, 1.2); });
    // A hand that carries something swings half as far, and wider, so the load clears the body.
    const loaded = {}; for (const s of ['L', 'R']) loaded[s] = scene.parts.some(x => !x.free && new RegExp(`^(weapon|offhand)_${s}$`).test(x.bone || ''));
    for (let lap = 0; lap < 2; lap++) for (let f = lap ? 0 : Math.min(24, F); lap ? f <= F : f >= 0; f += lap ? 1 : -1) { const x = f / fps, { B, feet } = raw[f]; const W = { [body]: B.R };
      if (lap) { const d = sub(B.at, P(body)); put(f, body, B.R, d); const w = wide(x), b = beat[f], top = mm(rx(B.a), mm(ry(yw(x, 0.06) + b * 9 * RAD), rx(B.run))), look = mm(ry(yw(x, 0.17)), rx((6 + 6 * w) * RAD)), n = Math.max(1, spine.indexOf(chest) + 1);
        const mix = (A, C2, s) => { const D = mm(tr(A), C2), c = clamp((D[0][0]+D[1][1]+D[2][2]-1)/2, -1, 1), g = Math.acos(c); return g < 1e-6 ? A : mm(A, turn(unit([D[2][1]-D[1][2], D[0][2]-D[2][0], D[1][0]-D[0][1]]), g * s)); };
        spine.forEach((id, i) => { W[id] = i < n ? mix(B.R, top, (i + 1) / n) : mix(top, mix(top, look, 0.92), (i + 1 - n) / (spine.length - n)); put(f, id, mm(tr(W[by[id].parent]), W[id])); });
        for (const s of ['L', 'R']) { const arm = scene.bones.find(a => a.id === 'arm_' + s), fore = scene.bones.find(a => a.id === 'forearm_' + s); if (!arm || !fore || Math.abs(fore.rest[0]) < Math.abs(fore.rest[1])) continue; const e = s === 'L' ? 1 : -1, k2 = loaded[s] ? 0.45 : 1, g = (-e * b * 46 * k2 - 10) * RAD, bend = (88 + e * -b * 14 - 12 * w) * RAD, open = (loaded[s] ? 0.42 : 0.20) + 0.36 * w * k2, u = unit([e * open, -Math.cos(g), Math.sin(g)]), v = unit([-e * 0.22, -Math.cos(g + bend), Math.sin(g + bend)]);
          const Z = unit(sub(v, mul(u, dot(v, u)))), X = mul(u, e); put(f, arm.id, cols(X, cross(Z, X), Z)); put(f, fore.id, ry(-e * Math.acos(clamp(dot(u, v), -1, 1)))); if (by['clavicle_' + s]) put(f, 'clavicle_' + s, ID); } }
      let raised = 0; for (const s of ['L', 'R']) { const l = legs[s], g = feet[s], from = hip(s, B); let a = Plant.solve(l, from, B.R, g.at, prev[s]); if (prev[s] && len(sub(a.o.at(-1), g.at)) > 0.03 * H) { const b = Plant.solve(l, from, B.R, g.at, null); if (len(sub(b.o.at(-1), g.at)) < len(sub(a.o.at(-1), g.at))) a = b; } prev[s] = a.q; if (!lap) continue; const th = mv(tr(B.R), mv(a.Rs[0], l.segs[0])); raised = Math.max(raised, Math.atan2(th[2], -th[1])); const d = len(sub(a.o.at(-1), g.at)); if (g.down && d > miss[0]) { miss[0] = d; miss[1] = l.chain.at(-1); miss[2] = f; }
        a.Rs.forEach((M, i) => put(f, l.chain[i], mm(tr(i ? a.Rs[i-1] : B.R), M))); if (l.flat) put(f, l.chain.at(-1), mm(tr(a.Rs.at(-1)), g.R)); if (shape[s].ball) put(f, shape[s].ball, rx(g.tip > 0 ? -g.tip * g.bend : 0)); }
      if (lap) for (const id of ['tasset_F', 'skirt_F']) if (by[id]) put(f, id, rx(-Math.min(1.5, raised))); } // the thigh pushes a front flap up
    const held = scene.keyframes[0] || {}; for (const b of scene.bones) if (!out[0][b.id] && held[b.id] && !legs.L.below.includes(b.id) && !legs.R.below.includes(b.id) && !/^tasset|^skirt/.test(b.id)) out[0][b.id] = { ...held[b.id] };
    for (const id of Object.keys(out[0])) if (!out[F][id]) out[F][id] = { ...out[0][id] };
    const steps = C.filter(c => c.a < total - 1e-6).map(c => ({ bone: legs[c.foot].chain.at(-1), frame: Math.round(c.a * fps) })), fr = v => Math.round(v * fps);
    return { keyframes: out, totalFrames: F, speed: +v0.toFixed(2), seconds: total, steps, phases: [['RUN IN', 0, fr(C[2].a)], ['BRAKE', fr(C[2].a), fr(to)], ['TURN', fr(to), fr(end)], ['PUSH OFF', fr(end), F]], turnFrame: fr(low), travel: +cz(low + 0.05).toFixed(2), miss: miss[0], notes: miss[0] > 0.005 ? [`${miss[1]} misses its step by ${(miss[0] * 100).toFixed(1)} cm at F${miss[2]}.`] : [] }; }
  return { two, go };
})();
if (typeof module !== 'undefined') module.exports = GDKRunTurn;
