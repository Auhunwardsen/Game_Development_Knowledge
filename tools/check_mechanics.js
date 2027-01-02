/* The mechanics check: does a moving thing work the way the real one does? It reads the finished animation, not the script that made it.
   Usage: node tools/check_mechanics.js SCENE.gdk_creator.json [RULES.json]
   The scene says what its parts are in a "mechanics" list (or RULES.json holds that list). Kinds, with the limits and where they come from:
     grip   weapon, hand [, slides]          the second hand stays on the handle: 1.5 cm, or only along the handle when it slides
     swing  weapon, tip, hand, tipSpeed [, hit]   tip speed inside the range filmed for that weapon; the tip outruns the hand; the fastest moment is at the hit
     shield shield, center, face, body, hand, radius [, toward]   held 25 to 80 cm in front, faces the opponent within 40 degrees, never shifts in the hand
     chain  links, length, anchor [, hit]    links keep their length (5 %), hang on the anchor, and the end is still moving after the blow
     feet   feet, ball                       a foot that carries weight does not slide (8 cm/s average) or sink (1.5 cm)
     gait   feet, order, duty, lift          feet land in the named order, stay down for the named share of a stride, and do not slide
     skirt  columns, body                    cloth does not stretch (3 %), the hem turns later than the hips
     car    body, cg, radius, wheelbase, track, wheels, rollPerG [, ground]   wheels turn by the distance they roll (3 %), tyres stay on the road, the inner wheel steers more, the body leans out of a turn and dips when braking
   Exit code 0: nothing found. 1: faults. 2: nothing to check. */
const fs = require('fs'), path = require('path'); const { math } = require(path.join(__dirname, 'studio_ui/leg_plant.js')); const { add, sub, mul, len, mm, mv, tr, turn } = math;
const DEG = Math.PI / 180, ID = [[1, 0, 0], [0, 1, 0], [0, 0, 1]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], unit = a => mul(a, 1 / (len(a) || 1)), flat = a => [a[0], 0, a[2]], angle = (a, b) => Math.acos(Math.max(-1, Math.min(1, dot(unit(a), unit(b))))) / DEG;
const col = (R, i) => [R[0][i], R[1][i], R[2][i]], mean = a => a.reduce((x, y) => x + y, 0) / (a.length || 1);

/* Where every bone is in every frame, with its bind position so that a point on a part can be followed. */
function read(scene) {
  const bones = scene.bones, by = Object.fromEntries(bones.map(b => [b.id, b])), bind = {}, bindOf = id => bind[id] || (bind[id] = by[id].parent ? add(bindOf(by[id].parent), by[id].rest) : by[id].rest); bones.forEach(b => bindOf(b.id));
  const euler = e => mm(turn([0, 1, 0], (e.ry || 0) * DEG), mm(turn([1, 0, 0], (e.rx || 0) * DEG), turn([0, 0, 1], (e.rz || 0) * DEG))), frames = [], held = {};
  for (let f = 0; f <= scene.totalFrames; f++) {
    const key = scene.keyframes[f] || {}, W = {}; for (const b of bones) { if (key[b.id]) held[b.id] = key[b.id]; const e = held[b.id] || {}, p = W[b.parent] || { p: [0, 0, 0], R: ID }; W[b.id] = { p: add(p.p, mv(p.R, add(b.rest, [e.tx || 0, e.ty || 0, e.tz || 0]))), R: mm(p.R, euler(e)) } }
    frames.push(W);
  }
  return { fps: scene.fps, frames, bind, at: (f, id, q) => add(frames[f][id].p, mv(frames[f][id].R, sub(q, bind[id]))) };
}
const speeds = (pts, fps) => pts.map((p, i) => { const a = Math.max(0, i - 1), b = Math.min(pts.length - 1, i + 1); return len(sub(pts[b], pts[a])) * fps / (b - a) });

