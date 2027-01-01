/* Plants the feet of any walking thing: two legs, four, six, paws, hooves, claws or machine pads.
   Each leg is solved from its own bones, so nothing here knows a wolf from a walker. Feet on the ground stay
   where they stand, legs the clip lifts on purpose follow the clip, and the body moves only as far as the legs
   reach and the balance allows. The result is ordinary keys. */
const GDKLegPlant = (() => {
  'use strict';
  const Feel = typeof GDKMotionFeel !== 'undefined' ? GDKMotionFeel : require('./motion_feel.js'), Real = typeof GDKRealWorld !== 'undefined' ? GDKRealWorld : require('./real_world.js');
  const DEG = 180 / Math.PI, ID = [[1,0,0],[0,1,0],[0,0,1]], FINE = /(^|_)(thumb|index|middle|ring|little|toe|ball|big|second|fourth|claw|talon|dewclaw|paw|inner|outer|clamp)(_|\d|$)/i;
  const add = (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]], sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], mul = (a, s) => a.map(v => v * s), len = a => Math.hypot(...a), dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
  const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], unit = (a, d) => len(a) > 1e-9 ? mul(a, 1 / len(a)) : d;
  const mm = (A, B) => A.map(r => [0,1,2].map(c => r[0]*B[0][c]+r[1]*B[1][c]+r[2]*B[2][c])), mv = (A, v) => A.map(r => dot(r, v)), tr = A => [0,1,2].map(r => [A[0][r], A[1][r], A[2][r]]);
  const rot = m => [0,1,2].map(r => [m[r], m[r+4], m[r+8]]), at = m => [m[12], m[13], m[14]], smooth = t => t <= 0 ? 0 : t >= 1 ? 1 : t * t * (3 - 2 * t);
  const turn = (a, w) => { const [x, y, z] = a, C = Math.cos(w), S = Math.sin(w), t = 1 - C; return [[t*x*x+C, t*x*y-S*z, t*x*z+S*y], [t*x*y+S*z, t*y*y+C, t*y*z-S*x], [t*x*z-S*y, t*y*z+S*x, t*z*z+C]]; };
  const spin = v => { const w = len(v); return w < 1e-9 ? ID : turn(mul(v, 1 / w), w); };
  const mixRot = (A, B, t) => { if (t <= 0) return A; if (t >= 1) return B; const D = mm(tr(A), B), c = Math.max(-1, Math.min(1, (D[0][0]+D[1][1]+D[2][2]-1)/2)), w = Math.acos(c); if (w < 1e-6) return A; return mm(A, turn(unit([D[2][1]-D[1][2], D[0][2]-D[2][0], D[1][0]-D[0][1]], [1,0,0]), w * t)); };

  /* Legs: every chain from the body down to something that stands on the ground at rest. */
  function legs(scene) {
    const by = {}, kids = {}, rest = scene.rest(), P = id => at(rest[id]); scene.bones.forEach(b => { by[b.id] = b; (kids[b.parent] = kids[b.parent] || []).push(b.id); });
    const under = id => [id, ...(kids[id] || []).flatMap(under)], low = {}, solid = scene.parts.filter(p => p.bone && !p.skinned && !p.free);
    for (const p of solid) { const m = rest[p.bone]; for (let i = 0; i < p.pos.length; i += 3) { const v = add(mv(rot(m), [p.pos[i], p.pos[i+1], p.pos[i+2]]), at(m)); if (!low[p.bone] || v[1] < low[p.bone][1]) low[p.bone] = v; } }
    const ys = scene.bones.map(b => P(b.id)[1]), size = Math.max(0.05, Math.max(...ys)), out = [];
    for (const b of scene.bones) { if (FINE.test(b.id) || Feel.isLoose(b) || !low[b.id] || (kids[b.id] || []).some(k => !FINE.test(k) && low[k] && !Feel.isLoose(by[k]))) continue;
      const all = under(b.id), floor = Math.min(...all.map(i => low[i] ? low[i][1] : Infinity)); if (floor > size * 0.07) continue;
      const chain = [b.id]; let t = by[b.id].parent; while (by[t] && (kids[t] || []).filter(k => under(k).some(i => low[i]) && !FINE.test(k) && !Feel.isLoose(by[k])).length < 2 && by[by[t].parent]) { chain.unshift(t); t = by[t].parent; }
      if (chain.length < 2 || !by[t] || /weapon|offhand|hand_[LR]$/i.test(chain[0]) || P(chain[0])[1] - floor < size * 0.15) continue;
      // A joint far above the ground ends in a spike: its tip stands, and it may tilt. A real foot stays flat.
      const flat = P(b.id)[1] - floor < (P(chain[0])[1] - floor) * 0.3 && chain.length > 2, tip = flat ? [0,0,0] : sub(low[b.id], P(b.id));
      const js = chain.map(P), end = add(js.at(-1), tip), pts = flat ? js : js.concat([end]), segs = pts.slice(1).map((q, i) => sub(q, pts[i]));
      const line = unit(sub(end, js[0]), [0,-1,0]), side = [line[1] ? -line[1] : 1, 0, 0]; let n = [0,0,0]; segs.slice(1).forEach((s, i) => { const c = cross(segs[i], s); if (dot(c, n) < 0) n = sub(n, c); else n = add(n, c); });
      const plane = len(n) > 0.02 * len(segs[0]) * len(segs.at(-1)) ? unit(n) : [1,0,0];
      out.push({ body: t, chain, flat, tip, segs, plane, bent: segs.slice(1).map((s, i) => Math.atan2(dot(cross(segs[i], s), plane), dot(segs[i], s))), spot: [end[0], end[1] - floor, end[2]], floor, reach: segs.reduce((s, v) => s + len(v), 0), below: under(b.id).slice(1), restAt: js, side }); }
    return out; }

  // Joint angles that put the end of a leg on a point. Starts from the last frame, so the leg never flips.
  function solve(leg, hip, R0, goal, last) {
    const J = leg.segs.length - 1, n = 3 + J, q = last ? last.slice() : [0,0,0, ...leg.bent.map(b => Math.abs(b) < 0.05 ? 0.15 : 0)];
    const fk = q => { const Rs = [mm(R0, spin(q.slice(0, 3)))], o = [hip]; for (let i = 0; i < leg.segs.length; i++) { if (i) Rs.push(mm(Rs[i-1], turn(leg.plane, q[2+i]))); o.push(add(o[i], mv(Rs[i], leg.segs[i]))); } return { Rs, o }; };
    for (let it = 0; it < 34; it++) { const a = fk(q), e = sub(goal, a.o.at(-1)), JT = []; if (len(e) < 1e-5 && it > 18) break;
      for (let k = 0; k < n; k++) { const d = q.slice(); d[k] += 1e-4; JT.push(mul(sub(fk(d).o.at(-1), a.o.at(-1)), 1e4)); }
      // Pull back to the rest shape without moving the foot, then close the gap.
      const pull = q.map((v, k) => -0.12 * Math.max(0, 1 - it / 18) * v * (k === 1 ? 3 : 1)), slide = [0,1,2].map(r => JT.reduce((s, c, k) => s + c[r] * pull[k], 0)), want = sub(e, slide), lam = 1e-6 * leg.reach * leg.reach;
      const A = [0,1,2].map(r => [0,1,2].map(c => JT.reduce((s, v) => s + v[r] * v[c], 0) + (r === c ? lam + 1e-9 : 0))), det = dot(A[0], cross(A[1], A[2])), x = [dot(want, cross(A[1], A[2])) / det, dot(A[0], cross(want, A[2])) / det, dot(A[0], cross(A[1], want)) / det];
      for (let k = 0; k < n; k++) q[k] += Math.max(-0.35, Math.min(0.35, pull[k] + dot(JT[k], x)));
      for (let i = 0; i < J; i++) { const b = leg.bent[i], way = Math.abs(b) < 0.05 ? 1 : Math.sign(b), w = Math.max(0.01, Math.min(2.6, (b + q[3+i]) * way)); q[3+i] = w * way - b; } }
    return { q, ...fk(q) }; }

  function plant(scene) {
    const F = scene.totalFrames, out = JSON.parse(JSON.stringify(scene.keyframes)), by = {}, all = legs(scene), notes = []; scene.bones.forEach(b => by[b.id] = b); if (!all.length) return { keyframes: out, moved: [], legs: 0, notes };
    const rest = scene.rest(), poses = [], worlds = []; for (let f = 0; f <= F; f++) { poses.push(scene.pose(f)); worlds.push(scene.world(f)); }
    const euler = Feel.euler, moved = new Set(), bodies = {}; for (const l of all) { let t = l.body, top = t; while (by[top].parent && by[by[top].parent].parent) top = by[top].parent; (bodies[top] = bodies[top] || []).push(l); }
    for (const [top, set] of Object.entries(bodies)) { const R = Math.max(...set.map(l => l.reach)), pad = Math.max(2, Math.round(scene.fps * 0.2));
      for (const l of set) { // how high the clip lifts this leg by its own joints, whatever the body does
        const up = poses.map((_, f) => { let M = ID, p = l.restAt[0]; l.chain.forEach((id, i) => { const w = worlds[f], par = by[id].parent; M = mm(M, mm(tr(rot(w[par])), rot(w[id]))); if (l.segs[i]) p = add(p, mv(M, l.segs[i])); }); return p[1] - (l.restAt[0][1] + l.segs.reduce((s, v) => s + v[1], 0)); });
        const on = up.map(u => u > l.reach * 0.08); l.w = up.map((_, f) => { let best = 0; for (let g = Math.max(0, f - pad); g <= Math.min(F, f + pad); g++) if (on[g]) best = Math.max(best, 1 - Math.abs(g - f) / (pad + 1)); return best; });
        l.aim = (f, d) => { let p = add(at(worlds[f][l.chain.at(-1)]), d); if (!l.flat) p = add(p, mv(rot(worlds[f][l.chain.at(-1)]), l.tip)); const t = l.w[f], go = smooth((t - 0.3) / 0.7), rise = smooth(t / 0.5), x = (p[0]-l.spot[0]) * go, z = (p[2]-l.spot[2]) * go;
          return [l.spot[0] + x, l.spot[1] + Math.max(Math.max(p[1] - l.spot[1], up[f] * 0.9, 0) * rise, Math.min(Math.hypot(x, z) * 0.6, l.reach * 0.15)), l.spot[2] + z]; }; // up first, then across
        l.goal = worlds.map((_, f) => l.aim(f, [0,0,0])); }
      // The body: first inside the reach of the standing legs, then over the feet.
      const hipAt = (l, f) => at(worlds[f][l.chain[0]]), own = scene.parts.filter(p => { for (let b = by[p.bone]; b; b = by[b.parent]) if (b.id === top) return true; return false; }), H = Math.max(...own.flatMap(p => [at(rest[p.bone])[1]]), 0.1);
      const base = set.flatMap(l => { const z = own.filter(p => l.chain.at(-1) === p.bone || l.below.includes(p.bone)).flatMap(p => { const m = rest[p.bone], a = []; for (let i = 0; i < p.pos.length; i += 3) { const v = add(mv(rot(m), [p.pos[i], p.pos[i+1], p.pos[i+2]]), at(m)); if (v[1] < l.floor + H * 0.03) a.push(v[2]); } return a; }); return [{ l, lo: Math.min(...z), hi: Math.max(...z) }]; });
      const pullIn = (d, f) => { let most = 0; for (const l of set) { if (l.w[f] > 0.4) continue; const v = sub(l.goal[f], add(hipAt(l, f), d)), x = len(v) - l.reach * 0.985; if (x > 0) { most = Math.max(most, x); d = add(d, [0, v[1] / len(v) * x * 0.8, v[2] / len(v) * x * 0.5]); } } return [d, most]; };
      let shift = worlds.map((w, f) => { let d = [0,0,0]; const st = Real.stance(own, w, H);
        for (let it = 0; it < 30; it++) { let most = 0; const stand = base.filter(b => b.l.w[f] < 0.4); if (stand.length && it < 12) { const lo = Math.min(...stand.map(b => b.lo)), hi = Math.max(...stand.map(b => b.hi)), in_ = Math.min((hi - lo) * 0.2, H * 0.04), z = st.com[2] + d[2], off = z < lo + in_ ? lo + in_ - z : z > hi - in_ ? hi - in_ - z : 0; d[2] += off * 0.7; }
          [d, most] = pullIn(d, f); if (!most && it > 11) break; } return d; });
      const soft = Math.max(1, Math.round(scene.fps * 0.06)); for (let run = 0; run < 2; run++) shift = shift.map((_, f) => { let s = [0,0,0], n = 0; for (let g = -soft; g <= soft; g++) { const h = Math.max(0, Math.min(F, f + g)), k = soft + 1 - Math.abs(g); s = add(s, mul(shift[h], k)); n += k; } return mul(s, 1 / n); }).map((d, f) => { for (let it = 0, m = 1; it < 20 && m > 1e-4; it++) [d, m] = pullIn(d, f); return d; });
      if (shift.some(s => len(s) > 1e-4)) { const PR = f => by[top].parent ? tr(rot(worlds[f][by[top].parent])) : ID; for (const k of Object.keys(out)) delete out[k][top];
        for (let f = 0; f <= F; f++) { const d = mv(PR(f), [0, shift[f][1], shift[f][2]]), p = poses[f][top]; (out[f] = out[f] || {})[top] = { rx: p.rx, ry: p.ry, rz: p.rz, ...(p.tx ? { tx: p.tx } : {}), ty: +(p.ty + d[1]).toFixed(5), tz: +(p.tz + d[2]).toFixed(5) }; } moved.add(top); }
      for (const l of set) l.goal = l.goal.map((_, f) => l.aim(f, shift[f])); // a lifted leg travels with the body
      for (const l of set) { let q = null; const was = {}, tail = l.chain.at(-1); let miss = 0, when = 0; for (const id of l.chain.concat(l.below)) { for (const k of Object.keys(out)) delete out[k][id]; moved.add(id); }
        const write = (f, id, M, src) => { const e = euler(M, was[id]); was[id] = e; (out[f] = out[f] || {})[id] = { rx: +e[0].toFixed(3) || 0, ry: +e[1].toFixed(3) || 0, rz: +e[2].toFixed(3) || 0, ty: 0, tz: 0 }; };
        for (let run = 0; run < 2; run++) for (let f = 0; f <= F; f++) { const w = worlds[f], R0 = rot(w[by[l.chain[0]].parent]), s = solve(l, add(hipAt(l, f), shift[f]), R0, l.goal[f], q); q = s.q; if (!run) { if (f) continue; f = F; continue; }
          const d = len(sub(s.o.at(-1), l.goal[f])); if (l.w[f] < 0.05 && d > miss) { miss = d; when = f; }
          s.Rs.forEach((M, i) => write(f, l.chain[i], mm(tr(i ? s.Rs[i-1] : R0), M))); if (l.flat) write(f, tail, mm(tr(s.Rs.at(-1)), mixRot(ID, rot(w[tail]), smooth(l.w[f]) * 0.6)));
          for (const id of l.below) write(f, id, mixRot(ID, mm(tr(rot(w[by[id].parent])), rot(w[id])), smooth(l.w[f]))); }
        if (miss > 0.01) notes.push(`${tail} cannot reach its spot at F${when} (${(miss * 100).toFixed(1)} cm). Bring the body closer, or lift that leg to take a step.`); } }
    // A joint that never moves needs two keys, not one on every frame.
    for (const id of moved) { const first = JSON.stringify(out[0]?.[id]); if (first && Object.keys(out).every(k => !out[k][id] || JSON.stringify(out[k][id]) === first)) for (const k of Object.keys(out)) if (+k && +k !== F) delete out[k][id]; }
    for (const k of Object.keys(out)) if (!Object.keys(out[k]).length) delete out[k];
    return { keyframes: out, moved: [...moved], legs: all.length, notes };
  }
  return { legs, solve, plant, math: { add, sub, mul, len, mm, mv, tr, at, turn, smooth } };
})();
if (typeof module !== 'undefined') module.exports = GDKLegPlant;
