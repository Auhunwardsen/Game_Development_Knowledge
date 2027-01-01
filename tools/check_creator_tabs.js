/* Proves that each Creator Studio tab does its job, in a real browser (needs the playwright package).
   Usage: node tools/check_creator_tabs.js [Creator_Studio.html] [--json] [--only=studio:level] [--write-starters]
   Every tab in tools/studio_ui/tab_contract.json must have a test below, so a new tab cannot ship unchecked. */
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const ROOT = path.resolve(__dirname, '..'), args = process.argv.slice(2);
const page0 = path.resolve(args.find(a => a.endsWith('.html')) || path.join(ROOT, 'Creator_Studio.html'));
const only = (args.find(a => a.startsWith('--only=')) || '').slice(7);
const tabs = JSON.parse(fs.readFileSync(path.join(__dirname, 'studio_ui', 'tab_contract.json'), 'utf8')).tabs;

/* Runs inside the page. Each test returns '' when the tab does its job, else what went wrong. */
const jobs = {
  'creator:model': () => { const S = creatorScene.state, n = S.objects.length; document.getElementById('btnDupMesh').click(); const grew = S.objects.length === n + 1; document.getElementById('btnUndo').click();
    return !grew ? 'duplicating a part did nothing' : S.objects.length !== n ? 'undo did not bring the scene back' : (() => { const o = S.objects.find(x => x.bone === 'weapon_R') || S.objects[0], m = document.getElementById('matReal'); S.selMeshId = o.id; creatorScene.refresh(); m.value = 'bronze'; m.dispatchEvent(new Event('change')); return o.metallic === 1 && /^Weighs [\d.]+ kg/.test(document.getElementById('matMass').textContent) ? '' : 'picking a material did not set weight and look'; })(); },
  'studio:model': () => { const m = STUDIO.models[0], o = creatorScene.state.objects[0]; if (!m || m.parts.length < creatorScene.state.objects.length) return 'the scene is not shown';
    const was = o.pos[1], p = m.parts.find(x => x.srcId === o.id); selPartName = p.name; loadPartSliders(); const s = document.getElementById('studio_slPDz'); s.value = '0.1'; tunePart(); [...document.querySelectorAll('#bridge-model button')].find(b => b.textContent === 'Apply to scene').click();
    const now = creatorScene.state.objects[0].pos[1]; return Math.abs(now - was - 0.1) < 1e-6 ? '' : `moving a part up 0.10 m changed the scene by ${(now - was).toFixed(3)} m`; },
  'creator:scan': async () => { const n = creatorScene.state.objects.length; document.querySelector('.scan-sample-btn[data-sample=shield]').click(); await wait(200); document.getElementById('btnScanToRelief3D').click(); await wait(300); return creatorScene.state.objects.length > n ? '' : 'the picture did not become a mesh'; },
  'studio:exchange': () => document.querySelectorAll('#studio_exCatalog a[href^="https://"]').length >= 10 ? '' : 'the free asset list is empty',
  'studio:designer': () => { const n = document.querySelectorAll('#studio_room-designer button').length; [...document.querySelectorAll('#studio_room-designer button')].find(b => b.textContent === 'Progress').click(); return document.querySelectorAll('#studio_room-designer button').length > n ? '' : 'adding an element did nothing'; },
  'creator:export': async () => { const S = creatorScene.state, codes = async () => (await creatorScene.checks()).issues.map(i => i.code); creatorScene.template('boss'); if ((await codes()).includes('loose_part')) return 'a whole model is reported as loose';
    const o = S.objects.find(x => x.bone === 'head') || S.objects[0], was = o.pos.slice(); o.pos = [was[0], was[1] + 1.2, was[2]]; creatorScene.touch(o.id); const hit = (await codes()).includes('loose_part'), hud = document.getElementById('vpGateHud').textContent;
    o.pos = was; creatorScene.touch(o.id); const stale = document.getElementById('vpGateHud'); creatorScene.refresh(); if (!hit) return 'a floating head was not reported'; if (/clean/i.test(hud)) return 'the status light stayed green with a floating head'; if (/clean/i.test(stale.textContent)) return 'an old result counts for a changed scene';
    const g = creatorScene.glb(), dv = new DataView(g); if (dv.getUint32(0, true) !== 0x46546C67 || g.byteLength < 10000) return 'the GLB export is not valid';
    // Every painted part must carry its picture, and the picture must open.
    const n = dv.getUint32(12, true), j = JSON.parse(new TextDecoder().decode(new Uint8Array(g, 20, n))), painted = S.objects.filter(o => o.visible && o.texSlot >= 0); if (!painted.length) return 'the test model has no painted part';
    for (const o of painted) { const m = j.meshes.find(x => x.name.startsWith(o.name)), t = m && j.materials[m.primitives[0].material].pbrMetallicRoughness.baseColorTexture; if (!t) return `${o.name} is painted, but its picture is not in the exported file`; }
    for (const i of j.images) { const v = j.bufferViews[i.bufferView]; try { const b = await createImageBitmap(new Blob([new Uint8Array(g, 28 + n + (v.byteOffset || 0), v.byteLength)], { type: i.mimeType })); if (b.width < 2) throw 0; } catch { return 'a picture in the exported file does not open'; } }
    // Opened again in an empty scene, the file must stand, bend, slide, look and time as it did.
    const part = S.objects.find(o => o.bone === 'head' || o.bone === 'chest'), ids = ['pelvis', 'chest'].filter(i => S.bones.some(b => b.id === i)); S.fps = 60; S.keyframes[0][ids[0]] = { ...S.keyframes[0][ids[0]], tx: 0.07 };
    if (part && ids.length === 2) { const n = part.bakedMesh ? part.bakedMesh.pos.length / 3 : 0; if (n) part.skin = { bones: ids, j: Array.from({ length: n * 4 }, (_, i) => i % 4 === 1 ? 1 : 0), w: Array.from({ length: n * 4 }, (_, i) => i % 4 < 2 ? 0.5 : 0) }; }
    creatorScene.touch(part.id); const F = S.totalFrames, at = f => { const w = creatorScene.world(f); return creatorScene.parts().map(p => { const v = creatorScene.posed(p, w), b = [9e9, 9e9, 9e9, -9e9, -9e9, -9e9]; for (let i = 0; i < v.length; i++) { b[i % 3] = Math.min(b[i % 3], v[i]); b[3 + i % 3] = Math.max(b[3 + i % 3], v[i]); } return b; }); };
    const frames = [0, Math.round(F / 2), F], was2 = frames.map(at), skins = S.objects.filter(o => o.skin).length, pics = painted.length, g2 = creatorScene.glb(); creatorScene.load({ bones: [{ id: 'root', parent: null, rest: [0, 0, 0], len: .1 }], objects: [], keyframes: {}, fps: 24, totalFrames: 24 }); await creatorScene.importFile(new File([g2], 'again.glb'));
    if (S.fps !== 60 || S.totalFrames !== F) return `opened again, the clip runs at ${S.fps} frames a second for ${S.totalFrames} frames, not 60 for ${F}`; if (S.objects.filter(o => o.skin).length !== skins) return 'opened again, the bending skin is gone'; if (S.objects.filter(o => o.scanRgba).length < pics) return 'opened again, painted parts lost their picture';
    let far = 0; frames.forEach((f, i) => at(f).forEach((b, k) => b.forEach((v, q) => { far = Math.max(far, Math.abs(v - was2[i][k][q])); }))); return far < 0.002 ? '' : `opened again, a part stands ${(far * 100).toFixed(1)} cm from its place`; },
  'creator:rig': async () => { const S = creatorScene.state, s = document.getElementById('boneRx'); S.selBoneId = 'head'; S.curFrame = 0; creatorScene.refresh(); s.value = '25'; s.dispatchEvent(new Event('input', { bubbles: true })); s.dispatchEvent(new Event('change', { bubbles: true })); if (Math.abs((S.keyframes[0]?.head?.rx ?? 0) - 25) > 0.5) return 'posing a bone did not set a key';
    const lag = () => { const o = creatorScene.feelOrder(), at = id => Number((o.match(new RegExp(id + ' F([\\d.]+)')) || [])[1]); return at('weapon_R') - at('pelvis'); }, l = document.getElementById('feelLead'), was = lag(); l.value = '0.2'; document.getElementById('btnFeelApply').click(); const c = document.getElementById('dopeCanvas'), keys = c.toDataURL(); S.selBoneId = 'pelvis'; document.getElementById('btnCurves').click(); await wait(200); if (c.toDataURL() === keys) return 'the curves view shows nothing';
    return lag() > was + 1 ? '' : `momentum did not change the swing (hips lead by ${was}, then ${lag()} frames)`; },
  'studio:anim': async () => { const c = STUDIO.clips[0]; if (c?.id !== 'scene-clip') return 'the scene motion is not shown'; if (c.frames.length !== creatorScene.state.totalFrames + 1) return 'the clip has the wrong length';
    const s = document.getElementById('studio_slRel'); s.value = '40'; s.dispatchEvent(new Event('input', { bubbles: true })); [...document.querySelectorAll('#bridge-anim button')].find(b => b.textContent === 'Apply timing to scene').click(); return creatorScene.state.events.hitStart === 40 ? '' : 'retiming the hit did not reach the scene'; },
  'studio:motion': async () => { document.getElementById('studio_moDemo').click(); await wait(300); return Number(document.getElementById('studio_moFrame').max) > 10 ? '' : 'the motion sample did not load'; },
  'creator:vfx': async () => { // Crowded particles must keep their own color and fade at the edge, never pile up into white blocks.
    const soft = async () => { const S = creatorScene.state, keep = S.vfxEmitters, shot = async list => { S.vfxEmitters = list; const im = new Image(); im.src = creatorScene.turnaround({ real: true, frames: [47], angles: 1, size: 300 }).png; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0); return x.getImageData(0, 0, c.width, c.height).data; };
      const none = await shot([]), dust = await shot([{ id: 'v', name: 'Dust', kind: 'dust', bone: 'root', startFrame: 40, endFrame: 56, color: '#B9A58A', rate: 96, speed: 1.2, size: 0.2 }]); S.vfxEmitters = keep; let seen = 0, white = 0, faint = 0; for (let i = 0; i < dust.length; i += 4) { const d = Math.abs(dust[i] - none[i]); if (d < 4) continue; seen++; if (dust[i] > 215 && dust[i+2] > 190 && none[i] < 120) white++; if (d < 60) faint++; }
      return !seen ? 'dust is not drawn' : white > seen * 0.02 ? 'crowded dust burns out to white' : faint < seen * 0.15 ? 'dust has hard edges' : ''; };
    const S = creatorScene.state, n = S.vfxEmitters.length; [...document.querySelectorAll('#drawerVfx button')].find(b => /Shockwave/.test(b.textContent)).click(); const v = S.vfxEmitters.at(-1); return S.vfxEmitters.length === n + 1 && S.bones.some(b => b.id === v.bone) ? await soft() : 'a new effect was not tied to a bone'; },
  'studio:lighting': () => { const c = document.getElementById('studio_litCanvas'), a = c.toDataURL(), s = document.getElementById('studio_slLAz'); s.value = '60'; s.dispatchEvent(new Event('input', { bubbles: true })); return !STUDIO.models.length ? 'the scene is not shown' : c.toDataURL() !== a ? '' : 'turning the light changed nothing'; },
  'creator:paint': () => { const before = creatorScene.sprites()[1].uri; [...document.querySelectorAll('#drawerPaint button')].find(b => b.textContent.trim() === 'Bronze').click(); return creatorScene.sprites()[1].uri !== before ? '' : 'painting changed nothing'; },
  'studio:sprite': async () => { const s = STUDIO.sprites[0]; if (!s) return 'the sprite strip is not shown'; const im = new Image(); im.src = s.data_uri; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0);
    const d = x.getImageData(0, 0, c.width, c.height).data; let on = 0, edge = 0; for (let y = 0; y < c.height; y++) for (let q = 0; q < c.width; q++) if (d[(y * c.width + q) * 4 + 3]) { on++; if (q < 2) edge++; }
    return !on ? 'the baked sprite is empty' : edge ? 'the floor grid is baked into the sprite' : ''; },
  'creator:audio': () => { const S = creatorScene.state, n = S.audioCues.length; document.getElementById('inpCueFrame').value = '30'; document.getElementById('btnAddAudioCue').click(); return S.audioCues.length === n + 1 && S.audioCues.at(-1).frame === 30 ? '' : 'a new sound cue was not added'; },
  'studio:audio': () => { const a = STUDIO.audio.find(x => x.id === 'scene-mix'), S = creatorScene.state; if (!a) return 'the scene mix is missing'; if (a.metrics.lufs < -60) return 'the scene mix is silent';
    const first = Math.min(...S.audioCues.map(c => c.frame)) / S.fps * 1000; const press = t => [...document.querySelectorAll('#bridge-audio button')].find(b => b.textContent === t).click(); press('Hear from'); const far = STUDIO.audio.find(x => x.id === 'test-far'); if (!(far?.metrics.lufs < a.metrics.lufs - 15)) return 'the distance test is not quieter'; press('Repeat test'); if (!STUDIO.audio.some(x => x.id === 'test-repeat')) return 'the repeat test made no sound';
    return Math.abs(a.metrics.onset_ms - first) < 120 ? '' : `the first sound is heard at ${a.metrics.onset_ms} ms, the cue is at ${first.toFixed(0)} ms`; },
  'studio:level': () => { const l = STUDIO.levels[0], n = l?.items.length; if (l?.id !== 'scene-level') return 'the scene actors are not shown'; const press = t => [...document.querySelectorAll('#bridge-level button')].find(b => b.textContent === t).click();
    press('Add actor'); if (l.items.length !== n + 1) return 'adding an actor did nothing'; l.items.at(-1).x = l.items[0].x; l.items.at(-1).y = l.items[0].y; document.getElementById('studio_slCamFov').dispatchEvent(new Event('input')); press('Delete actor'); if (l.items.length !== n) return 'deleting an actor did nothing';
    const g = creatorScene.groups()[0].x; l.items[0].x += 1; press('Apply to scene'); return Math.abs(creatorScene.groups()[0].x - g - 1) < 0.02 ? '' : 'moving an actor did not move it in the scene'; },
  'studio:narrative': async () => { document.getElementById('studio_narSample').click(); await wait(100); document.getElementById('studio_narAudit').click(); await wait(100); return /reach|ending|state/i.test(document.getElementById('studio_room-narrative').innerText) && document.querySelectorAll('#studio_room-narrative button').length > 15 ? '' : 'the story check gave no answer'; }
};

