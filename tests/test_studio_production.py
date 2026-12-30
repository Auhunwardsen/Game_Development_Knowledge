"""Golden and broken-twin tests for the scoped V7–12 features."""
import copy, json, pathlib, shutil, subprocess, tempfile, unittest, wave, sys
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'tools'))
import studio_delivery as D
PRE="const C=require('./tools/studio_ui/production_core.js'),S=require('./tools/studio_ui/skeleton_core.js'),A=require('assert');\n"
@unittest.skipUnless(shutil.which('node'),'Node unavailable')
class BrowserCore(unittest.TestCase):
    def js(self,code):
        r=subprocess.run(['node','-e',PRE+code],cwd=ROOT,capture_output=True,text=True);self.assertEqual(r.returncode,0,r.stderr)
    def test_workspace_bounds(self):self.js("A.equal(C.prefs({schema:'gdk-workspace/1',sidebar:999}).sidebar,320);A.throws(()=>C.prefs({schema:'bad'}));A.equal(C.prefs({schema:'gdk-workspace/1',room:'x'}).room,'exchange');")
    def test_rotations(self):self.js("const a=C.swing([1,0,0],[0,1,0]);A(Math.abs(C.rotate(a,[1,0,0])[1]-1)<1e-7);const b=C.swing([1,0,0],[-1,0,0]);A(Math.abs(C.rotate(b,[1,0,0])[0]+1)<1e-6);A.throws(()=>C.swing([0,0,0],[1,0,0]));")
    def test_audited_rotation_tracks(self):self.js("A.throws(()=>C.directions(S.demo(),S));const c=S.repair(S.demo()).clip,r=C.directions(c,S);A.equal(Object.keys(r.tracks).length,11);A.equal(r.times.length,45);A(r.max_direction_error_rad<1e-6);A(r.limitations.length);A(Object.values(r.tracks).flat().every(q=>Math.abs(Math.hypot(...q)-1)<1e-6));")
    def test_mix_alignment(self):self.js("const r=C.mixPCM([{name:'cue',start:.001,gain:0,pcm:new Float32Array([.2,.3])}],8000);A.equal(r.pcm.length,10);A.equal(r.pcm[7],0);A(Math.abs(r.pcm[8]-.2)<1e-6);A.equal(new DataView(C.wav(r.pcm,8000)).getUint32(24,true),8000);")
    def test_mix_rejects_clipping(self):self.js("const a={name:'a',start:0,gain:0,pcm:new Float32Array([.8])};const r=C.mixPCM([a,a],8000);A(r.clipped);A.throws(()=>C.wav(r.pcm,8000));A.throws(()=>C.mixPCM([{...a,start:-1}],8000));")
    def test_preview_budget(self):self.js("const m={parts:[{color:'#ff0000',v:[[0,0,0],[1,0,0],[0,1,0]],f:Array(10000).fill([0,1,2]),tris:10000}]};const b=C.budget(m,'low');A(b.triangles<=8000);A.equal(b.positions.length,b.triangles*9);A.equal(b.original,10000);A.equal(C.budget({parts:[{v:[[0,0,0]],f:[[0,0,0]],tris:1}]},'low').triangles,0);")
class Delivery(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.p=pathlib.Path(self.tmp.name)
    def tearDown(self):self.tmp.cleanup()
    def test_images_roundtrip_and_no_overwrite(self):
        a=self.p/'a.png';b=self.p/'b.webp';Image.new('RGB',(13,17),(12,25,42)).save(a);h=D.digest(a);r=D.convert(a,b);self.assertEqual(r['metrics']['width'],13);self.assertEqual(h,D.digest(a));self.assertEqual(r['output_sha256'],D.digest(b));self.assertEqual(r['status'],'REVIEW');self.assertRaises(ValueError,D.convert,a,b)
    def test_transparency_rejection(self):
        a=self.p/'a.png';b=self.p/'b.jpg';Image.new('RGBA',(3,3),(0,0,0,0)).save(a);self.assertRaises(ValueError,D.convert,a,b);self.assertFalse(b.exists())
    def test_self_contained_gltf(self):
        j={'asset':{'version':'2.0'},'buffers':[{'byteLength':4,'uri':'data:application/octet-stream;base64,AQIDBA=='}],'nodes':[{'name':'fixture'}]};a=self.p/'a.gltf';b=self.p/'b.glb';c=self.p/'c.gltf';a.write_text(json.dumps(j));D.convert(a,b);D.convert(b,c);self.assertEqual(json.loads(c.read_text()),j)
    def test_broken_gltf(self):
        a=self.p/'a.gltf';b=self.p/'b.glb';a.write_text(json.dumps({'asset':{'version':'2.0'},'buffers':[{'byteLength':4,'uri':'../private.bin'}]}));self.assertRaises(ValueError,D.convert,a,b);self.assertFalse(b.exists())
    @unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'),'FFmpeg unavailable')
    def test_audio_conversion(self):
        a=self.p/'a.wav';b=self.p/'b.flac';c=self.p/'c.wav';
        with wave.open(str(a),'wb') as w:w.setparams((1,2,24000,2400,'NONE','not compressed'));w.writeframes(b'\0\0'*2400)
        r=D.convert(a,b);self.assertEqual(r['metrics']['sample_rate'],48000);D.convert(b,c)
        with wave.open(str(c),'rb') as w:self.assertEqual(w.getframerate(),48000);self.assertEqual(w.getnchannels(),1)