const KINDS = {
  grip(m, r, say) {
    const local = m.frames.map(W => mv(tr(W[r.weapon].R), sub(W[r.hand].p, W[r.weapon].p))), mid = [0, 1, 2].map(k => mean(local.map(p => p[k]))), axis = r.axis || [0, 0, 1]; let worst = 0, at = 0;
    local.forEach((p, f) => { let d = sub(p, mid); if (r.slides) { /* only the distance from the handle counts */ const A = principal(local, mid); d = sub(d, mul(A, dot(d, A))) } if (len(d) > worst) { worst = len(d); at = f } });
    say(worst <= (r.slides ? .03 : .015), `second hand leaves the handle by ${(worst * 100).toFixed(1)} cm`, at);
  },
  swing(m, r, say) {
    const tip = m.frames.map((_, f) => m.at(f, r.weapon, r.tip)), hand = m.frames.map(W => W[r.hand].p), vt = speeds(tip, m.fps), vh = speeds(hand, m.fps), top = Math.max(...vt), f = vt.indexOf(top), [lo, hi] = r.tipSpeed;
    say(top >= lo && top <= hi, `fastest tip speed ${top.toFixed(1)} m/s, filmed range ${lo} to ${hi}`, f); say(top > 1.25 * Math.max(...vh.slice(Math.max(0, f - 3), f + 4)), 'the tip does not outrun the hand, so the weapon is pushed and not swung', f);
    let jerk = 0, at = 0; for (let i = 2; i < vt.length - 1; i++) { const a = Math.abs(vt[i] - vt[i - 1]) * m.fps; if (a > jerk && !(r.hit && Math.abs(i - r.hit) < 5)) { jerk = a; at = i } } say(jerk < 400, `tip changes speed by ${jerk.toFixed(0)} m/s each second without a hit: too light`, at);
    if (r.hit) say(Math.abs(f - r.hit) <= m.fps * .06, `fastest moment is ${Math.abs(f - r.hit)} frames from the hit`, f);
  },
  shield(m, r, say) {
    let near = 9, far = 0, turnAway = 0, shift = 0, at = [0, 0, 0, 0]; const l0 = mv(tr(m.frames[0][r.hand].R), sub(m.at(0, r.shield, r.center), m.frames[0][r.hand].p)), to = unit(r.toward || [0, 0, 1]);
    m.frames.forEach((W, f) => { const c = m.at(f, r.shield, r.center), d = dot(sub(c, W[r.body].p), to), a = angle(mv(W[r.shield].R, r.face), to), s = len(sub(mv(tr(W[r.hand].R), sub(c, W[r.hand].p)), l0)); if (d < near) { near = d; at[0] = f } if (d > far) { far = d; at[1] = f } if (a > turnAway) { turnAway = a; at[2] = f } if (s > shift) { shift = s; at[3] = f } });
    say(near >= .25, `shield is only ${(near * 100).toFixed(0)} cm in front of the chest`, at[0]); say(far <= .8, `shield is ${(far * 100).toFixed(0)} cm away, out of reach`, at[1]); say(turnAway <= 40, `shield turns ${turnAway.toFixed(0)} degrees away from the opponent`, at[2]); say(shift <= .015, `shield shifts ${(shift * 100).toFixed(1)} cm in the hand`, at[3]);
  },
  chain(m, r, say) {
    let off = 0, loose = 0, a = 0, b = 0; m.frames.forEach((W, f) => { const top = m.at(f, r.anchor.bone, r.anchor.at), d = len(sub(W[r.links[0]].p, top)); if (d > loose) { loose = d; b = f } for (let i = 1; i < r.links.length; i++) { const e = Math.abs(len(sub(W[r.links[i]].p, W[r.links[i - 1]].p)) / r.length - 1); if (e > off) { off = e; a = f } } });
    say(off <= .05, `a link stretches by ${(off * 100).toFixed(0)} %`, a); say(loose <= .006, `chain is ${(loose * 100).toFixed(1)} cm off its eye`, b);
    if (r.hit) { const end = r.links[r.links.length - 1], v = speeds(m.frames.map(W => W[end].p), m.fps), s = Math.max(...v.slice(r.hit + 2, r.hit + Math.round(m.fps * .25))); say(s > .5, 'the end of the chain stops together with the weapon', r.hit) }
  },
  feet(m, r, say) { planted(m, Object.fromEntries(r.ball.map((b, i) => [r.feet[i], b])), say, r) },
  gait(m, r, say) {
    const T = planted(m, r.feet, say, r), land = []; for (const k in T) T[k].forEach(([a]) => { if (a > 0) land.push([a, k]) }); land.sort((a, b) => a[0] - b[0]); const seq = land.map(x => x[1]), i0 = r.order.indexOf(seq[0]), bad = seq.findIndex((k, i) => k !== r.order[(i0 + i) % r.order.length]);
    say(bad < 0, `feet land in the wrong order: ${seq.slice(0, 8).join(', ')}`, bad < 0 ? 0 : land[bad][0]);
    for (const k in T) { const s = T[k].filter(([a, b]) => a > 0 && b < m.frames.length - 1), n = T[k].filter(([a]) => a > 0); if (s.length && n.length > 1) { const d = mean(s.map(([a, b]) => b - a + 1)) / mean(n.slice(1).map((x, i) => x[0] - n[i][0])); say(d >= r.duty[0] && d <= r.duty[1], `${k} is down for ${(d * 100).toFixed(0)} % of a stride, filmed range ${r.duty.map(v => Math.round(v * 100)).join(' to ')}`, s[0][0]) } }
  },
  skirt(m, r, say) {
    const ends = r.columns.map(c => c[c.length - 1]), hip = [], hem = []; let worst = 0, at = 0; const rest = r.columns.map(c => c.slice(1).map((id, j) => len(sub(m.bind[id], m.bind[c[j]]))));
    m.frames.forEach((W, f) => { r.columns.forEach((c, i) => c.slice(1).forEach((id, j) => { const e = Math.abs(len(sub(W[id].p, W[c[j]].p)) / rest[i][j] - 1); if (e > worst) { worst = e; at = f } })); const z = col(W[r.body].R, 2); hip.push(Math.atan2(z[0], z[2])); const c = mul(ends.reduce((a, id) => add(a, W[id].p), [0, 0, 0]), 1 / ends.length); let s = 0, k = 0; ends.forEach((id, i) => { const a = sub(m.bind[id], [0, 0, 0]), q = sub(W[id].p, c), b = mul(ends.reduce((x, e) => add(x, m.bind[e]), [0, 0, 0]), 1 / ends.length), o = sub(a, b); s += q[0] * o[2] - q[2] * o[0]; k += q[0] * o[0] + q[2] * o[2] }); hem.push(Math.atan2(s, k)) });
    say(worst <= .03, `cloth stretches by ${(worst * 100).toFixed(0)} %`, at);
    const open = a => { const o = [a[0]]; for (let i = 1; i < a.length; i++) { let d = a[i] - a[i - 1]; d -= Math.round(d / 2 / Math.PI) * 2 * Math.PI; o.push(o[i - 1] + d) } return o }, H = open(hip), E = open(hem), vH = H.map((v, i) => i ? v - H[i - 1] : 0), vE = E.map((v, i) => i ? v - E[i - 1] : 0);
    if (Math.max(...H) - Math.min(...H) > 1.2) { let best = -1e9, lag = 0; for (let L = -6; L <= Math.round(m.fps * .6); L++) { let s = 0; for (let i = 10; i < vH.length - 10; i++) if (vE[i + L] !== undefined) s += vH[i] * vE[i + L]; if (s > best) { best = s; lag = L } } say(lag >= 1, `the hem turns ${lag < 0 ? 'before' : 'together with'} the hips, as if it were a board`, H.length >> 1); return `hem follows the hips after ${(lag / m.fps).toFixed(2)} s` }
  },
  car(m, r, say) {
    const N = m.frames.length, out = []; for (const [n, w] of Object.entries(r.wheels)) { const c = m.frames.map(W => W[w.hub].p); let roll = 0, spun = 0, side = 0, lift = 0, lf = 0, sf = 0; for (let f = 1; f < N; f++) { const d = sub(c[f], c[f - 1]), ax = col(m.frames[f][w.hub].R, 0), fw = col(m.frames[f][w.hub].R, 2); roll += dot(d, fw); const s = Math.abs(dot(flat(d), ax)) * m.fps; if (s > side) { side = s; sf = f } const q = mm(tr(m.frames[f - 1][w.spin].R), m.frames[f][w.spin].R); spun += Math.atan2(q[2][1], q[2][2]) }
      let bottom = 0; for (let f = 0; f < N; f++) { const on = (r.ground || []).some(([a, b]) => c[f][2] > a - r.radius && c[f][2] < b + r.radius); if (!on) { const g = Math.abs(c[f][1] - r.radius); if (g > lift) { lift = g; lf = f } } } const e = Math.abs(spun * r.radius / (roll || 1) - 1); say(e <= .03, `wheel ${n} turns ${(e * 100).toFixed(0)} % too much or too little for the distance it rolls`, 0); say(side <= .35, `wheel ${n} slides sideways at ${side.toFixed(2)} m/s`, sf); say(lift <= .025, `wheel ${n} is ${(lift * 100).toFixed(1)} cm off the road or in it`, lf) }
    const yaw = R => { const z = col(R, 2); return Math.atan2(z[0], z[2]) }, steer = (f, k) => { let d = yaw(m.frames[f][r.wheels[k].hub].R) - yaw(m.frames[f][r.body].R); return Math.atan2(Math.sin(d), Math.cos(d)) }, P = m.frames.map((_, f) => m.at(f, r.body, r.cg)), v = P.map((p, i) => mul(sub(P[Math.min(N - 1, i + 2)], P[Math.max(0, i - 2)]), m.fps / (Math.min(N - 1, i + 2) - Math.max(0, i - 2)))), acc = v.map((_, i) => mul(sub(v[Math.min(N - 1, i + 2)], v[Math.max(0, i - 2)]), m.fps / (Math.min(N - 1, i + 2) - Math.max(0, i - 2)))); let sf = 0, big = 0; for (let f = 0; f < N; f++) { const s = Math.abs(steer(f, 'FL')); if (s > big) { big = s; sf = f } }
    if (big > 3 * DEG) { const l = steer(sf, 'FL'), q = steer(sf, 'FR'), inner = l > 0 ? l : -q, outer = l > 0 ? q : -l, want = Math.atan(1 / (1 / Math.tan(outer) - r.track / r.wheelbase)); say(Math.abs(inner - want) < 1 * DEG, `inner wheel steers ${(inner / DEG).toFixed(1)} degrees, ${(want / DEG).toFixed(1)} needed for the same turning point`, sf);
      const g = [], lean = []; m.frames.forEach((W, f) => { const x = flat(col(W[r.body].R, 0)), a = dot(flat(acc[f]), unit(x)) / 9.81; if (Math.abs(a) > .15) { g.push(a); lean.push(Math.asin(col(W[r.body].R, 0)[1]) / DEG) } }); if (g.length > 10) { const k = g.reduce((s, a, i) => s + a * lean[i], 0) / g.reduce((s, a) => s + a * a, 0); say(k >= r.rollPerG[0] && k <= r.rollPerG[1], `body leans ${k.toFixed(1)} degrees per g out of the turn, real cars ${r.rollPerG.join(' to ')}`, sf); out.push(`leans ${k.toFixed(1)} degrees per g`) } }
    let br = 0, bf = 0; acc.forEach((a, f) => { const z = unit(flat(col(m.frames[f][r.body].R, 2))), s = dot(flat(a), z); if (s < br) { br = s; bf = f } }); if (br < -3) { const dip = -Math.asin(col(m.frames[bf][r.body].R, 2)[1]) / DEG; say(dip > .2 && dip < 4, `nose ${dip > 0 ? 'dips' : 'rises'} ${Math.abs(dip).toFixed(1)} degrees while braking`, bf); out.push(`nose dips ${dip.toFixed(1)} degrees when braking`) } return out.join(', ');
  }
};
function principal(pts, mid) { let a = [1, 1, 1]; for (let k = 0; k < 20; k++) { let s = [0, 0, 0]; for (const p of pts) { const d = sub(p, mid); s = add(s, mul(d, dot(d, a))) } a = unit(s) } return a }
/* When each foot carries weight: the ball is low and nearly still from one frame to the next. Returns the stretches on the ground. */
function planted(m, feet, say, r) {
  const res = {}; for (const [name, id] of Object.entries(feet)) { const p = m.frames.map(W => W[id].p), low = Math.min(...p.map(q => q[1])), v = speeds(p, m.fps), top = Math.max(...v), on = p.map((q, i) => q[1] < low + (r.lift || .035) && v[i] < Math.max(.35, top * .18)), runs = []; on.forEach((o, i) => { if (!o) return; const l = runs[runs.length - 1]; if (l && i - l[1] <= 3) l[1] = i; else runs.push([i, i]) }); const long = runs.filter(([a, b]) => b - a >= m.fps * (a === 0 || b === p.length - 1 ? .2 : .06)); // cut off by the clip's edge: half a landing proves nothing
     let slide = 0, at = 0; for (const [a, b] of long) { const n = b - a, A = a + Math.round(n * .15), B = b - Math.round(n * .25); if (B - A < 3) continue; const d = len(flat(sub(p[B], p[A]))) * m.fps / (B - A); if (d > slide) { slide = d; at = A } } say(slide <= (r.slide || .08), `${name} slides at ${(slide * 100).toFixed(0)} cm/s while it carries weight`, at); const sink = (r.floorY !== undefined ? r.floorY : m.bind[id][1]) - low; say(sink <= .015 + (r.allowSink || 0), `${name} sinks ${(sink * 100).toFixed(1)} cm into the ground`, p.findIndex(q => q[1] === low)); res[name] = long } return res;
}

