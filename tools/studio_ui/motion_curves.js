/* Speed of the hips and bend of each knee over a clip, and when each foot is down. Pure maths on any rig.
   A weak brake or push-off hides in a picture and shows at once in a curve: a real stop drains speed over several steps,
   and a real push opens the knee while the speed climbs. Reads the scene object that scene_checks.js uses. */
const GDKMotionCurves = (() => {
  'use strict';
  const DEG = 180 / Math.PI, at = m => [m[12], m[13], m[14]], sub = (a, b) => a.map((v, i) => v - b[i]), len = a => Math.hypot(...a);
  /* Legs by bone order, so a body made as one skin has them too: a foot, and the two bones above it. */
  function legs(scene) { const by = {}; scene.bones.forEach(b => by[b.id] = b); return scene.bones.filter(b => /(^|_)(foot|paw|hoof|ankle|pad)(_|\d|$)/i.test(b.id) && by[b.parent] && by[by[b.parent].parent] && !/(^|_)(foot|paw|hoof|ankle|pad)(_|\d|$)/i.test(b.parent)).map(b => ({ foot: b.id, knee: b.parent, hip: by[b.parent].parent })); }
  function curves(scene, worlds) {
    const F = scene.totalFrames, fps = scene.fps, e = scene.events || {}, w = worlds || Array.from({ length: F + 1 }, (_, f) => scene.world(f)), L = legs(scene), by = {}; scene.bones.forEach(b => by[b.id] = b);
    const hip = (scene.bones.find(b => /(^|_)(pelvis|hips?|body)$/i.test(b.id)) || (L[0] && by[by[L[0].hip].parent]) || scene.bones[0] || {}).id; if (!hip || F < 1) return null;
    const go = e.inPlace ? e.groundSpeed || 0 : 0, k = Math.max(1, Math.round(fps * 0.02)), speed = w.map((_, f) => { const a = Math.max(0, f - k), b = Math.min(F, f + k), d = sub(at(w[b][hip]), at(w[a][hip])), t = (b - a) / fps; return Math.hypot(d[0] / t, d[2] / t + go); });
    const rest = scene.rest(), knees = L.map(l => ({ ...l, bend: w.map(m => { const u = sub(at(m[l.knee]), at(m[l.hip])), v = sub(at(m[l.foot]), at(m[l.knee])); return Math.acos(Math.max(-1, Math.min(1, u.reduce((s, x, i) => s + x * v[i], 0) / (len(u) * len(v) || 1)))) * DEG; }),
      down: w.map((m, f) => { const q = m[l.foot][13] - rest[l.foot][13], n = Math.max(1, Math.round(fps * 0.02)), a = at(w[Math.max(0, f - n)][l.foot]), b = at(w[Math.min(F, f + n)][l.foot]), t = (Math.min(F, f + n) - Math.max(0, f - n)) / fps; return q < 0.08 * rest[l.hip][13] && Math.hypot((b[0] - a[0]) / t, (b[2] - a[2]) / t + go) < Math.max(0.35 * rest[l.hip][13], 0.15 * Math.max(...speed)); }) }));
    let brake = 0, push = 0, brakeAt = 0, pushAt = 0; const m = Math.max(1, Math.round(fps * 0.1)); for (let f = m; f <= F; f++) { const a = (speed[f] - speed[f - m]) * fps / m; if (a < brake) { brake = a; brakeAt = f; } if (a > push) { push = a; pushAt = f; } }
    return { hip, fps, speed, knees, top: Math.max(...speed), low: Math.min(...speed), brake, brakeAt, push, pushAt }; }

  /* Draws the curves in a box: speed in blue, one colour per knee, bars for feet on the ground, a line at the frame shown. */
  const COLORS = ['#ffb454', '#ff7ab6', '#8be36a', '#c084fc', '#5fe3b5', '#ffe066'];
  function draw(ctx, c, frame, x, y, w, h) {
    const F = c.speed.length - 1, n = c.knees.length, bar = Math.min(6, 24 / Math.max(1, n)), y0 = y + 16, hh = h - 20 - n * (bar + 1), X = f => x + w * f / F, top = Math.max(0.5, c.top) * 1.08, f0 = Math.max(0, Math.min(F, Math.round(frame)));
    const path = (v, max, col, wide) => { ctx.strokeStyle = col; ctx.lineWidth = wide; ctx.beginPath(); v.forEach((s, f) => { const yy = y0 + hh * (1 - Math.min(1, s / max)); f ? ctx.lineTo(X(f), yy) : ctx.moveTo(X(f), yy); }); ctx.stroke(); };
    ctx.save(); ctx.fillStyle = 'rgba(8,12,22,.82)'; ctx.fillRect(x - 8, y - 4, w + 16, h + 8); ctx.font = '11px sans-serif';
    c.knees.forEach((k, i) => { const col = COLORS[i % COLORS.length], yy = y0 + hh + 3 + i * (bar + 1); path(k.bend, 160, col, 1.2); ctx.fillStyle = col; k.down.forEach((d, f) => { if (d) ctx.fillRect(X(f), yy, Math.max(1, w / F), bar); }); });
    path(c.speed, top, '#58a6ff', 2.2); ctx.strokeStyle = '#fff'; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(X(f0), y0); ctx.lineTo(X(f0), y + h); ctx.stroke();
    let tx = x; const word = (t, col) => { ctx.fillStyle = col; ctx.fillText(t, tx, y + 9); tx += ctx.measureText(t).width + 14; };
    word(`Hips ${c.speed[f0].toFixed(1)} m/s (top ${c.top.toFixed(1)})`, '#58a6ff'); c.knees.slice(0, 4).forEach((k, i) => word(`${k.knee} bend ${k.bend[f0].toFixed(0)}°`, COLORS[i])); if (tx < x + w - 90) word('bars: foot down', '#9fb0cc'); ctx.restore(); }
  return { curves, draw, legs };
})();
if (typeof module !== 'undefined') module.exports = GDKMotionCurves;