/* The command line uses the same starters as the page. This saves them, or says which saved copy is out of date. */
const STARTERS = ['fighter', 'mage', 'wolf', 'drake', 'hexapod', 'boss', 'digitigrade_biped', 'unguligrade_biped', 'serpentine', 'centaur', 'mech_walker'];
const starterFile = k => path.join(__dirname, 'studio_ui', 'starters', k + '.json');
const starterOf = k => { creatorScene.template(k); const S = creatorScene.state, tracks = {}, r = (v, n) => +(+v || 0).toFixed(n) || 0;
  for (const f of Object.keys(S.keyframes).map(Number).sort((a, b) => a - b)) for (const [b, p] of Object.entries(S.keyframes[f])) { const t = tracks[b] = tracks[b] || { f: [], rx: [], ry: [], rz: [], tx: [], ty: [], tz: [] }; t.f.push(f); for (const c of ['rx', 'ry', 'rz']) t[c].push(r(p[c], 2)); for (const c of ['tx', 'ty', 'tz']) t[c].push(r(p[c], 4)); }
  for (const t of Object.values(tracks)) for (const c of ['rx', 'ry', 'rz', 'tx', 'ty', 'tz']) if (t[c].every(v => !v)) delete t[c];
  const plain = o => Object.fromEntries(Object.entries(o).filter(([, v]) => v !== null && v !== undefined));
  return { gdk_creator_version: '2.0', name: 'GDK_' + k, fps: S.fps, totalFrames: S.totalFrames, interp: S.interp, ikFootL: S.ikFootL, ikFootR: S.ikFootR, coupleWeapon: S.coupleWeapon, phases: S.phases.map(p => ({ name: p.name, start: p.start, end: p.end, color: p.col })),
    events: S.events, sfx: S.sfx, bones: S.bones.map(({ looseBase, plantBase, ...b }) => b), objects: S.objects.map(plain), audioCues: S.audioCues, vfxEmitters: S.vfxEmitters, tracks }; };
