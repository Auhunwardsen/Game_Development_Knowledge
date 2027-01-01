/* Scene bridge: every Studio room works on the scene that is open in Scene Builder, or on a file loaded here. */
(() => {
  'use strict';
  const $ = id => document.getElementById('studio_' + id), C = () => window.creatorScene;
  const el = (tag, props, ...kids) => { const n = Object.assign(document.createElement(tag), props); n.append(...kids); return n; };
  const save = (name, text, type = 'application/json') => { const a = el('a', { href: URL.createObjectURL(new Blob([text], { type })), download: name }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); };
  const say = (room, text) => { const n = document.getElementById('bridge-status-' + room); if (n) n.textContent = text; };
  const mul = (m, p) => [m[0]*p[0]+m[4]*p[1]+m[8]*p[2]+m[12], m[1]*p[0]+m[5]*p[1]+m[9]*p[2]+m[13], m[2]*p[0]+m[6]*p[1]+m[10]*p[2]+m[14]];
  const round = (v, n = 4) => Number(v.toFixed(n));

  // ---- lists: the live scene first, loaded files after it ----
  const put = (list, items) => { for (let i = list.length - 1; i >= 0; i--) if (list[i].live) list.splice(i, 1); list.unshift(...items); };
  function options(id, list, label) { const s = $(id), old = s.selectedOptions[0]?.dataset.key; s.replaceChildren(...list.map((x, i) => { const o = new Option(label(x), i); o.dataset.key = x.id; return o; }));
    const at = list.findIndex(x => x.id === old); s.value = String(Math.max(0, at)); return Math.max(0, at); }

  // ---- model and lighting ----
  function sceneModel(id, file, world) {
    const seen = {}, parts = C().parts().map(p => { const n = seen[p.name] = (seen[p.name] || 0) + 1, src = p.skinned ? p.worldPos(world) : p.pos, m = !p.skinned && world[p.bone], v = [], f = [];
      for (let i = 0; i < src.length; i += 3) { const q = [src[i], src[i+1], src[i+2]]; v.push((m ? mul(m, q) : q).map(x => round(x))); }
      for (let i = 0; i < p.idx.length; i += 3) f.push([p.idx[i], p.idx[i+1], p.idx[i+2]]);
      return { srcId: p.id, name: n > 1 ? `${p.name} ${n}` : p.name, color: p.color || '#8B9BB4', material: 'scene', tris: f.length, has_uv: !!p.uv, texture: null, uv: null,
        pbr: { base: [1,1,1,1], rough: p.roughness ?? 0.6, metal: p.metallic ?? 0, alpha: 'OPAQUE', cutoff: 0.5, aoStrength: 1, normalScale: 1 }, v, f }; });
    return { id, file, live: true, path: '', issues: [], preview_textures: {}, parts, metrics: { total_triangles: parts.reduce((n, p) => n + p.tris, 0) } };
  }
  function syncModels() {
    const f = Math.round(C().state.curFrame);
    put(STUDIO.models, C().state.objects.length ? [sceneModel('scene-rest', 'Current scene, rest pose', C().rest()), sceneModel('scene-pose', `Current scene, frame ${f}`, C().world(f))] : []);
  }
  function openModel() {
    syncModels(); const i = options('modelSelect', STUDIO.models, m => `${m.file} (${m.metrics.total_triangles} tris, ${m.parts.length} parts)`);
    if (!STUDIO.models.length) return;
    const keep = selPartName; selectModel(i); if (STUDIO.models[i].parts.some(p => p.name === keep)) { selPartName = keep; renderPartList(); loadPartSliders(); }
    if (typeof GDKViewUI !== 'undefined') GDKViewUI.reset(); drawModel();
  }
  function applyPart() {
    const m = STUDIO.models[curModelIdx], all = PATCH.models[m?.file] || {}; if (!m || m.id !== 'scene-rest') return say('model', 'Pick "Current scene, rest pose" first.');
    let n = 0; for (const [name, t] of Object.entries(all)) { const p = m.parts.find(x => x.name === name); if (!p) continue;
      const flip = / \(mirrored\)/.test(name) ? -1 : 1; if (C().tunePart(p.srcId, { scale: t.scale || 1, dx: (t.dx || 0) * flip, dy: t.dz || 0, dz: t.dy || 0 })) n++; }
    delete PATCH.models[m.file]; updatePatchUI(); openModel(); say('model', n ? `${n} part(s) changed in the scene. Undo works in Scene Builder.` : 'Nothing to apply yet. Move a slider first.');
  }
  function openLighting() { syncModels(); $('litModelSelect').replaceChildren(...STUDIO.models.map((m, i) => new Option(m.file, i))); if (STUDIO.models.length > 1) $('litModelSelect').value = '1'; drawLighting(); }

  // ---- clip ----
  function sceneClip() {
    const S = C().state, trace = C().clip(), by = Object.fromEntries(S.bones.map(b => [b.id, b])), kid = {};
    for (const b of S.bones) if (b.parent && (!kid[b.parent] || Math.hypot(...b.rest) > Math.hypot(...kid[b.parent].rest))) kid[b.parent] = b;
    const top = id => { while (by[id]?.parent && by[by[id].parent]) id = by[id].parent; return id; }, main = top(by.pelvis ? 'pelvis' : S.bones[0].id); // one actor, or they overlap in a side view
    const limbs = Object.entries(kid).filter(([id, c]) => top(id) === main && by[id]?.parent && Math.hypot(...c.rest) > 1e-4).sort((a, b) => Math.hypot(...b[1].rest) - Math.hypot(...a[1].rest)).slice(0, 36);
    const flat = p => p ? [p[0], p[2]] : null, speed = [0];
    const frames = trace.frames.map((t, i) => { const w = C().world(i), parts = {};
      for (const [id, c] of limbs) { const a = w[id], b = w[c.id]; parts[id] = [[round(a[14]), round(a[13])], [round(b[14]), round(b[13])], round(Math.hypot(...c.rest) * 0.14)]; }
      if (i) { const q = trace.frames[i-1].tip; speed.push(round(Math.hypot(...t.tip.map((v, k) => v - q[k])) * S.fps, 3)); }
      return { i, source: flat(t.source), object: by.weapon_R ? flat(t.object) : null, tip: by.weapon_R ? flat(t.tip) : null, target: null, com: flat(t.com), parts,
        feet: Object.fromEntries(Object.entries(t.feet).map(([k, v]) => [k, { at: flat(v.at), planted: v.planted }])), projectile: null, aoe: null, bvh: [] }; });
    const r = lastReport, cue = (S.audioCues || [])[0], bad = (r?.issues || []).filter(i => i.tier !== 'NOTE').map(i => ({ code: i.code, frame: i.frame, message: i.text }));
    return { id: 'scene-clip', file: 'current_scene.json', live: true, path: '', report: { ok: !bad.length, status: bad.length ? 'WARN' : 'PASS', motion_style: 'current scene', archetypes: [], fps: S.fps, frame_count: frames.length, duration_s: round(frames.length / S.fps, 3),
      height: 1.7, tier1_failures: bad, tier2_advisories: r ? [] : [{ code: 'checking', message: 'Checking the scene...' }], passed_checks: [], telemetry: { tip_speeds_mps: speed, ang_speeds_rads: [], com_heights_m: frames.map(f => f.com[1]) } },
      events: { active_start: S.events.hitStart, active_end: S.events.hitEnd }, sfx_frame: S.events.sfxFrame ?? cue?.frame ?? 0, linked_audio: 'scene-mix', ground: 0, target_radius: 0.08, part_layers: limbs.map(l => l[0]), frames, thumbs: {} };
  }
  let lastReport = null;
  async function openClip() {
    if (!C().state.bones.length) return;
    const fill = () => { const old = $('animSelect').selectedOptions[0]?.dataset.key; put(STUDIO.clips, [sceneClip()]); const i = options('animSelect', STUDIO.clips, c => `${c.id === 'scene-clip' ? 'Current scene' : c.id} (${c.report.motion_style})`);
      syncAudio(); const a = $('animAudioSelect'); a.replaceChildren(new Option('(none)', ''), ...STUDIO.audio.map(x => new Option(x.file, x.id)));
      const at = old ? i : 0; $('animSelect').value = String(at); selectClip(at); };
    lastReport = null; fill(); lastReport = await C().checks(); if (!$('room-anim').classList.contains('active')) return; fill();
  }
  function applyTiming() {
    const c = STUDIO.clips[curClipIdx]; if (c?.id !== 'scene-clip') return say('anim', 'Pick "Current scene" first.');
    C().setTiming({ fps: c.report.fps, hitStart: c.events.active_start, hitEnd: c.events.active_end, sfxFrame: c.sfx_frame }); delete PATCH.clips[c.file]; updatePatchUI(); openClip(); say('anim', 'Hit, sound and speed are set in the scene.');
  }
  function traceClip(name, d) { // the file Validate & Export writes
    if (!Array.isArray(d.frames) || !d.frames.length || !Number.isFinite(d.fps)) throw Error('This is not a motion clip.');
    const up = d.body?.up ?? 2, flat = p => Array.isArray(p) ? [p[0], p[up] ?? p[1]] : null, sp = d.frames.map((f, i) => i && f.tip && d.frames[i-1].tip ? Math.hypot(...f.tip.map((v, k) => v - d.frames[i-1].tip[k])) * d.fps : 0);
    return { id: name.replace(/\.json$/i, ''), file: name, path: '', report: { ok: true, status: 'UNCHECKED', motion_style: d.motion_style || 'loaded', archetypes: [], fps: d.fps, frame_count: d.frames.length, duration_s: d.frames.length / d.fps, height: 1, tier1_failures: [], tier2_advisories: [{ code: 'not_checked', message: 'Loaded file. Run tools/action_forensics.py for a full check.' }], passed_checks: [], telemetry: { tip_speeds_mps: sp, ang_speeds_rads: [], com_heights_m: [] } },
      events: d.events || {}, sfx_frame: d.cues?.sfx?.frame ?? 0, linked_audio: '', ground: d.body?.ground ?? 0, target_radius: d.target_radius ?? 0.08, part_layers: [...new Set(d.frames.flatMap(f => Object.keys(f.parts || {})))],
      frames: d.frames.map((f, i) => ({ i, source: flat(f.source), object: flat(f.object), tip: flat(f.tip), target: flat(f.target), com: flat(f.com), parts: Object.fromEntries(Object.entries(f.parts || {}).map(([k, v]) => [k, [flat(v[0]), flat(v[1]), v[2]]])), feet: Object.fromEntries(Object.entries(f.feet || {}).map(([k, v]) => [k, { at: flat(v.at), planted: !!v.planted }])), projectile: f.projectile?.pos ? { pos: flat(f.projectile.pos), radius: f.projectile.radius || 0.05 } : null, aoe: null, bvh: [] })), thumbs: {} };
  }

  // ---- audio ----
  function wavUri(x, sr) { const b = new DataView(new ArrayBuffer(44 + x.length * 2)), t = (o, s) => [...s].forEach((c, i) => b.setUint8(o + i, c.charCodeAt(0)));
    t(0, 'RIFF'); b.setUint32(4, 36 + x.length * 2, true); t(8, 'WAVEfmt '); b.setUint32(16, 16, true); b.setUint16(20, 1, true); b.setUint16(22, 1, true); b.setUint32(24, sr, true); b.setUint32(28, sr * 2, true); b.setUint16(32, 2, true); b.setUint16(34, 16, true); t(36, 'data'); b.setUint32(40, x.length * 2, true);
    for (let i = 0; i < x.length; i++) b.setInt16(44 + i * 2, Math.round(Math.max(-1, Math.min(1, x[i])) * 32767), true);
    const u = new Uint8Array(b.buffer); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return 'data:audio/wav;base64,' + btoa(s); }
  function audioItem(id, file, x, sr, extra = []) {
    let peak = 0, at = 0, sum = 0, lo = 0, hi = 0, a = 0, b = 0, eL = 0, eM = 0, eH = 0; const kL = 1 - Math.exp(-2 * Math.PI * 250 / sr), kH = 1 - Math.exp(-2 * Math.PI * 4000 / sr);
    for (let i = 0; i < x.length; i++) { const v = Math.abs(x[i]); if (v > peak) { peak = v; at = i; } sum += v * v; a += kL * (x[i] - a); b += kH * (x[i] - b); eL += a * a; eM += (b - a) ** 2; eH += (x[i] - b) ** 2; }
    const on = Math.max(0, x.findIndex(v => Math.abs(v) > peak * 0.05)), all = eL + eM + eH || 1, tail = x.slice(-Math.min(x.length, Math.round(sr * 0.01))).reduce((m, v) => Math.max(m, Math.abs(v)), 0), issues = extra.slice();
    if (peak >= 0.995) issues.push({ code: 'clipping', message: 'The loudest moment hits the limit and will distort', fix_recipe: 'lower Gain Trim' });
    if (peak > 0 && tail > peak * 0.1) issues.push({ code: 'cut_tail', message: 'The sound stops before it fades out', fix_recipe: 'keep more of the tail' });
    if (!peak) issues.push({ code: 'silent', message: 'There is no sound here', fix_recipe: 'bind a cue in SFX Builder' });
    const bins = 240, step = Math.max(1, Math.floor(x.length / bins)), peaks = []; for (let i = 0; i < x.length && peaks.length < bins; i += step) { let m = 0; for (let j = i; j < Math.min(x.length, i + step); j++) m = Math.max(m, Math.abs(x[j])); peaks.push(round(m)); }
    return { id, file, live: id.startsWith('scene-'), path: '', status: issues.length ? 'WARN' : 'PASS', embedded_full: true, issues, peaks, data_uri: wavUri(x, sr),
      metrics: { sample_rate: sr, duration_ms: Math.round(x.length / sr * 1000), lufs: peak ? round(10 * Math.log10(sum / x.length) - 0.7, 1) : -99, onset_ms: Math.round(on / sr * 1000), peak_ms: Math.round(at / sr * 1000), spectrum_low_mid_high_pct: [eL, eM, eH].map(e => Math.round(e / all * 100)) } };
  }
  let audioKey = '';
  function syncAudio() {
    const S = C().state, key = JSON.stringify([S.audioCues, S.sfx, S.fps, S.totalFrames, S.customAudioSamples?.length]); if (key === audioKey && STUDIO.audio.some(a => a.live)) return; audioKey = key;
    const sr = 48000, cues = (S.audioCues || []).filter(c => c.frame <= S.totalFrames), secs = (S.totalFrames + 1) / S.fps, clips = cues.map(c => { const g = C().cueSamples(c), rate = g.sr / sr * (c.pitch || 1); return { c, g, rate, n: Math.floor(g.samples.length / rate) }; });
    const mix = new Float32Array(Math.ceil(Math.max(secs * sr, ...clips.map(k => k.c.frame / S.fps * sr + k.n), 1)));
    for (const k of clips) { const o = Math.round(k.c.frame / S.fps * sr), g = 10 ** (((k.c.gainDb ?? -2) + 2) / 20); for (let i = 0; i < k.n; i++) { const p = i * k.rate, n = Math.floor(p), t = p - n; mix[o + i] += g * ((k.g.samples[n] || 0) * (1 - t) + (k.g.samples[n + 1] || 0) * t); } }
    const close = cues.map(c => cues.filter(d => Math.abs(d.frame - c.frame) / S.fps <= 0.08)).sort((a, b) => b.length - a.length)[0] || [], over = close.length > 2 ? [{ code: 'crowded', message: `${close.length} sounds start together near F${close[0].frame}`, fix_recipe: 'keep one lead sound and drop or move the rest' }] : [];
    const names = [...new Set(cues.map(c => c.sound))].map(s => { const g = C().cueSamples(cues.find(c => c.sound === s)); return audioItem('scene-' + s, s === 'custom' ? 'Loaded recording' : `Cue sound: ${s}`, g.samples, g.sr); });
    Object.keys(decodedAudio).filter(k => k.startsWith('scene-')).forEach(k => delete decodedAudio[k]);
    const sfx = C().sfx(); put(STUDIO.audio, [audioItem('scene-mix', `Scene mix, ${cues.length} cue(s)`, mix, sr, over), audioItem('scene-sfx', 'SFX Builder sound', sfx.samples, sfx.sr), ...names]);
  }
  // Listening tests: the picked sound from a distance, or six times in a row with and without small changes.
  function picked() { const a = STUDIO.audio[Number($('audioSelect').value)], s = atob(a.data_uri.split(',')[1]), n = (s.length - 44) >> 1, x = new Float32Array(n); for (let i = 0; i < n; i++) { const v = s.charCodeAt(44 + i*2) | s.charCodeAt(45 + i*2) << 8; x[i] = (v > 32767 ? v - 65536 : v) / 32768; } return { a, x, sr: a.metrics.sample_rate }; }
  function test(id, name, x, sr) { delete decodedAudio[id]; const i = add(STUDIO.audio, audioItem(id, name, x, sr)); options('audioSelect', STUDIO.audio, a => `${a.file} (${a.metrics.lufs} LUFS, ${a.metrics.duration_ms}ms)`); $('audioSelect').value = String(i); selectAudio(i); }
  let source = null; const original = () => { const p = picked(); return source = p.a.id.startsWith('test-') && source ? source : p; };
  function hearFrom() { const m = Math.max(1, Number(document.getElementById('bridge-metres').value) || 10), { a, x, sr } = original(), y = new Float32Array(x.length), k = 1 - Math.exp(-2 * Math.PI * Math.min(sr * 0.45, 20000 / (1 + m / 15)) / sr); let s = 0; for (let i = 0; i < x.length; i++) { s += k * (x[i] - s); y[i] = s / m; } test('test-far', `${a.file}, heard from ${m} m`, y, sr); say('audio', `${(20 * Math.log10(m)).toFixed(0)} dB quieter than at 1 m. Play it: can you still tell what hit?`); }
  function repeat() { const { a, x, sr } = original(), gap = Math.round(Math.max(0.3, Math.min(0.9, x.length / sr)) * sr), y = new Float32Array(gap * 12 + x.length), vary = [0, 0.04, -0.05, 0.02, -0.03, 0.05]; for (let n = 0; n < 12; n++) { const v = n < 6 ? 0 : vary[n - 6], r = 1 + v, g = 0.7 * (1 - Math.abs(v) * 3); for (let i = 0; i * r < x.length - 1; i++) { const p = i * r, q = Math.floor(p); y[n * gap + i] += g * (x[q] + (x[q+1] - x[q]) * (p - q)); } } test('test-repeat', `${a.file}, repeat test`, y, sr); say('audio', 'Six identical plays, then six with small changes. If the first six feel like a machine, give the game variations.'); }
  function openAudio() { syncAudio(); selectAudio(options('audioSelect', STUDIO.audio, a => `${a.file} (${a.metrics.lufs} LUFS, ${a.metrics.duration_ms}ms)`)); }

  // ---- sprite ----
  function openSprite() {
    const shots = C().sprites().map(s => ({ id: 'scene-' + s.id, file: s.name, live: true, path: '', metrics: { width: s.width, height: s.height }, data_uri: s.uri }));
    Object.keys(spriteImgs).filter(k => k.startsWith('scene-')).forEach(k => delete spriteImgs[k]); put(STUDIO.sprites, shots);
    const used = {}; C().state.objects.forEach(o => { const c = (o.color || '').toUpperCase(); if (/^#[0-9A-F]{6}$/.test(c)) used[c] = (used[c] || 0) + 1; });
    if (!STUDIO.palette.length || STUDIO.palette.live) { STUDIO.palette.splice(0, Infinity, ...Object.keys(used).sort((a, b) => used[b] - used[a]).slice(0, 20)); STUDIO.palette.live = true;
      $('paletteBar').replaceChildren(...STUDIO.palette.map(h => { const s = el('button', { type: 'button', className: 'swatch', title: h, ariaLabel: 'Scene colour ' + h, onclick: () => { $('eyedropReadout').textContent = 'Scene colour: ' + h; } }); s.style.cssText = `background:${h};width:20px;height:20px;min-height:0;padding:0`; return s; })); }
    selectSprite(options('spriteSelect', STUDIO.sprites, s => `${s.file} (${s.metrics.width}x${s.metrics.height})`));
  }

  // ---- level ----
  const radius = it => (it.r || 0.45) * (it.scale || 1);
  function openLevel() {
    const old = STUDIO.levels.find(l => l.id === 'scene-level'), items = C().groups().map(g => ({ key: 'scene:' + g.id, kind: g.name, x: round(g.x, 2), y: round(g.z, 2), z: 0, yaw: 0, scale: 1, r: g.r, was: [round(g.x, 2), round(g.z, 2)] }));
    const extra = old ? old.items.filter(i => !i.key.startsWith('scene:')) : [];
    put(STUDIO.levels, [{ id: 'scene-level', file: 'Current scene', live: true, path: '', camera: old?.camera || { pos: [0, -9, 4], target: [0, 0, 1], fov: 45 }, items: [...items, ...extra] }]);
    showLevel(options('lvlSelect', STUDIO.levels, l => `${l.file} (${l.items.length} actors)`));
  }
  function showLevel(i) { $('lvlSelect').value = String(i); selectLevel(i); levelCheck(); }
  function levelCheck() {
    const l = STUDIO.levels[curLvlIdx]; if (!l) return; const hit = [], out = [], c = l.camera, ang = Math.atan2((c.target?.[1] ?? 0) - c.pos[1], (c.target?.[0] ?? 0) - c.pos[0]), half = (c.fov || 45) * Math.PI / 360;
    l.items.forEach((a, i) => { l.items.slice(i + 1).forEach(b => { if (Math.hypot(a.x - b.x, a.y - b.y) < radius(a) + radius(b)) hit.push(`${a.kind} and ${b.kind}`); });
      const d = Math.atan2(a.y - c.pos[1], a.x - c.pos[0]) - ang; if (Math.abs(Math.atan2(Math.sin(d), Math.cos(d))) > half) out.push(a.kind); });
    say('level', [hit.length ? 'Overlapping: ' + hit.slice(0, 3).join(', ') + '.' : 'No actors overlap.', out.length ? 'Outside the camera: ' + out.slice(0, 4).join(', ') + '.' : 'All actors are in view.'].join(' '));
  }
  function addActor() { const l = STUDIO.levels[curLvlIdx], n = document.getElementById('bridge-actor'); if (!l) return; const kind = n.value.trim() || 'Actor';
    l.items.push({ key: 'added:' + Date.now().toString(36) + l.items.length, kind, x: 0, y: 2, z: 0, yaw: 0, scale: 1 }); n.value = ''; refreshLevel(l.items.length - 1); }
  function dropActor() { const l = STUDIO.levels[curLvlIdx], it = l?.items[selItemIdx]; if (!it) return; if (it.key.startsWith('scene:')) return say('level', 'This actor is part of the scene. Delete it in Scene Builder.'); l.items.splice(selItemIdx, 1); refreshLevel(0); }
  function refreshLevel(sel) { const l = STUDIO.levels[curLvlIdx]; $('lvlSelect').options[curLvlIdx].text = `${l.file} (${l.items.length} actors)`; selItemIdx = Math.max(0, sel); renderLevelList(); syncLevelSliders(); drawLevel(); levelCheck(); }
  function saveLevel() { const l = STUDIO.levels[curLvlIdx]; if (l) save('stage_layout.json', JSON.stringify({ camera: l.camera, layout: l.items.map(i => [i.kind, i.x, i.y, i.z, i.yaw, i.scale]) }, null, 2)); }
  function applyLevel() { const l = STUDIO.levels[curLvlIdx]; if (l?.id !== 'scene-level') return say('level', 'Pick "Current scene" first.'); let n = 0;
    for (const i of l.items) if (i.was && (i.x !== i.was[0] || i.y !== i.was[1])) { C().moveGroup(i.key.slice(6), i.x - i.was[0], i.y - i.was[1]); n++; } delete PATCH.levels[l.file]; updatePatchUI(); openLevel(); if (n) say('level', `${n} actor(s) moved in the scene.`); }
  function readLevel(name, d) { const raw = Array.isArray(d.layout) ? d.layout.map(r => ({ kind: String(r[0]), x: +r[1], y: +r[2], z: +(r[3] || 0), yaw: +(r[4] || 0), scale: +(r[5] || 1) })) : ['entities', 'actors', 'spawns', 'nodes', 'objects'].map(k => d[k]).find(Array.isArray)?.map(e => { const p = e.pos || e.position || [e.x || 0, e.y || 0, e.z || 0]; return { kind: String(e.type || e.name || 'Actor'), x: +p[0], y: +p[1], z: +(p[2] || 0), yaw: +(e.yaw || 0), scale: +(e.scale || 1) }; });
    for (const k of ['hero', 'boss']) if (raw && Array.isArray(d[k])) raw.push({ kind: k.toUpperCase(), x: +d[k][0], y: +d[k][1], z: +(d[k][2] || 0), yaw: 0, scale: 1 });
    if (!raw || raw.some(i => ![i.x, i.y, i.z, i.yaw, i.scale].every(Number.isFinite))) throw Error('This is not a level layout.');
    const c = d.camera && Array.isArray(d.camera.pos) ? d.camera : { pos: [0, -18, 5.5], target: [0, 0, 2], fov: 45 }; return { id: 'file-' + name, file: name, path: '', camera: c, items: raw.map((i, n) => ({ key: 'layout:' + n, ...i })) }; }

  // ---- files and buttons ----
  const add = (list, item) => { const i = list.findIndex(x => x.id === item.id); if (i >= 0) list.splice(i, 1, item); else list.push(item); return list.indexOf(item); };
  const loaders = {
    model: ['.glb,.obj,.json', async f => { await C().importFile(f); openModel(); return `${f.name} was added to the scene.`; }],
    lighting: ['.glb,.obj,.json', async f => { await C().importFile(f); openLighting(); return `${f.name} was added to the scene.`; }],
    anim: ['.json', async f => { const d = JSON.parse(await f.text()); if (d.gdk_creator_version) { C().load(d); await openClip(); return `${f.name} is open as the scene.`; } const i = add(STUDIO.clips, traceClip(f.name, d)); options('animSelect', STUDIO.clips, c => `${c.id === 'scene-clip' ? 'Current scene' : c.id} (${c.report.motion_style})`); $('animSelect').value = String(i); selectClip(i); return `${f.name} loaded.`; }],
    audio: ['audio/*', async f => { if (!actx) actx = new (window.AudioContext || window.webkitAudioContext)(); const b = await actx.decodeAudioData(await f.arrayBuffer()), x = new Float32Array(b.length); for (let c = 0; c < b.numberOfChannels; c++) { const d = b.getChannelData(c); for (let i = 0; i < x.length; i++) x[i] += d[i] / b.numberOfChannels; }
      const id = 'file-' + f.name; delete decodedAudio[id]; const i = add(STUDIO.audio, audioItem(id, f.name, x, b.sampleRate)); options('audioSelect', STUDIO.audio, a => `${a.file} (${a.metrics.lufs} LUFS, ${a.metrics.duration_ms}ms)`); $('audioSelect').value = String(i); selectAudio(i); return `${f.name} loaded.`; }],
    sprite: ['image/png,image/webp,image/jpeg', async f => { const uri = await new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result); r.onerror = no; r.readAsDataURL(f); }), im = new Image(); await new Promise((ok, no) => { im.onload = ok; im.onerror = () => no(Error('This picture could not be read.')); im.src = uri; });
      const id = 'file-' + f.name; delete spriteImgs[id]; const i = add(STUDIO.sprites, { id, file: f.name, path: '', metrics: { width: im.width, height: im.height }, data_uri: uri }); options('spriteSelect', STUDIO.sprites, s => `${s.file} (${s.metrics.width}x${s.metrics.height})`); $('spriteSelect').value = String(i); selectSprite(i); return `${f.name} loaded.`; }],
    level: ['.json', async f => { const i = add(STUDIO.levels, readLevel(f.name, JSON.parse(await f.text()))); options('lvlSelect', STUDIO.levels, l => `${l.file} (${l.items.length} actors)`); showLevel(i); return null; }]
  };
  const rooms = { model: openModel, lighting: openLighting, anim: openClip, audio: openAudio, sprite: openSprite, level: openLevel };
  const extras = { model: [['Apply to scene', applyPart]], anim: [['Apply timing to scene', applyTiming]], audio: [['Hear from', hearFrom], ['Repeat test', repeat]], level: [['Add actor', addActor], ['Delete actor', dropActor], ['Save layout', saveLevel], ['Apply to scene', applyLevel]] };
  function dress(room) {
    if (document.getElementById('bridge-' + room)) return;
    const [accept, load] = loaders[room], file = el('input', { type: 'file', accept, hidden: true }), bar = el('div', { id: 'bridge-' + room, className: 'bridge-bar' });
    file.onchange = async () => { const f = file.files[0]; file.value = ''; if (!f) return; try { const t = await load(f); if (t) say(room, t); } catch (e) { say(room, `${f.name} was not loaded: ${e.message}`); } };
    bar.append(el('button', { type: 'button', textContent: 'Load file', onclick: () => file.click() }), file);
    if (room === 'level') bar.append(el('input', { id: 'bridge-actor', type: 'text', placeholder: 'Actor name', ariaLabel: 'New actor name', maxLength: 40 }));
    if (room === 'audio') bar.append(el('input', { id: 'bridge-metres', type: 'number', min: 1, max: 200, value: 15, ariaLabel: 'Distance in metres', title: 'Distance in metres' }));
    for (const [t, fn] of extras[room] || []) bar.append(el('button', { type: 'button', textContent: t, onclick: fn }));
    bar.append(el('span', { id: 'bridge-status-' + room, role: 'status' })); $('room-' + room).querySelector('.ws-heading, .anim-heading, header, h1').append(bar);
  }

  // ---- words: what the terms mean and where to see them, for the open tab first ----
  function showWords(tab) { const list = window.CREATOR_WORDS || [], box = document.getElementById('tab-words'), btn = document.getElementById('tab-words-btn'); if (!box) return; const find = el('input', { type: 'search', placeholder: 'Find a word', ariaLabel: 'Find a word' }), rows = el('dl');
    const fill = () => { const q = find.value.trim().toLowerCase(), hit = list.filter(w => q ? (w.word + ' ' + w.means).toLowerCase().includes(q) : w.tabs.includes(tab)); rows.replaceChildren(...hit.flatMap(w => [el('dt', { textContent: w.word }), el('dd', {}, w.means, el('i', { textContent: w.where }))])); if (!hit.length) rows.append(el('dd', { textContent: 'No word found.' })); };
    find.oninput = fill; fill(); box.replaceChildren(find, rows); btn.onclick = () => { box.hidden = !box.hidden; btn.setAttribute('aria-expanded', String(!box.hidden)); }; }

  document.addEventListener('creator-workspace', e => { const { app, key } = e.detail;
    const t = (window.CREATOR_TABS || {})[app + ':' + key], n = document.getElementById('tab-purpose'); if (n && t) { n.replaceChildren(el('b', { textContent: t.point }), ' ', el('span', { textContent: t.limit })); n.title = t.point + ' ' + t.limit; }
    showWords(app + ':' + key);
    if (app !== 'studio' || !rooms[key] || !C()) return; dress(key); rooms[key](); });
  for (const id of ['lvlCanvas', 'slLX', 'slLY', 'slLScl', 'slCamFov', 'lvlSelect']) $(id)?.addEventListener(id === 'lvlCanvas' ? 'mouseup' : 'input', () => setTimeout(levelCheck, 0));
})();
