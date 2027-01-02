/* The 360 degree check. It looks at the model from a full circle in its most different poses and reports what a careful eye would:
   cuts: two parts that pass through each other where it shows, with how deep and how long, the frame and the angle;
   balloons: skinned cloth that swings far away from the body it hangs on, such as a shirt that bags under a raised arm.
   raised: a braid or scarf that stands up instead of hanging down.
   It draws with its own small painter, so it gives the same answer with or without a graphics card, in a browser or in node.
   Parts come from creatorScene.parts(); worlds is the list of bone matrices per frame. */
const GDKLookAround = (() => {
  'use strict';
  const CLOTH = new Set(['wool', 'leather']), SKIP = new Set(['energy', 'hair']);
  const posed = (p, w) => { if (p.skinned) return p.worldPos(w); const m = w[p.bone], a = p.pos; if (!m) return a; const q = new Float32Array(a.length); for (let i = 0; i < a.length; i += 3) { const x = a[i], y = a[i+1], z = a[i+2]; q[i] = m[0]*x + m[4]*y + m[8]*z + m[12]; q[i+1] = m[1]*x + m[5]*y + m[9]*z + m[13]; q[i+2] = m[2]*x + m[6]*y + m[10]*z + m[14]; } return q; };

  /* The frames whose poses differ most: start from the first, then always add the one farthest from all chosen so far. */
  function poses(worlds, bones, count) {
    const last = worlds.length - 1, ids = bones.map(b => b.id), step = Math.max(1, Math.floor(last / 240)), at = f => ids.flatMap(id => { const m = worlds[f][id]; return [m[0], m[1], m[2], m[4], m[5], m[6]]; }); // turns only, so a flying arrow does not count as a pose
    const all = []; for (let f = 0; f <= last; f += step) all.push({ f, p: at(f), d: 1e9 }); const picked = [all[0]];
    while (picked.length < count) { const n = picked[picked.length - 1]; let best = null; for (const c of all) { let s = 0; for (let i = 0; i < c.p.length; i++) s += (c.p[i] - n.p[i]) ** 2; c.d = Math.min(c.d, s); if (!best || c.d > best.d) best = c; } if (!(best.d > 1e-4)) break; picked.push(best); }
    return picked.map(c => c.f).sort((a, b) => a - b);
  }

  /* Draws every part seen from one side and keeps the two nearest different parts of each point in the picture. */
  function paint(list, yaw, pitch, box, size) {
    const n = size * size, i1 = new Int16Array(n).fill(-1), i2 = new Int16Array(n).fill(-1), z1 = new Float32Array(n).fill(-1e9), z2 = new Float32Array(n).fill(-1e9), k = size / (box.r * 2), cy = Math.cos(yaw), sy = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
    for (let id = 0; id < list.length; id++) { const v = list[id].v, ix = list[id].part.idx, m = v.length / 3, X = new Float32Array(m), Y = new Float32Array(m), Z = new Float32Array(m);
      for (let i = 0; i < m; i++) { const x = v[i*3] - box.c[0], y = v[i*3+1] - box.c[1], z = v[i*3+2] - box.c[2], a = x * cy - z * sy, d = x * sy + z * cy; X[i] = (a + box.r) * k; Y[i] = (box.r - (y * cp - d * sp)) * k; Z[i] = d * cp + y * sp; }
      for (let t = 0; t < ix.length; t += 3) { const a = ix[t], b = ix[t+1], c = ix[t+2], xa = X[a], ya = Y[a], xb = X[b], yb = Y[b], xc = X[c], yc = Y[c], den = (yb - yc) * (xa - xc) + (xc - xb) * (ya - yc); if (Math.abs(den) < 1e-9) continue;
        const x0 = Math.max(0, Math.ceil(Math.min(xa, xb, xc) - .5)), x1 = Math.min(size - 1, Math.floor(Math.max(xa, xb, xc) - .5)), y0 = Math.max(0, Math.ceil(Math.min(ya, yb, yc) - .5)), y1 = Math.min(size - 1, Math.floor(Math.max(ya, yb, yc) - .5));
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) { const px = x + .5 - xc, py = y + .5 - yc, u = ((yb - yc) * px + (xc - xb) * py) / den, w = ((yc - ya) * px + (xa - xc) * py) / den; if (u < -1e-5 || w < -1e-5 || u + w > 1.00001) continue;
          const z = u * Z[a] + w * Z[b] + (1 - u - w) * Z[c], q = y * size + x;
          if (id === i1[q]) { if (z > z1[q]) z1[q] = z; } else if (z > z1[q]) { i2[q] = i1[q]; z2[q] = z1[q]; i1[q] = id; z1[q] = z; } else if (z > z2[q]) { i2[q] = id; z2[q] = z; } } } }
    return { i1, i2, z1, z2, px: 1 / k };
  }

  /* Where two parts change places in the picture and both go on under the other, they pass through each other. */
  function cutsIn(pic, size, list, near, watch) {
    const { i1, i2, z1, z2, px } = pic, found = new Map(), run = (q, d, a, b) => { let deep = 0, last = z1[q] - z2[q]; for (let n = 0; n < 24; n++, q += d) { if (i1[q] !== a || i2[q] !== b) break; const gap = z1[q] - z2[q]; if (gap - last > px * 6) break; last = gap; deep = Math.max(deep, gap); // a sudden step means the far side of a hollow garment, not a deeper cut
      if (deep > near * 8) break; } return deep; };
    for (let y = 1; y < size - 1; y++) for (let x = 1; x < size - 1; x++) { const q = y * size + x, a = i1[q]; if (a < 0) continue;
      for (const d of [1, size]) { const r = q + d, b = i1[r]; if (b < 0 || b === a || i2[q] !== b || i2[r] !== a || !watch(list[a].part, list[b].part)) continue;
        if (z1[q] - z2[q] > px * 2.5 || z1[r] - z2[r] > px * 2.5) continue; // one simply stands in front of the other
        const deep = Math.min(run(q, -d, a, b), run(r, d, b, a)); if (deep < near) continue;
        const key = a < b ? a + ':' + b : b + ':' + a, f = found.get(key) || { n: 0, deep: 0, x, y }; f.n++; if (deep > f.deep) { f.deep = deep; f.x = x; f.y = y; } found.set(key, f); } }
    // Skin always goes into a sleeve or collar. It is a fault only where a patch of it shows through, closed in by the cloth.
    for (const [key, f] of found) { const [a, b] = key.split(':').map(Number); f.patch = Math.max(patch(pic, size, a, b), patch(pic, size, b, a)); }
    return found;
  }
  function patch({ i1 }, size, a, b) { const seen = new Uint8Array(i1.length); let big = 0; for (let s = 0; s < i1.length; s++) { if (i1[s] !== a || seen[s]) continue; const todo = [s]; seen[s] = 1; let n = 0, rim = 0, own = 0; while (todo.length) { const q = todo.pop(), x = q % size, y = (q - x) / size; n++; for (const r of [x > 0 ? q - 1 : -1, x < size - 1 ? q + 1 : -1, y > 0 ? q - size : -1, y < size - 1 ? q + size : -1]) { if (r < 0) { rim++; continue; } if (i1[r] === a) { if (!seen[r]) { seen[r] = 1; todo.push(r); } } else { rim++; if (i1[r] === b) own++; } } } if (n > 5 && own > rim * .9) big = Math.max(big, n); } return big; }

  /* opts: angles, poses (how many), frames (exact ones instead), size (picture side in points), onProgress */
  async function run(parts, worlds, bones, opts = {}) {
    const use = parts.filter(p => p.idx.length >= 3 && !p.strands && !SKIP.has(p.material)), angles = opts.angles || 12, worn = new Set(parts.filter(p => p.skinned && CLOTH.has(p.material)).flatMap(p => p.skinBones)), frames = opts.frames || poses(worlds, worn.size ? bones.filter(b => worn.has(b.id)) : bones, opts.poses || 10), by = Object.fromEntries(bones.map(b => [b.id, b]));
    const ys = Object.values(worlds[0]).map(m => m[13]), unit = opts.unit || Math.max(.1, Math.max(...ys) - Math.min(...ys)), near = unit * .0018, size = opts.size || 560, pairs = new Map(), sheet = p => p.skinned && CLOTH.has(p.material);
    const watch = (a, b) => (sheet(a) || sheet(b)) && !(a.material === 'flesh' && b.material === 'flesh');
    const around = use.some(sheet) ? use : []; let seen = 0;
    for (const f of around.length ? frames : []) { const w = worlds[f], all = around.map(part => ({ part, v: posed(part, w) })), lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9];
      for (const l of all) if (sheet(l.part)) for (let i = 0; i < l.v.length; i++) { const k = i % 3; if (l.v[i] < lo[k]) lo[k] = l.v[i]; if (l.v[i] > hi[k]) hi[k] = l.v[i]; }
      const c = lo.map((v, k) => (v + hi[k]) / 2), r = Math.hypot(hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]) / 2 * 1.02;
      const list = all.filter(l => { for (let i = 0; i < l.v.length; i += 9) if (Math.hypot(l.v[i]-c[0], l.v[i+1]-c[1], l.v[i+2]-c[2]) < r) return true; return false; });
      for (let a = 0; a < angles; a++) { const yaw = a / angles * Math.PI * 2, pitch = [.10, -.35, .45][a % 3], pic = paint(list, yaw, pitch, { c, r }, size); seen++;
        for (const [key, h] of cutsIn(pic, size, list, near, watch)) { const [i, j] = key.split(':').map(Number), id = list[i].part.id + '|' + list[j].part.id, p = pairs.get(id) || { a: list[i].part, b: list[j].part, deep: 0, cm: 0, by: {} }, cm = h.n * pic.px * 100; if ((list[i].part.material === 'flesh' || list[j].part.material === 'flesh') && !h.patch) continue;
          p.patch = Math.max(p.patch || 0, h.patch * (pic.px * 100) ** 2);
          p.by[f] = Math.max(p.by[f] || 0, h.deep); if (cm * h.deep > p.cm * p.deep) Object.assign(p, { deep: h.deep, cm, frame: f, angle: Math.round(yaw / Math.PI * 180) }); pairs.set(id, p); } }
      opts.onProgress?.(frames.indexOf(f) + 1, frames.length); await new Promise(r => setTimeout(r, 0)); }
    const fine = new Set((opts.fine || []).map(p => [...p].sort().join('|'))), cuts = [], sunk = []; for (const p of pairs.values()) { if (p.cm < unit * .6 || fine.has([p.a.name, p.b.name].sort().join('|'))) continue; const d = frames.map(f => p.by[f] || 0), still = Math.max(...d) - Math.min(...d) < near * 1.6, r = { a: p.a.name, b: p.b.name, ids: [p.a.id, p.b.id], deep: p.deep, cm: p.cm, patch: p.patch || 0, frame: p.frame, angle: p.angle, frames: d.filter(Boolean).length, always: still }; cuts.push(r); if (still) sunk.push(r); } // the same overlap in every pose is a fault too, unless the scene lists the pair under meantToTouch
    cuts.sort((a, b) => b.deep * b.cm - a.deep * a.cm); return { cuts, sunk, balloons: balloons(use.filter(sheet), worlds, bones, by, frames, unit, opts), raised: raised(parts, worlds, bones, opts.fps || 30), frames, angles, pictures: seen };
  }

  /* Cloth lies around each bone at a usual distance. Cloth far beyond that from every bone at once holds air, such as a shirt that hangs like a wing under a raised arm.
     Some parts of a cut always stand off, so mostly air that comes and goes with the pose counts, as area in cm2.
     Air that never leaves counts from four times that area. A garment puffed evenly all over has no usual distance to compare with: look at its picture. */
  function balloons(list, worlds, bones, by, frames, unit, opts) {
    const out = []; for (const p of list) { const own = new Set(p.skinBones || [p.bone]), segs = bones.filter(b => b.parent && by[b.parent] && (own.has(b.id) || own.has(b.parent))).map(b => [b.parent, b.id]).filter(([a, b]) => { const A = worlds[0][a], B = worlds[0][b]; return Math.hypot(A[12]-B[12], A[13]-B[13], A[14]-B[14]) > unit * .03; }); if (segs.length < 2) continue;
      const count = p.pos.length / 3, share = new Float32Array(count), far = unit * (opts.air || .022), rows = [];
      for (const f of frames) { const v = posed(p, worlds[f]), w = worlds[f], near = segs.map(() => []), step = Math.max(1, Math.floor(count / 3000)), all = []; share.fill(0);
        for (let t = 0; t < p.idx.length; t += 3) { const a = p.idx[t]*3, b = p.idx[t+1]*3, c = p.idx[t+2]*3, ux = v[b]-v[a], uy = v[b+1]-v[a+1], uz = v[b+2]-v[a+2], sx = v[c]-v[a], sy = v[c+1]-v[a+1], sz = v[c+2]-v[a+2], l = Math.hypot(uy*sz - uz*sy, uz*sx - ux*sz, ux*sy - uy*sx) / 6e-4; share[a/3] += l; share[b/3] += l; share[c/3] += l; }
        for (let i = 0; i < count; i += step) { const d = segs.map(([a, b]) => { const A = w[a], B = w[b], ex = B[12]-A[12], ey = B[13]-A[13], ez = B[14]-A[14], qx = v[i*3]-A[12], qy = v[i*3+1]-A[13], qz = v[i*3+2]-A[14], l = ex*ex + ey*ey + ez*ez, t = Math.max(0, Math.min(1, (qx*ex + qy*ey + qz*ez) / l)); return Math.hypot(qx - ex*t, qy - ey*t, qz - ez*t); }); let k = 0; for (let s = 1; s < d.length; s++) if (d[s] < d[k]) k = s; near[k].push(d[k]); all.push([d, share[i] * step]); }
        const usual = near.map(a => a.length < 8 ? 0 : a.sort((x, y) => x - y)[Math.floor(a.length * .5)]); let area = 0; for (const [d, cm] of all) if (Math.min(...d.map((x, s) => usual[s] ? x - usual[s] : 1e9)) > far) area += cm; rows.push({ area, frame: f }); }
      out.push({ name: p.name, id: p.id, area: Math.max(...rows.map(r => r.area)) - Math.min(...rows.map(r => r.area)), always: Math.min(...rows.map(r => r.area)), frame: rows.reduce((m, r) => r.area > m.area ? r : m).frame, limit: unit * unit * (opts.bag || 45) * (1 + 2 * (p.loose || 0)) }); }
    return out.map(b => ({ ...b, puffed: b.always > b.limit * 4, bad: b.area > b.limit || b.always > b.limit * 4 })).sort((a, b) => b.area / b.limit - a.area / a.limit); }

  /* A braid, scarf or tassel hangs down at rest. When its end stays above its root for a while, the motion that drives it has gone wrong. */
  function raised(parts, worlds, bones, fps) {
    const kids = {}, by = Object.fromEntries(bones.map(b => [b.id, b])), made = {}, out = []; for (const b of bones) if (b.parent) (kids[b.parent] = kids[b.parent] || []).push(b.id);
    for (const p of parts) for (const b of p.skinned ? p.skinBones : [p.bone]) (made[b] = made[b] || []).push(p);
    const soft = b => made[b] && made[b].every(p => p.strands || p.material === 'hair' || CLOTH.has(p.material));
    for (const b of bones) { if (!soft(b.id) || (b.parent && soft(b.parent) && kids[b.parent].length === 1)) continue; const chain = [b.id]; while ((kids[chain[chain.length - 1]] || []).length === 1) chain.push(kids[chain[chain.length - 1]][0]); if (chain.length < 3 || !chain.every(soft)) continue; let up = b, limb = false; while (up && !limb) { limb = /hand|finger|thumb|wrist/i.test(up.id); up = by[up.parent]; } if (limb) continue; // a gloved finger points where the hand points
      const end = chain[chain.length - 1], drop = w => w[b.id][13] - w[end][13], rest = chain.slice(1).reduce((y, id) => y + by[id].rest[1], 0), long = chain.slice(1).reduce((l, id) => l + Math.hypot(...by[id].rest), 0); if (rest > -long * .7) continue;
      let run = 0, best = 0, at = 0; worlds.forEach((w, f) => { run = drop(w) < 0 ? run + 1 : 0; if (run > best) { best = run; at = f - (run >> 1); } });
      if (best > fps * .15) out.push({ bone: b.id, ids: [made[b.id][0].id], name: made[b.id][0].name, frame: at, time: best / fps }); }
    return out; }

  const lines = r => [...(r.raised || []).map(h => ({ frame: h.frame, angle: 0, ids: h.ids, text: `${h.name} should hang down but points up for ${h.time.toFixed(1)} s, around F${h.frame}.` })), ...r.cuts.map(c => ({ frame: c.frame, angle: c.angle, ids: c.ids, pair: [c.a, c.b], text: `${c.a} and ${c.b} cut through each other where it shows: ${(c.deep * 100).toFixed(1)} cm deep, seen at ${c.angle}° on F${c.frame}${c.always ? ', and the same in every pose. If they belong together, list the pair under meantToTouch' : ''}.` })),
    ...r.balloons.filter(b => b.bad).map(b => ({ frame: b.frame, angle: 0, ids: [b.id], text: b.area > b.limit ? `${b.name} holds air like a balloon: ${Math.round(b.area)} cm² of cloth swings away from the body, most on F${b.frame}.` : `${b.name} is puffed in every pose: ${Math.round(b.always)} cm² of cloth stands off the body, most on F${b.frame}.` }))];

  return { run, poses, paint, cutsIn, raised, lines };
})();
if (typeof module !== 'undefined') module.exports = GDKLookAround;