const starterText = d => JSON.stringify(d).replace(/,"(events|bones|objects|audioCues|vfxEmitters|tracks)":/g, ',\n"$1":').replace(/\},\{"id"/g, '},\n{"id"').replace(/\},"(\w+)":\{"f"/g, '},\n"$1":{"f"') + '\n';

(async () => {
  const gap = Object.keys(tabs).filter(t => !jobs[t]).concat(Object.keys(jobs).filter(t => !tabs[t]));
  const results = gap.map(t => ({ tab: t, ok: false, why: 'tab list and tests disagree' }));
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  const todo = Object.keys(jobs).filter(t => tabs[t] && (!only || t === only));
  await Promise.all([0, 1, 2].map(async () => { while (todo.length) { const tab = todo.shift(), [app, key] = tab.split(':'), page = await browser.newPage({ viewport: { width: 1440, height: 900 } }), errors = [];
    page.on('pageerror', e => errors.push(e.message)); page.on('dialog', d => d.dismiss());
    let why = '';
    try {
      await page.goto('file://' + page0); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
      await page.evaluate(() => { window.wait = ms => new Promise(r => setTimeout(r, ms)); creatorScene.template('boss'); });
      if (!await page.evaluate(([a, k]) => openCreatorStudioWorkspace(a, k), [app, key])) throw Error('the tab does not open');
      await page.waitForTimeout(900);
      why = await page.evaluate(t => document.getElementById('tab-purpose').textContent.startsWith(t) ? '' : 'the purpose line is missing', tabs[tab].point) || await page.evaluate(`(${jobs[tab]})()`);
      if (!why && app === 'studio') why = await page.evaluate(k => { const room = document.getElementById('studio_room-' + k), b = [...room.querySelectorAll('button')].find(x => x.textContent === 'Focus view'); if (!b) return '';
        const wide = () => [...room.querySelectorAll('canvas')].find(c => c.getClientRects().length).getBoundingClientRect().width, was = wide(); b.click(); const on = b.textContent === 'Exit focus' && wide() > was + 50; b.click(); return on && b.textContent === 'Focus view' ? '' : 'Focus view does nothing'; }, key);
      // Controls a person cannot see or reach are missing controls.
      if (!why) why = await page.evaluate(a => { const r = document.getElementById(a + '-app'), cut = [...r.querySelectorAll('button,select,input')].filter(e => { const b = e.getBoundingClientRect(); return e.getClientRects().length && b.width > 4 && !e.closest('#leftDock,#bottomDock,#topBar') && (b.right > innerWidth + 2 || b.left < -2); }); return cut.length ? `${cut.length} control(s) run off the screen: ${cut.slice(0, 3).map(e => e.id || e.textContent.trim().slice(0, 30)).join(', ')}` : ''; }, app);
    } catch (e) { why = e.message.split('\n')[0]; }
    if (!why && errors.length) why = 'page error: ' + errors[0];
    results.push({ tab, ok: !why, why }); await page.close(); } }));
  if (!only) { const write = args.includes('--write-starters'), old = []; if (write) fs.mkdirSync(path.dirname(starterFile('x')), { recursive: true });
    const left = STARTERS.slice(); await Promise.all([0, 1, 2].map(async () => { while (left.length) { const k = left.shift(), page = await browser.newPage(); await page.goto('file://' + page0); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
      const text = starterText(await page.evaluate(starterOf, k)); if (write) fs.writeFileSync(starterFile(k), text); else if (!fs.existsSync(starterFile(k)) || fs.readFileSync(starterFile(k), 'utf8') !== text) old.push(k);
      const found = await page.evaluate(async () => (await creatorScene.checks()).issues.filter(i => !['mesh_open', 'uv_stretch'].includes(i.code)).map(i => i.code)); if (found.length) results.push({ tab: 'starter:' + k, ok: false, why: 'the full check reports ' + found.join(', ') }); await page.close(); } }));
    results.push({ tab: 'starters', ok: !old.length, why: old.length ? `saved copies differ from the page (${old.join(', ')}). Run with --write-starters.` : '' });
    const page = await browser.newPage(); await page.goto('file://' + page0); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
    // The turnaround: a full circle of pictures, touching parts in different colors, nothing in the scene changed, and a flipped part shows stripes.
    const turn = await page.evaluate(async () => { const S = creatorScene.state, snap = () => JSON.stringify([S.objects, S.curFrame, S.camYaw, S.camDist, S.camTarget, S.camMode, S.shadeMode]);
      const cells = async o => { const r = creatorScene.turnaround(o), im = new Image(); im.src = r.png; await im.decode(); const c = document.createElement('canvas'); c.width = im.width; c.height = im.height; const x = c.getContext('2d'); x.drawImage(im, 0, 0); const d = x.getImageData(0, 0, c.width, c.height).data, seen = new Array(r.angles * r.frames.length).fill(0), edge = seen.slice(), W = o.size, H = W + 22; let stripe = 0;
        for (let y = 0; y < c.height; y++) for (let q = 0; q < c.width; q++) { const k = (y * c.width + q) * 4, v = y % H - 22, a = Math.floor(y / H) * r.angles + Math.floor(q / W), hi = Math.max(d[k], d[k+1], d[k+2]), lo = Math.min(d[k], d[k+1], d[k+2]); if (v < 0) continue; if (hi - lo > 70) { seen[a]++; if (q % W < 2 || q % W > W - 3 || v < 2 || v > W - 3) edge[a]++; } if (hi < 6) stripe++; } return { r, seen, edge, stripe }; };
      for (const k of ['fighter', 'wolf', 'serpentine', 'drake']) { creatorScene.template(k); const was = snap(), { r, seen, edge, stripe } = await cells({ angles: 6, frames: [0, 12], size: 160 }); if (snap() !== was) return k + ': the scene or the view changed';
        if (seen.length !== 12 || seen.some(n => n < 160)) return k + ': a picture is empty'; if (edge.some(Boolean)) return k + ': the model is cut off at the edge of a picture'; if (r.weak.length > r.touching * 0.03) return `${k}: ${r.weak.length} of ${r.touching} touching pairs look alike`; if (stripe > 60) return k + ': a part shows its inside'; }
      creatorScene.template('fighter'); const o = S.objects.find(x => x.bone === 'head'); o.scale = o.scale.map((v, i) => i ? v : -v); creatorScene.touch(o.id); return (await cells({ angles: 6, frames: [0], size: 160 })).stripe > 60 ? '' : 'a part turned inside out was not striped'; });
    results.push({ tab: 'turnaround', ok: !turn, why: turn });
    // The four-legged gaits: clean at every pace, still clean on a body it has not seen, and a wrong travel speed must be caught.
    for (const [k, size] of [['wolf', 1], ['centaur', 1], ['wolf', 1.3]]) { const bad = await page.evaluate(async ([k, size]) => { creatorScene.template(k); const S = creatorScene.state, out = []; if (size !== 1) for (const b of S.bones) if (/^(shin|forearm|foot|hand)_[LR]$/.test(b.id)) b.rest[1] *= size;
        if (size !== 1) S.bones.find(b => b.id === 'pelvis').rest[1] += 0.06; creatorScene.refresh();
        for (const [gait, pace] of [['walk', 0.5], ['walk', 1], ['walk', 1.4], ['trot', 0.7], ['trot', 1], ['trot', 1.4], ['run', 0.7], ['run', 1], ['run', 1.2]]) { const r = creatorScene.gait(gait, pace); if (!r || r.miss > 0.005) { out.push(`no ${gait} at pace ${pace}`); continue; } for (const i of (await creatorScene.checks()).issues) if (!['mesh_open', 'uv_stretch', ...(size === 1 ? [] : ['loose_part', 'clipping'])].includes(i.code)) out.push(`${i.code} in ${gait} at pace ${pace}`); }
        S.events.groundSpeed *= 1.5; creatorScene.refresh(); if (!(await creatorScene.checks()).issues.some(i => i.code === 'foot_slides')) out.push('a wrong travel speed was not noticed'); return out; }, [k, size]);
      results.push({ tab: `gaits:${k}${size === 1 ? '' : ' with longer legs'}`, ok: !bad.length, why: bad.join(', ') }); } }
  await browser.close();
  results.sort((a, b) => Object.keys(tabs).indexOf(a.tab) - Object.keys(tabs).indexOf(b.tab));
  const bad = results.filter(r => !r.ok);
  if (args.includes('--json')) console.log(JSON.stringify({ ok: !bad.length, results }, null, 2));
  else { for (const r of results) console.log(`${r.ok ? 'PASS' : 'FAIL'} ${r.tab}${r.why ? ': ' + r.why : ''}`); console.log(`${results.length - bad.length} of ${results.length} checks pass.`); }
  process.exitCode = bad.length ? 1 : 0;
})();
