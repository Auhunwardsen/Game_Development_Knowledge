/* Saves a Creator Studio scene as a game-ready model: detail levels, collision, one skeleton (needs the playwright package).
   Usage: node tools/game_ready.js SCENE OUT_FOLDER [--levels=3] [--engine=unreal|godot] [--separate] [--no-bends] [--no-collision] [--pictures]
   SCENE is a .gdk_creator.json file or a starter name. --separate also saves each lower level as its own file. --pictures saves every level and the collision shapes seen from four sides.
   Then run: python3 exams/grade_lod_chain.py OUT/SK_Model.glb SPEC.json and python3 tools/inspect_rig.py OUT/SK_Model.glb */
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const args = process.argv.slice(2), [scene, out] = args.filter(a => !a.startsWith('--')), opt = k => (args.find(a => a.startsWith(`--${k}=`)) || '').split('=')[1], on = k => args.includes('--' + k);
if (!scene || !out) { console.error('Usage: node tools/game_ready.js SCENE OUT_FOLDER [--levels=3] [--engine=unreal|godot] [--separate] [--no-bends] [--no-collision] [--pictures]'); process.exit(2); }
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  try {
    const page = await browser.newPage(); await page.goto('file://' + path.resolve(__dirname, '..', 'Creator_Studio.html')); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
    if (fs.existsSync(scene)) await page.evaluate(t => creatorScene.load(JSON.parse(t)), fs.readFileSync(scene, 'utf8')); else await page.evaluate(k => creatorScene.template(k), scene);
    const r = await page.evaluate(x => {
      const S = creatorScene.state, pack = a => { const u = new Uint8Array(typeof a === 'string' ? new TextEncoder().encode(a) : a); let s = ''; for (let i = 0; i < u.length; i += 32768) s += String.fromCharCode(...u.subarray(i, i + 32768)); return btoa(s); }, root = creatorScene.oneRoot(), bends = x.bends ? creatorScene.softBends() : [], g = creatorScene.gameReady(x); if (g.error) return g;
      const files = g.files.map(f => [f.name, pack(f.data)]);
      if (x.pictures) { const put = (id, m, o) => ({ ...o, id, name: m.name || m.bone || m.part, prim: 'custom', bone: '', pos: [0, 0, 0], rot: [0, 0, 0], scale: [1, 1, 1], mirrorX: false, sculptOffsets: null, bakedMesh: { pos: Array.from(m.pos), uv: m.uv ? Array.from(m.uv) : new Array(m.pos.length / 3 * 2).fill(0), idx: Array.from(m.idx) }, skin: m.skin ? { bones: m.skin.bones, j: Array.from(m.skin.j), w: Array.from(m.skin.w) } : null }), shot = (name, L, q) => { S.objects = L; L.forEach(o => creatorScene.touch(o.id)); creatorScene.refresh(); files.push([name, creatorScene.turnaround({ angles: 4, size: 480, ...q }).png.split(',')[1]]); }, any = S.objects[0];
        g.levels.forEach((_, l) => shot(`level_${l}.png`, g.meshes.map((m, i) => put(`L${l}_${i}`, m[Math.min(l, m.length - 1)], m[0].o)), { frames: [0], real: true })); S.keyframes = { 0: {} }; S.ikFootL = S.ikFootR = false; if (g.shapes.length) shot('collision.png', g.shapes.map((c, i) => put('C' + i, { ...(c.mesh || c), name: c.bone || c.part }, any)), { frames: [0] }); }
      return { root, bends, levels: g.levels, capsules: g.capsules, hulls: g.hulls, fit: g.fit, stays: g.bend, files };
    }, { levels: +(opt('levels') || 3), engine: opt('engine') || 'unreal', separate: on('separate'), collision: !on('no-collision'), bends: !on('no-bends'), pictures: on('pictures') });
    if (r.error) throw Error(r.error); fs.mkdirSync(out, { recursive: true }); for (const [n, b] of r.files) fs.writeFileSync(path.join(out, n), Buffer.from(b, 'base64'));
    r.levels.forEach((l, i) => console.log(`Level ${i}: ${l.triangles} triangles${i ? `, off by ${(l.error * 1000).toFixed(1)} mm, use from about ${Math.max(1, Math.round(l.from))} m` : ''}`));
    console.log(r.capsules ? `Collision: ${r.capsules} capsules, covering ${Math.round(r.fit.covered * 100)}% of the skin` : r.hulls ? `Collision: ${r.hulls} hulls` : 'Collision: none'); if (r.root && r.root.changed) console.log(`Root: ${r.root.had} loose joints now hang from "${r.root.root}"`);
    const B = r.bends.filter(b => b.before && b.after); console.log(B.length ? `Bends: ${r.bends.length} helpers, thinnest spot at 90 degrees ${Math.round(Math.min(...B.map(b => b.before)) * 100)}% before, ${Math.round(Math.min(...B.map(b => b.after)) * 100)}% after` : 'Bends: no helper added'); console.log('Files: ' + r.files.map(f => f[0]).join(', ')); console.log('Not tried in an engine.');
  } catch (e) { console.error('FAIL ' + e.message.split('\n')[0]); process.exitCode = 1; } finally { await browser.close(); }
})();
