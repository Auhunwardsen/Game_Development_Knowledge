/* Real-world properties for Creator Studio: one material per part sets its mass, swing, sound and look,
   and the checks say when those disagree. Also balance, falling, foot contact, loops and mesh health.
   Density: engineeringtoolbox.com/density-solids-d_1265.html (wool, wood and flesh rounded from common tables).
   Ring: metal and glass ring on, wood and rubber die quickly (Klatzky, Pai and Krotkov 2000).
   Strength: golfers put 1.7 to 3.9 kW into a club at the peak (pmc.ncbi.nlm.nih.gov/articles/PMC3899668). */
const GDKRealWorld = (() => {
  'use strict';
  // density kg/m3, ring = seconds to fade by 20 dB for a hand-sized piece, tone = base pitch of a 1 m piece, air = how fast a swing dies, bounce 0..1 (a starting value)
  const MATERIALS = {
    flesh:   { label: 'Flesh, fur', density: 1050, ring: 0.05, tone: 60, air: 0.5, bounce: 0.1, metallic: 0, roughness: 0.6 },
    bone:    { label: 'Bone, horn', density: 1850, ring: 0.06, tone: 320, air: 0.25, bounce: 0.4, metallic: 0, roughness: 0.55 },
    hair:    { label: 'Hair, feather', density: 300, ring: 0.03, tone: 50, air: 0.55, bounce: 0, metallic: 0, roughness: 0.7 },
    wool:    { label: 'Wool, cloth', density: 300, ring: 0.03, tone: 50, air: 0.6, bounce: 0, metallic: 0, roughness: 0.95 },
    leather: { label: 'Leather', density: 860, ring: 0.04, tone: 90, air: 0.45, bounce: 0.1, metallic: 0, roughness: 0.7 },
    wood:    { label: 'Wood', density: 720, ring: 0.08, tone: 260, air: 0.25, bounce: 0.4, metallic: 0, roughness: 0.7 },
    bark:    { label: 'Bark', density: 500, ring: 0.05, tone: 180, air: 0.3, bounce: 0.2, metallic: 0, roughness: 0.9 },
    stone:   { label: 'Stone', density: 2600, ring: 0.07, tone: 420, air: 0.15, bounce: 0.3, metallic: 0, roughness: 0.9 },
    clay:    { label: 'Clay, brick', density: 1900, ring: 0.06, tone: 300, air: 0.2, bounce: 0.2, metallic: 0, roughness: 0.9 },
    glass:   { label: 'Glass, crystal', density: 2500, ring: 0.5, tone: 900, air: 0.12, bounce: 0.5, metallic: 0, roughness: 0.08 },
    ice:     { label: 'Ice', density: 917, ring: 0.2, tone: 700, air: 0.15, bounce: 0.3, metallic: 0, roughness: 0.15 },
    steel:   { label: 'Steel, iron', density: 7820, ring: 0.7, tone: 520, air: 0.12, bounce: 0.5, metallic: 1, roughness: 0.35 },
    bronze:  { label: 'Bronze, brass', density: 8800, ring: 0.9, tone: 380, air: 0.12, bounce: 0.5, metallic: 1, roughness: 0.4 },
    gold:    { label: 'Gold', density: 19290, ring: 0.3, tone: 300, air: 0.12, bounce: 0.2, metallic: 1, roughness: 0.25 },
    energy:  { label: 'Fire, light, magic', density: 0, ring: 0, tone: 0, air: 0.5, bounce: 0, metallic: 0, roughness: 1 }
  };
  const of = p => MATERIALS[p.material] || null, RINGS = ['glass', 'ice', 'steel', 'bronze', 'gold'];
  const len = Math.hypot, G = 9.81, pt = (m, p) => m ? [m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12], m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13], m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]] : p;

  /* Volume, centre and mass in the part's own space. An open mesh has no true volume, so its box is halved instead. */
  function body(p) {
    if (p.body) return p.body; let V = 0; const c = [0,0,0], lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9], q = p.pos;
    for (let i = 0; i < q.length; i += 3) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], q[i+k]); hi[k] = Math.max(hi[k], q[i+k]); }
    const o = lo.map((v, k) => (v + hi[k]) / 2);
    for (let i = 0; i < p.idx.length; i += 3) { const [a, b, d] = [0,1,2].map(j => [0,1,2].map(k => q[p.idx[i+j]*3+k] - o[k])), v = (a[0]*(b[1]*d[2]-b[2]*d[1]) + a[1]*(b[2]*d[0]-b[0]*d[2]) + a[2]*(b[0]*d[1]-b[1]*d[0])) / 6; V += v; for (let k = 0; k < 3; k++) c[k] += v * (a[k]+b[k]+d[k]) / 4; }
    const box = hi.reduce((m, v, k) => m * Math.max(v - lo[k], 1e-4), 1), good = Math.abs(V) > box * 0.02 && Math.abs(V) <= box * 1.001;
    const vol = good ? Math.abs(V) : box / 2, mid = good ? c.map((v, k) => v / V + o[k]) : o, m = of(p);
    return p.body = { volume: vol, mid, size: Math.max(...hi.map((v, k) => v - lo[k])), mass: vol * (m ? m.density : 1000) * (p.solid ?? 1) };
  }

  /* Convex hull of ground contact, and how far a point lies outside it. */
  function outside(pts, x, z) { if (!pts.length) return Infinity; const s = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), turn = (o, a, b) => (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0]);
    const half = l => { const h = []; for (const p of l) { while (h.length > 1 && turn(h.at(-2), h.at(-1), p) <= 0) h.pop(); h.push(p); } h.pop(); return h; }, h = s.length < 3 ? s : half(s).concat(half(s.reverse()));
    let inn = h.length > 2, best = Infinity; for (let i = 0; i < h.length; i++) { const a = h[i], b = h[(i + 1) % h.length]; if (turn(a, b, [x, z]) < 0) inn = false; const dx = b[0]-a[0], dz = b[1]-a[1], t = Math.max(0, Math.min(1, ((x-a[0])*dx + (z-a[1])*dz) / (dx*dx + dz*dz || 1))); best = Math.min(best, len(x - a[0] - t*dx, z - a[1] - t*dz)); }
    return inn ? 0 : best; }

  /* What an actor can stand or sit on besides the floor at zero: upward faces of parts that are not its own body.
     Returns a function of the world: (x, y, z, tol) -> how far the point is above the highest surface at or under it, and whose it is.
     Loose things, light and bending cloth hold nobody. */
  const SIDE = 24, mine = (ps, g) => { const own = ps.filter(p => p.group === g), body = own.filter(p => p.bone || p.skinned); return body.length ? body : own; };
  function supports(parts, g) {
    const own = new Set(mine(parts, g)), list = own.size && (new Set([...own].map(p => p.bone)).size > 1 || [...own].some(p => p.skinned)) ? parts.filter(p => !own.has(p) && !p.skinned && !p.free && p.material !== 'energy' && p.idx.length >= 3) : [], saved = new Map();
    const lay = (p, m) => { const T = []; let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9; for (let i = 0; i < p.idx.length; i += 3) { const [a, b, c] = [0,1,2].map(j => pt(m, [p.pos[p.idx[i+j]*3], p.pos[p.idx[i+j]*3+1], p.pos[p.idx[i+j]*3+2]])), u = [0,1,2].map(k => b[k]-a[k]), v = [0,1,2].map(k => c[k]-a[k]), nx = u[1]*v[2]-u[2]*v[1], ny = u[2]*v[0]-u[0]*v[2], nz = u[0]*v[1]-u[1]*v[0], n = len(nx, ny, nz);
        if (!(n > 1e-12) || ny < 0.7 * n || Math.max(a[1], b[1], c[1]) < 1e-4) continue; T.push([a, b, c, ny]); for (const q of [a, b, c]) { x0 = Math.min(x0, q[0]); x1 = Math.max(x1, q[0]); z0 = Math.min(z0, q[2]); z1 = Math.max(z1, q[2]); } }
      const w = Math.max((x1 - x0) / SIDE, 1e-6), d = Math.max((z1 - z0) / SIDE, 1e-6), at = (v, o, s) => Math.max(0, Math.min(SIDE - 1, Math.floor((v - o) / s))), cell = new Map();
      for (const t of T) { const X = [t[0][0], t[1][0], t[2][0]], Z = [t[0][2], t[1][2], t[2][2]]; for (let i = at(Math.min(...X), x0, w); i <= at(Math.max(...X), x0, w); i++) for (let j = at(Math.min(...Z), z0, d); j <= at(Math.max(...Z), z0, d); j++) { const k = i * SIDE + j; if (!cell.has(k)) cell.set(k, []); cell.get(k).push(t); } }
      return { p, x0, x1, z0, z1, some: T.length, over: (x, z) => { if (x < x0 || x > x1 || z < z0 || z > z1) return []; const out = []; for (const [a, b, c, ny] of cell.get(at(x, x0, w) * SIDE + at(z, z0, d)) || []) { const e1 = ((c[2]-b[2])*(x-b[0]) - (c[0]-b[0])*(z-b[2])) / ny, e2 = ((a[2]-c[2])*(x-c[0]) - (a[0]-c[0])*(z-c[2])) / ny, e0 = 1 - e1 - e2; if (e0 >= -1e-6 && e1 >= -1e-6 && e2 >= -1e-6) out.push(a[1]*e1 + b[1]*e2 + c[1]*e0); } return out; } }; };
    return world => { const now = list.map(p => { const m = p.bone ? world[p.bone] : null, key = m ? m.join() : ''; let s = saved.get(p); if (!s || s.key !== key) { s = { key, ...lay(p, m), moved: !!s }; saved.set(p, s); } else s.moved = false; return s; }).filter(s => s.some);
      const gap = (x, y, z, tol) => { let best = y, on = null; for (const s of now) for (const h of s.over(x, z)) if (h <= y + tol && y - h < best) { best = y - h; on = s; } return { gap: best, on: on && on.p, moved: !!on && on.moved }; }; gap.any = now.length > 0; return gap; }; }

  /* The points of one skin that belong to each foot, about 120 a foot. Feet are told apart by the side in the bone name. */
  function skinFeet(p, foot, pins) { const all = new Map(), n = p.pos.length / 3; for (let i = 0; i < n; i++) { const b = p.lead(i); if (!b || !foot.test(b) || pins.has(b)) continue; const k = (/_((?:(?:f|h|fl|hl|fr|hr|front|fore|hind|rear)_)?[LR]\d?)$/.exec(b) || [0, b])[1]; if (!all.has(k)) all.set(k, []); all.get(k).push(i); }
    for (const [k, v] of all) { const st = Math.max(1, Math.floor(v.length / 120)); all.set(k, v.filter((_, i) => i % st === 0)); } return all; }

  /* Centre of mass and contact of one actor on one frame. floor: what supports() gave for this world, if anything.
     over: the nearest thing under the actor that it does not quite touch. */
  function stance(parts, world, unit, floor) { let M = 0, over = null; const c = [0,0,0], feet = [], more = floor && floor.any, near = unit * 0.025;
    for (const p of parts) { if (p.free || p.material === 'energy') continue; const b = body(p), w = p.skinned ? null : world[p.bone], v = p.skinned && p.worldPos ? p.worldPos(world) : p.pos, mid = p.skinned ? [0,1,2].map(k => { let s = 0; for (let i = k; i < v.length; i += 3) s += v[i]; return s / (v.length / 3); }) : pt(w, b.mid);
      M += b.mass; for (let k = 0; k < 3; k++) c[k] += mid[k] * b.mass;
      const touch = q => { if (q[1] < near) { feet.push([q[0], q[2]]); return; } if (!more) return; const g = floor(q[0], q[1], q[2], unit * 0.04); if (!g.on) return; if (g.gap < near) feet.push([q[0], q[2]]); else if (g.gap < unit * 0.2 && (!over || g.gap < over.gap)) over = { gap: g.gap, name: g.on.name }; };
      if (!more && mid[1] - b.size > unit * 0.03) continue;
      // One skin for a whole body needs many more points than a single shoe.
      const st = Math.max(1, Math.floor(v.length / 3 / (p.skinned ? 3000 : 60))); for (let i = 0; i < v.length; i += 3 * st) touch(pt(w, [v[i], v[i+1], v[i+2]]));
      if (more) { const n = p.idx.length / 3, jump = Math.max(1, Math.floor(n / 60)); for (let t = 0; t < n; t += jump) { const q = [0,1,2].map(k => (v[p.idx[t*3]*3+k] + v[p.idx[t*3+1]*3+k] + v[p.idx[t*3+2]*3+k]) / 3), a = pt(w, q); if (a[1] >= near) touch(a); } } }
    return { mass: M, com: c.map(v => v / (M || 1)), feet, over }; }

  function health(p) { // welded by position, because a seam splits points that belong together
    const at = new Map(), id = [], q = p.pos, e = new Map(); let lo = 1e9, hi = -1e9; for (const v of q) { lo = Math.min(lo, v); hi = Math.max(hi, v); } const s = Math.max(hi - lo, 1e-6) * 2e-5;
    for (let i = 0; i < q.length; i += 3) { const k = `${Math.round(q[i]/s)},${Math.round(q[i+1]/s)},${Math.round(q[i+2]/s)}`; if (!at.has(k)) at.set(k, at.size); id.push(at.get(k)); }
    let flat = 0, V = 0; const o = [q[0], q[1], q[2]];
    for (let i = 0; i < p.idx.length; i += 3) { const [a, b, c] = [id[p.idx[i]], id[p.idx[i+1]], id[p.idx[i+2]]]; if (a === b || b === c || a === c) { flat++; continue; }
      const [A, B, D] = [0,1,2].map(j => [0,1,2].map(k => q[p.idx[i+j]*3+k] - o[k])); V += A[0]*(B[1]*D[2]-B[2]*D[1]) + A[1]*(B[2]*D[0]-B[0]*D[2]) + A[2]*(B[0]*D[1]-B[1]*D[0]);
      for (const [x, y] of [[a, b], [b, c], [c, a]]) { const k = x < y ? x + '_' + y : y + '_' + x, r = e.get(k) || [0, 0]; r[x < y ? 0 : 1]++; e.set(k, r); } }
    let open = 0, mixed = 0, many = 0; for (const [a, b] of e.values()) { if (a + b === 1) open++; else if (a + b > 2) many++; else if (a !== b) mixed++; }
    return { open, mixed, many, flat, inside: open < e.size * 0.1 && !mixed && V < 0 }; }

  function stretch(p) { if (!p.uv || p.uv.length < p.pos.length / 3 * 2) return null; let all = 0, bad = 0, du = 0; const q = p.pos, t = p.uv;
    for (let i = 0; i < p.idx.length; i += 3) { const [a, b, c] = [p.idx[i], p.idx[i+1], p.idx[i+2]], E = [0,1,2].map(k => q[b*3+k] - q[a*3+k]), H = [0,1,2].map(k => q[c*3+k] - q[a*3+k]), u1 = t[b*2]-t[a*2], v1 = t[b*2+1]-t[a*2+1], u2 = t[c*2]-t[a*2], v2 = t[c*2+1]-t[a*2+1], r = u1*v2 - u2*v1;
      const area = len(E[1]*H[2]-E[2]*H[1], E[2]*H[0]-E[0]*H[2], E[0]*H[1]-E[1]*H[0]) / 2; if (area < 1e-10) continue; all += area; du += Math.abs(r) / 2; if (Math.abs(r) < 1e-9) { bad += area; continue; }
      const S = E.map((v, k) => (v*v2 - H[k]*v1) / r), T = E.map((v, k) => (H[k]*u1 - v*u2) / r), a2 = S.reduce((m, v) => m + v*v, 0), c2 = T.reduce((m, v) => m + v*v, 0), ab = S.reduce((m, v, k) => m + v*T[k], 0), d = Math.sqrt(Math.max(0, (a2-c2)**2 / 4 + ab*ab)), big = (a2+c2)/2 + d, small = Math.max((a2+c2)/2 - d, 1e-12); if (Math.sqrt(big / small) > 4) bad += area; }
    return all ? { share: bad / all, density: Math.sqrt(du / all) } : null; }

  function check(scene, worlds, add, unit) {
    const F = worlds.length - 1, fps = scene.fps, e = scene.events || {}, list = a => a.slice(0, 3).join(', ') + (a.length > 3 ? ` and ${a.length - 3} more` : ''), cm = v => (v * 100).toFixed(1) + ' cm', solid = scene.parts.filter(p => p.idx.length >= 3);

    // Mesh health.
    const H = solid.map(p => [p, health(p)]), bad = H.filter(([, h]) => h.inside || h.mixed || h.many), open = H.filter(([, h]) => h.open), flat = H.filter(([p, h]) => h.flat > p.idx.length / 3 * 0.25);
    if (bad.length) add('WARN', 'mesh_faces', `${list(bad.map(x => x[0].name))}: some faces point inward or share a broken edge. They will look black or see-through in the engine. Recalculate the normals or rebuild the part.`, null, bad.map(x => x[0].id));
    if (open.length) add('NOTE', 'mesh_open', `${list(open.map(x => x[0].name))}: the surface has open edges. Fine for cloth and cards, not for a solid.`, null, open.map(x => x[0].id));
    if (flat.length) add('NOTE', 'mesh_flat', `${list(flat.map(x => x[0].name))}: over a quarter of the triangles have no area.`, null, flat.map(x => x[0].id));
    const uv = solid.filter(p => p.texSlot >= 0).map(p => [p, stretch(p)]), pulled = uv.filter(([, s]) => s && s.share > 0.4); if (pulled.length) add('NOTE', 'uv_stretch', `${list(pulled.map(x => x[0].name))}: the texture is stretched over much of the surface. Look with UV checker.`, null, pulled.map(x => x[0].id));

    // One material, one look.
    if (solid.length && !solid.some(of)) add('NOTE', 'no_material', 'No part says what it is made of, so weight, falling and sound were not compared. Set Made of under Material in Scene Builder.', null);
    const look = solid.filter(p => of(p) && p.material !== 'energy' && Math.abs((p.metallic ?? 0.2) - of(p).metallic) > 0.6);
    if (look.length) add('WARN', 'look_mismatch', `${list(look.map(p => `${p.name} (${of(p).label})`))}: the metal setting does not fit the material.`, null, look.map(p => p.id));
    if (F < 2) return;

    // One material, one sound: how long the sound rings against what the part is made of.
    const wrong = []; for (const c of scene.audioCues || []) { if (c.sound === 'material' || !scene.cueRing) continue; const own = solid.filter(p => p.bone === c.bone && of(p)).sort((a, b) => body(b).mass - body(a).mass)[0]; if (!own || own.material === 'energy') continue; const r = scene.cueRing(c), ring = RINGS.includes(own.material);
      if (ring ? r < 0.06 : r > 0.4) wrong.push([c, own, ring]); }
    if (wrong.length) add('WARN', 'sound_mismatch', `The sound at F${wrong[0][0].frame} ${wrong[0][2] ? 'dies at once, but' : 'rings on, but'} ${wrong[0][1].name} is ${of(wrong[0][1]).label.toLowerCase()}. Use "Material of the part" or a matching recording.`, wrong[0][0].frame);

    // Strength: power needed to speed up a held weight, scaled from human golfers by body mass.
    const top = Math.max(...Object.values(scene.rest()).map(m => m[13])), limit = 4000 * Math.max(0.05, top / 1.7) ** 3 * (e.strength || 1), heavy = {}, step = Math.max(1, Math.round(fps * 0.03)); for (const p of solid) if (of(p) && !p.free && !p.skinned && p.material !== 'flesh' && /weapon|hand|prop|held|bow|shield|offhand|watch/i.test(p.bone)) (heavy[p.bone] = heavy[p.bone] || []).push(p);
    let worst = null; for (const [bone, ps] of Object.entries(heavy)) { const E = worlds.map((w, f) => ps.reduce((s, p) => { if (!f) return 0; const b = body(p), a = pt(w[bone], b.mid), q = pt(worlds[f-1][bone], b.mid); return s + 0.5 * b.mass * ((a[0]-q[0])**2 + (a[1]-q[1])**2 + (a[2]-q[2])**2) * fps * fps; }, 0)); for (let f = step; f <= F; f++) { const W = (E[f] - E[f-step]) / step * fps; if (!worst || W > worst.W) worst = { W, f, bone, kg: ps.reduce((s, p) => s + body(p).mass, 0) }; } }
    if (worst && worst.W > limit) add('WARN', 'weightless', `The ${worst.kg.toFixed(1)} kg held by ${worst.bone} speeds up as if it weighed nothing at F${worst.f} (${(worst.W / 1000).toFixed(1)} kW; a strong body of this size gives about ${(limit / 1000).toFixed(1)}). Take longer to swing it, make it hollow, or raise Strength.`, worst.f);

    // Falling: a part in free flight gains 9.81 m/s every second, whatever its size.
    for (const p of solid) { if (!p.free || p.skinned || !of(p) || p.material === 'energy') continue; const y = worlds.map(w => pt(w[p.bone], body(p).mid)), k = Math.max(1, Math.round(fps * 0.05)), a = []; for (let f = k; f <= F - k; f++) { const v = len(y[f+k][0]-y[f-k][0], y[f+k][1]-y[f-k][1], y[f+k][2]-y[f-k][2]) / (2*k) * fps; if (v > 0.6 && y[f][1] > body(p).size) a.push([(y[f+k][1] - 2*y[f][1] + y[f-k][1]) / (k*k) * fps * fps, f]); }
      if (a.length < fps * 0.1) continue; const m = a.map(x => x[0]).sort((x, z) => x - z)[Math.floor(a.length / 2)]; if (Math.abs(m + G) > 5) { add('WARN', 'wrong_fall', `${p.name} falls at ${(-m).toFixed(1)} m/s² from F${a[0][1]}; real gravity is 9.8. Check the scale and timing of the flight.`, a[0][1], [p.id]); break; } }

    // A body made as one skin: its soles are noted while the balance is measured, so the skin is bent once per frame, not twice.
    const soles = new Map(), FEET = /foot|toe|ball|paw|hoof|pad|claw|talon|clamp|spike/i; for (let n = 0; n < solid.length; n++) { const p = solid[n]; if (!p.skinned || !p.lead || p.free || !p.worldPos) continue; const ids = [...skinFeet(p, FEET, new Set()).values()].flat(); if (!ids.length) continue;
      const kept = Array(F + 1), frame = new Map(worlds.map((w, f) => [w, f])), note = v => new Map(ids.map(i => [i, [v[i*3], v[i*3+1], v[i*3+2]]])), q = { ...p, worldPos: w => { const v = p.worldPos(w), f = frame.get(w); if (f !== undefined) kept[f] = note(v); return v; } }; solid[n] = q;
      soles.set(q, f => kept[f] || (kept[f] = note(p.worldPos(worlds[f])))); }

    // Balance: the weight must stay over the feet. Ignores short moments, which are steps and leaps.
    const fly = scene.bones.some(b => /wing/i.test(b.id)), tell = new Set();
    for (const g of new Set(solid.map(p => p.group))) { const own = mine(solid, g), under = supports(solid, g), st = worlds.map(w => stance(own, w, unit, under(w))), k = Math.max(1, Math.round(fps * 0.08)), need = Math.max(3, Math.round(fps * 0.25)); let run = 0, air = 0, far = 0; if (!st[0].feet.length) continue;
      for (let f = k; f <= F - k; f++) { const [a, b, c] = [st[f-k].com, st[f].com, st[f+k].com], acc = i => (c[i] - 2*b[i] + a[i]) / (k*k) * fps * fps; if (!st[f].feet.length) { air++; run = 0; if (!fly && air >= need && acc(1) > -4 && !tell.has('air')) { tell.add('air'); add('WARN', 'hangs_in_air', `${g} hangs in the air at F${f} instead of falling.`, f); } continue; } air = 0;
        if (e.loop && e.inPlace && e.groundSpeed ** 2 > G * b[1]) continue; // above this speed (Froude number 1) no body can walk: it bounds from foot to foot and its momentum carries it
        // A lean is fine while the body speeds up against it, so both the still and the moving reading must be outside.
        const out = Math.min(outside(st[f].feet, b[0], b[2]), outside(st[f].feet, b[0] - b[1] / G * acc(0), b[2] - b[1] / G * acc(2))); far = out > unit * 0.06 ? Math.max(far, out) : 0; run = far ? run + 1 : 0; if (run >= need && !tell.has(g)) { const from = f - run + 1, h = st[from].com[1];
          // A fall on purpose: the body drops, and hands, knees or a back land under it in the time a fall takes. That is caught, not floating.
          const land = Math.min(F, from + Math.ceil(Math.sqrt(2 * h / G) * 1.3 * fps)); let caught = 0; for (let n = f; n <= land && !caught; n++) if (st[n].com[1] < h * 0.9 && st[n].feet.length && outside(st[n].feet, st[n].com[0], st[n].com[2]) <= unit * 0.06) caught = n; if (caught) { run = 0; f = caught; continue; }
          tell.add(g); add('WARN', 'off_balance', `${g} would fall over at F${f}: its weight is ${cm(far)} outside what it stands or sits on. ${st[f].over ? `It hovers ${cm(st[f].over.gap)} above ${st[f].over.name} without touching it. ` : ''}Move the hips over the feet or the seat, step, or widen the stance. Turn on Balance point to see it.`, f); } } }

    // Feet that touch the ground may roll but not skate. On the spot, a standing foot must move back exactly as fast as
    // the character will travel; without that speed the clip cannot be judged, so it is excused.
    const go = (e.inPlace ? e.groundSpeed || 0 : 0) / fps; if (!e.inPlace || go) { const slip = [], pins = new Set(scene.pinned || []), FOOT = /foot|toe|ball|paw|hoof|pad|claw|talon|clamp|spike/i, unders = new Map();
      const under = (g, f) => { if (!unders.has(g)) { const s = supports(solid, g); unders.set(g, worlds.map(w => s(w))); } return unders.get(g)[f]; };
      for (const p of solid) { if (p.free || (!p.skinned && (pins.has(p.bone) || !FOOT.test(p.bone + p.name)))) continue; const tracks = [];
        if (!p.skinned) { const q = [], s = Math.max(1, Math.floor(p.pos.length / 3 / 40)); for (let i = 0; i < p.pos.length; i += 3*s) q.push([p.pos[i], p.pos[i+1], p.pos[i+2]]); tracks.push({ name: p.name, at: f => q.map(v => pt(worlds[f][p.bone], v)) }); }
        else if (p.lead) for (const [side, ids] of skinFeet(p, FOOT, pins)) tracks.push({ name: `${p.name} (${side})`, at: f => { const v = soles.get(p)(f); return ids.map(i => v.get(i)); } });
        for (const t of tracks) { let run = 0, most = 0, when = 0, was = t.at(0);
          for (let f = 1; f <= F; f++) { const now = t.at(f), up = under(p.group, f), old = under(p.group, f - 1), gap = (u, a) => u.any ? u(a[0], a[1], a[2], unit * 0.04) : { gap: a[1] }; let low = null; now.forEach((a, i) => { const g = gap(up, a); if (!low || g.gap < low.g.gap) low = { g, i }; });
            const a = now[low.i], b = was[low.i]; run = low.g.gap < unit * 0.012 && !low.g.moved && gap(old, b).gap < unit * 0.012 ? run + len(a[0]-b[0], a[2]-b[2]+go) : 0; if (run > most) { most = run; when = f; } was = now; }
          if (most > unit * 0.04) slip.push([{ id: p.id, name: t.name }, most, when]); } }
      slip.sort((a, b) => b[1] - a[1]); if (slip.length) add('WARN', 'foot_slides', `${list(slip.map(s => s[0].name))} skate(s) ${cm(slip[0][1])} while on the ground, by F${slip[0][2]}. ${go ? `Each standing foot must move back at ${e.groundSpeed.toFixed(2)} m/s, the speed the character travels.` : 'Lift the foot, plant it, or mark the clip as On the spot.'}`, slip[0][2], slip.map(s => s[0].id)); }

    // A loop needs the same pose and the same speed on both sides of the join. A limb that also snaps elsewhere, such as
    // a paw leaving the ground, is no hitch.
    const usual = id => { let m = 0; for (let f = 1; f < F; f++) { const a = scene.pose(f - 1)[id], b = scene.pose(f)[id], c = scene.pose(f + 1)[id]; for (const k of ['rx', 'ry', 'rz']) m = Math.max(m, Math.abs(near0(c[k] - b[k]) - near0(b[k] - a[k])) * fps); } return m; };
    if (e.loop && scene.pose) { const a = scene.pose(0), b = scene.pose(F), c = scene.pose(1), d = scene.pose(F - 1), near = v => Math.abs(v - 360 * Math.round(v / 360)); let jump = [0, ''], kick = [0, '']; for (const x of scene.bones) for (const k of ['rx', 'ry', 'rz']) { const j = near((b[x.id][k] || 0) - (a[x.id][k] || 0)), s = Math.abs(near0(c[x.id][k] - a[x.id][k]) - near0(b[x.id][k] - d[x.id][k])) * fps; if (j > jump[0]) jump = [j, x.id]; if (s > kick[0]) kick = [s, x.id]; }
      if (jump[0] > 2) add('WARN', 'loop_jump', `The loop jumps: ${jump[1]} ends ${jump[0].toFixed(0)}° away from where it starts.`, F); else if (kick[0] > 90 && kick[0] > usual(kick[1]) * 1.5) add('WARN', 'loop_jump', `The loop hitches: ${kick[1]} changes speed by ${kick[0].toFixed(0)}° per second at the join.`, F); }
    const sparks = f => (scene.vfx || []).reduce((n, v) => n + (f >= (v.startFrame ?? 0) && f <= (v.endFrame ?? F) ? Math.max(6, Math.min(96, v.rate || 32)) : 0), 0); let many = [0, 0]; for (let f = 0; f <= F; f++) if (sparks(f) > many[0]) many = [sparks(f), f]; if (many[0] > 300) add('NOTE', 'effects_heavy', `About ${many[0]} sparks are alive at F${many[1]}. See-through layers are slow in any engine, so keep the ones that read.`, many[1]);
  }
  const near0 = v => { v = v || 0; return v - 360 * Math.round(v / 360); };

  /* The voice of a hit on a 0.3 m piece, as [Hz, dB, ms to fade by 20 dB]: modes are tones, noise is bands about an octave and a half wide.
     Flesh, wood, stone and steel are set from real hits measured band by band (CC0 clips on freesound.org: flesh 321810, 223965 to 223967, 399183;
     wood 319226, 547414, 676730, 679772; stone 179360, 179365, 328926, 350750, 513694, 858891; steel 270588, 270589, 321889, 434339, 554012).
     The others are starting values from modal tables. */
  const VOICE = {
    flesh:   { modes: [[97, 0, 75], [122, -3, 65], [192, -5, 50], [330, -11, 35]],
      noise: [[500, -4, 28], [1000, -4, 24], [2000, -6, 26], [4000, -7, 22], [8000, -12, 18]] },
    leather: { modes: [[120, 0, 55], [180, -5, 37]],
      noise: [[652, -8, 16]] },
    hair:    { modes: [[60, -1, 30]],
      noise: [[367, -4, 35]] },
    wool:    { modes: [[60, -1, 30]],
      noise: [[265, -4, 35]] },
    wood:    { modes: [[150, -8, 45], [230, 0, 45], [252, -4, 40], [361, -2, 38], [423, -3, 36], [654, 0, 30], [739, -4, 28], [1043, -5, 26], [1277, -9, 22], [1680, -10, 18]],
      noise: [[110, -4, 25], [600, -6, 20], [1500, -2, 15], [3200, -12, 12], [6500, -20, 10]] },
    bone:    { modes: [[750, 0, 45], [1929, -5, 17], [3483, -10, 10]],
      noise: [[2324, -16, 4]] },
    stone:   { modes: [[182, -7, 30], [310, -9, 26], [586, -4, 20], [720, -3, 20], [871, 0, 18], [1015, -2, 16], [1352, 0, 15], [1576, -2, 14], [1740, -4, 13], [2000, -3, 12], [2303, -6, 11], [2911, -9, 10]],
      noise: [[250, -9, 22], [1100, -3, 14], [2100, 0, 12], [4000, 0, 12], [7500, -7, 11]] },
    clay:    { modes: [[620, 0, 32], [911, -4, 22], [1308, -7, 15], [1593, -9, 12]],
      noise: [[1715, -8, 22]] },
    glass:   { modes: [[1500, 0, 500], [3480, -4, 216], [6375, -7, 118], [9945, -10, 75], [14070, -14, 53]],
      noise: [[6928, -22, 4]] },
    ice:     { modes: [[1100, 0, 200], [2552, -4, 86], [4675, -8, 47], [7293, -11, 30]],
      noise: [[4743, -10, 12]] },
    steel:   { modes: [[240, -10, 25], [620, -14, 60], [1961, -6, 520], [2588, -9, 260], [2962, -3, 220], [3312, 0, 190], [3330, -4, 600], [3871, -4, 160], [4590, -2, 260], [5163, -8, 130], [5965, -5, 110], [6867, -9, 100], [8480, -14, 80]],
      noise: [[200, -8, 20], [900, -6, 25], [3500, -4, 10], [8000, -6, 12]] },
    bronze:  { modes: [[430, 0, 900], [771, -4, 502], [1084, -7, 357], [1286, -9, 301], [1628, -10, 238], [1965, -12, 197], [2613, -13, 148]],
      noise: [[3742, -26, 4]] },
    gold:    { modes: [[380, 0, 300], [1047, -5, 109], [2061, -9, 55]],
      noise: [[2000, -22, 4]] }
  };

  /* One hit on a part as samples. Bigger parts are lower and ring longer. Each take is a little different, as real repeats are. */
  function hit(part, sr, gainDb = -3, take = 0) {
    const v = VOICE[part.material] || VOICE.wood, big = Math.sqrt(Math.max(0.05, body(part).size) / 0.3), two = 2 * Math.PI, amp = d => 10 ** (d / 20), top = sr * 0.45;
    let seed = 1337 + 7919 * Math.abs(Math.round(take)); const rnd = () => (seed = (seed * 16807) % 2147483647) / 1073741823.5 - 1; for (let i = 0; i < 9; i++) rnd();
    const modes = v.modes.map(([f, d, ms], i) => ({ f: Math.max(36, f / big * (1 + 0.008 * rnd())), a: amp(d + 1.5 * rnd()) * (i % 2 ? -1 : 1), t: ms * big / 2303 })).filter(q => q.f < top);
    const bands = v.noise.map(([f, d, ms]) => ({ f: f / big, a: amp(d + rnd()), t: ms * Math.max(0.7, big) / 2303 })).filter(q => q.f < top);
    const n = Math.ceil(Math.min(3, Math.max(0.09, 8 * Math.max(...modes.concat(bands).map(q => q.t)))) * sr), x = new Float32Array(n), rise = 0.0004 + 0.05 / Math.max(...modes.map(q => q.f)); let peak = 0;
    for (const q of modes) for (let i = 0; i < n; i++) x[i] += q.a * Math.sin(two * q.f * i / sr) * Math.exp(-i / sr / q.t);
    for (const q of bands) { const w = two * q.f / sr, al = Math.sin(w) / 1.8, c = Math.cos(w), g = new Float32Array(n); let x1 = 0, x2 = 0, y1 = 0, y2 = 0, m = 0; // a band-pass filter over white noise
      for (let i = 0; i < n; i++) { const u = rnd(), y = (al * (u - x2) + 2 * c * y1 - (1 - al) * y2) / (1 + al); x2 = x1; x1 = u; y2 = y1; y1 = y; g[i] = y; m += y * y; }
      m = Math.sqrt(2 * m / n) || 1; for (let i = 0; i < n; i++) x[i] += q.a * g[i] / m * Math.exp(-i / sr / q.t); }
    for (let i = 0; i < n; i++) { const t = i / sr; x[i] *= (t < rise ? 0.5 - 0.5 * Math.cos(Math.PI * t / rise) : 1) * Math.min(1, (n - 1 - i) / (0.008 * sr)); peak = Math.max(peak, Math.abs(x[i])); }
    const k = 0.85 / (peak || 1) * Math.min(1, amp(gainDb + 3)); for (let i = 0; i < n; i++) x[i] *= k; return { sr, samples: x, peak: peak * k };
  }

  return { MATERIALS, body, stance, supports, mine, outside, health, stretch, check, hit, of };
})();
if (typeof module !== 'undefined') module.exports = GDKRealWorld;
