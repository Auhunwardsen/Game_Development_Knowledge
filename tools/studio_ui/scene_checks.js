/* Scene checks for Creator Studio: loose parts, clipping, joints, motion, contact and cues.
   Pure geometry on any rig or prop; nothing here is tuned to one character.
   scene = { fps, totalFrames, interp, bones, events, keyframes, parts, audioCues, vfx, hasCustomAudio,
             pinned:[boneId], world(frame) -> {boneId: mat4 column-major}, rest() -> same, skinned(part, world) -> Float32Array }
   part  = { id, name, bone, group, free, skinned, pos:Float32Array (bone space), idx } */
const GDKSceneChecks = (() => {
  'use strict';
  const Real = typeof GDKRealWorld !== 'undefined' ? GDKRealWorld : require('./real_world.js');
  const Feel = typeof GDKMotionFeel !== 'undefined' ? GDKMotionFeel : require('./motion_feel.js');
  const DEG = 180 / Math.PI;
  const ID = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];
  const len = a => Math.hypot(a[0], a[1], a[2]);
  const dot = (a, b) => a[0]*b[0] + a[1]*b[1] + a[2]*b[2];
  const pt = (m, x, y, z) => [m[0]*x+m[4]*y+m[8]*z+m[12], m[1]*x+m[5]*y+m[9]*z+m[13], m[2]*x+m[6]*y+m[10]*z+m[14]];
  const inv = (m, p) => { const x=p[0]-m[12], y=p[1]-m[13], z=p[2]-m[14];
    return [m[0]*x+m[1]*y+m[2]*z, m[4]*x+m[5]*y+m[6]*z, m[8]*x+m[9]*y+m[10]*z]; };
  const dirInv = (m, d) => [m[0]*d[0]+m[1]*d[1]+m[2]*d[2], m[4]*d[0]+m[5]*d[1]+m[6]*d[2], m[8]*d[0]+m[9]*d[1]+m[10]*d[2]];
  // Rotation of child c seen from parent p, as rows.
  const relRot = (p, c) => [0,1,2].map(r => [0,1,2].map(k => p[r*4]*c[k*4] + p[r*4+1]*c[k*4+1] + p[r*4+2]*c[k*4+2]));
  const rotAngle = (A, B) => { let t = 0; for (let i=0;i<3;i++) for (let j=0;j<3;j++) t += A[i][j]*B[i][j];
    return Math.acos(Math.max(-1, Math.min(1, (t - 1) / 2))) * DEG; };
  const rotVec = (A, B) => { // axis * sin(angle) of B * A^T
    const M = [0,1,2].map(r => [0,1,2].map(c => B[r][0]*A[c][0] + B[r][1]*A[c][1] + B[r][2]*A[c][2]));
    return [M[2][1]-M[1][2], M[0][2]-M[2][0], M[1][0]-M[0][1]]; };

  function triDist2(p, a, b, c) { // closest point on triangle (Ericson)
    const s=(u,v)=>[u[0]-v[0],u[1]-v[1],u[2]-v[2]], ab=s(b,a), ac=s(c,a), ap=s(p,a);
    const d2=q=>{const e=s(p,q);return dot(e,e);}, at=(o,d,t)=>[o[0]+d[0]*t,o[1]+d[1]*t,o[2]+d[2]*t];
    const d1=dot(ab,ap), dd2=dot(ac,ap); if (d1<=0&&dd2<=0) return d2(a);
    const bp=s(p,b), d3=dot(ab,bp), d4=dot(ac,bp); if (d3>=0&&d4<=d3) return d2(b);
    const vc=d1*d4-d3*dd2; if (vc<=0&&d1>=0&&d3<=0) return d2(at(a,ab,d1/((d1-d3)||1)));
    const cp=s(p,c), d5=dot(ab,cp), d6=dot(ac,cp); if (d6>=0&&d5<=d6) return d2(c);
    const vb=d5*dd2-d1*d6; if (vb<=0&&dd2>=0&&d6<=0) return d2(at(a,ac,dd2/((dd2-d6)||1)));
    const va=d3*d6-d5*d4; if (va<=0&&d4-d3>=0&&d5-d6>=0) return d2(at(b,s(c,b),(d4-d3)/(((d4-d3)+(d5-d6))||1)));
    const k=1/((va+vb+vc)||1); return d2([a[0]+ab[0]*vb*k+ac[0]*vc*k,a[1]+ab[1]*vb*k+ac[1]*vc*k,a[2]+ab[2]*vb*k+ac[2]*vc*k]);
  }

  // Shape = one mesh in one space, with surface samples and a grid of nearby triangles.
  function shape(pos, idx, unit) {
    const P = i => [pos[i*3], pos[i*3+1], pos[i*3+2]], tris = [], mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
    let area = 0;
    for (let i = 0; i + 2 < idx.length; i += 3) {
      const t = [P(idx[i]), P(idx[i+1]), P(idx[i+2])], u=[0,1,2].map(k=>t[1][k]-t[0][k]), v=[0,1,2].map(k=>t[2][k]-t[0][k]);
      const ar = Math.hypot(u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]) / 2;
      if (!(ar > 1e-12)) continue;
      t.area = ar; area += ar; tris.push(t);
      for (const q of t) for (let k=0;k<3;k++) { mn[k]=Math.min(mn[k],q[k]); mx[k]=Math.max(mx[k],q[k]); }
    }
    const gap = Math.max(Math.sqrt(area / 500), unit * 0.003), samples = [];
    for (const t of tris) { const n = Math.min(40, Math.max(1, Math.ceil(Math.sqrt(t.area * 2) / gap)));
      for (let a = 0; a < n; a++) for (let b = 0; a + b < n; b++) { const u=(a+1/3)/n, v=(b+1/3)/n;
        samples.push([0,1,2].map(k => t[0][k] + (t[1][k]-t[0][k])*u + (t[2][k]-t[0][k])*v)); } }
    const size = Math.max(mx[0]-mn[0], mx[1]-mn[1], mx[2]-mn[2], 1e-6);
    const near = Math.min(unit * 0.006, size * 0.15) + gap * 0.5;
    return { tris, samples, mn, mx, size, near, cell: Math.max(near * 2, size / 24), grid: null, cols: null };
  }
  const cellKey = (x, y, z) => (x + 512) * 1048576 + (y + 512) * 1024 + (z + 512); // parts span at most ~24 cells an axis
  function grid(s) {
    if (s.grid) return s.grid;
    const g = new Map(), c = s.cell, o = s.mn;
    s.tris.forEach((t, n) => { const lo=[0,1,2].map(k=>Math.floor((Math.min(t[0][k],t[1][k],t[2][k])-o[k])/c)-1), hi=[0,1,2].map(k=>Math.floor((Math.max(t[0][k],t[1][k],t[2][k])-o[k])/c)+1);
      for (let x=lo[0];x<=hi[0];x++) for (let y=lo[1];y<=hi[1];y++) for (let z=lo[2];z<=hi[2];z++) { const key=cellKey(x,y,z); let l=g.get(key); if(!l) g.set(key,l=[]); l.push(n); } });
    return s.grid = g;
  }
  function within(s, p, r) {
    for (let k=0;k<3;k++) if (p[k] < s.mn[k]-r || p[k] > s.mx[k]+r) return false;
    const c = s.cell, l = grid(s).get(cellKey(Math.floor((p[0]-s.mn[0])/c), Math.floor((p[1]-s.mn[1])/c), Math.floor((p[2]-s.mn[2])/c))); if (!l) return false;
    for (const n of l) { const t = s.tris[n]; if (triDist2(p, t[0], t[1], t[2]) <= r*r) return true; }
    return false;
  }
  function columns(s) { // triangles by (y, z) cell, for a straight line along x
    if (s.cols) return s.cols;
    const g = new Map(), c = s.size / 24, o = s.mn;
    s.tris.forEach((t, n) => { for (let y=Math.floor((Math.min(t[0][1],t[1][1],t[2][1])-o[1])/c); y<=Math.floor((Math.max(t[0][1],t[1][1],t[2][1])-o[1])/c); y++)
      for (let z=Math.floor((Math.min(t[0][2],t[1][2],t[2][2])-o[2])/c); z<=Math.floor((Math.max(t[0][2],t[1][2],t[2][2])-o[2])/c); z++) { const key=y*1024+z; let l=g.get(key); if(!l) g.set(key,l=[]); l.push(n); } });
    return s.cols = g;
  }
  // Separate cards, such as grass or leaves, enclose nothing, yet a point between two of them has an odd number of crossings on both sides.
  function cards(idx, pos) { const at = new Map(), id = [], n = new Map(); for (let i = 0; i < pos.length; i += 3) { const k = [0,1,2].map(j => Math.round(pos[i+j] * 1e5)).join(); if (!at.has(k)) at.set(k, at.size); id.push(at.get(k)); }
    for (let i = 0; i < idx.length; i += 3) for (const [a, b] of [[0,1],[1,2],[2,0]]) { const x = id[idx[i+a]], y = id[idx[i+b]]; if (x === y) continue; const k = x < y ? x + '_' + y : y + '_' + x; n.set(k, (n.get(k) || 0) + 1); }
    let open = 0; for (const v of n.values()) if (v === 1) open++; return n.size > 0 && open > n.size / 2; }
  function inside(s, p) { // odd crossings both ways along x, so open cloth never counts as solid
    if (s.cards) return false;
    for (let k=0;k<3;k++) if (p[k] <= s.mn[k] || p[k] >= s.mx[k]) return false;
    const c = s.size / 24, y = p[1] + s.size * 1.37e-6, z = p[2] + s.size * 2.11e-6, l = columns(s).get(Math.floor((y-s.mn[1])/c)*1024 + Math.floor((z-s.mn[2])/c)); if (!l) return false;
    let f = 0, b = 0;
    for (const n of l) { const [A, B, C] = s.tris[n], d = (B[1]-A[1])*(C[2]-A[2]) - (C[1]-A[1])*(B[2]-A[2]); if (Math.abs(d) < 1e-16) continue;
      const u = ((y-A[1])*(C[2]-A[2]) - (C[1]-A[1])*(z-A[2])) / d, v = ((B[1]-A[1])*(z-A[2]) - (y-A[1])*(B[2]-A[2])) / d;
      if (u < 0 || v < 0 || u + v > 1) continue;
      if (A[0] + u*(B[0]-A[0]) + v*(C[0]-A[0]) > p[0]) f++; else b++; }
    return f % 2 === 1 && b % 2 === 1;
  }
  const surfaceDist = (s, p) => { let best = 1e9; for (const t of s.tris) best = Math.min(best, triDist2(p, t[0], t[1], t[2])); return Math.sqrt(best); };

  function placed(part, world, unit) { // {shape, m, mn, mx} in world space for one frame
    let s = part.shape, m = (part.bone && world[part.bone]) || ID;
    if (part.skinned) { s = shape(part.worldPos(world), part.idx, unit); m = ID; }
    const mn=[1e9,1e9,1e9], mx=[-1e9,-1e9,-1e9];
    for (let c=0;c<8;c++) { const q = pt(m, c&1?s.mx[0]:s.mn[0], c&2?s.mx[1]:s.mn[1], c&4?s.mx[2]:s.mn[2]);
      for (let k=0;k<3;k++) { mn[k]=Math.min(mn[k],q[k]); mx[k]=Math.max(mx[k],q[k]); } }
    return { s, m, mn, mx };
  }
  const apart = (A, B, r) => { for (let k=0;k<3;k++) if (A.mn[k] > B.mx[k]+r || B.mn[k] > A.mx[k]+r) return true; return false; };
  function touching(A, B) {
    const r = Math.max(A.s.near, B.s.near); if (apart(A, B, r)) return false;
    const [S, T] = A.s.size <= B.s.size ? [A, B] : [B, A];
    for (const q of S.s.samples) if (within(T.s, inv(T.m, pt(S.m, ...q)), r)) return true;
    return inside(T.s, inv(T.m, pt(S.m, ...S.s.samples[0]))); // an eye sealed inside a head still counts as held
  }
  function depth(A, B) { // how far one solid sits inside the other, metres
    if (apart(A, B, 0)) return 0;
    let deep = 0;
    for (const [S, T] of [[A, B], [B, A]]) { const hit = [], step = Math.max(1, Math.floor(S.s.samples.length / 120)); let tried = 0;
      for (let i = 0; i < S.s.samples.length; i += step) { tried++; const p = inv(T.m, pt(S.m, ...S.s.samples[i])); if (inside(T.s, p)) hit.push(p); }
      if (hit.length === tried) return 0; // wholly enclosed (an arrow in a quiver, a scene in its sky dome) is not cutting through
      for (let i = 0, n = Math.max(1, Math.ceil(hit.length / 16)); i < hit.length; i += n) deep = Math.max(deep, surfaceDist(T.s, hit[i])); }
    return deep;
  }

  // A pair that has not moved relative to each other keeps its last answer.
  const relKey = (A, B) => { const a = A.m, b = B.m, o = [b[12]-a[12], b[13]-a[13], b[14]-a[14]], r = []; for (let i = 0; i < 3; i++) { r.push(Math.round((a[i*4]*o[0]+a[i*4+1]*o[1]+a[i*4+2]*o[2]) * 1e4)); for (let k = 0; k < 3; k++) r.push(Math.round((a[i*4]*b[k*4]+a[i*4+1]*b[k*4+1]+a[i*4+2]*b[k*4+2]) * 1e4)); } return r.join(); };
  function remember(store, key, A, B, moving, fn) {
    if (moving) return fn(A, B);
    const k = relKey(A, B), old = store.get(key); if (old && old.k === k) return old.v;
    const v = fn(A, B); store.set(key, { k, v }); return v;
  }

  const cm = v => (v * 100).toFixed(1) + ' cm';
  const list = (a, n = 3) => a.slice(0, n).join(', ') + (a.length > n ? ` and ${a.length - n} more` : '');
  const tick = () => new Promise(r => setTimeout(r, 0));

  async function run(scene, opts = {}) {
    const out = [], add = (tier, code, text, frame, parts) => out.push({ tier, code, text, frame: frame ?? null, parts: parts || [] });
    const F = Math.max(0, Math.round(scene.totalFrames || 0)), by = {}; scene.bones.forEach(b => by[b.id] = b);
    const rest = scene.rest(), ys = Object.values(rest).map(m => m[13]);
    const unit = Math.max(0.02, opts.height || (ys.length > 1 ? Math.max(...ys) - Math.min(...ys, 0) : 0) || 1); // scales every tolerance
    const parts = scene.parts.filter(p => p.idx.length >= 3);
    for (const p of parts) if (!p.skinned) { p.shape = shape(p.pos, p.idx, unit); p.shape.cards = cards(p.idx, p.pos); }
    const worlds = []; for (let f = 0; f <= F; f++) worlds.push(scene.world(f));

    motion(scene, add, by, rest, worlds, F);
    Feel.check(scene, worlds, add);
    Real.check(scene, worlds, add, unit);
    cues(scene, add, by, F);

    // Frames looked at for solid geometry: every frame when asked, else an even spread plus the action frames.
    const pick = new Set([0, F]); const n = opts.everyFrame ? F : Math.min(F, opts.frames || 16);
    for (let i = 0; i <= n; i++) pick.add(Math.round(i * F / Math.max(1, n)));
    for (const k of ['hitStart', 'hitEnd']) if (scene.events?.[k] > 0 && scene.events[k] <= F) pick.add(scene.events[k]);
    const frames = [...pick].sort((a, b) => a - b);

    const hops = (a, b) => { const up = x => { const c=[]; while (x && by[x] && !c.includes(x)) { c.push(x); x = by[x].parent; } return c; }, A=up(a), B=up(b);
      for (let i=0;i<A.length;i++) { const j=B.indexOf(A[i]); if (j>=0) return i+j; } return 99; };
    const restPlaced = parts.map(p => placed(p, rest, unit)), baseDepth = new Map(), near = new Map(), deep = new Map();
    const loose = new Map(), clip = new Map(); let low = { y: 0, f: 0, name: '' };
    for (const f of frames) {
      const pl = parts.map(p => placed(p, worlds[f], unit)), root = parts.map((_, i) => i), find = i => root[i] === i ? i : (root[i] = find(root[i]));
      parts.forEach((p, i) => { if (pl[i].mn[1] < low.y && pl[i].mx[1] >= -unit * 0.25) { let y = 1e9; for (const q of pl[i].s.samples) y = Math.min(y, pt(pl[i].m, ...q)[1]); y -= Math.min(0, restPlaced[i].mn[1]); if (y < low.y) low = { y, f, name: p.name }; } });
      const parked = pl.map(q => q.mx[1] < -unit * 0.25);
      const pairs = []; for (let i=0;i<parts.length;i++) for (let j=i+1;j<parts.length;j++) if (parts[i].group === parts[j].group && !parked[i] && !parked[j]) pairs.push([i, j, parts[i].bone === parts[j].bone && !parts[i].skinned && !parts[j].skinned]);
      pairs.sort((a, b) => b[2] - a[2]);
      for (const [i, j, same] of pairs) { if (find(i) === find(j)) continue;
        if (remember(near, i + ':' + j, pl[i], pl[j], parts[i].skinned || parts[j].skinned, touching)) root[find(i)] = find(j); }
      const comps = {}; parts.forEach((p, i) => { const k = p.group + '|' + find(i); (comps[k] = comps[k] || []).push(i); });
      for (const g of new Set(parts.map(p => p.group))) {
        const cs = Object.keys(comps).filter(k => k.startsWith(g + '|')).map(k => comps[k]).sort((a, b) => b.length - a.length);
        for (const c of cs.slice(1)) { if (c.some(i => parts[i].free || parked[i]) || c.some(i => pl[i].mn[1] <= unit * 0.01)) continue;
          for (const i of c) { const r = loose.get(i) || { first: f, n: 0 }; r.n++; loose.set(i, r); } }
      }
      for (let i=0;i<parts.length;i++) for (let j=i+1;j<parts.length;j++) {
        const a = parts[i], b = parts[j]; if (apart(pl[i], pl[j], 0) || a.bone === b.bone || (a.group === b.group && hops(a.bone, b.bone) <= 1)) continue;
        const key = i + ':' + j, d = remember(deep, key, pl[i], pl[j], a.skinned || b.skinned, depth); if (d < unit * 0.012) continue;
        if (!baseDepth.has(key)) baseDepth.set(key, a.group === b.group ? depth(restPlaced[i], restPlaced[j]) : 0);
        const grow = d - baseDepth.get(key); if (grow < unit * 0.012) continue;
        const r = clip.get(key); if (!r || grow > r.d) clip.set(key, { d: grow, f, a, b });
      }
      opts.onProgress?.(frames.indexOf(f) + 1, frames.length);
      await tick();
    }
    if (loose.size) { const names = [...loose.keys()].map(i => parts[i].name), first = Math.min(...[...loose.values()].map(r => r.first));
      add('WARN', 'loose_part', `${loose.size} part(s) are not attached to anything: ${list(names)}. First seen at F${first}. Move them onto the body, or tick "Free part" if they should fly.`, first, [...loose.keys()].map(i => parts[i].id)); }
    const hits = [...clip.values()].sort((a, b) => b.d - a.d);
    if (hits.length) add('WARN', 'clipping', `${hits.length} pair(s) cut into each other during the motion. Worst: ${hits[0].a.name} into ${hits[0].b.name}, ${cm(hits[0].d)} deeper than at rest, F${hits[0].f}.`, hits[0].f, hits.flatMap(h => [h.a.id, h.b.id]));
    if (low.y < -unit * 0.015) add('WARN', 'below_ground', `${low.name} goes ${cm(-low.y)} under the ground at F${low.f}.`, low.f);
    const done = { issues: out, framesChecked: frames.length, totalFrames: F + 1, parts: parts.length, clean: !out.some(i => i.tier !== 'NOTE') };
    return done;
  }

  function motion(scene, add, by, rest, worlds, F) {
    const bones = scene.bones, kids = {}; bones.forEach(b => { if (b.parent) (kids[b.parent] = kids[b.parent] || []).push(b); });
    const has = re => bones.some(b => re.test(b.id)), local = (w, b) => relRot((b.parent && w[b.parent]) || ID, w[b.id]);
    for (const b of bones) for (let f = 0; f <= F; f++) if (worlds[f][b.id].some(v => !Number.isFinite(v))) { add('FAIL', 'broken_pose', `${b.id} has a broken position at F${f}.`, f); return; }

    // Hinges: bend from the child direction, twist from turning about the bone's own length.
    const back = [], side = [], twist = [], folded = [];
    for (const b of bones) {
      const arm = /(^|_)(forearm|lowerarm|elbow)(_|$)/i.test(b.id), leg = /(^|_)(shin|calf|knee)(_|$)/i.test(b.id);
      if ((!arm && !leg) || b.freeJoint || !b.parent) continue;
      const child = (kids[b.id] || []).slice().sort((x, y) => len(y.rest) - len(x.rest))[0]; if (!child || len(child.rest) < 1e-5 || len(b.rest) < 1e-5) continue;
      const d = child.rest.map(v => v / len(child.rest)), u = b.rest.map(v => v / len(b.rest));
      let wb = [0, 0], ws = [0, 0], most = 0, spin = [0, 0], fold = [0, 0];
      for (let f = 0; f <= F; f++) { const R = local(worlds[f], b), v = R.map(r => dot(r, d));
        const bend = Math.acos(Math.max(-1, Math.min(1, dot(u, v)))) * DEG, turn = rotAngle([[1,0,0],[0,1,0],[0,0,1]], R);
        const z = Math.asin(Math.max(-1, Math.min(1, v[2] - u[2] * dot(u, v)))) * DEG * (arm ? -1 : 1); // elbows fold forward, knees fold back
        if (z > wb[0]) wb = [z, f]; if (leg) { const x = Math.abs(Math.asin(Math.max(-1, Math.min(1, v[0] - u[0])))) * DEG; if (x > ws[0]) ws = [x, f]; }
        if (bend > most) most = bend; if (bend > fold[0]) fold = [bend, f]; if (turn > spin[0]) spin = [turn, f]; }
      if (wb[0] > 10) back.push([b.id, ...wb]); if (ws[0] > 15) side.push([b.id, ...ws]); if (fold[0] > 155) folded.push([b.id, ...fold]);
      if (spin[0] > 10 && most < spin[0] * 0.25) twist.push([b.id, ...spin]);
    }
    const say = (a, t) => { a.sort((x, y) => y[1] - x[1]); return `${list(a.map(x => x[0]))} ${t} Worst: ${a[0][1].toFixed(0)}° at F${a[0][2]}.`; };
    if (back.length) add('WARN', 'joint_backward', say(back, 'bend(s) the wrong way.'), back[0][2]);
    if (side.length) add('WARN', 'joint_sideways', say(side, 'bend(s) sideways like a broken knee.'), side[0][2]);
    if (folded.length) add('WARN', 'joint_overfold', say(folded, 'fold(s) through the limb above.'), folded[0][2]);
    if (twist.length) add('WARN', 'twist_not_bend', say(twist, 'only spin(s) around its own length, so the joint never bends. Rotate it on another axis.'), twist[0][2]);

    // Speed through keys, and pops between two frames.
    const keys = Object.keys(scene.keyframes || {}).map(Number).sort((a, b) => a - b), stops = new Map(), pops = [];
    const e = scene.events || {}, held = k => e.hitStop > 0 && k >= e.hitStart - 1 && k <= e.hitStart + e.hitStop + 1;
    if (scene.interp !== 'stepped') {
      const at = new Map(), w = f => { if (!at.has(f)) at.set(f, scene.world(f)); return at.get(f); };
      for (const b of bones) { const ks = keys.filter(k => scene.keyframes[k] && scene.keyframes[k][b.id]);
        for (let i = 1; i < ks.length - 1; i++) { const [p, k, q] = [ks[i-1], ks[i], ks[i+1]]; if (k - p < 3 || q - k < 3 || held(k) || q > F) continue;
          const A = local(worlds[p], b), K = local(worlds[k], b), B = local(worlds[q], b), d1 = rotAngle(A, K), d2 = rotAngle(K, B); if (d1 < 8 || d2 < 8) continue;
          const a1 = rotVec(A, K), a2 = rotVec(K, B); if (dot(a1, a2) < 0.5 * len(a1) * len(a2)) continue; // a real turn-round may rest
          const v = Math.min(rotAngle(local(w(k - 0.2), b), K), rotAngle(K, local(w(k + 0.2), b))) / 0.2, mean = Math.min(d1 / (k - p), d2 / (q - k));
          if (v < mean * 0.25) { const s = stops.get(b.id) || []; s.push(k); stops.set(b.id, s); } } }
      for (const b of bones) for (let f = 1; f <= F; f++) { const a = rotAngle(local(worlds[f-1], b), local(worlds[f], b)); if (a > 45 && a * scene.fps > 3000) { pops.push([b.id, a, f]); break; } }
    }
    if (stops.size) { const ids = [...stops.keys()], f = stops.get(ids[0])[0]; add('WARN', 'stops_at_keys', `${stops.size} joint(s) stop dead in the middle of a movement: ${list(ids)}. First at F${f}. Set the curve to Flowing.`, f); }
    if (pops.length) add('WARN', 'motion_pop', say(pops, 'jump(s) in a single frame.'), pops[0][2]);

    // Pinned feet: measured, not assumed.
    for (const id of scene.pinned || []) if (by[id]) { let d = 0, at = 0; const o = worlds[0][id];
      for (let f = 1; f <= F; f++) { const m = worlds[f][id], s = Math.hypot(m[12]-o[12], m[14]-o[14]); if (s > d) { d = s; at = f; } }
      if (d > 0.01) add('WARN', 'pinned_foot_slides', `${id} is pinned but slides ${cm(d)} by F${at}. The leg cannot reach; bring the hips closer.`, at); }

    // Left and right limbs should match; human arms are compared with common body measurements as a note only.
    const odd = []; for (const b of bones) if (/_L$/.test(b.id)) { const o = by[b.id.slice(0, -1) + 'R'], l = len(b.rest), r = o ? len(o.rest) : l; if (Math.abs(l - r) > 0.03 * Math.max(l, r) && Math.max(l, r) > 0.02) odd.push(b.id.slice(0, -2)); }
    if (odd.length) add('NOTE', 'uneven_limbs', `Left and right lengths differ: ${list(odd)}.`);
    if (['forearm_L', 'hand_L', 'shin_L', 'foot_L', 'head'].every(id => by[id]) && !has(/hock|fetlock|cannon|paw_|metatarsal/i)) {
      const H = rest.head[13] + (by.head.len || 0), up = len(by.forearm_L.rest) / H, fo = len(by.hand_L.rest) / H;
      if (H > 0 && (Math.abs(up / 0.186 - 1) > 0.15 || Math.abs(fo / 0.146 - 1) > 0.15)) add('NOTE', 'arm_proportion', `Upper arm is ${(up*100).toFixed(1)}% of body height and forearm ${(fo*100).toFixed(1)}%. An average adult is near 18.6% and 14.6%. Fine if the style wants it.`);
    }
  }

  function cues(scene, add, by, F) {
    const all = [...(scene.audioCues || []).map(c => ({ n: 'Sound ' + c.sound, b: c.bone, a: c.frame, z: c.frame, c })), ...(scene.vfx || []).map(v => ({ n: 'Effect ' + (v.name || v.kind), b: v.bone, a: v.startFrame, z: v.startFrame, c: v }))];
    const lost = all.filter(x => x.b && !by[x.b] && !scene.parts.some(p => p.name === x.b || p.id === x.b)).map(x => x.n), late = all.filter(x => x.a > F).map(x => x.n);
    if (lost.length) add('WARN', 'cue_without_bone', `${list(lost)}: the bone it was tied to is gone.`);
    if (late.length) add('WARN', 'cue_after_end', `${list(late)}: starts after the last frame (F${F}), so it never plays.`);
    if ((scene.audioCues || []).some(c => c.sound === 'custom') && !scene.hasCustomAudio) add('WARN', 'missing_audio', 'A sound cue uses an imported recording that is not loaded.');
    const e = scene.events || {}; if (e.hitStart > F) add('WARN', 'hit_after_end', `The hit frame (F${e.hitStart}) is after the last frame (F${F}).`);
  }
  // Moves for parts that float at rest: each loose cluster goes straight to its nearest neighbour and sinks in a little.
  // Returns {partId: [dx, dy, dz]} in metres. Long gaps are left for a person, since those are a layout choice.
  function attachMoves(scene) {
    const rest = scene.rest(), ys = Object.values(rest).map(m => m[13]), unit = Math.max(0.02, ys.length > 1 ? Math.max(...ys) - Math.min(...ys, 0) : 1);
    const parts = scene.parts.filter(p => p.idx.length >= 3 && !p.skinned), moves = {}, pl = parts.map(p => { p.shape = shape(p.pos, p.idx, unit); return placed(p, rest, unit); });
    const pts = pl.map(q => { const st = Math.max(1, Math.floor(q.s.samples.length / 90)); return q.s.samples.filter((_, i) => i % st === 0).map(x => pt(q.m, ...x)); });
    for (const g of new Set(parts.map(p => p.group))) { const left = new Set(parts.map((p, i) => i).filter(i => parts[i].group === g && !parts[i].free));
      const comps = []; while (left.size) { const c = [left.values().next().value]; left.delete(c[0]); for (let n = 0; n < c.length; n++) for (const j of [...left]) if (touching(pl[c[n]], pl[j])) { c.push(j); left.delete(j); } comps.push(c); }
      comps.sort((a, b) => b.length - a.length); const main = comps.shift() || [];
      while (comps.length) { let best = null;
        for (const c of comps) for (const i of c) for (const j of main) for (const a of pts[i]) for (const b of pts[j]) { const d = (a[0]-b[0])**2 + (a[1]-b[1])**2 + (a[2]-b[2])**2; if (!best || d < best.d) best = { d, c, i, j, a, b }; }
        if (!best) break; comps.splice(comps.indexOf(best.c), 1); const gap = Math.sqrt(best.d), sink = Math.min(0.12 * Math.min(pl[best.i].s.size, pl[best.j].s.size), unit * 0.02);
        if (gap > unit * 0.15) continue;
        const v = [0,1,2].map(k => (best.b[k] - best.a[k]) * (1 + sink / (gap || 1e-6)));
        for (const i of best.c) { pts[i] = pts[i].map(q => [q[0]+v[0], q[1]+v[1], q[2]+v[2]]); const sign = /\(mirrored\)$/.test(parts[i].name) ? -1 : 1; if (!moves[parts[i].id]) moves[parts[i].id] = [v[0] * sign, v[1], v[2]]; main.push(i); } } }
    return moves;
  }
  return { run, attachMoves, shape, touching, depth, placed };
})();
if (typeof module !== 'undefined') module.exports = GDKSceneChecks;
