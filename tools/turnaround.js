/* Bright part colors and pictures in a full circle, on one sheet (needs the playwright package).
   Usage: node tools/turnaround.js SCENE OUT.png [--frames=0,24,31] [--angles=8] [--focus=hand_R] [--size=420] [--pitch=8] [--real]
   SCENE is a .gdk_creator.json file, a .glb or .obj model, or a starter name such as wolf. --real shows the true materials instead.
   Look at the sheet: gaps, loose parts, parts poking through, striped insides (a hole or a flipped face), wrong shapes.
   A close look leaves out parts that stand in front of the lens, so an open sleeve can show its striped inside. */
const fs = require('fs'), path = require('path'), { chromium } = require('playwright');
const args = process.argv.slice(2), [scene, out] = args.filter(a => !a.startsWith('--')), opt = k => (args.find(a => a.startsWith(`--${k}=`)) || '').split('=').slice(1).join('=');
if (!scene || !out) { console.error('Usage: node tools/turnaround.js SCENE OUT.png [--frames=0,24,31] [--angles=8] [--focus=hand_R] [--size=420] [--pitch=8] [--real]'); process.exit(2); }
(async () => {
  const browser = await chromium.launch({ args: ['--use-gl=swiftshader', '--enable-webgl', '--ignore-gpu-blocklist'] });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 800 } });
    await page.goto('file://' + path.resolve(__dirname, '..', 'Creator_Studio.html')); await page.waitForFunction(() => window.creatorScene && creatorScene.state.objects.length);
    if (fs.existsSync(scene)) {
      const low = scene.toLowerCase();
      if (low.endsWith('.json')) await page.evaluate(t => creatorScene.load(JSON.parse(t)), fs.readFileSync(scene, 'utf8'));
      else await page.evaluate(async ([name, b64]) => { const S = creatorScene.state; S.objects.length = 0; creatorScene.refresh(); await creatorScene.importFile(new File([Uint8Array.from(atob(b64), c => c.charCodeAt(0))], name)); }, [path.basename(scene), fs.readFileSync(scene).toString('base64')]);
    } else if (fs.existsSync(path.join(__dirname, 'studio_ui', 'starters', path.basename(scene) + '.json'))) await page.evaluate(k => creatorScene.template(k), scene);
    else throw Error(`there is no file or starter called ${scene}`);
    const o = { focus: opt('focus'), real: args.includes('--real') }; for (const k of ['angles', 'size', 'pitch']) if (opt(k)) o[k] = +opt(k); if (opt('frames')) o.frames = opt('frames').split(',').map(Number);
    const r = await page.evaluate(x => creatorScene.turnaround(x), o);
    fs.writeFileSync(out, Buffer.from(r.png.split(',')[1], 'base64'));
    console.log(`Saved ${out} (${r.width}x${r.height}): ${r.angles} angles, frames ${r.frames.join(', ')}, framed on ${r.framed} of ${r.of} parts${r.framed < r.of && !o.focus ? ' (--focus=all shows the whole scene)' : ''}.`);
    if (r.weak.length) console.log(`${r.weak.length} touching pairs have similar colors, look closer: ${r.weak.slice(0, 5).map(p => p.join(' and ')).join('; ')}`);
  } catch (e) { console.error('FAIL ' + e.message.split('\n')[0]); process.exitCode = 1; } finally { await browser.close(); }
})();
