/* Turnaround check: every part gets its own bright flat color, and the model is seen from a full circle.
   Colors are picked so parts that touch look nothing alike. They are only for looking; materials are never changed.
   colors(parts, worlds, bones) -> {color: {'id|side': '#hex'}, touching, weakest, pair}. pos/posed come from creatorScene.parts(). */
const GDKTurnaround = (() => {
  const PALETTE = { red: '#ff1f36', green: '#00c83c', yellow: '#ffe600', blue: '#1f4dff', orange: '#ff8a00', violet: '#8a20e0', cyan: '#00e5ff', magenta: '#ff2bd6', lime: '#b4ff00', pink: '#ffb3c6', teal: '#008577', white: '#ffffff', brown: '#964800', mint: '#8dffc4', lilac: '#c69cff', navy: '#101080' };
  const STRONG = 45; // color difference (CIE76, brightness at 0.6 because shading changes it) that reads at a glance
  const lab = hex => {
    const [r, g, b] = [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16) / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    const f = t => t > 0.008856 ? Math.cbrt(t) : 7.787 * t + 16 / 116;
    const x = f((0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047), y = f(0.2126 * r + 0.7152 * g + 0.0722 * b), z = f((0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883);
    return [(116 * y - 16) * 0.6, 500 * (x - y), 200 * (y - z)];
  };
  const names = Object.keys(PALETTE), LAB = names.map(n => lab(PALETTE[n]));
  const DIFF = LAB.map(a => LAB.map(b => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])));

  // Where a part is when the bones stand as in `world`. Rigid points are stored from their bone.
  function posed(p, world) {
    if (p.skinned) return p.worldPos(world);
    const m = world[p.bone]; if (!m) return p.pos;
    const q = new Float32Array(p.pos.length);
    for (let i = 0; i < q.length; i += 3) { const x = p.pos[i], y = p.pos[i+1], z = p.pos[i+2];
      q[i] = m[0]*x + m[4]*y + m[8]*z + m[12]; q[i+1] = m[1]*x + m[5]*y + m[9]*z + m[13]; q[i+2] = m[2]*x + m[6]*y + m[10]*z + m[14]; }
    return q;
  }
  function box(v) { const lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (let i = 0; i < v.length; i++) { const k = i % 3; if (v[i] < lo[k]) lo[k] = v[i]; if (v[i] > hi[k]) hi[k] = v[i]; } return { lo, hi }; }
  const apart = (a, b) => Math.hypot(...[0, 1, 2].map(k => Math.max(0, a.lo[k] - b.hi[k], b.lo[k] - a.hi[k])));
  // In a scene with a floor and scenery, the model is the group of close parts that hangs on the most bones,
  // or the largest branch of the skeleton when scenery stands close to it.
  function main(parts, world, bones = []) {
    const b = parts.map(p => box(posed(p, world))), lo = Math.min(...b.map(x => x.lo[1])), tall = Math.max(...b.map(x => x.hi[1])) - lo, own = parts.map((_, i) => i), root = i => { while (own[i] !== i) i = own[i]; return i; };
    const floor = b.map(x => { const h = x.hi[1] - x.lo[1], w = Math.min(x.hi[0] - x.lo[0], x.hi[2] - x.lo[2]); return w > tall * 0.8 && h < w * 0.1; }), use = own.filter(i => !floor[i] && !parts[i].free);
    for (const i of use) for (const j of use) if (i < j && apart(b[i], b[j]) < tall * 0.02) own[root(i)] = root(j);
    const sets = new Map(); for (const i of use) { const k = root(i); if (!sets.has(k)) sets.set(k, []); sets.get(k).push(parts[i]); }
    const count = l => new Set(l.flatMap(p => p.skinBones || [p.bone])).size, close = [...sets.values()].sort((a, c) => count(c) - count(a) || c.length - a.length)[0] || parts;
    const up = Object.fromEntries(bones.map(x => [x.id, x.parent])), limbs = {}, branch = id => { let q = id; for (let i = 0; i < 200 && up[q] && up[up[q]]; i++) q = up[q]; return up[q] ? q : ''; };
    for (const x of bones) { const k = branch(x.id); if (k) limbs[k] = (limbs[k] || 0) + 1; }
    const top = Object.keys(limbs).sort((a, c) => limbs[c] - limbs[a])[0], limb = parts.filter(p => top && !p.free && branch(p.bone) === top);
    const span = l => Math.max(...[0, 1, 2].map(k => Math.max(...l.map(p => b[parts.indexOf(p)].hi[k])) - Math.min(...l.map(p => b[parts.indexOf(p)].lo[k]))));
    return limb.length > 1 && span(limb) * 3 < span(close) ? limb : close;
  }
  // Which parts have surfaces in the same small cell of space. Boxes would call everything near a long part a neighbor.
  function touches(parts, verts, cell, area, mark) {
    const cells = new Map(), put = (x, y, z, i) => { const k = `${Math.round(x / cell)},${Math.round(y / cell)},${Math.round(z / cell)}`; let s = cells.get(k); if (!s) cells.set(k, s = new Set()); s.add(i); };
    parts.forEach((p, i) => { const v = verts[i], t = p.idx; for (let q = 0; q < t.length; q += 3) { const a = t[q] * 3, b = t[q+1] * 3, c = t[q+2] * 3;
      if ([0, 1, 2].some(k => Math.max(v[a+k], v[b+k], v[c+k]) < area.lo[k] || Math.min(v[a+k], v[b+k], v[c+k]) > area.hi[k])) continue;
      const len = (m, n) => Math.hypot(v[m] - v[n], v[m+1] - v[n+1], v[m+2] - v[n+2]), n = Math.min(60, Math.max(1, Math.ceil(Math.max(len(a, b), len(b, c), len(c, a)) / cell)));
      for (let u = 0; u <= n; u++) for (let w = 0; w <= n - u; w++) { const e = u / n, f = w / n, g = 1 - e - f; put(v[a]*g + v[b]*e + v[c]*f, v[a+1]*g + v[b+1]*e + v[c+1]*f, v[a+2]*g + v[b+2]*e + v[c+2]*f, i); } } });
    for (const s of cells.values()) if (s.size > 1) { const l = [...s].sort((a, b) => a - b); for (let i = 0; i < l.length; i++) for (let j = i + 1; j < l.length; j++) mark(l[i], l[j]); }
  }

  function colors(parts, worlds, bones) {
    const n = parts.length, keyOf = p => p.id + (/\(mirrored\)$/.test(p.name) ? '|-1' : '|1'), near = Array.from({ length: n }, () => new Float32Array(n).fill(1e9));
    let size = 0.01; const mine = new Set(main(parts, worlds[0], bones)), pick = new Array(n).fill(-1), share = Array.from({ length: n }, () => new Float32Array(n));
    for (const w of worlds) { const v = parts.map(p => posed(p, w)), b = v.map(box), use = b.filter((_, i) => mine.has(parts[i]));
      size = Math.max(size, Math.max(...use.map(x => x.hi[1])) - Math.min(...use.map(x => x.lo[1])));
      for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) near[i][j] = near[j][i] = Math.min(near[i][j], apart(b[i], b[j]));
      touches(parts, v, size * 0.008, { lo: [0, 1, 2].map(k => Math.min(...use.map(x => x.lo[k]))), hi: [0, 1, 2].map(k => Math.max(...use.map(x => x.hi[k]))) }, (i, j) => { share[i][j]++; share[j][i]++; }); }
    // How much two parts are seen side by side: shared surface first, then closeness. Small parts count too, so one cell already weighs 1.
    const weight = (i, j) => share[i][j] ? 1 + Math.log2(share[i][j]) : 0.25 * Math.exp(-near[i][j] / (size * 0.05));
    const links = parts.map((_, i) => parts.map((_, j) => j).filter(j => j !== i).map(j => [j, weight(i, j)]).filter(l => l[1] > 0.002)), load = links.map(l => l.reduce((s, x) => s + x[1], 0)), order = parts.map((_, i) => i).sort((a, b) => load[b] - load[a] || a - b);
    const used = new Array(names.length).fill(0), cost = (i, c) => { let s = used[c] * 0.002; for (const [j, w] of links[i]) if (pick[j] >= 0) s += w * Math.max(0, 1 - DIFF[c][pick[j]] / 85) ** 2; return s; };
    for (let round = 0; round < 8; round++) for (const i of order) { if (pick[i] >= 0) used[pick[i]]--; let top = 1e9, at = 0; for (let c = 0; c < names.length; c++) { const s = cost(i, c); if (s < top - 1e-9) { top = s; at = c; } } pick[i] = at; used[at]++; }
    let weakest = 999, touching = 0, pair = null; const weak = [];
    for (let i = 0; i < n; i++) for (let j = i + 1; j < n; j++) if (share[i][j]) { touching++; const d = DIFF[pick[i]][pick[j]]; if (d < STRONG) weak.push([parts[i].name, parts[j].name]); if (d < weakest) { weakest = d; pair = [parts[i].name, parts[j].name]; } }
    return { color: Object.fromEntries(parts.map((p, i) => [keyOf(p), PALETTE[names[pick[i]]]])), named: Object.fromEntries(parts.map((p, i) => [p.name, names[pick[i]]])), touching, weakest: Math.round(weakest), pair, weak };
  }
  return { PALETTE, STRONG, colors, posed, box, main };
})();
if (typeof module !== 'undefined') module.exports = GDKTurnaround;
