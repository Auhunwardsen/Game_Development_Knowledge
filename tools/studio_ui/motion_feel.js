/* Momentum, inertia and blending for Creator Studio. Pure maths on any rig or prop; no character names are needed.
   scene is the same object scene_checks.js uses. Every tool returns new keyframes and leaves the scene alone.
   momentum: the body leads and the hand, head or weapon follows.  inertia: hair, cloth, tails and chains drag and settle.
   blend: one clip runs into the next without a cut. */
const GDKMotionFeel = (() => {
  'use strict';
  const DEG = 180 / Math.PI, CH = ['rx', 'ry', 'rz', 'tx', 'ty', 'tz'], ID = [[1,0,0],[0,1,0],[0,0,1]];
  const LOOSE = /(^|_)(scarf|cape|cloak|skirt|tasset|sash|braid|hair|pony|ponytail|lock|plume|feather|ribbon|cloth|robe|tail|ear|ears|chain|rope|strap|tassel|censer|antenna|whip|beard|mane)(_|\d|$)/i;
  const isLoose = b => b.loose === undefined ? LOOSE.test(b.id) : !!b.loose;
  const add = (a, b) => a.map((v, i) => v + b[i]), sub = (a, b) => a.map((v, i) => v - b[i]), mulS = (a, s) => a.map(v => v * s), dot = (a, b) => a[0]*b[0]+a[1]*b[1]+a[2]*b[2], len = a => Math.hypot(...a);
  const unit = a => { const l = len(a); return l > 1e-9 ? mulS(a, 1 / l) : [0, -1, 0]; }, cross = (a, b) => [a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0]];
  const mm = (A, B) => A.map(r => [0,1,2].map(c => r[0]*B[0][c]+r[1]*B[1][c]+r[2]*B[2][c])), mv = (A, v) => A.map(r => dot(r, v)), tr = A => [0,1,2].map(r => [A[0][r], A[1][r], A[2][r]]);
  const rot = m => [0,1,2].map(r => [m[r], m[r+4], m[r+8]]), at = m => [m[12], m[13], m[14]];
  const angle = (A, B) => { let t = 0; for (let i = 0; i < 3; i++) t += dot(A[i], B[i]); return Math.acos(Math.max(-1, Math.min(1, (t - 1) / 2))) * DEG; };
  function arc(a, b, most) { // shortest turn from a to b, held to a limit in degrees
    const c = cross(a, b), s = len(c); let w = Math.atan2(s, dot(a, b)); if (w < 1e-7 || s < 1e-9) return ID; w = Math.min(w, most / DEG);
    const [x, y, z] = mulS(c, 1 / s), C = Math.cos(w), S = Math.sin(w), t = 1 - C;
    return [[t*x*x+C, t*x*y-S*z, t*x*z+S*y], [t*x*y+S*z, t*y*y+C, t*y*z-S*x], [t*x*z-S*y, t*y*z+S*x, t*z*z+C]]; }
  function euler(R, last) { // YXZ degrees, on the turn nearest the last frame so a curve never spins the long way round
    const x = Math.asin(Math.max(-1, Math.min(1, -R[1][2]))) * DEG; let y, z = 0;
    if (Math.abs(R[1][2]) < 0.9999) { y = Math.atan2(R[0][2], R[2][2]) * DEG; z = Math.atan2(R[1][0], R[1][1]) * DEG; } else y = Math.atan2(-R[2][0], R[0][0]) * DEG;
    if (!last) return [x, y, z];
    const near = e => e.map((v, i) => v - 360 * Math.round((v - last[i]) / 360)), a = near([x, y, z]), b = near([180 - x, y + 180, z + 180]);
    return len(sub(a, last)) <= len(sub(b, last)) ? a : b; }

  const copy = k => JSON.parse(JSON.stringify(k || {}));
  const keysOf = (kf, id) => Object.keys(kf).map(Number).filter(f => kf[f][id]).sort((a, b) => a - b);
  const put = (kf, f, id, p) => { (kf[f] = kf[f] || {})[id] = p; };
  const prune = kf => { for (const f of Object.keys(kf)) if (!Object.keys(kf[f]).length) delete kf[f]; return kf; };
  const localRot = (w, b) => mm(tr(b.parent && w[b.parent] ? rot(w[b.parent]) : ID), rot(w[b.id]));
  const held = (scene, f, pad) => { const e = scene.events || {}; return (e.multiHits || []).concat([[e.hitStart, e.hitEnd]]).some(h => f >= h[0] - pad && f <= h[0] + (e.hitStop || 0) + pad); };

  // Bones that only move free parts, such as a flame. A bone that also carries the body still counts as body.
  const freeBones = scene => { const of = p => p.skinBones || [p.bone], body = new Set(scene.parts.filter(p => !p.free).flatMap(of)); return new Set(scene.parts.filter(p => p.free).flatMap(of).filter(b => !body.has(b))); };

  /* Frames where a string, spring or trigger lets go: something beside a hand leaves from rest at over four times the speed
     of every hand near it. A thrown thing leaves at the speed of the hand, so a throw is still judged as a swing. */
  function releases(scene, worlds) {
    const F = scene.totalFrames, fps = scene.fps, hand = scene.bones.filter(b => /(^|_)(hand|paw|claw|fist)(_|$)/i.test(b.id)), out = []; if (!hand.length || F < 3) return out;
    const ys = Object.values(scene.rest()).map(m => m[13]), size = Math.max(0.02, Math.max(...ys) - Math.min(...ys, 0)), v = (id, f) => len(sub(at(worlds[f][id]), at(worlds[f-1][id]))) * fps, snap = Math.max(1, Math.round(fps * 0.05)), hands = new Set(hand.map(h => h.id));
    for (const p of new Set(scene.parts.flatMap(p => p.skinned ? [] : [p.bone]))) { if (!worlds[0][p] || hands.has(p)) continue;
      for (let f = 2; f + snap <= F; f++) { const top = v(p, f + snap); if (top < size * 4 || v(p, f - 1) > top * 0.05) continue;
        const near = hand.filter(h => len(sub(at(worlds[f-1][h.id]), at(worlds[f-1][p]))) < size * 0.5); if (!near.length) continue;
        let quick = 0; for (const h of near) for (let g = f - 1; g <= Math.min(F, f + snap); g++) quick = Math.max(quick, v(h.id, g)); if (quick * 4 < top) { if (!out.some(x => Math.abs(x - f) <= snap)) out.push(f); break; } } }
    return out;
  }

  /* The action: the quickest hand, head, paw or weapon, the chain that drives it, and when each joint is fastest. */
  function action(scene, worlds) {
    const F = scene.totalFrames, by = {}, kids = new Set(); scene.bones.forEach(b => { by[b.id] = b; if (b.parent) kids.add(b.parent); });
    const rest = scene.rest(), ys = Object.values(rest).map(m => m[13]), size = Math.max(0.02, Math.max(...ys) - Math.min(...ys, 0)), fps = scene.fps;
    const used = freeBones(scene), fine = /(^|_)(thumb|index|middle|ring|little|toe|big|second|fourth|pinky|finger)(_|\d|$)/i, pinned = new Set(scene.pinned || []);
    const up = id => { const c = []; for (let b = by[id]; b && !c.includes(b); b = by[b.parent]) c.unshift(b); return c; };
    const found = [], off = releases(scene, worlds), loose = f => off.some(x => f >= x - 2 && f <= x + fps * 0.5); // the recoil after a release is not a swing
    for (const b of scene.bones) { if (isLoose(b) || fine.test(b.id) || used.has(b.id) || /turret|wheel|recoil|piston/i.test(b.id)) continue; const c = up(b.id); if (c.length < 3 || c.some(x => pinned.has(x.id) || isLoose(x))) continue; let best = null;
      // Speed against the top of its own chain, so a thrown or parked prop is not mistaken for a swing.
      for (let f = 1; f <= F; f++) { if (loose(f)) continue; const v = len(sub(sub(at(worlds[f][b.id]), at(worlds[f-1][b.id])), sub(at(worlds[f][c[0].id]), at(worlds[f-1][c[0].id])))) * fps / size; if (!best || v > best.v * 1.02) best = { v, f, id: b.id, c }; } if (best) found.push(best); }
    if (!found.length) return null; found.sort((a, b) => b.v - a.v);
    // The quickest tip with a real chain behind it. An arrow in flight is quicker than the arm, but only the arm has joints.
    const one = best => { const span = Math.max(2, Math.round(fps * 0.3)), lo = Math.max(0, best.f - span), hi = Math.min(F, best.f + span), joints = [], step = Math.min(0.5, 30 / fps), ws = []; for (let f = lo; f <= hi + 1e-6; f += step) ws.push([f, scene.world(f)]);
    for (const b of best.c) { let top = 0, when = 0; const v = ws.slice(1).map(([f, w], i) => [f - step / 2, angle(localRot(ws[i][1], b), localRot(w, b)) / step * fps]); v.forEach(([f, s]) => { if (s > top) { top = s; when = f; } });
      if (top < 60) continue; let n = 0, d = 0; for (const [f, s] of v) if (s > top * 0.6 && Math.abs(f - when) < span / 2) { n += f * s; d += s; } joints.push({ id: b.id, peak: top, at: n / d }); }
    // The limb's moment is the middle of its outer joints, so one late wobble of a weapon does not hide a body that fires all at once.
    const outer = joints.slice(Math.floor(joints.length / 2)).map(j => j.at).sort((a, b) => a - b), tipAt = outer[Math.floor(outer.length / 2)] || 0;
    return { tip: best.id, tipAt, speed: best.v, frame: best.f, joints, size, lead: joints.length > 1 ? (tipAt - joints[0].at) / fps : 0 }; };
    let top = null; for (const b of found.filter(x => x.v > found[0].v * 0.05).slice(0, 24)) { const a = one(b); top = top || a; if (a.joints.length >= 3) return a; } return top;
  }

  // Each character or machine in the scene is judged by its own swing.
  function actors(scene) { const by = {}, sets = {}; scene.bones.forEach(b => by[b.id] = b); for (const b of scene.bones) { let t = b; while (by[t.parent]) t = by[t.parent]; (sets[t.id] = sets[t.id] || []).push(b); } return Object.values(sets).filter(x => x.length > 2).map(bones => ({ ...scene, bones })); }
  const steady = s => { const e = s.events || {}; return !!(e.loop && e.inPlace && e.groundSpeed); }; // a gait has no one strike for the hips to lead
  const stiffSwing = a => a && a.joints.length >= 3 && a.speed > 1.2 && a.lead < 0.012;

  function check(scene, worlds, report) {
    const F = scene.totalFrames, fps = scene.fps, list = a => a.slice(0, 3).join(', ') + (a.length > 3 ? ` and ${a.length - 3} more` : ''); if (F < 3) return null;
    const solid = freeBones(scene), off = releases(scene, worlds), acts = actors(scene).map(s => action(s, worlds)), act = acts.find(stiffSwing);
    if (act && !steady(scene)) { // spread of the peaks, measured and not guessed from the keys
      report('WARN', 'no_momentum', `The whole chain from ${act.joints[0].id} to ${act.joints.at(-1).id} ${act.lead < -0.012 ? 'fires from the hand back to the body' : 'moves at the same moment'} near F${act.frame}, so nothing carries the weight. Let the hips lead with Weight & Flow.`, act.frame); }
    if (scene.interp !== 'stepped') { const cut = new Map(), stop = new Map(), lone = new Map(), slid = new Map();
      const ys = Object.values(scene.rest()).map(m => m[13]), size = Math.max(0.02, Math.max(...ys) - Math.min(...ys, 0)), main = b => !isLoose(b) && /(^|_)(root|hips?|pelvis|spine|chest|torso|neck|head|(upper|fore)?arm|shoulder|clavicle|hand|thigh|shin|calf|leg|foot)(_|\d|$)/i.test(b.id);
      for (const b of scene.bones) { if (solid.has(b.id) || /(^|_)(eye|eyeball|pupil)(_|\d|$)/i.test(b.id)) continue; /* eyes do jump and stop dead */ const s = [0]; for (let f = 1; f <= F; f++) s.push(angle(localRot(worlds[f-1], b), localRot(worlds[f], b)) * fps); const top = Math.max(...s);
        for (let f = 2; f < F; f++) if (s[f] > 8 * fps && s[f] > 300 && s[f] > 4 * Math.max(s[f-1], s[f+1]) && !held(scene, f, 1)) cut.set(f, [...(cut.get(f) || []), b.id]);
        // One main joint is enough when it jumps far in one frame with calm on both sides. A joint that slides out of place is a cut as well.
        if (main(b)) { const at0 = f => { const w = worlds[f], q = b.parent && w[b.parent], d = q ? sub(at(w[b.id]), at(q)) : at(w[b.id]); return q ? mv(tr(rot(q)), d) : d; }, g = [0, 0]; for (let f = 1; f <= F; f++) g[f] = len(sub(at0(f), at0(f-1)));
          for (let f = 2; f < F; f++) { if (held(scene, f, 1) || off.some(x => Math.abs(f - x) <= 1)) continue; if (s[f] > 20 * fps && s[f] > 600 && s[f] > 8 * Math.max(s[f-1], s[f+1])) lone.set(f, b.id); if (g[f] > size * 0.05 && g[f] > 6 * Math.max(g[f-1], g[f+1])) slid.set(f, b.id); } }
        // Slow at one moment is also the turning point of an overshoot, so a dead stop has to stay still for a fifth of a second.
        const soon = Math.max(1, Math.round(fps * 0.03)); if (top > 200) for (let f = 2; f + 2 <= F; f++) if (s[f] > top * 0.5 && s[f-1] > top * 0.25 && s[Math.min(F, f + soon)] < top * 0.04 && s[Math.min(F, f + soon + 1)] < top * 0.04 && Math.max(...s.slice(f + soon, f + soon + Math.ceil(fps * 0.2))) < top * 0.04 && !held(scene, f, Math.ceil(fps * 0.05)) && !off.some(x => f >= x && f <= x + fps * 0.08)) { stop.set(f, [...(stop.get(f) || []), b.id]); break; } }
      const c = [...cut].filter(x => x[1].length >= 2).sort((a, b) => b[1].length - a[1].length)[0], d = [...stop].filter(x => x[1].length >= 2).sort((a, b) => b[1].length - a[1].length)[0];
      if (c) report('WARN', 'no_blend', `The pose cuts from one to another at F${c[0]} (${list(c[1])}). Go to that frame and press Blend here.`, c[0]);
      else if (lone.size) { const [f, id] = [...lone][0]; report('WARN', 'no_blend', `${id} cuts from one turn to another at F${f}. Go to that frame and press Blend here.`, f); }
      if (slid.size) { const [f, id] = [...slid][0]; report('WARN', 'no_blend', `${id} jumps to another place at F${f}. Unless it is a teleport, press Blend here at that frame.`, f); }
      if (d && !steady(scene)) report('WARN', 'no_settle', `${list(d[1])} stop dead at F${d[0]} with nothing to hit. Add a small overshoot and a settle.`, d[0]); }
    // A chain or rope with a weight on it hangs straight, so its links may keep still against each other while the top link swings.
    const own0 = b => { const a = localRot(worlds[0], b); let m = 0; for (let f = 1; f <= F; f++) m = Math.max(m, angle(a, localRot(worlds[f], b))); return m; }, byId = Object.fromEntries(scene.bones.map(b => [b.id, b]));
    const taut = b => { let t = b; while (byId[t.parent] && isLoose(byId[t.parent])) t = byId[t.parent]; if (t === b || own0(t) < 5) return false; const under = x => { for (let y = x; y; y = byId[y.parent]) if (y.id === b.id) return true; return false; }; return scene.bones.some(x => !isLoose(x) && under(x) && scene.parts.some(p => p.bone === x.id)); };
    const spin = (A, B) => { const d = mm(tr(A), B); return [d[2][1] - d[1][2], d[0][2] - d[2][0], d[1][0] - d[0][1]]; }; // turn of one frame, seen from the part itself
    const stiff = [], instep = []; for (const b of scene.bones) { if (!isLoose(b) || solid.has(b.id) || !b.parent || !scene.parts.some(p => p.bone === b.id || p.skinned)) continue; let own = 0, par = 0; const a = localRot(worlds[0], b), q = rot(worlds[0][b.parent]);
      for (let f = 1; f <= F; f++) { own = Math.max(own, angle(a, localRot(worlds[f], b))); par = Math.max(par, angle(q, rot(worlds[f][b.parent]))); } if (par > 15 && own < par * 0.1 && !taut(b)) stiff.push(b.id);
      // Moving is not enough. A dragged part first turns against its parent and catches up late; one keyed along with it turns the same way at the same moment.
      else if (par > 15 && own > 8) { let xy = 0, xx = 0, yy = 0; for (let f = 1; f <= F; f++) { const p = worlds[f-1][b.parent], v = spin(rot(p), rot(worlds[f][b.parent])), u = mv(localRot(worlds[f-1], b), spin(localRot(worlds[f-1], b), localRot(worlds[f], b))); xy += dot(u, v); xx += dot(u, u); yy += dot(v, v); } if (xy > 0.95 * Math.sqrt(xx * yy)) instep.push(b.id); } }
    if (stiff.length) report('WARN', 'no_inertia', `${list(stiff)} ${stiff.length > 1 ? 'are' : 'is'} stuck rigid to a body that turns. Loose parts should drag behind and settle. Use Weight & Flow.`, 0);
    if (instep.length) report('WARN', 'no_inertia', `${list(instep)} ${instep.length > 1 ? 'turn' : 'turns'} together with the body, at the same moment and the same way, so nothing drags. Loose parts should start late and settle after. Use Weight & Flow.`, 0);
    return acts;
  }

  /* Momentum: joints nearer the body move their keys earlier; the tip keeps its timing, so the hit frame stays. */
  function lead(scene, seconds) {
    const F = scene.totalFrames, worlds = []; for (let f = 0; f <= F; f++) worlds.push(scene.world(f));
    const out = copy(scene.keyframes), moved = [], src = scene.keyframes;
    for (const one of actors(scene)) { const act = action(one, worlds), n = act ? act.joints.length : 0; if (n < 2) continue;
    act.joints.forEach((j, i) => { const have = act.tipAt - j.at, shift = Math.round(seconds * scene.fps * (1 - i / (n - 1)) - have); if (shift < 1) return; // pressing twice adds nothing
      const ks = keysOf(src, j.id); if (ks.length < 3) return; const before = ks.map(k => src[k][j.id]);
      for (const k of ks) delete out[k][j.id];
      if ((ks.at(-1) - ks[0]) / (ks.length - 1) <= 2) ks.forEach((k, q) => { const w = Math.min(1, (k - ks[0]) / (2 * shift), (ks.at(-1) - k) / (2 * shift)), p = scene.pose(Math.min(ks.at(-1), k + shift * w))[j.id]; put(out, k, j.id, q && q < ks.length - 1 ? { ...before[q], ...p } : before[q]); });
      else { let last = ks[0]; ks.forEach((k, q) => { const f = q && q < ks.length - 1 ? Math.max(last + 1, k - shift) : k; last = f; put(out, f, j.id, before[q]); }); }
      moved.push(j.id); }); }
    return { keyframes: prune(out), moved };
  }

  /* Inertia: every loose chain swings as a damped pendulum from the moving body, then is baked to ordinary keys.
     Its pace comes from its own length, so a charm flicks and a giant's cloak rolls. */
  function drag(scene, amount) {
    const F = scene.totalFrames, out = copy(scene.keyframes), by = {}, done = []; scene.bones.forEach(b => by[b.id] = b);
    const rest = scene.rest(), loose = scene.bones.filter(b => isLoose(b) && b.parent && by[b.parent]); if (!loose.length || amount <= 0) return { keyframes: out, moved: done };
    const first = scene.pose(0), last = scene.pose(F), loop = scene.bones.every(b => CH.every(c => Math.abs((first[b.id]?.[c] || 0) - (last[b.id]?.[c] || 0)) < (c[0] === 'r' ? 0.5 : 0.005)));
    const SUB = Math.max(2, Math.ceil(240 / scene.fps)), dt = 1 / scene.fps / SUB, worlds = [], poses = []; for (let f = 0; f <= F; f++) { worlds.push(scene.world(f)); poses.push(scene.pose(f)); }
    // What a loose part is made of decides how soon its swing dies: wool stops quickly, a bronze charm swings on.
    const Real = typeof GDKRealWorld !== 'undefined' ? GDKRealWorld : require('./real_world.js'), air = id => { const p = scene.parts.find(x => x.bone === id && Real.of(x)); return p ? Real.of(p).air : 0.38; };
    const order = []; const visit = b => { order.push(b); loose.filter(x => x.parent === b.id).forEach(visit); }; loose.filter(b => !loose.includes(by[b.parent])).forEach(visit);
    const root = b => { while (loose.includes(by[b.parent])) b = by[b.parent]; return b.id; }, span = {}; const limb = {};
    for (const b of order) { const kid = loose.find(x => x.parent === b.id), L = kid ? len(kid.rest) : (b.len || len(b.rest)); let d = kid && len(kid.rest) > 1e-5 ? unit(kid.rest) : null;
      if (!d) { const p = scene.parts.filter(x => x.bone === b.id && !x.skinned); const c = [0,0,0]; let n = 0; for (const x of p) for (let i = 0; i < x.pos.length; i += 3) { c[0] += x.pos[i]; c[1] += x.pos[i+1]; c[2] += x.pos[i+2]; n++; } d = n && len(c) / n > 0.1 * L ? unit(c) : unit(b.rest); }
      limb[b.id] = { L: Math.max(L, 1e-3), d }; span[root(b)] = (span[root(b)] || 0) + Math.max(L, 1e-3); }
    // Away from the body: sideways from the bone the chain hangs on, in that bone's own space.
    const away = {}; for (const b of order) { const anchor = by[by[root(b)].parent].id, p = add(at(rest[b.id]), mv(rot(rest[b.id]), mulS(limb[b.id].d, limb[b.id].L))), h = sub(p, at(rest[anchor])); h[1] = 0; if (len(h) > 0.15 * span[root(b)]) away[b.id] = unit(h); }
    const baseOf = (b, cur, f0, f, t) => { const a = by[root(b)].parent; return mixRot(rot(worlds[f0][a]), rot(worlds[f][a]), t); };
    const damp = {}; for (const b of order) damp[b.id] = air(b.id);
    const state = {}, baked = {}, passes = loop ? 3 : 1, mixRot = (A, B, t) => A.map((r, i) => r.map((v, j) => v + (B[i][j] - v) * t)), lerp = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
    const localOf = (b, f) => { const w = worlds[f]; return localRot(w, b); };
    for (let run = -1; run < passes; run++) for (let f = run < 0 ? 0 : 1; f <= (run < 0 ? 0 : F); f++) { const now = {};
      for (let s = 1; s <= (run < 0 ? 1 : SUB); s++) { const t = run < 0 ? 1 : s / SUB, f0 = Math.max(0, f - 1), cur = {};
        for (const b of order) { const P = cur[b.parent], PR = P ? P.R : mixRot(rot(worlds[f0][b.parent]), rot(worlds[f][b.parent]), t), o = P ? add(P.o, mv(P.R, b.rest)) : lerp(at(worlds[f0][b.id]), at(worlds[f][b.id]), t);
          const { L, d } = limb[b.id], RR = mm(PR, mixRot(localOf(b, f0), localOf(b, f), t)), stiff = unit(mv(RR, d)), home = unit(mv(rot(rest[b.id]), d));
          const goal = home[1] < -0.5 ? unit(add(mulS(stiff, 0.4), mulS(home, 0.6))) : stiff, pace = Math.min(14, Math.sqrt(9.81 / span[root(b)]) * 1.6), st = state[b.id] = state[b.id] || { p: add(o, mulS(goal, L)), v: [0,0,0] };
          if (run >= 0) { const pull = add(mulS(sub(add(o, mulS(goal, L)), st.p), pace * pace), mulS(st.v, -2 * damp[b.id] * pace)); st.v = add(st.v, mulS(pull, dt)); const p = add(o, mulS(mv(arc(stiff, unit(sub(add(st.p, mulS(st.v, dt)), o)), 65), stiff), L)); const v = mulS(sub(p, st.p), 1 / dt); st.v = v; st.p = p; }
          // Cloth and hair swing out or sideways, and hardly into the body they hang on.
          let goalDir = unit(sub(st.p, o)); if (away[b.id]) { const out = mv(baseOf(b, cur, f0, f, t), away[b.id]), inn = dot(sub(goalDir, stiff), out); if (inn < 0) goalDir = unit(sub(goalDir, mulS(out, inn * 0.95))); }
          const turn = arc(stiff, goalDir, 65), part = amount >= 1 ? turn : arc(stiff, unit(mv(turn, stiff)), 65 * amount), R = mm(amount >= 1 ? turn : arc(stiff, unit(add(mulS(stiff, 1 - amount), mulS(unit(mv(part, stiff)), amount))), 65), RR);
          cur[b.id] = { R, o, PR }; if (s === SUB || run < 0) now[b.id] = mm(tr(PR), R); } }
      if (run === passes - 1 || run < 0) for (const b of order) { const e = euler(now[b.id], baked[b.id]?.at(-1)?.[1]); (baked[b.id] = run < 0 ? [] : baked[b.id] || []).push([f, e]); } }
    for (const b of order) { const list = baked[b.id]; if (loop) list[0] = [0, euler(now0(list), list[1][1])]; for (const k of keysOf(out, b.id)) delete out[k][b.id];
      const step = scene.fps > 60 ? 2 : 1; for (const [f, e] of list) if (f % step === 0 || f === F) put(out, f, b.id, { ...poses[f][b.id], rx: +e[0].toFixed(3), ry: +e[1].toFixed(3), rz: +e[2].toFixed(3) }); done.push(b.id); }
    return { keyframes: prune(out), moved: done, loop };
    function now0(list) { const [x, y, z] = list.at(-1)[1].map(v => v / DEG), c = Math.cos, s = Math.sin; return mm(mm([[c(y),0,s(y)],[0,1,0],[-s(y),0,c(y)]], [[1,0,0],[0,c(x),-s(x)],[0,s(x),c(x)]]), [[c(z),-s(z),0],[s(z),c(z),0],[0,0,1]]); }
  }

  /* Keys of a loose bone as they were before the last bake, so a second press starts from the same motion.
     Keys that were edited since then count as new motion. */
  const mark = (kf, id) => { let h = 7; const t = JSON.stringify(keysOf(kf, id).map(k => [k, kf[k][id]])); for (let i = 0; i < t.length; i++) h = Math.imul(h ^ t.charCodeAt(i), 16777619); return (h >>> 0).toString(36); };
  function unbake(bones, keyframes, slot = 'looseBase') {
    const out = copy(keyframes); for (const b of bones) if (b[slot] && b[slot].mark === mark(out, b.id)) { for (const k of keysOf(out, b.id)) delete out[k][b.id]; for (const [k, p] of b[slot].keys) put(out, k, b.id, p); } return prune(out); }
  function remember(bones, before, after, ids, slot = 'looseBase') { for (const b of bones) if (ids.includes(b.id)) b[slot] = { mark: mark(after, b.id), keys: keysOf(before, b.id).map(k => [k, before[k][b.id]]) }; }

  /* Blend: carries the pose and speed from before the cut into the next clip and lets the difference fade out. */
  function blend(scene, cut, frames) {
    const S = Math.round(cut), F = scene.totalFrames, N = Math.min(Math.round(frames), F - S), out = copy(scene.keyframes); if (S < 2 || N < 2) return { keyframes: out, moved: [], jump: 0 };
    const p = {}; for (let f = 0; f <= F; f++) p[f] = scene.pose(f); const moved = []; let jump = 0;
    for (const b of scene.bones) { const ks = keysOf(out, b.id); if (!ks.length) continue; const off = {}, turned = {};
      // Written out from the key before to the key after, so the untouched motion on both sides keeps its curve.
      const from = ks.filter(k => k <= S - 2).at(-1) ?? S - 2, to = ks.find(k => k >= S + N) ?? S + N;
      // 179 and -179 degrees are 2 apart, so a turn is followed along its shortest way and never spins back through zero.
      const run = Object.fromEntries(CH.map(c => { const r = { [from]: p[from][b.id][c] || 0 }; for (let f = from + 1; f <= to; f++) { const step = (p[f][b.id][c] || 0) - (p[f-1][b.id][c] || 0); r[f] = r[f-1] + step - (c[0] === 'r' ? 360 * Math.round(step / 360) : 0); } turned[c] = Math.round((r[to] - (p[to][b.id][c] || 0)) / 360) * 360; return [c, r]; }));
      for (const c of CH) { const v = f => run[c][f], was = v(S-1) - v(S-2); let d = v(S-1) + was - v(S); if (c[0] === 'r') d -= 360 * Math.round(d / 360); const dv = was - (v(S+1) - v(S)); off[c] = [d, dv]; if (c[0] === 'r') jump = Math.max(jump, Math.abs(d)); }
      if (CH.every(c => Math.abs(off[c][0]) < (c[0] === 'r' ? 0.5 : 0.002) && Math.abs(off[c][1]) < (c[0] === 'r' ? 0.5 : 0.002))) continue;
      for (const c of CH) if (c[0] === 'r' && turned[c]) for (const k of ks) if (k > to) out[k][b.id][c] = (out[k][b.id][c] || 0) + turned[c]; // whole turns only: the same pose
      for (const k of ks) if (k >= from && k <= to) delete out[k][b.id];
      for (let f = from; f <= to; f++) { const q = { ...p[f][b.id] }; for (const c of CH) if (c[0] === 'r' && (q[c] || run[c][f])) q[c] = +run[c][f].toFixed(4); if (f >= S && f <= S + N) { const u = (f - S) / N, h = 1 - u*u*u*(10 - 15*u + 6*u*u), g = N * u * (1-u)*(1-u)*(1-u) * (1 + 3*u); for (const c of CH) q[c] = +((q[c] || 0) + off[c][0] * h + off[c][1] * g).toFixed(4); } put(out, f, b.id, q); }
      moved.push(b.id); }
    return { keyframes: prune(out), moved, jump };
  }
  return { releases, isLoose, euler, action, check, lead, drag, blend, unbake, remember };
})();
if (typeof module !== 'undefined') module.exports = GDKMotionFeel;
