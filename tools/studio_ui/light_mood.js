/* Light and lens: turns an hour, clouds and fog into sun, sky, haze and exposure, finds the lamps in a scene, and works out blur from a real lens.
   Light colors follow measured color temperatures: flame 1900 K, low sun 2000 K, day 5500 K, moon 4100 K seen as cool blue. Facts and sources: research/sheets/light-and-lens.json */
const GDKLightMood = (() => {
  'use strict';
  const MOODS = { studio: { label: 'Photo studio' }, noon: { label: 'Noon', hour: 12.5, cloud: 0, fog: 0.08 }, sunset: { label: 'Sunset', hour: 17.68, cloud: 0.05, fog: 0.22 }, dusk: { label: 'Dusk', hour: 18.5, cloud: 0.1, fog: 0.25 }, overcast: { label: 'Overcast', hour: 14, cloud: 0.95, fog: 0.35 }, night: { label: 'Night', hour: 23, cloud: 0, fog: 0.2 } };
  const LIGHT = { mood: 'studio', hour: 12.5, cloud: 0, fog: 0.1, exposure: 0, lamps: true }, LENS = { mm: 31, stop: 0, glow: 0, gray: false }, STOPS = [0, 8, 4, 2, 1.2, .7], FILM = 24; // film height in mm, full frame
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v)), mix = (a, b, t) => a + (b - a) * t, mix3 = (a, b, t) => a.map((v, i) => mix(v, b[i], t)), lum = c => c[0] * .2126 + c[1] * .7152 + c[2] * .0722;
  const num = (v, d, a, b) => Number.isFinite(Number(v)) && v !== null && v !== '' ? clamp(Number(v), a, b) : d;
  /* Anything read from a file goes through here. */
  function clean(d) { d = d || {}; const mood = MOODS[d.mood] ? d.mood : 'studio', p = MOODS[mood]; return { mood, hour: num(d.hour, p.hour ?? 12.5, 0, 24), cloud: num(d.cloud, p.cloud ?? 0, 0, 1), fog: num(d.fog, p.fog ?? .1, 0, 1), exposure: num(d.exposure, 0, -3, 3), lamps: d.lamps !== false }; }
  function cleanLens(d) { d = d || {}; const s = Number(d.stop) || 0; return { mm: num(d.mm, 31, 14, 200), stop: STOPS.includes(s) ? s : 0, glow: num(d.glow, 0, 0, 1), gray: d.gray === true }; }
  /* Linear color of a glowing body at this temperature, brightest channel 1 (fit by Tanner Helland, 1000 to 40000 K). */
  function kelvin(k) { const t = clamp(k, 1000, 40000) / 100, r = t <= 66 ? 255 : 329.699 * Math.pow(t - 60, -.1332), g = t <= 66 ? 99.4708 * Math.log(t) - 161.1196 : 288.1222 * Math.pow(t - 60, -.0755), b = t >= 66 ? 255 : t <= 19 ? 0 : 138.5177 * Math.log(t - 10) - 305.0448; const c = [r, g, b].map(v => Math.pow(clamp(v, 0, 255) / 255, 2.2)), m = Math.max(...c); return c.map(v => v / m); }
  /* Height of the sun in degrees: up at 6, highest at 12, down at 18. */
  const sunHeight = hour => 62 * Math.sin((hour - 6) / 12 * Math.PI);
  // Sky by sun height: top, horizon, ground bounce (all linear), strength of the sun, its temperature, and how far the camera opens.
  const SKY = [
    [-18, [.0022, .0042, .0115], [.0062, .0100, .0205], [.004, .005, .007], 0, 2000, 6.5],
    [-8, [.012, .022, .060], [.050, .050, .085], [.010, .010, .014], 0, 2000, 4.2],
    [-3, [.050, .080, .18], [.36, .20, .15], [.035, .030, .032], .12, 1900, 2.0],
    [2, [.13, .20, .38], [1.0, .46, .17], [.10, .075, .055], 1.9, 2100, 1.05],
    [10, [.17, .31, .60], [.95, .58, .31], [.17, .14, .10], 3.4, 3400, .80],
    [30, [.17, .36, .78], [.62, .75, .92], [.24, .21, .16], 4.6, 5000, .66],
    [62, [.15, .34, .80], [.55, .72, .95], [.27, .25, .20], 5.0, 5500, .62]];
  function band(h) { h = clamp(h, SKY[0][0], SKY[SKY.length-1][0]); let i = 0; while (i < SKY.length - 2 && h > SKY[i+1][0]) i++; const a = SKY[i], b = SKY[i+1], t = (h - a[0]) / (b[0] - a[0]); return { top: mix3(a[1], b[1], t), horizon: mix3(a[2], b[2], t), ground: mix3(a[3], b[3], t), sun: mix(a[4], b[4], t), k: mix(a[5], b[5], t), open: mix(a[6], b[6], t) }; }
  const dirOf = (high, round) => { const h = high * Math.PI / 180; return [Math.sin(round) * Math.cos(h), Math.sin(h), Math.cos(round) * Math.cos(h)]; };
  /* Everything the shader needs. turn (radians) swings sun and moon around the scene. null means the photo studio. */
  function place(light, turn = 0) {
    const L = clean(light); if (L.mood === 'studio') return null;
    const high = sunHeight(L.hour), B = band(high), c = L.cloud, sunDir = dirOf(high, 2.25 + turn), day = clamp((high + 8) / 14, 0, 1), night = high < -6, moonDir = dirOf(42, 5.4 + turn);
    const gray = lum(mix3(B.top, B.horizon, .5)) * mix(1, .9, c), flat = [gray * .95, gray, gray * 1.07], top = mix3(B.top, flat, c), horizon = mix3(B.horizon, flat.map(v => v * 1.12), c);
    const moon = [.050, .078, .135].map(v => v * clamp((-6 - high) / 8, 0, 1) * mix(1, .25, c)), sun = kelvin(B.k).map(v => v * B.sun * Math.pow(1 - c, 1.6)), key = night ? moon : sun.map(v => v + .0);
    return { mood: L.mood, height: high, night, keyDir: night ? moonDir : high < 1.5 ? dirOf(1.5, 2.25 + turn) : sunDir, key, discDir: night ? moonDir : sunDir, disc: night ? [.55, .62, .75].map(v => v * (1 - c)) : kelvin(Math.max(B.k, 2300)).map(v => v * 9 * day * Math.pow(1 - c, 3)),
      top, horizon, ground: B.ground.map(v => v * mix(1, .8, c)), glow: sun.map(v => v * mix(.16, .05, clamp(high / 40, 0, 1)) * (1 - c)), stars: clamp((-7 - high) / 7, 0, 1) * (1 - c), cloud: c, fog: .003 + L.fog * L.fog * .11, soft: mix(1, 9, c), ambient: mix(2.4, 1.15, clamp((high + 10) / 14, 0, 1)), exposure: B.open * mix(1, 1.18, c) * Math.pow(2, L.exposure) };
  }
  const STUDIO = { key: [1.55, 1.42, 1.26], fill: [.30, .40, .54] };

  /* Lamps: every glowing part lights what is near it. parts: [{ id, color (linear), glow, box: { lo, hi } }]. Close ones, such as the tongues of one flame, count as one.
     The strength follows the size that is really seen, so a flame that shrinks to nothing stops giving light. */
  function lamps(parts, most = 4, look = null) {
    const list = []; for (const p of parts) { const size = p.box.hi.map((v, k) => v - p.box.lo[k]); if (!size.every(Number.isFinite) || p.box.hi[1] < -3) continue; // parts that wait their turn are parked deep under the ground
      const area = (size[0] * size[1] + size[1] * size[2] + size[0] * size[2]) / 3; if (area < 1e-6) continue;
      const at = p.box.lo.map((v, k) => v + size[k] / 2), power = Math.min(.9, area * 16 * (p.glow || 1)), near = list.find(l => Math.hypot(...l.at.map((v, k) => v - at[k])) < Math.max(.3, l.size));
      if (near) { const t = power / (power + near.sum); near.at = mix3(near.at, at, t); near.color = mix3(near.color, p.color, t); near.sum += power; near.power = Math.max(near.power, power); near.size = Math.max(near.size, ...size.map(v => v / 2)); } else list.push({ at, color: p.color, power, sum: power, size: Math.max(...size) / 2 }); }
    const seen = l => look ? l.power / (1 + l.at.reduce((s, v, k) => s + (v - look[k]) ** 2, 0) / 9) : l.power; // lamps far from what is looked at give way
    return list.sort((a, b) => seen(b) - seen(a)).slice(0, most).map(l => ({ at: l.at, size: l.size, light: l.color.map(v => v * l.power) }));
  }
  /* Light color of a part, with a little white because eye and camera adapt to a flame: the brightness-weighted mean of its picture, or its own color. Returned linear, brightest channel 1. */
  function glowColor(rgb, rgba) { let c = rgb; if (rgba && rgba.length) { const s = [0, 0, 0]; let w = 0; for (let i = 0; i < rgba.length; i += 4) { const q = [rgba[i], rgba[i+1], rgba[i+2]].map(v => Math.pow(v / 255, 2.2)), k = rgba[i+3] / 255 * Math.max(...q); for (let j = 0; j < 3; j++) s[j] += q[j] * k; w += k; } if (w > 0) c = s.map(v => v / w); } const m = Math.max(...c, 1e-4); return c.map(v => .84 * v / m + .16); }

  /* Lens. fov in radians from top to bottom; stay: how much farther the camera stands so the subject keeps its size. */
  const fov = mm => 2 * Math.atan(FILM / 2 / mm), BASE = 42 * Math.PI / 180, stay = mm => Math.abs(mm - 31) < .5 ? 1 : Math.tan(BASE / 2) / Math.tan(fov(mm) / 2);
  const view = lens => { const mm = cleanLens(lens).mm; return Math.abs(mm - 31) < .5 ? { fov: BASE, stay: 1 } : { fov: fov(mm), stay: stay(mm) }; };
  /* Width of the blur spot of a far point as a share of picture height; multiply by |d - focus| / d for a point at distance d (metres). */
  const spot = (lens, focus) => { const L = cleanLens(lens); return L.stop ? L.mm * L.mm / (L.stop * Math.max(1, focus * 1000 - L.mm)) / FILM : 0; };
  return { MOODS, LIGHT, LENS, STOPS, STUDIO, clean, cleanLens, kelvin, sunHeight, place, lamps, glowColor, view, spot, lum };
})();
if (typeof module !== 'undefined') module.exports = GDKLightMood;