function check(scene, rules) {
  const list = rules || scene.mechanics || [], m = list.length ? read(scene) : null, out = [];
  for (const r of list) { const k = KINDS[r.kind], tests = []; if (!k) { out.push({ kind: r.kind, faults: [{ text: 'unknown kind: ' + r.kind, frame: 0 }], tests: 1 }); continue } const note = k(m, r, (ok, text, frame) => tests.push({ ok: !!ok, text, frame })); out.push({ kind: r.kind, tests: tests.length, note: typeof note === 'string' ? note : '', all: tests, faults: tests.filter(t => !t.ok).map(({ text, frame }) => ({ text, frame })) }) }
  return out;
}
module.exports = { check, read, KINDS };
if (require.main === module) {
  const [, , file, rules] = process.argv; if (!file) { console.error('Usage: node tools/check_mechanics.js SCENE.gdk_creator.json [RULES.json]'); process.exit(2) }
  const r = check(JSON.parse(fs.readFileSync(file, 'utf8')), rules && JSON.parse(fs.readFileSync(rules, 'utf8'))); if (!r.length) { console.log('SKIPPED (the scene has no "mechanics" list)'); process.exit(2) }
  let bad = 0; for (const k of r) { bad += k.faults.length; console.log(`${k.faults.length ? 'FAIL' : 'PASS'} ${k.kind}: ${k.tests} tests${k.note ? ', ' + k.note : ''}`); for (const f of k.faults) console.log(`  frame ${f.frame}: ${f.text}`) } process.exit(bad ? 1 : 0);
}
