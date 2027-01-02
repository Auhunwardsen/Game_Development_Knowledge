/* Grass from real blades on any ground. Blades stand in clumps, lean away from the middle of their clump, get narrow to a point and are darker at the root.
   One mesh and one small picture for the whole field, so it costs one draw. */
const GDKGrass = (() => {
  'use strict';
  const PICTURE = { w: 32, h: 64 }, clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const rng = seed => { let s = seed >>> 0 || 1; return () => { s = (s + 0x6D2B79F5) >>> 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; };
  /* Each column is one kind of blade: fresh, older, and a few dry ones. Root at the bottom row. */
  function picture(hex) { const c = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)), px = new Uint8Array(PICTURE.w * PICTURE.h * 4), R = rng(7);
    for (let x = 0; x < PICTURE.w; x++) { const dry = x >= PICTURE.w * .9, old = R(), warm = dry ? [1.75, 1.35, .95] : [.86 + old * .42, .90 + old * .22, .80 + R() * .25];
      for (let y = 0; y < PICTURE.h; y++) { const v = y / (PICTURE.h - 1), k = .42 + .78 * Math.pow(v, .7), tip = Math.max(0, v - .8) * (dry ? 1 : .9); for (let j = 0; j < 3; j++) px[(y * PICTURE.w + x) * 4 + j] = clamp(c[j] * warm[j] * k * (1 + tip * [.9, .45, -.1][j]), 0, 255); px[(y * PICTURE.w + x) * 4 + 3] = 255; } }
    return { ...PICTURE, rgba: px }; }
  /* ground: { pos, idx } in metres, y up; with uv and picture { w, h, rgba } grass keeps to the green parts and leaves paths bare. opts: height (m), amount (0 to 1), most (blades), around [x, y, z] and reach (m), seed. */
  function grow(ground, opts = {}) {
    const { pos, idx } = ground, H = clamp(Number(opts.height) || .22, .03, 1.5), amount = clamp(opts.amount ?? .5, .02, 1), most = opts.most || 12000, C = opts.around, far = opts.reach || 9, R = rng(opts.seed || 11), T = []; let sum = 0;
    for (let i = 0; i < idx.length; i += 3) { const [a, b, c] = [idx[i] * 3, idx[i+1] * 3, idx[i+2] * 3], u = [0, 1, 2].map(k => pos[b+k] - pos[a+k]), v = [0, 1, 2].map(k => pos[c+k] - pos[a+k]), n = [u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]], L = Math.hypot(...n); if (L < 1e-9 || Math.abs(n[1]) / L < .6) continue; // too steep
      const flat = Math.abs(n[1]) / 2; sum += flat; T.push({ a, b, c, sum, n: n.map(q => q / L * Math.sign(n[1])) }); }
    if (!T.length) return null;
    // Only the part of the ground that is in reach counts, so the blades are not spread over land nobody sees.
    const pic = ground.picture, uv = ground.uv, green = f => { if (!pic || !uv) return 1; const at = (r, s, j) => uv[f.a/3*2+j] + r * (uv[f.b/3*2+j] - uv[f.a/3*2+j]) + s * (uv[f.c/3*2+j] - uv[f.a/3*2+j]); return (r, s) => { const x = clamp(Math.floor(at(r, s, 0) * pic.w), 0, pic.w - 1), y = clamp(Math.floor(at(r, s, 1) * pic.h), 0, pic.h - 1), q = (y * pic.w + x) * 4; return clamp((pic.rgba[q+1] / Math.max(1, pic.rgba[q], pic.rgba[q+2]) - .93) * 8, .03, 1); }; };
    const spots = [], tries = 60000, seen = C ? Math.min(sum, Math.PI * far * far) : sum, blades = Math.round(Math.min(most, seen * 160 * amount / Math.sqrt(H / .22))), per = 11, clumps = Math.max(1, Math.round(blades / per));
    for (let t = 0; t < tries && spots.length < clumps; t++) { const q = R() * sum; let lo = 0, hi = T.length - 1; while (lo < hi) { const m = lo + hi >> 1; if (T[m].sum < q) lo = m + 1; else hi = m; } const f = T[lo]; let r = R(), s = R(); if (r + s > 1) { r = 1 - r; s = 1 - s; }
      const p = [0, 1, 2].map(k => pos[f.a+k] + r * (pos[f.b+k] - pos[f.a+k]) + s * (pos[f.c+k] - pos[f.a+k])); if (C) { const d = Math.hypot(p[0] - C[0], p[2] - C[2]) / far; if (d > 1 || R() < d * d * .7) continue; } const keep = green(f); if (keep !== 1 && R() > keep(r, s)) continue; spots.push({ p, n: f.n }); }
    const P = [], U = [], I = [];
    for (const { p, n } of spots) { const own = .65 + R() * .6, lean = R() * 6.283, hue = R(), many = Math.round(per * (.5 + R()));
      for (let i = 0; i < many && P.length / 21 < most; i++) { const q = R() * 6.283, far1 = Math.sqrt(R()) * .055 * (H / .22), x = Math.cos(q) * far1, z = Math.sin(q) * far1, h = H * own * (.55 + R() * .6), out = q * .6 + lean * .4 + (R() - .5) * 1.4, bend = h * (.18 + R() * .55), w = (.0035 + R() * .0035) * Math.sqrt(H / .22), dx = Math.cos(out), dz = Math.sin(out), turn = out + 1.57 + (R() - .5) * 1.2, wx = Math.cos(turn) * w, wz = Math.sin(turn) * w;
        const base = [p[0] + x, p[1] - (n[0] * x + n[2] * z) / n[1] - .006, p[2] + z], u = clamp(hue * .55 + R() * .45, .01, .99), at = P.length / 3;
        for (const [v, k] of [[0, 1], [.38, .92], [.72, .62]]) { const y = h * v * (1 - .12 * v * v), b = bend * v * v; for (const s of [-1, 1]) { P.push(base[0] + dx * b + s * wx * k, base[1] + y, base[2] + dz * b + s * wz * k); U.push(u, v); } }
        P.push(base[0] + dx * bend, base[1] + h * .88, base[2] + dz * bend); U.push(u, 1); I.push(at, at+1, at+2, at+1, at+3, at+2, at+2, at+3, at+4, at+3, at+5, at+4, at+4, at+5, at+6); } }
    return P.length ? { pos: P, uv: U, idx: I, blades: P.length / 21 } : null;
  }
  return { grow, picture };
})();
if (typeof module !== 'undefined') module.exports = GDKGrass;
