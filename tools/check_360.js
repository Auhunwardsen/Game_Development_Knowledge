/* The 360 degree check: looks at a model from every side, in the most different poses of its animation, and reports clipping and ballooning cloth (needs the playwright package).
   Usage: node tools/check_360.js SCENE [OUT_FOLDER] [--angles=12] [--poses=10] [--frames=0,24] [--size=560]
   SCENE is a .gdk_creator.json file or a starter name. Run it after every change to a body, its clothes or its motion, not only at the end.
   OUT_FOLDER gets one sheet of the whole model and a close look at each fault, in bright part colors. Look at them too: the check cannot judge shape or style.
   Exit code 0: nothing found. 1: faults. Parts that belong together, such as a strap on a shirt, are listed in the scene under meantToTouch as pairs of names. */
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const args = process.argv.slice(2), [scene, out] = args.filter(a => !a.startsWith('--')), opt = k => (args.find(a => a.startsWith(`--${k}=`)) || '').split('=').slice(1).join('=');
if (!scene) { console.error('Usage: node tools/check_360.js SCENE [OUT_FOLDER] [--angles=12] [--poses=10] [--frames=0,24] [--size=560]'); process.exit(2); }
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } }); await page.addInitScript(() => { window.GDK_SURFACES = 'plain'; });
    await page.goto('file://' + path.resolve(__dirname, '..', 'Creator_Studio.html')); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
    if (fs.existsSync(scene)) await page.evaluate(t => creatorScene.load(JSON.parse(t)), fs.readFileSync(scene, 'utf8')); else await page.evaluate(k => creatorScene.template(k), scene);
    const o = {}; for (const k of ['angles', 'poses', 'size']) if (opt(k)) o[k] = +opt(k); if (opt('frames')) o.frames = opt('frames').split(',').map(Number);
    const r = await page.evaluate(async x => { const r = await creatorScene.lookAround(x); return { lines: r.lines, sunk: r.sunk.map(c => `${c.a} and ${c.b}`), frames: r.frames, pictures: r.pictures }; }, o);
    console.log(`Looked at ${r.pictures} pictures, frames ${r.frames.join(', ')}.`);
    if (!r.pictures) console.log('SKIPPED clipping and cloth: no part is bending wool or leather. Look at the pictures instead.');
    for (const l of r.lines) console.log('FAULT ' + l.text); if (r.sunk.length) console.log('NOTE always joined, look once: ' + r.sunk.join('; '));
    if (out) { fs.mkdirSync(out, { recursive: true }); const shot = async (name, x) => { const q = await page.evaluate(x => creatorScene.turnaround(x), x); fs.writeFileSync(path.join(out, name), Buffer.from(q.png.split(',')[1], 'base64')); };
      await shot('all_around.png', { angles: 8, size: 360, frames: r.frames.filter((_, i) => !(i % Math.ceil(r.frames.length / 4))) });
      const ids = await page.evaluate(() => Object.fromEntries(creatorScene.state.objects.map(o => [o.id, o.name]))); let n = 0; for (const l of r.lines.slice(0, 6)) await shot(`fault_${++n}.png`, { angles: 8, size: 360, frames: [l.frame], focus: ids[l.ids[l.ids.length - 1]] }); }
    console.log(r.lines.length ? `FAIL ${r.lines.length} faults` : r.pictures ? 'PASS' : 'SKIPPED'); process.exitCode = r.lines.length ? 1 : 0;
  } catch (e) { console.error('FAIL ' + e.message.split('\n')[0]); process.exitCode = 1; } finally { await browser.close(); }
})();
