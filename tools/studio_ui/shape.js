/* Shape: what motion checks cannot see. Sizes of a human body against measured people, and lumps in bending skin on
   any body. A lump is skin that stands above a straight edge laid along a bone, so it needs no reference model. */
const GDKShape = (() => {
  'use strict';
  const sub = (a, b) => [a[0]-b[0], a[1]-b[1], a[2]-b[2]], add = (a, b) => [a[0]+b[0], a[1]+b[1], a[2]+b[2]], mul = (a, s) => [a[0]*s, a[1]*s, a[2]*s], dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], len = a => Math.hypot(a[0], a[1], a[2]);
  const cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]], at = m => [m[12], m[13], m[14]], SIDES = 16;
  const pointsOf = (p, rest) => { const m = rest[p.bone] || [1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]; return i => { const x = p.pos[i*3], y = p.pos[i*3+1], z = p.pos[i*3+2]; return [m[0]*x+m[4]*y+m[8]*z+m[12], m[1]*x+m[5]*y+m[9]*z+m[13], m[2]*x+m[6]*y+m[10]*z+m[14]]; }; };
  const PROP = /(^|_)(weapon|offhand|bow|sword|shield|staff|spear|axe|gun|arrow|string|haft|tool|prop)(_|\d|$)/i;
  const median = a => a.slice().sort((x, y) => x - y)[Math.floor(a.length / 2)];

  /* The skin around one bone: distance from the bone to the surface, by place along the bone and direction around it. */
  function sleeve(tri, a, b, t0 = 0, t1 = 1) { // t0..t1: how far to look past each end, as shares of the bone
    const L = len(sub(b, a)), u = mul(sub(b, a), 1 / L), s = Math.abs(u[1]) < 0.8 ? [0,1,0] : [1,0,0], v0 = cross(u, s), v = mul(v0, 1 / len(v0)), w = cross(u, v), N = 48, span = (t1 - t0) / N, grid = Array.from({ length: N + 1 }, () => new Float32Array(SIDES));
    for (const t of tri) { const [p, q, r] = t, e1 = sub(q, p), e2 = sub(r, p), ts = [p, q, r].map(x => (dot(sub(x, a), u) / L - t0) / span / N), lo = Math.max(0, Math.ceil(Math.min(...ts) * N)), hi = Math.min(N, Math.floor(Math.max(...ts) * N)); if (lo > hi) continue;
      for (let k = 0; k < SIDES; k++) { const A = k / SIDES * 2 * Math.PI, d = add(mul(v, Math.cos(A)), mul(w, Math.sin(A))), h = cross(d, e2), det = dot(e1, h); if (Math.abs(det) < 1e-14) continue;
        for (let i = lo; i <= hi; i++) { const o = add(a, mul(u, L * (t0 + i * span))), g = sub(o, p), x = dot(g, h) / det; if (x < -1e-6 || x > 1 + 1e-6) continue; const c = cross(g, e1), y = dot(d, c) / det; if (y < -1e-6 || x + y > 1 + 1e-6) continue; const z = dot(e2, c) / det; if (z > 0 && (!grid[i][k] || z < grid[i][k])) grid[i][k] = z; } } }
    return { grid, L, N, u, v, w, t0, span }; }

  // A neck widens into the head and the shoulders, and a braid or a strap is bumpy by design.
  const FLARE = /(^|_)(neck|head|skull)(_|\d|$)/i, LOOSE = b => b.loose === undefined ? /hair|braid|tail|cloth|cape|skirt|chain|strap|rope/i.test(b.id) : !!b.loose;
  function lumps(scene, rest) {
    const by = {}, out = []; scene.bones.forEach(b => by[b.id] = b); const segs = scene.bones.filter(b => b.parent && by[b.parent].parent && len(b.rest) > 1e-4).map(b => ({ id: b.parent, to: b.id, a: at(rest[b.parent]), b: at(rest[b.id]) }));
    const kids = {}; scene.bones.forEach(b => (kids[b.parent] = kids[b.parent] || []).push(b.id)); const near = (p, s) => { const d = sub(s.b, s.a), t = Math.max(0, Math.min(1, dot(sub(p, s.a), d) / dot(d, d))); return len(sub(p, add(s.a, mul(d, t)))); };
    for (const p of scene.parts.filter(p => p.skinned && !p.free)) { const inSkin = new Set(p.skinBones || scene.bones.map(b => b.id)), mine = segs.filter(s => inSkin.has(s.id) && inSkin.has(s.to) && !PROP.test(s.id) && !PROP.test(s.to) && !FLARE.test(s.to) && !LOOSE(by[s.to]));
      // Helper bones (a twist, a biceps) lie beside the real limb: measure along the child that carries on, or the first of equals.
      const run = mine.filter(s => { const sib = mine.filter(x => x.id === s.id); return (kids[s.to] || !sib.some(x => kids[x.to])) && sib.find(x => len(sub(x.b, s.b)) < 1e-4 && !!kids[x.to] === !!kids[s.to]) === s; });
 const P = pointsOf(p, rest);
      for (const s of run) { const L = len(sub(s.b, s.a)), u = mul(sub(s.b, s.a), 1 / L), tri = [];
        for (let i = 0; i < p.idx.length; i += 3) { const c = P(p.idx[i]), t = dot(sub(c, s.a), u); if (t > -0.6 * L && t < 1.6 * L && len(sub(sub(c, s.a), mul(u, t))) < 0.8 * L) tri.push([c, P(p.idx[i+1]), P(p.idx[i+2])]); }
        if (tri.length < 24) continue; const over = x => x && dot(mul(sub(x.b, x.a), 1 / len(sub(x.b, x.a))), u) > 0.94 ? Math.min(0.45, 0.8 * len(sub(x.b, x.a)) / L) : 0, g = sleeve(tri, s.a, s.b, -over(run.find(x => x.to === s.id)), 1 + over(run.find(x => x.id === s.to && dot(sub(x.b, x.a), u) > 0))), rivals = run.filter(x => x !== s && x.to !== s.id && x.id !== s.to);
        // Skin that lies nearer to another bone, such as the palm beside one finger bone, belongs to that one.
        g.grid.forEach((row, i) => row.forEach((d, k) => { if (!d) return; const A = k / SIDES * 2 * Math.PI, h = add(add(s.a, mul(g.u, g.L * (g.t0 + i * g.span))), add(mul(g.v, d * Math.cos(A)), mul(g.w, d * Math.sin(A)))); if (rivals.some(x => near(h, x) < near(h, s) * 0.98)) row[k] = -1; }));
        const all = g.grid.flatMap(r => [...r]).filter(d => d > 0); if (g.grid.flatMap(r => [...r]).filter(Boolean).length < 0.7 * (g.N + 1) * SIDES || all.length < SIDES * 8) continue; // the bone is not inside this skin
        const R = median(all), arm = 1.5 * R, n = Math.round(arm / L / g.span); if (n < 2 || n * 2 >= g.N) continue;
        // A palm is padded on purpose, so a hand or paw is judged on its back: the side where the skin lies closer to the bones.
        const way = k => { const A = k / SIDES * 2 * Math.PI; return add(mul(g.v, Math.cos(A)), mul(g.w, Math.sin(A))); }, sib = run.filter(x => x.id === s.id); let palm = null;
        if (sib.length > 2) { const n0 = cross(sub(sib[0].b, s.a), sub(sib.at(-1).b, s.a)), nn = mul(n0, 1 / (len(n0) || 1)), side = z => median([0, ...Array.from({ length: SIDES }, (_, k) => k).filter(k => dot(way(k), nn) * z > 0.8).flatMap(k => g.grid.map(r => r[k]).filter(d => d > 0))].slice(1).concat(0)); palm = mul(nn, side(1) > side(-1) ? 1 : -1); }
        let top = { rise: 0 }; for (let k = 0; k < SIDES; k++) if (!palm || dot(way(k), palm) < -0.3) for (let i = n; i <= g.N - n; i++) { const m = g.grid[i][k], l = g.grid[i-n][k], r = g.grid[i+n][k]; if (!(m > 0 && l > 0 && r > 0) || Math.max(m, l, r) > 3 * R) continue; const rise = (m - (l + r) / 2) / arm; if (rise > top.rise) top = { rise, mm: rise * arm * 1000, t: +(g.t0 + i * g.span).toFixed(2), k }; }
        out.push({ part: p, bone: s.id, to: s.to, R, ...top, dir: top.rise ? way(top.k) : null, spot: top.rise ? add(s.a, mul(g.u, g.L * top.t)) : null }); } }
    return out; }
  /* Limit: on a hand the owner found lumpy every bad joint measured 0.17 to 0.23 of the straight edge; on the corrected
     hand, arms and thighs nothing passed 0.14. */
  const LIMIT = 0.155;

  /* Shares of body height. Foot and thigh: 0.151 and 0.242 (women), 0.152 and 0.245 (men), PMC9602786 table 4. Hand, shin and
     arms: the common Drillis and Contini shares 0.108, 0.246, 0.186 and 0.146. The margins are our own. */
  function sizes(scene, rest) {
    const by = {}; scene.bones.forEach(b => by[b.id] = b); const H = rest.head[13] + (by.head.len || 0), kid = (id, top) => { for (let b = by[id]; b && !PROP.test(b.id); b = by[b.parent]) if (b.id === top) return true; return false; }; // what the hand holds is not the hand
    const reach = (top, axis) => { let lo = Infinity, hi = -Infinity; for (const p of scene.parts) { if (p.free || !kid(p.bone, top)) continue; const P = pointsOf(p, rest); for (let i = 0; i < p.pos.length / 3; i++) { const v = dot(sub(P(i), at(rest[top])), axis); lo = Math.min(lo, v); hi = Math.max(hi, v); } } return [lo, hi]; };
    const gap = (a, b) => len(sub(at(rest[b]), at(rest[a]))); // joint to joint, whatever helper bones lie between
    const out = (a, b) => { const d = sub(at(rest[b]), at(rest[a])); return mul(d, 1 / len(d)); }, foot = reach('foot_L', [0,0,1]);
    return [['upper arm', gap('arm_L', 'forearm_L'), 0.186, 0.15], ['forearm', gap('forearm_L', 'hand_L'), 0.146, 0.15], ...['L', 'R'].filter(k => by['hand_' + k] && by['forearm_' + k]).map(k => [k === 'L' ? 'left hand' : 'right hand', reach('hand_' + k, out('forearm_' + k, 'hand_' + k))[1], 0.108, 0.12]), ['thigh', gap('thigh_L', 'shin_L'), 0.244, 0.15], ['shin', gap('shin_L', 'foot_L'), 0.246, 0.18], ['foot or shoe', foot[1] - foot[0], 0.16, 0.25]]
      .filter(x => Number.isFinite(x[1]) && x[1] > 0 && H > 0).map(([name, v, norm, slack]) => ({ name, share: v / H, norm, off: Math.abs(v / H / norm - 1) > slack })); }

  function check(scene, rest, add, human) {
    const pct = v => (v * 100).toFixed(1) + '%';
    if (human) { const off = sizes(scene, rest).filter(x => x.off); if (off.length) add('NOTE', 'body_proportion', `${off.map(x => `${x.name} is ${pct(x.share)} of body height, an average adult is near ${pct(x.norm)}`).join('; ')}. Fine if the style wants it.`); }
    const bad = lumps(scene, rest).filter(x => x.rise > LIMIT).sort((a, b) => b.rise - a.rise); if (bad.length) { const b = bad[0], n = new Set(bad.map(x => x.part.name)).size;
      add('WARN', 'skin_lump', `${b.part.name} has a lump of ${b.mm.toFixed(1)} mm ${b.t < 0.2 ? 'at ' + b.bone : b.t > 0.8 ? 'at ' + b.to : 'between ' + b.bone + ' and ' + b.to}${bad.length > 1 ? `, and ${bad.length - 1} more place(s)${n > 1 ? ` on ${n} parts` : ''}` : ''}. Look at it alone and flat, beside a photo, then smooth it.`, 0, [...new Set(bad.map(x => x.part.id))]); } }
  return { lumps, sleeve, sizes, check, LIMIT };
})();
if (typeof module !== 'undefined') module.exports = GDKShape;
