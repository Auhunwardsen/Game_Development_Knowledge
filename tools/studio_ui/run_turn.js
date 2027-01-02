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
    // Stocky legs need room: the foot the body turns on is set down that much farther out to its own side.
    const girth = id => Math.max(0, ...set.parts.filter(x => x.bone === id && !x.skinned).map(x => { let m = 0; for (let i = 0; i < x.pos.length; i += 3) m = Math.max(m, Math.abs(x.pos[i])); return m; })), room = clamp(2 * (girth(legs.L.chain[1]) + girth(legs.R.chain[1]) - 0.17 * H), 0, 0.09 * H);
    for (const c of C) { const mid = (c.a + c.b) / 2, side = (c.foot === 'L' ? 1 : -1) * (c.a < tp ? 1 : -1); c.turn = facing[c.kind](c).map(v => v * sign * RAD); const reach = 0.62 * H, off = 0.66 * H; let f;
      if (c.kind === 'under') f = [(p === 'L' ? 1 : -1) * room, Math.min(turnAt + 0.10 * H, cz(c.a) + 0.54 * H)]; else if (c.kind === 'outer') f = [(p === 'L' ? 1 : -1) * room, turnAt + 0.66 * H]; else { f = [side * (0.045 * H + room * (c.a < tp ? 0.6 : 0.9)), cz(mid) - Math.tan(lean(mid)) * 0.35 * H]; for (let i = 0; i < 4; i++) { f[1] = clamp(f[1], cz(c.a) - reach, cz(c.a) + reach); f[1] = clamp(f[1], cz(c.b) - off, cz(c.b) + off); } } c.spot = f; }

    // ---- one foot at one time ----
    const foot = (s, x) => { const mine = C.filter(c => c.foot === s), g = shape[s]; let c = mine.find(c => x >= c.a && x <= c.b); if (!c) return null; const u = (x - c.a) / (c.b - c.a), braking = c.kind !== 'run' ? 1 : clamp(-force(c.a + 0.3 * (c.b - c.a)) * (c.a < tp ? 1 : -1) / 6, 0, 1);
      const land = c.kind === 'under' ? 14 : c.kind === 'outer' ? 4 : 3 + 12 * braking, leave = c.kind === 'outer' ? 38 : 48, tip = (u < 0.22 ? -land * (1 - smooth(u / 0.22)) : leave * smooth((u - (c.kind === 'under' ? 0.58 : 0.5)) / 0.5)) * RAD, face = lerp(c.turn[0], c.turn[1], smooth((tip / RAD - 22) / 20)), piv = tip < 0 ? g.heel : g.toe;
      // The ball of the foot stays where it is while the heel lifts and swings round.
      const hold = add([c.spot[0], g.up, c.spot[1]], mv(ry(c.turn[0]), piv)), R = mm(ry(face), rx(tip)); return { R, tip, bend: 1, at: sub(hold, mv(R, piv)), down: true }; };
    const pelvis = x => { const a = lean(x), W = yw(x, 0), run = 7 * RAD * (1 - wide(x)) + 16 * RAD * wide(x), R = mm(rx(a * 0.55), mm(ry(W), rx(run * 0.45))); return { R, at: [0, height(x) + P(body)[1] - set.L.restAt[0][1] , cz(x) - Math.sin(a) * 0.10 * H], a, W, run }; };
    const hip = (s, B) => add(B.at, mv(B.R, sub(legs[s].restAt[0], P(body))));
    // A step is only as long as the leg can reach at the height the hips have then, both as it lands and as it leaves.
    for (let n = 0; n < 3; n++) for (const c of C) for (const x of c.kind === 'under' ? [c.a] : [c.b, c.a]) { const h = hip(c.foot, pelvis(x)), d = sub(foot(c.foot, x).at, h), far = Math.sqrt(Math.max(0.01 * H * H, (legs[c.foot].reach * 0.975) ** 2 - d[0] * d[0] - d[1] * d[1])); c.spot[1] += clamp(d[2], -far, far) - d[2]; }
    // A swinging foot passes the standing leg as far out as it is wide.
    const lane = s => shape[s].lane || (shape[s].lane = legs[s].segs.length > 2 ? clamp(1.6 * Math.max(0, ...limbs[s].at(-1).map(p => Math.abs(p[0]))), 0.05 * H, 0.16 * H) : 0.05 * H);
    const swing = (s, x, B) => { const mine = C.filter(c => c.foot === s), i = mine.findIndex(c => c.a > x), n = mine[i], w = i < 0 ? mine.at(-1) : mine[i-1], a = w ? w.b : n.a - (cad(v0) * 2 - down(v0)), b = n ? n.a : a + cad(v0) * 2 - down(v0), T = b - a, u = (x - a) / T; 
      const g = shape[s], A = w ? foot(s, w.b) : null, Z = n ? foot(s, n.a) : null, Ba = pelvis(a), Bb = pelvis(b), ha = hip(s, Ba), hb = hip(s, Bb), dir = a < tp ? 1 : -1;
      const ra = A ? sub(A.at, ha) : [0, 0.2 * H - ha[1], -0.6 * H], rb = Z ? sub(Z.at, hb) : [0, g.up - hb[1], dir * 0.45 * H], va = -velocity(a), vb = -velocity(b), h = hip(s, B);
      const pace = Math.abs(velocity((a + b) / 2)) / q, rise = H * clamp(0.13 + 0.075 * (pace - 2), 0.10, 0.36), bump = Math.sin(Math.PI * Math.pow(u, 0.72)) ** 1.3;
      const r = [herm(ra[0], 0, rb[0], 0, T, x - a) + (s === 'L' ? 1 : -1) * lane(s) * Math.sin(Math.PI * clamp(u, 0, 1)) * Math.cos(B.W), herm(ra[1], 1.3 * H, rb[1], -1.0 * H, T, x - a) + rise * bump, herm(ra[2], va, rb[2], vb, T, x - a)];
      // The leg passes outside the standing one while the body is side on.
      const ta = A ? A.tip : 48 * RAD, tz = Z ? Z.tip : -3 * RAD, fa = w ? w.turn[1] : 0, fz = n ? n.turn[0] : sign * Math.PI, tip = u < 0.3 ? lerp(ta, 62 * RAD, smooth(u / 0.3)) : lerp(62 * RAD, tz, smooth((u - 0.3) / 0.62));
      let goal = add(h, r); const d = sub(goal, h), far = legs[s].reach * lerp(legs[s].segs.length > 2 ? 0.94 : 0.975, 0.999, Math.abs(2 * u - 1) ** 4); if (len(d) > far) goal = add(h, mul(d, far / len(d)));
      if (legs[s].segs.length > 2) { const n = len(d) / legs[s].reach, soft = 0.55 + 0.06 * Math.log(1 + Math.exp((n - 0.55) / 0.06)); if (n < 0.8) goal = add(h, mul(d, soft / n)); } // a long folding leg keeps some length, or every joint folds to its stop
      // Toes never drag: the lowest point of the tilted foot stays clear of the ground.
      const bend = u < 0.3 ? lerp(1, 0.35, smooth(u / 0.3)) : 0.35, R = mm(ry(lerp(fa, fz, smooth(u))), rx(tip)), y = v => mv(R, v)[1], front = y(g.toe) - Math.sin(Math.max(0, tip * (1 - bend))) * (g.front[2] - g.toe[2]), under = Math.min(y(g.heel), y(g.toe), front, tip < 0 ? y(g.front) : 0);
      goal[1] = Math.max(goal[1], -under + 0.035 * H * Math.sqrt(Math.max(0, Math.sin(Math.PI * u)))); return { R, tip, bend, at: goal, down: false }; };

    const folded = (l, to) => { const bend = k => l.bent.map(b => { const m = Math.max(0.2, Math.abs(b)) * (Math.abs(b) < 0.05 ? 1 : Math.sign(b)); return 2.2 * Math.tanh(m * k / 2.2) - b; }), tip = q2 => { let M = ID, o = [0,0,0]; l.segs.forEach((g, i) => { if (i) M = mm(M, turn(l.plane, q2[i-1])); o = add(o, mv(M, g)); }); return o; };
      let a = 0, b = 12; for (let n = 0; n < 40; n++) { const k = (a + b) / 2; if (len(tip(bend(k))) > len(to)) a = k; else b = k; } const q2 = bend(a), from = tip(q2), flat = v => sub(v, mul(l.plane, dot(v, l.plane))), u = flat(from), w = flat(to);
      return [...mul(l.plane, Math.atan2(dot(l.plane, cross(u, w)), dot(u, w))), ...q2]; };
    // Front and back flaps hang from the hips. The legs push them: take the smallest swing, and then the smallest shove outward,
    // that leaves every point of the legs on the inner side of the flap.
    const cloud = bone => set.parts.filter(x => x.bone === bone).flatMap(x => { const o = [], at3 = i => [x.pos[i*3], x.pos[i*3+1], x.pos[i*3+2]], seen = new Set(), keep = p => { const k = p.map(v => Math.round(v / (0.008 * H))).join(); if (!seen.has(k)) { seen.add(k); o.push(p); } };
      for (let i = 0; i < x.pos.length / 3; i++) keep(at3(i)); for (let t = 0; t + 2 < (x.idx || []).length; t += 3) for (let e = 0; e < 3; e++) { const a = at3(x.idx[t+e]), b = at3(x.idx[t+(e+1)%3]), n = Math.ceil(len(sub(a, b)) / (0.02 * H)); for (let k = 1; k < n; k++) keep(add(a, mul(sub(b, a), k / n))); } return o; }); // corners, and points along the long edges between them
    const cloth = scene.bones.filter(b => b.parent === body && /^(tasset|skirt)_[FB]$/.test(b.id)).map(b => { const way = /F$/.test(b.id) ? 1 : -1, v = cloud(b.id), ys = v.map(p => p[1]), xs = v.map(p => Math.abs(p[0])); const high = Math.max(...ys), inner = Math.min(...v.map(p => p[2] * way)), edge = [0, high, inner * way]; /* it turns about its upper inner edge, where it is sewn on */ return v.length && { id: b.id, way, edge, at: add(sub(P(b.id), P(body)), edge), inner: 0, low: Math.min(...ys) - high, high: 0, wide: Math.max(...xs), set: [] }; }).filter(Boolean);
    const limbs = {}; for (const s of ['L', 'R']) limbs[s] = legs[s].chain.map(cloud);
    const clear = (c, feet, B, solved) => { const pts = []; for (const s of ['L', 'R']) limbs[s].forEach((v, i) => { const R = i < solved[s].Rs.length ? solved[s].Rs[i] : feet[s].R, o = solved[s].o[i]; if (R && o) for (const p of v) { const q2 = sub(mv(tr(B.R), sub(add(o, mv(R, p)), B.at)), c.at); if (Math.abs(q2[0]) < c.wide) pts.push([q2[1], q2[2] * c.way]); } });
      let best = null; for (let d = 0; d <= 110; d += 2) { const a = d * RAD, sn = Math.sin(a), cs = Math.cos(a); let need = 0; for (const [y, z] of pts) { const along = y * cs - z * sn, out = y * sn + z * cs; if (along > c.low && along < c.high + 0.03 * H) need = Math.max(need, out - c.inner); } const shove = Math.min(0.028 * H, need), cost = a + 25 * Math.max(0, need - 0.008 * H) / H; if (!best || cost < best.cost) best = { cost, v: [a, shove] }; } return best.v; };
    // ---- keys ----
    // Joint angles that put the foot on its spot, changed as little as possible from the angles given.
    const lead = (l, from, R0, goal, q0) => { const q2 = q0.slice(), spin = v => { const w = len(v); return w < 1e-9 ? ID : turn(mul(v, 1 / w), w); }, fk = v => { const Rs = [mm(R0, spin(v.slice(0, 3)))], o = [from]; l.segs.forEach((g, i) => { if (i) Rs.push(mm(Rs[i-1], turn(l.plane, v[2+i]))); o.push(add(o[i], mv(Rs[i], g))); }); return { Rs, o }; };
      for (let it = 0; it < 16; it++) { const a = fk(q2), e = sub(goal, a.o.at(-1)); if (len(e) < 1e-5) break; const J = q2.map((_, i) => { const d = q2.slice(); d[i] += 1e-4; return mul(sub(fk(d).o.at(-1), a.o.at(-1)), 1e4); }), A = [0,1,2].map(r => [0,1,2].map(c => J.reduce((s, v) => s + v[r] * v[c], 0) + (r === c ? 1e-5 * l.reach * l.reach : 0))), det = dot(A[0], cross(A[1], A[2])), x = [dot(e, cross(A[1], A[2])) / det, dot(A[0], cross(e, A[2])) / det, dot(A[0], cross(A[1], e)) / det]; J.forEach((v, i) => q2[i] += clamp(dot(v, x), -0.3, 0.3)); l.bent.forEach((b, i) => { const way = Math.abs(b) < 0.05 ? 1 : Math.sign(b); q2[3+i] = way * clamp((b + q2[3+i]) * way, 0.01, 2.35) - b; }); }
      return { q: q2, ...fk(q2) }; };
    const out = {}, was = {}, put = (f, id, M, d) => { const e = Feel.euler(M, was[id]); was[id] = e; (out[f] = out[f] || {})[id] = { rx: +e[0].toFixed(3) || 0, ry: +e[1].toFixed(3) || 0, rz: +e[2].toFixed(3) || 0, ...(d && Math.abs(d[0]) > 1e-6 ? { tx: +d[0].toFixed(5) } : {}), ty: d ? +d[1].toFixed(5) : 0, tz: d ? +d[2].toFixed(5) : 0 }; };
    const angles = { L: [], R: [] }, prev = { L: null, R: null }, miss = [0, '', 0], raw = [], rootAt = by[body].parent ? P(by[body].parent) : [0,0,0]; let sink = Array(F + 1).fill(0);
    const aside = { L: [], R: [] };
    // The swinging foot goes around the standing leg: out to its side, in front of it or behind it.
    const around = (s, x, B, a) => { const r = swing(s, x, B); if (a) { const e = s === 'L' ? 1 : -1, c = Math.cos(B.W), n = Math.sin(B.W), dir = [[e * c, 0, -e * n], [n, 0, c], [-n, 0, -c]][a.way], h = hip(s, B), d = sub(add(r.at, mul(dir, a.m)), h), y = r.at[1], far = legs[s].reach * 0.97; r.at = add(h, len(d) > far ? mul(d, far / len(d)) : d); r.at[1] = Math.max(r.at[1], y + 0.3 * a.m); } return r; };
    const plan = () => { raw.length = 0; for (let f = 0; f <= F; f++) { const x = f / fps, B = pelvis(x); B.at = add(B.at, [0, -sink[f], 0]); raw.push({ B, feet: { L: foot('L', x) || around('L', x, B, aside.L[f]), R: foot('R', x) || around('R', x, B, aside.R[f]) } }); } };
    // Where a standing leg cannot reach its spot, the body gives way, and the dip is spread over its neighbours so it never jerks.
    for (let n = 0; n < 8; n++) { plan(); const need = raw.map(r => Math.max(0, ...['L', 'R'].filter(s => r.feet[s].down).map(s => { const d = sub(r.feet[s].at, hip(s, r.B)), far = legs[s].reach * 0.985, flat = Math.hypot(d[0], d[2]); return flat < far ? -d[1] - Math.sqrt(far * far - flat * flat) : 0.05 * H; }))); if (Math.max(...need) < 0.001) break;
      const wide_ = Math.max(1, Math.round(fps * 0.09)); sink = sink.map((v, f) => { let m = 0; for (let g = Math.max(0, f - wide_); g <= Math.min(F, f + wide_); g++) m = Math.max(m, need[g] * smooth(1 - Math.abs(g - f) / (wide_ + 1)) ); return v + m; }); }
    plan();
    const thick = {}; for (const s of ['L', 'R']) thick[s] = legs[s].segs.map((g, i) => { const u = unit(g), v = limbs[s][i].map(p => len(sub(p, mul(u, dot(p, u))))).sort((a, b) => a - b); return v.length ? v[Math.floor(v.length * 0.8)] : 0.03 * H; }); for (const s of ['L', 'R']) if (shape[s].l && legs[s].segs.length) thick[s].push(1.15 * Math.max(0.01 * H, ...limbs[s].at(-1).map(p => Math.abs(p[0]))));
    const line = (s, { B, feet }, q2) => { const a = lead(legs[s], hip(s, B), B.R, feet[s].at, q2); return [...a.o, ...(feet[s].R ? [add(feet[s].at, mv(feet[s].R, mul(add(shape[s].front, [0, shape[s].up, 0]), 1)))] : [])]; };
    // Stocky legs also turn their knees outward, about the line from hip to foot, so the foot stays where it is.
    const splay = (s, r2, v) => { const phi = (s === 'L' ? 1 : -1) * 4 * room / H; if (!phi) return v; const axis = unit(mv(tr(r2.B.R), sub(r2.feet[s].at, hip(s, r2.B)))), w = len(v.slice(0, 3)), M = mm(turn(axis, -phi), w < 1e-9 ? ID : turn(mul(v.slice(0, 3), 1 / w), w)), c = clamp((M[0][0] + M[1][1] + M[2][2] - 1) / 2, -1, 1), g = Math.acos(c), a = [M[2][1]-M[1][2], M[0][2]-M[2][0], M[1][0]-M[0][1]];
      return [...(len(a) < 1e-9 ? [0, 0, 0] : mul(unit(a), g)), ...v.slice(3)]; };
    const start = (s, r2) => splay(s, r2, bare(s, r2));
    const bare = (s, r2) => legs[s].segs.length > 2 ? folded(legs[s], mv(tr(r2.B.R), sub(r2.feet[s].at, hip(s, r2.B)))) : Plant.solve(legs[s], hip(s, r2.B), r2.B.R, r2.feet[s].at, null).q;
    const inside = (sa, a, sb, b) => { let m = 0; for (let i = 0; i + 1 < a.length; i++) for (let j = 0; j + 1 < b.length; j++) for (let t = i ? 0 : 0.4; t < 1.01; t += 0.2) for (let w = j ? 0 : 0.4; w < 1.01; w += 0.2) { const p = add(a[i], mul(sub(a[i+1], a[i]), t)), o = add(b[j], mul(sub(b[j+1], b[j]), w)); m = Math.max(m, (thick[sa][i] || thick[sa].at(-1)) + (thick[sb][j] || thick[sb].at(-1)) - len(sub(p, o))); } return m; };
    for (const s of ['L', 'R']) { const o = s === 'L' ? 'R' : 'L'; for (let f0 = 0; f0 <= F; f0++) { if (raw[f0].feet[s].down) continue; let f1 = f0; while (f1 < F && !raw[f1+1].feet[s].down) f1++;
        const u = f => f0 ? f1 < F ? (f - f0 + 1) / (f1 - f0 + 2) : 0.5 * (f - f0 + 1) / (f1 - f0 + 1) : 0.5 + 0.5 * f / (f1 + 1), look = []; for (let f = f0; f <= f1; f++) look.push([f, line(o, raw[f], start(o, raw[f]))]);
        const trial = (way, m) => look.reduce((n, [f, other]) => { const g = { way, m: m * Math.sin(Math.PI * u(f)) }, r2 = { B: raw[f].B, feet: { [s]: m ? around(s, f / fps, raw[f].B, g) : raw[f].feet[s] } }; return Math.max(n, inside(s, line(s, r2, start(s, r2)), o, other)); }, 0);
        let best = { m: 0, way: 0, hit: trial(0, 0) }; if (best.hit > 0.004 * H) { best.cost = best.hit * 8; for (let way = 0; way < 3; way++) for (const k of [0.03, 0.06, 0.09, 0.12, 0.16, 0.2]) { const hit = trial(way, k * H), cost = Math.max(0, hit - 0.002 * H) * 8 + k * H * (way ? 1 : 0.7); if (cost < best.cost) best = { m: k * H, way, hit, cost }; } }
        if (best.m) for (let f = f0; f <= f1; f++) { aside[s][f] = { way: best.way, m: best.m * Math.sin(Math.PI * u(f)) }; raw[f].feet[s] = around(s, f / fps, raw[f].B, aside[s][f]); }
        if (opts && opts.log) opts.log.push([s, f0, f1, best.way, +(best.m / H).toFixed(2), +best.hit.toFixed(3)]); f0 = f1; } }
    // Arms swing against the legs: read from how far each foot is ahead of the hips, so they keep time at any speed.
    const fwd = raw.map(r => { const w = r.B.W, d = sub(r.feet.L.at, r.feet.R.at); return (d[0] * Math.sin(w) + d[2] * Math.cos(w)) / H; }), soft = Math.max(1, Math.round(fps * 0.05)), beat = fwd.map((_, f) => { let s = 0, n = 0; for (let g = -soft * 2; g <= soft * 2; g++) { const w = Math.exp(-g * g / (soft * soft)); s += w * fwd[clamp(f + g, 0, F)]; n += w; } return clamp(s / n, -1.2, 1.2); });
    // A hand that carries something swings half as far, and wider, so the load clears the body.
    const sleeve = s => { const x = set.parts.filter(x => x.bone === 'forearm_' + s && !x.skinned && !x.free).map(x => { let m = 0; for (let i = 0; i < x.pos.length; i += 3) m = Math.max(m, Math.hypot(x.pos[i+1], x.pos[i+2])); return m; }); return clamp((Math.max(0, ...x) / H - 0.07) / 0.02, 0, 1); }, cuff = { L: sleeve('L'), R: sleeve('R') }; // a wide sleeve clears the hips too
    const loaded = {}; for (const s of ['L', 'R']) loaded[s] = scene.parts.some(x => !x.free && new RegExp(`^(weapon|offhand)_${s}$`).test(x.bone || ''));
    for (let lap = 0; lap < 2; lap++) for (let f = lap ? 0 : Math.min(24, F); lap ? f <= F : f >= 0; f += lap ? 1 : -1) { const x = f / fps, { B, feet } = raw[f]; const W = { [body]: B.R };
      if (lap) { const d = sub(B.at, P(body)); put(f, body, B.R, d); const w = wide(x), b = beat[f], top = mm(rx(B.a), mm(ry(yw(x, 0.06) + b * 9 * RAD), rx(B.run))), look = mm(ry(yw(x, 0.17)), rx((6 + 6 * w) * RAD)), n = Math.max(1, spine.indexOf(chest) + 1);
        const mix = (A, C2, s) => { const D = mm(tr(A), C2), c = clamp((D[0][0]+D[1][1]+D[2][2]-1)/2, -1, 1), g = Math.acos(c); return g < 1e-6 ? A : mm(A, turn(unit([D[2][1]-D[1][2], D[0][2]-D[2][0], D[1][0]-D[0][1]]), g * s)); };
        spine.forEach((id, i) => { W[id] = i < n ? mix(B.R, top, (i + 1) / n) : mix(top, mix(top, look, room ? 0.6 : 0.92), (i + 1 - n) / (spine.length - n)); put(f, id, mm(tr(W[by[id].parent]), W[id])); });
        for (const s of ['L', 'R']) { const arm = scene.bones.find(a => a.id === 'arm_' + s), fore = scene.bones.find(a => a.id === 'forearm_' + s); if (!arm || !fore || Math.abs(fore.rest[0]) < Math.abs(fore.rest[1])) continue; const e = s === 'L' ? 1 : -1, k2 = loaded[s] ? 0.45 : 1, g = (-e * b * 46 * k2 - 10) * RAD, bend = (88 + e * -b * 14 - 12 * w) * RAD, open = (loaded[s] ? 0.42 : 0.20) + 0.36 * w * k2 + 0.27 * cuff[s], u = unit([e * open, -Math.cos(g), Math.sin(g)]), v = unit([e * (loaded[s] ? 0.3 : -0.22 + 0.42 * cuff[s]), -Math.cos(g + bend), Math.sin(g + bend)]);
          const Z = unit(sub(v, mul(u, dot(v, u)))), X = mul(u, e); put(f, arm.id, cols(X, cross(Z, X), Z)); put(f, fore.id, ry(-e * Math.acos(clamp(dot(u, v), -1, 1)))); if (by['clavicle_' + s]) put(f, 'clavicle_' + s, ID); } }
      for (const s of ['L', 'R']) { const l = legs[s], from = hip(s, B), goal = feet[s].at; let a = Plant.solve(l, from, B.R, goal, prev[s]); if (prev[s] && len(sub(a.o.at(-1), goal)) > 0.03 * H) { const b = Plant.solve(l, from, B.R, goal, null); if (len(sub(b.o.at(-1), goal)) < len(sub(a.o.at(-1), goal))) a = b; } prev[s] = a.q; if (lap) angles[s][f] = splay(s, raw[f], a.q); } }
    // A leg of three or more bones can reach a spot in many shapes, and the solver may hop from one to another. So all its joints
    // fold together, in step with how they are bent at rest: each distance from hip to foot then has one shape only.
    for (const s of ['L', 'R']) if (legs[s].segs.length > 2) angles[s] = raw.map(({ B, feet }) => folded(legs[s], mv(tr(B.R), sub(feet[s].at, hip(s, B)))));
    for (let f = 0; f <= F; f++) { const { B, feet } = raw[f]; const solved = {};
      for (const s of ['L', 'R']) { const l = legs[s], g = feet[s], a = solved[s] = lead(l, hip(s, B), B.R, g.at, angles[s][f]), d = len(sub(a.o.at(-1), g.at)); if (g.down && d > miss[0]) { miss[0] = d; miss[1] = l.chain.at(-1); miss[2] = f; }
        a.Rs.forEach((M, i) => put(f, l.chain[i], mm(tr(i ? a.Rs[i-1] : B.R), M))); if (l.flat) put(f, l.chain.at(-1), mm(tr(a.Rs.at(-1)), g.R)); if (shape[s].ball) put(f, shape[s].ball, rx(g.tip > 0 ? -g.tip * g.bend : 0)); }
      cloth.forEach(c => c.set.push(clear(c, feet, B, solved))); }
    // Cloth gives way before the leg arrives and falls back after it: the most needed within two frames, then evened out.
    for (const c of cloth) { const top = c.set.map((_, f) => [0,1].map(i => Math.max(...c.set.slice(Math.max(0, f - 2), f + 3).map(v => v[i])))); top.forEach((_, f) => { const near = top.slice(Math.max(0, f - 2), f + 3), v = [0,1].map(i => near.reduce((n, w) => n + w[i], 0) / near.length); const M = rx(-c.way * v[0]); put(f, c.id, M, add(sub(c.edge, mv(M, c.edge)), [0, v[1] * Math.sin(v[0]), c.way * v[1] * Math.cos(v[0])])); }); }
    const held = scene.keyframes[0] || {}; for (const b of scene.bones) if (!out[0][b.id] && held[b.id] && !legs.L.below.includes(b.id) && !legs.R.below.includes(b.id) && !/^tasset|^skirt/.test(b.id)) out[0][b.id] = { ...held[b.id] };
    for (const id of Object.keys(out[0])) if (!out[F][id]) out[F][id] = { ...out[0][id] };
    const steps = C.filter(c => c.a < total - 1e-6).map(c => ({ bone: legs[c.foot].chain.at(-1), frame: Math.round(c.a * fps) })), fr = v => Math.round(v * fps);
    return { keyframes: out, pushed: Object.fromEntries(cloth.map(c => [c.id, Object.fromEntries(Object.entries(out).filter(([, k]) => k[c.id]).map(([f, k]) => [f, { ...k[c.id] }]))])), totalFrames: F, speed: +v0.toFixed(2), seconds: total, steps, phases: [['RUN IN', 0, fr(C[2].a)], ['BRAKE', fr(C[2].a), fr(to)], ['TURN', fr(to), fr(end)], ['PUSH OFF', fr(end), F]], turnFrame: fr(low), travel: +cz(low + 0.05).toFixed(2), miss: miss[0], notes: miss[0] > 0.005 ? [`${miss[1]} misses its step by ${(miss[0] * 100).toFixed(1)} cm at F${miss[2]}.`] : [] }; }
  return { two, go };
})();
if (typeof module !== 'undefined') module.exports = GDKRunTurn;
