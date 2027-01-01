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

  /* Centre of mass and ground contact of one actor on one frame. */
  function stance(parts, world, unit) { let M = 0; const c = [0,0,0], feet = [];
    for (const p of parts) { if (p.free || p.material === 'energy') continue; const b = body(p), w = p.skinned ? null : world[p.bone], v = p.skinned && p.worldPos ? p.worldPos(world) : p.pos, mid = p.skinned ? [0,1,2].map(k => { let s = 0; for (let i = k; i < v.length; i += 3) s += v[i]; return s / (v.length / 3); }) : pt(w, b.mid);
      M += b.mass; for (let k = 0; k < 3; k++) c[k] += mid[k] * b.mass; if (mid[1] - b.size > unit * 0.03) continue;
      const st = Math.max(1, Math.floor(v.length / 3 / 60)); for (let i = 0; i < v.length; i += 3 * st) { const q = pt(w, [v[i], v[i+1], v[i+2]]); if (q[1] < unit * 0.025) feet.push([q[0], q[2]]); } }
    return { mass: M, com: c.map(v => v / (M || 1)), feet }; }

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

    // Balance: the weight must stay over the feet. Ignores short moments, which are steps and leaps.
    const fly = scene.bones.some(b => /wing/i.test(b.id)), tell = new Set();
    for (const g of new Set(solid.map(p => p.group))) { const own = solid.filter(p => p.group === g), st = worlds.map(w => stance(own, w, unit)), k = Math.max(1, Math.round(fps * 0.08)), need = Math.max(3, Math.round(fps * 0.25)); let run = 0, air = 0, far = 0; if (!st[0].feet.length) continue;
      for (let f = k; f <= F - k; f++) { const [a, b, c] = [st[f-k].com, st[f].com, st[f+k].com], acc = i => (c[i] - 2*b[i] + a[i]) / (k*k) * fps * fps; if (!st[f].feet.length) { air++; run = 0; if (!fly && air >= need && acc(1) > -4 && !tell.has('air')) { tell.add('air'); add('WARN', 'hangs_in_air', `${g} hangs in the air at F${f} instead of falling.`, f); } continue; } air = 0;
        if (e.loop && e.inPlace && e.groundSpeed ** 2 > G * b[1]) continue; // above this speed (Froude number 1) no body can walk: it bounds from foot to foot and its momentum carries it
        // A lean is fine while the body speeds up against it, so both the still and the moving reading must be outside.
        const out = Math.min(outside(st[f].feet, b[0], b[2]), outside(st[f].feet, b[0] - b[1] / G * acc(0), b[2] - b[1] / G * acc(2))); far = out > unit * 0.06 ? Math.max(far, out) : 0; run = far ? run + 1 : 0; if (run >= need && !tell.has(g)) { const from = f - run + 1, h = st[from].com[1];
          // A fall on purpose: the body drops, and hands, knees or a back land under it in the time a fall takes. That is caught, not floating.
          const land = Math.min(F, from + Math.ceil(Math.sqrt(2 * h / G) * 1.3 * fps)); let caught = 0; for (let n = f; n <= land && !caught; n++) if (st[n].com[1] < h * 0.9 && st[n].feet.length && outside(st[n].feet, st[n].com[0], st[n].com[2]) <= unit * 0.06) caught = n; if (caught) { run = 0; f = caught; continue; }
          tell.add(g); add('WARN', 'off_balance', `${g} would fall over at F${f}: its weight is ${cm(far)} outside its feet. Move the hips over the feet, step, or widen the stance. Turn on Balance point to see it.`, f); } } }

    // Feet that touch the ground may roll but not skate. On the spot, a standing foot must move back exactly as fast as
    // the character will travel; without that speed the clip cannot be judged, so it is excused.
    const go = (e.inPlace ? e.groundSpeed || 0 : 0) / fps; if (!e.inPlace || go) { const slip = []; const pins = new Set(scene.pinned || []); for (const p of solid) { if (p.skinned || p.free || pins.has(p.bone) || !/foot|toe|ball|paw|hoof|pad|claw|talon|clamp|spike/i.test(p.bone + p.name)) continue; const q = []; const s = Math.max(1, Math.floor(p.pos.length / 3 / 40)); for (let i = 0; i < p.pos.length; i += 3*s) q.push([p.pos[i], p.pos[i+1], p.pos[i+2]]); let run = 0, most = 0, when = 0;
      for (let f = 1; f <= F; f++) { let low = null; for (const v of q) { const a = pt(worlds[f][p.bone], v); if (!low || a[1] < low.a[1]) low = { a, v }; } const b = pt(worlds[f-1][p.bone], low.v); run = low.a[1] < unit * 0.012 && b[1] < unit * 0.012 ? run + len(low.a[0]-b[0], low.a[2]-b[2]+go) : 0; if (run > most) { most = run; when = f; } } if (most > unit * 0.04) slip.push([p, most, when]); }
      slip.sort((a, b) => b[1] - a[1]); if (slip.length) add('WARN', 'foot_slides', `${list(slip.map(s => s[0].name))} skate(s) ${cm(slip[0][1])} while on the ground, by F${slip[0][2]}. ${go ? `Each standing foot must move back at ${e.groundSpeed.toFixed(2)} m/s, the speed the character travels.` : 'Lift the foot, plant it, or mark the clip as On the spot.'}`, slip[0][2], slip.map(s => s[0].id)); }

    // A loop needs the same pose and the same speed on both sides of the join. A limb that also snaps elsewhere, such as
    // a paw leaving the ground, is no hitch.
    const usual = id => { let m = 0; for (let f = 1; f < F; f++) { const a = scene.pose(f - 1)[id], b = scene.pose(f)[id], c = scene.pose(f + 1)[id]; for (const k of ['rx', 'ry', 'rz']) m = Math.max(m, Math.abs(near0(c[k] - b[k]) - near0(b[k] - a[k])) * fps); } return m; };
    if (e.loop && scene.pose) { const a = scene.pose(0), b = scene.pose(F), c = scene.pose(1), d = scene.pose(F - 1), near = v => Math.abs(v - 360 * Math.round(v / 360)); let jump = [0, ''], kick = [0, '']; for (const x of scene.bones) for (const k of ['rx', 'ry', 'rz']) { const j = near((b[x.id][k] || 0) - (a[x.id][k] || 0)), s = Math.abs(near0(c[x.id][k] - a[x.id][k]) - near0(b[x.id][k] - d[x.id][k])) * fps; if (j > jump[0]) jump = [j, x.id]; if (s > kick[0]) kick = [s, x.id]; }
      if (jump[0] > 2) add('WARN', 'loop_jump', `The loop jumps: ${jump[1]} ends ${jump[0].toFixed(0)}° away from where it starts.`, F); else if (kick[0] > 90 && kick[0] > usual(kick[1]) * 1.5) add('WARN', 'loop_jump', `The loop hitches: ${kick[1]} changes speed by ${kick[0].toFixed(0)}° per second at the join.`, F); }
    const sparks = f => (scene.vfx || []).reduce((n, v) => n + (f >= (v.startFrame ?? 0) && f <= (v.endFrame ?? F) ? Math.max(6, Math.min(96, v.rate || 32)) : 0), 0); let many = [0, 0]; for (let f = 0; f <= F; f++) if (sparks(f) > many[0]) many = [sparks(f), f]; if (many[0] > 300) add('NOTE', 'effects_heavy', `About ${many[0]} sparks are alive at F${many[1]}. See-through layers are slow in any engine, so keep the ones that read.`, many[1]);
  }
  const near0 = v => { v = v || 0; return v - 360 * Math.round(v / 360); };

  /* Impact sound settings from what a part is made of and how big it is: bigger is lower and rings longer. */
  function sound(part) { const m = of(part) || MATERIALS.wood, s = Math.max(0.05, body(part).size), k = Math.sqrt(0.3 / s); const rings = m.ring >= 0.15; return { leadMs: 0, gapMs: 0, bodyHz: Math.max(45, Math.min(1400, m.tone * (0.3 / s) ** 0.5)), bellMix: rings ? 0.95 : 0.05, noiseMix: rings ? 0.12 : 0.5, decayMs: Math.max(80, Math.min(2500, m.ring * 1600 / k)), gainDb: -3 }; }
  return { MATERIALS, body, stance, outside, health, stretch, check, sound, of };
})();
if (typeof module !== 'undefined') module.exports = GDKRealWorld;
