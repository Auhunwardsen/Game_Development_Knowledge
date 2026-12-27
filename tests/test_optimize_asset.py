"""The optimizer: a steady plan, fake programs, missing programs, refusals, and an input that is never written."""
import contextlib,io,json,os,pathlib,sys,tempfile,unittest,warnings
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import make_vram_compression as M,optimize_asset as O,toolbox
HEAD=f'#!{sys.executable}\nimport sys;sys.path.insert(0,{str(root/"exams")!r})\n'
KTX=HEAD+'''import make_vram_compression as M,numpy as np
from PIL import Image
a=sys.argv;new=a[1]=='create';src,out=(a[-2],a[-1]) if new else (a[-1],a[-2]);w,h=Image.open(src).size
if '--resize' in a:w,h=map(int,a[a.index('--resize')+1].split('x'))
if '--width' in a:w,h=int(a[a.index('--width')+1]),int(a[a.index('--height')+1])
open(out,'wb').write(M.ktx2(w,h,'UASTC',a[a.index('--assign-tf' if new else '--assign_oetf')+1]=='srgb',np.random.default_rng(len(src))))
'''
PACK=HEAD+'''import shutil
a=sys.argv;shutil.copy(a[a.index('-i')+1],a[a.index('-o')+1])
'''
@unittest.skipIf(os.name=='nt','SKIPPED (fake programs need a shebang line)')
class Optimize(unittest.TestCase):
 def setUp(s):
  s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.have={};p=mock.patch.object(toolbox,'find',s.have.get);p.start();s.addCleanup(p.stop);s.log=[];s.src=s.d/'SM_Crate.glb';s.make()
 def make(s,px=64,**kw):s.b=dict(size=.3,cols=12,rows=8,**kw);M.write(s.src,s.b,[(f'T_{k}',M.png(px,(i,5,9,255)),M.SLOTS[k]) for i,k in enumerate(('BC','N','ORM'))],quant=False,pack=False)
 def fake(s,name,text):p=s.d/name;p.write_text(text);p.chmod(0o755);s.have[name]=str(p)
 def run_it(s,out='out',**k):s.log=[];return O.run(s.src,k.pop('spec',None),s.d/out,say=lambda *a:s.log.append(' '.join(map(str,a))),**k)
 def text(s,*a):
  f=io.StringIO()
  with contextlib.redirect_stdout(f),contextlib.redirect_stderr(f),warnings.catch_warnings():warnings.simplefilter('ignore');c=O.main([str(x) for x in a])
  return c,f.getvalue()
 def test_the_plan_is_steady_and_writes_nothing(s):
  a=s.text(s.src);s.assertEqual(a,s.text(s.src));s.assertEqual(a[0],0);s.assertEqual([p.name for p in s.d.iterdir()],['SM_Crate.glb']);s.assertIn('(estimate)',a[1]);s.assertIn('starting points',a[1])
  for w in('--assign_oetf srgb','--assign_oetf linear','--genmipmap','--generate-mipmap','R8G8B8A8_SRGB','R8G8B8A8_UNORM','gltfpack -i'):s.assertIn(w,a[1])
 def test_pictures_shrink_to_the_limits(s):
  s.make(2048);p=O.plan(s.src);s.assertEqual({tuple(q['to']) for q in p['pictures']},{(1024,1024)});s.assertTrue(all('--resize' in c['toktx'] and '1024x1024' in c['toktx'] for c in p['encode'].values()));q=json.loads(json.dumps(O.DEFAULT));q['optimization'].update(asset_texture_mb_max=3.01);p=O.plan(s.src,q);T={x['role']:x['to'][0] for x in p['pictures']};s.assertEqual(T,dict(color=1024,normal=1024,data=512));s.assertLessEqual(p['sizes']['textures_after_mb_estimate'],3.01);s.make(1000);s.assertEqual(O.plan(s.src)['pictures'][0]['to'],[1024,1024])
 def test_fake_programs_make_the_pictures_right(s):
  for t in('toktx','ktx'):
   s.have.clear();s.fake(t,KTX);s.fake('gltfpack',PACK);h=O.sha(s.src);s.assertEqual(s.run_it('o_'+t),1);r='\n'.join(s.log) # the fake packer packs nothing, and the grader must say so
   for c in('texture_memory','texture_sizes','texture_formats'):s.assertIn('PASS '+c,r)
   for c in('vertex_layout','shipping_extensions'):s.assertIn('FAIL '+c,r)
   s.assertEqual(h,O.sha(s.src));g=O.V.Glb(s.d/('o_'+t)/'SM_Crate.optimized.glb').j;s.assertEqual([i['mimeType'] for i in g['images']],['image/ktx2']*3);s.assertIn(O.V.BASIS,g['extensionsRequired']);a,b=(O.V.Asset(x) for x in(s.src,s.d/('o_'+t)/'SM_Crate.optimized.glb'));s.assertEqual(a.size(),b.size())
 def test_a_missing_program_is_skipped_and_never_a_pass(s):
  s.assertEqual(s.run_it(),2);s.assertIn('SKIPPED (toktx or ktx not available)',s.log[0]);s.assertIn('SKIPPED (gltfpack not available)',s.log[1]);s.assertFalse((s.d/'out/SM_Crate.optimized.glb').exists());s.fake('toktx',KTX);s.assertEqual(s.run_it(),2);s.assertTrue(any('SKIPPED (gltfpack' in x for x in s.log))
 def test_a_program_that_fails_is_a_failure(s):
  s.fake('toktx',HEAD+'sys.exit("no room")');s.fake('gltfpack',PACK);s.assertEqual(s.run_it(),1);s.assertTrue(any('FAIL toktx' in x and 'no room' in x for x in s.log));s.have.clear();s.fake('toktx',KTX);s.fake('gltfpack',HEAD);s.assertEqual(s.run_it('b'),1);s.assertTrue(any('FAIL gltfpack' in x for x in s.log)) # ends well but writes nothing
 def test_the_input_is_never_written(s):
  s.fake('toktx',KTX);s.fake('gltfpack',PACK);o=s.d/'out';o.mkdir();(o/'SM_Crate.optimized.glb').symlink_to(s.src);h=O.sha(s.src);c,t=s.text(s.src,'--out',o,'--run');s.assertEqual(c,3);s.assertIn('is the input',t);s.assertEqual(h,O.sha(s.src));(o/'SM_Crate.optimized.glb').unlink();os.link(s.src,o/'SM_Crate.optimized.glb');s.assertEqual(s.text(s.src,'--out',o,'--run')[0],3);s.assertEqual(h,O.sha(s.src))
 def test_refusals(s):
  s.assertEqual(s.text(s.src,'--run')[0],3);s.assertEqual(s.text(s.d/'none.glb')[0],3);(s.d/'x.glb').write_bytes(b'glTF');s.assertEqual(s.text(s.d/'x.glb')[0],3);M.write(s.d/'packed.glb',s.b,[]);c,t=s.text(s.d/'packed.glb');s.assertEqual(c,3);s.assertIn('already packed',t)
 def test_flags_follow_the_file_and_the_spec(s):
  f=lambda q=None:O.plan(s.src,q)['geometry'][0];s.assertIn('-kn',f());s.assertNotIn('-kv',f());M.write(s.src,s.b,[('T',M.png(64,(1,1,1,255)),'baseColorTexture')],quant=False,pack=False,apart=4);s.assertIn('-mi',f());s.assertNotIn('-kn',f());s.assertEqual([c[1] for c in O.plan(s.src,way='gltf-transform')['geometry']],['instance','meshopt'])
  q=json.loads(json.dumps(O.DEFAULT));q.update(rendering=dict(lightmap=dict(baked=True)),geometry=dict(triangles_max=100));g=f(q);s.assertIn('-kv',g);s.assertIn('-si',g);t=O.plan(root/'exams/golden/fps_slice/SK_TacticalTruck.glb',dict(O.DEFAULT,geometry=dict(triangles_max=100)));s.assertNotIn('-si',t['geometry'][0]);s.assertIn('-af',t['geometry'][0]);s.assertTrue(any('modeling program' in n for n in t['notes']))
class Real(unittest.TestCase):
 @unittest.skipUnless(toolbox.find('gltf-transform'),'SKIPPED (gltf-transform not available)')
 def test_real_geometry_packing(s):
  with tempfile.TemporaryDirectory() as d:
   L=[];h=O.sha(p:=root/'exams/golden/fps_slice/SK_FragGrenade.glb')
   with mock.patch.object(toolbox,'find',lambda n,f=toolbox.find:None if n in('toktx','ktx') else f(n)):s.assertEqual(O.run(p,None,d,'gltf-transform',lambda *a:L.append(' '.join(map(str,a)))),2)
   s.assertTrue(any(x.startswith('PASS vertex_layout') for x in L),L);s.assertEqual(h,O.sha(p));s.assertLess((pathlib.Path(d)/'SK_FragGrenade.optimized.glb').stat().st_size,p.stat().st_size)
if __name__=='__main__':unittest.main()
