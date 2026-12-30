"""Contracts for motion and layout workspaces; no optional model or browser needed."""
import base64,json,re,shutil,subprocess,sys,tempfile,unittest
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import motion_extract as m

class MotionWorkspace(unittest.TestCase):
    def test_stationary_no_motion(self):
        a=np.zeros((60,80),np.uint8)
        self.assertIsNone(m.motion_center(a,a))
        self.assertEqual(m.seed_points(a,a),[])
    def test_template_match_translation(self):
        rng=np.random.default_rng(5); p=rng.integers(0,255,(9,9),dtype=np.uint8)
        a=np.zeros((80,100),np.uint8);b=a.copy()
        a[31:40,40:49]=p;b[34:43,44:53]=p
        self.assertEqual(m.match_point(a,b,44,35)[:2],(48,38))
        self.assertIsNone(m.match_point(a,np.zeros_like(a),44,35))
    def test_observed_sample(self):
        d=json.loads((ROOT/'tools/studio_ui/motion_sample.json').read_text())
        self.assertEqual(d['schema'],m.SCHEMA);self.assertEqual(len(d['frames']),96)
        self.assertEqual(sum(bool(f['points']) for f in d['frames']),95)
        self.assertEqual(len({p['id'] for f in d['frames'] for p in f['points']}),97)
        self.assertFalse(d['training_approved'])
        self.assertRegex(d['source_sha256'],r'^[a-f0-9]{64}$')
        for i,f in enumerate(d['frames']):
            self.assertAlmostEqual(f['t'],i/12,places=5)
            for p in f['points']:
                self.assertTrue(0<=p['x']<=1 and 0<=p['y']<=1)
    @unittest.skipUnless(shutil.which('node'),'node unavailable')
    def test_gltf_actual_sample(self):
        js="const f=require('./tools/studio_ui/motion_gltf.js'),d=require('./tools/studio_ui/motion_sample.json');process.stdout.write(JSON.stringify(f(d,d.frames)))"
        g=json.loads(subprocess.check_output(['node','-e',js],cwd=ROOT,text=True))
        self.assertEqual(g['asset']['version'],'2.0');self.assertEqual(len(g['nodes']),97)
        self.assertEqual(len(g['animations'][0]['channels']),194)
        binary=base64.b64decode(g['buffers'][0]['uri'].split(',')[1]);self.assertEqual(len(binary),g['buffers'][0]['byteLength'])
        self.assertTrue(all(v['byteOffset']%4==0 and v['byteOffset']+v['byteLength']<=len(binary) for v in g['bufferViews']))
        self.assertTrue(all(s['interpolation']=='STEP' for s in g['animations'][0]['samplers']))
    def test_rights_guard(self):
        p=subprocess.run([sys.executable,str(ROOT/'tools/motion_extract.py'),'video.webm','--out','output.json','--license','unknown','--source','unknown'],capture_output=True,text=True)
        self.assertNotEqual(p.returncode,0);self.assertIn('rights',p.stderr)
    def test_workspace_scripts_and_ids(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td)/'studio.html'
            subprocess.run([sys.executable,str(ROOT/'tools/gdk_studio.py'),'--studio','designer','--project-dir',td,'--out',str(out)],check=True,capture_output=True)
            content=out.read_text();ids=re.findall(r'\bid="([^"]+)"',content)
            self.assertEqual(len(ids),len(set(ids)))
            for name in ('designer','motion'):
                self.assertIn('room-'+name,ids)
                js=(ROOT/f'tools/studio_ui/{name}.js').read_text()
                for id_ in set(re.findall(r"\$\('([^']+)'\)",js)):self.assertIn(id_,ids)
            for label in ('Workspace','Art &amp; Motion','World','GUI Designer','Motion Capture'):self.assertIn(label,content)
            self.assertIn('gdk-ui-layout/1',content)

    @unittest.skipUnless(shutil.which('node'),'node unavailable')
    def test_layout_roundtrip_and_rejection(self):
        js="""const normalize=require('./tools/studio_ui/layout_contract.js');const assert=require('assert');
        const item={id:'x1',kind:'button',text:'Play',x:20,y:30,w:200,h:50,fill:'#ffffff',color:'#000000',font:24,radius:8,value:80};
        const layout={schema:'gdk-ui-layout/1',width:960,height:540,background:'#122233',layers:[item]};
        assert.deepStrictEqual(normalize(JSON.parse(JSON.stringify(layout))),layout);
        for(const bad of [{...layout,layers:[item,item]},{...layout,layers:[{...item,x:950}]},{...layout,layers:[{...item,fill:'url(unsafe)'}]},{...layout,schema:'other'}])assert.throws(()=>normalize(bad));"""
        subprocess.run(['node','-e',js],cwd=ROOT,check=True)
