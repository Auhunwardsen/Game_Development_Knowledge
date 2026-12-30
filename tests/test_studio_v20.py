"""Golden/broken-twin tests for V20 recovery, bounded operations and native asset validation."""
import json, pathlib, shutil, struct, subprocess, tempfile, unittest, sys, wave
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import studio_preflight as P, studio_delivery as D
PRE="const W=require('./tools/studio_ui/workbench_core.js'),S=require('./tools/studio_ui/skeleton_core.js'),C=require('./tools/studio_ui/production_core.js'),G=require('./tools/studio_ui/rotation_gltf.js'),A=require('assert');\nconst row=(id,deps=[])=>({id,name:id,type:'model',deps});\n"
@unittest.skipUnless(shutil.which('node'),'Node missing')
class Workbench(unittest.TestCase):
    def js(self,code):
        r=subprocess.run(['node','-e',PRE+code],cwd=ROOT,capture_output=True,text=True,timeout=20);self.assertEqual(r.returncode,0,r.stderr)
    def test_registry_and_history(self):self.js("const h=W.history(W.empty('x'));h.commit(W.merge(h.get(),[row('a'),row('b',['a'])]));A.equal(h.get().assets.length,2);h.undo();A.equal(h.get().assets.length,0);h.redo();A.equal(h.get().assets.length,2);const n=W.remove(h.get(),'a');A.deepEqual(n.assets[0].deps,[]);")
    def test_reject_cycles_duplicates_unresolved(self):self.js("const s=W.empty('x');A.throws(()=>W.validate({...s,assets:[row('a',['b']),row('b',['a'])]}));A.throws(()=>W.validate({...s,assets:[row('a',['z'])]}));A.throws(()=>W.validate({...s,assets:[row('a'),row('a')]}));A.throws(()=>W.validate({...s,assets:[row('__proto__')]}));")
    def test_patch_ownership_and_bounds(self):self.js("const s=W.empty('x');A.throws(()=>W.validate({...s,patch:JSON.stringify({project:'y'})}));A.throws(()=>W.validate({...s,assets:Array.from({length:501},(_,i)=>row('a'+i))}));A.equal(W.audit(s).status,'REVIEW');")
    def test_navigation(self):self.js("const r=W.route(8,8,[],0,63);A.equal(r.path.length,15);A.equal(W.route(8,8,[1,8],0,63).path.length,0);A.throws(()=>W.route(129,10,[],0,9));")
    def test_device_profile(self):self.js("A.equal(W.quality('auto',{memory:4,cores:8}).quality,'low');A.equal(W.quality('auto',{memory:8,cores:8}).quality,'standard');A.equal(W.quality('quality').maxParticles,256);")
    def test_rotation_hierarchy_export(self):self.js("A.throws(()=>G(S.demo(),S,C));const g=G(S.repair(S.demo()).clip,S,C);A.equal(g.nodes.length,16);A.equal(g.animations[0].channels.filter(c=>c.target.path==='rotation').length,11);A.equal(g.animations[0].channels.filter(c=>c.target.path==='translation').length,1);A.equal(g.buffers[0].byteLength,Buffer.from(g.buffers[0].uri.split(',')[1],'base64').length);A(!g.skins);A(g.asset.extras.limitations.length);")
    def test_no_idle_animation_loop(self):
        s=(ROOT/'tools/gdk_studio.py').read_text();self.assertIn('if(animPlaying)animRAF=requestAnimationFrame(tick)',s);self.assertNotIn('\nrequestAnimationFrame(tick);\n{exchange_js}',s);self.assertIn('cancelAnimationFrame(animRAF)',s)
class Preflight(unittest.TestCase):
    def setUp(self):self.t=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.t.name)
    def tearDown(self):self.t.cleanup()
    def glb(self,vertices,indices=(0,1,2),bad_bounds=False):
        v=np.array(vertices,dtype='<f4').tobytes();i=np.array(indices,dtype='<u2').tobytes();b=v+i;import base64
        j={'asset':{'version':'2.0'},'buffers':[{'uri':'data:application/octet-stream;base64,'+base64.b64encode(b).decode(),'byteLength':len(b)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':len(v) if not bad_bounds else 4},{'buffer':0,'byteOffset':len(v),'byteLength':len(i)}],'accessors':[{'bufferView':0,'componentType':5126,'count':len(vertices),'type':'VEC3'},{'bufferView':1,'componentType':5123,'count':len(indices),'type':'SCALAR'}],'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1}]}]};p=self.p/'test.glb';p.write_bytes(D.glb_pack(j));return p
    def test_valid_triangle(self):
        r=P.inspect(self.glb([[0,0,0],[1,0,0],[0,1,0]]));self.assertEqual(r['status'],'REVIEW');self.assertEqual(r['metrics']['triangles'],1);self.assertEqual(r['metrics']['degenerate'],0)
    def test_invalid_bounds(self):
        self.assertEqual(P.inspect(self.glb([[0,0,0],[1,0,0],[0,1,0]],bad_bounds=True))['status'],'FAIL')
    def test_out_of_range(self):self.assertEqual(P.inspect(self.glb([[0,0,0],[1,0,0],[0,1,0]],indices=(0,1,5)))['status'],'FAIL')
    def test_degenerate(self):self.assertEqual(P.inspect(self.glb([[0,0,0],[1,0,0],[2,0,0]]))['metrics']['degenerate'],1)
    def test_obj_repair_non_destructive(self):
        a=self.p/'a.obj';b=self.p/'b.obj';a.write_text('v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\nf 1 1 2\nf 2 3 1\nusemtl front\nf 1 2 3\n');h=D.digest(a);r=P.repair_obj(a,b);self.assertEqual(r['removed'],2);self.assertEqual(r['after']['triangles'],2);self.assertEqual(D.digest(a),h);self.assertEqual(P.inspect(b)['status'],'REVIEW')
    def test_batch_path_escape(self):
        p=self.p/'jobs.json';p.write_text(json.dumps({'schema':'gdk-batch/1','jobs':[{'source':'../private.txt','output':'x.png'}]}));r=P.batch(p);self.assertEqual(r['status'],'FAIL');self.assertFalse((self.p/'x.png').exists())
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg missing')
    def test_audio_peak_rejects_hot_signal(self):
        f=self.p/'a.wav';x=(np.sin(np.arange(48000)*2*np.pi*440/48000)*32767).astype('<i2');
        with wave.open(str(f),'wb') as w:w.setparams((1,2,48000,48000,'NONE','not compressed'));w.writeframes(x.tobytes())
        r=P.inspect(f);self.assertEqual(r['status'],'FAIL');self.assertGreater(r['metrics']['true_peak_dbtp'],-1)
