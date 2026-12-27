"""Texture memory grader: good files, every twin, files broken by hand in other ways, specs with holes, other tools' readers, and the golden pack."""
import copy,json,pathlib,struct,sys,tempfile,unittest,zlib
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_vram_compression as G,make_vram_compression as M,toolbox
from glb import Glb
def edit(p,f):
 """Change the JSON of a .glb in place; the binary part stays."""
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);f(j);s=json.dumps(j).encode();s+=b' '*(-len(s)%4);r=b[20+n:];p.write_bytes(struct.pack('<4sII',b'glTF',2,20+len(s)+len(r))+struct.pack('<II',len(s),0x4E4F534A)+s+r)
class Vram(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,**kw):b=M.briefs(seed)[k];b.update(kw);s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,143]),F);return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(4):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_memory_agrees_with_the_older_function_and_with_sums_by_hand(s):
  import grade_performance as P
  for f in('BC1','BC3','BC5','BC7','RGBA8'):
   for w,h in((1,1),(4,4),(256,256),(1000,1000),(2048,1500),(4096,16)):
    for m in(True,False):s.assertEqual(P.bytes_on_gpu(w,h,f,m),G.gpu_bytes(w,h,f,None if m else 1),(f,w,h,m))
  s.assertEqual(G.gpu_bytes(4096,4096,'RGBA8',1),4**13);s.assertEqual(G.gpu_bytes(8,8,'ASTC_8x8'),16*4);s.assertEqual(G.gpu_bytes(16,16,'ASTC_6x6',1),9*16);s.assertEqual(G.gpu_bytes(4,4,'ETC2_RGB',1,faces=6,layers=2),96);s.assertEqual(G.gpu_bytes(4,4,'R16',depth=2),4*4*2*2+2*2*2+2)
 def test_ktx2_reader_reads_what_the_older_writer_makes(s):
  import make_shaders as A
  p=s.d/'a.ktx2';a=np.zeros((16,16,4),np.uint8)
  for vk in(37,43):
   for scheme in(0,3):A.ktx2(p,A.mips(a),vk,scheme);q=G.read_picture(p.read_bytes());s.assertEqual((q['fmt'],q['srgb'],q['levels'],q['bad']),('RGBA8',vk==43,5,[]))
 def test_damaged_pictures(s):
  good=M.ktx2(256,256,'BC7',True,np.random.default_rng(0));put=lambda o,f,*v:lambda b:struct.pack_into(f,b,o,*v)
  C=dict(other_format=put(12,'<I',131),other_width=put(20,'<I',512),level_past_the_end=put(80,'<Q',1<<40),linear_descriptor=lambda b:b.__setitem__(struct.unpack_from('<I',b,48)[0]+14,1),not_zstandard=put(44,'<I',2),not_zlib=put(44,'<I',3),lengths_that_lie=put(80+16,'<Q',99))
  s.assertEqual(G.read_ktx2(good)['bad'],[])
  for k,f in C.items():b=bytearray(good);f(b);s.assertTrue(G.read_ktx2(bytes(b))['bad'],k)
  for b in(good[:60],good[:79],b'\xabKTX'+good[4:12]+bytes(68)):
   with s.assertRaises((G.Unfit,struct.error)):G.read_ktx2(b)
  s.assertEqual(G.zstd_size(b'\x28\xb5\x2f\xfd\x60'+struct.pack('<H',744)),1000)
  p,b=s.file('vram_folder');b['optimization']['shipping']=False;f=next(p.glob('*ORM.ktx2'));f.write_bytes(f.read_bytes()[:-9]);s.assertIn('texture_formats',s.bad(p,b))
 def test_glb_files_broken_by_hand(s):
  X=lambda k,*n:lambda j:[j[k].remove(x) for x in n if x in j[k]]
  def no_ext(j):
   for t in j['textures']:t['source']=t.pop('extensions')[G.BASIS]['source']
  def mode(j):next(v for v in j['bufferViews'] if 'extensions' in v)['extensions'][G.PACK[0]]['mode']='INDICES'
  def two_roles(j):j['materials'][0]['normalTexture']['index']=0
  def shadow(j):j['materials'][0]['emissiveTexture']=j['materials'][0]['pbrMetallicRoughness'].pop('metallicRoughnessTexture')
  C=dict(nothing_listed=(lambda j:[j.pop('extensionsUsed'),j.pop('extensionsRequired')],'shipping_extensions'),used_list_too_short=(X('extensionsUsed',G.QUANT),'shipping_extensions'),ktx2_as_a_plain_picture=(no_ext,'shipping_extensions'),packed_view_of_another_mode=(mode,'shipping_extensions'),one_picture_as_color_and_normal=(two_roles,'texture_formats'),data_picture_used_as_color=(shadow,'texture_formats'),picture_nobody_uses=(lambda j:j['materials'][0].pop('normalTexture'),'texture_formats'),extra_uv_set=(lambda j:j['meshes'][0]['primitives'][0]['attributes'].update(TEXCOORD_3=j['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_0']),'vertex_layout'),joints_without_a_skin=(lambda j:j['meshes'][0]['primitives'][0]['attributes'].update(JOINTS_0=0),'vertex_layout'))
  for k,(f,c) in C.items():p,b=s.file('vram_shipping',3);edit(p,f);s.assertIn(c,s.bad(p,b),k)
  p,b=s.file('vram_source',3);edit(p,lambda j:j['images'].append(dict(uri='../x1.glb')));s.assertIn('texture_memory',s.bad(p,b))
 def test_folders_broken_by_hand(s):
  def j(p,f):q=p/'textures.json';t=json.loads(q.read_text());f(t);q.write_text(json.dumps(t))
  C=dict(unknown_role=(lambda p:j(p,lambda t:t['T_Demo_BC.ktx2'].update(role='pretty')),'texture_formats'),file_without_a_line=(lambda p:j(p,lambda t:t.pop('T_Demo_BC.ktx2')),'texture_formats'),line_without_a_file=(lambda p:(p/'T_Demo_BC.ktx2').unlink(),'texture_memory'),png_instead=(lambda p:[(p/'T_Demo_BC.png').write_bytes(M.png(64,(9,9,9,255))),j(p,lambda t:t.update({'T_Demo_BC.png':dict(role='base_color',format='BC7',mips=True)}))],'texture_formats'),not_a_picture=(lambda p:(p/'T_Demo_BC.ktx2').write_bytes(b'hello'),'texture_memory'))
  for k,(f,c) in C.items():p,b=s.file('vram_folder',2);f(p);s.assertIn(c,s.bad(p,b),k)
  p,b=s.file('vram_folder',2);C['png_instead'][0](p);(p/'T_Demo_BC.ktx2').unlink();j(p,lambda t:t.pop('T_Demo_BC.ktx2'));b['optimization'].update(formats_allowed=['BC7','BC5','BC4','BC1','ASTC_4x4','ASTC_6x6'],ktx2_required_when_shipping=False);r=s.rows(p,b);s.assertTrue(r['texture_formats'][3]);s.assertIn('declared BC7',str(r['texture_formats'][1]));s.assertIn('as RGBA8',str(r['texture_memory'][1])) # a claim is shown, the count stays uncompressed
 def test_packed_white_is_seen_and_other_colors_pass(s):
  for f,n in((M.white,1),(M.shade,0),(lambda n:np.full((n,4),200,'u1'),0),(lambda n:np.r_[np.full((n-1,4),255,'u1'),[[0,0,0,255]]].astype('u1'),0)):
   for rows in(3,31):
    p,b=s.file('vram_shipping',3,rows=rows,copies=1);r=np.random.default_rng(1);M.write(p,b,[('T',M.ktx2(64,64,'UASTC',True,r),'baseColorTexture')],extra=dict(COLOR_0=f));s.assertEqual('vertex_layout' in s.bad(p,b),bool(n))
 def test_three_copies_are_fine_and_moving_ones_too(s):
  p,b=s.file('vram_shipping',3,copies=3);s.assertEqual(s.bad(p,b),[]);p,b=s.file('vram_shipping',3,'copies_not_instanced')
  edit(p,lambda j:j.update(animations=[dict(samplers=[dict(input=0,output=0)],channels=[dict(sampler=0,target=dict(node=0,path='translation'))])]));s.assertEqual(s.bad(p,b),[])
 def test_a_small_prop_is_measured_by_one_copy(s):
  p,b=s.file('vram_shipping',3,size=.1,copies=30);v,_=G.Asset(p).size();s.assertAlmostEqual(v,.1,3);p,b=s.file('vram_shipping',3,size=2.);s.assertAlmostEqual(G.Asset(p).size()[0],2,2)
 def test_a_missing_field_is_named(s):
  p,b=s.file('vram_shipping',3)
  for f in('asset_texture_mb_max','texture_px_max','small_prop_m','small_prop_px_max','formats_allowed','transfer_formats','transcode_format','normal_format','mips_required','ktx2_required_when_shipping','meshopt_required_when_shipping','instancing_min_copies','shipping'):c=copy.deepcopy(b);del c['optimization'][f];s.assertTrue(any(f'lacks optimization.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),f)
 def test_unreadable_input_fails_every_check(s):
  p,b=s.file('vram_source');p.write_bytes(p.read_bytes()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS);s.assertEqual(s.bad(s.d/'none.glb',b),G.CHECKS)
 def test_golden_pack_in_both_modes(s):
  import resolve_spec as R
  for f,a,px in(('SK_FragGrenade','grenade',1024),('SK_TacticalTruck','tactical truck',2048)):
   q=R.plain(R.resolve(dict(asset=a)));p=root/f'exams/golden/fps_slice/{f}.glb';r={c[0]:c for c in G.measure(p,q,False)[0]};s.assertEqual(r['texture_memory'][1]['mb'],round(3*G.gpu_bytes(px,px,'RGBA8')/G.MB,2));s.assertIn('not required: source file',r['texture_formats'][1]);s.assertTrue(r['vertex_layout'][3]);s.assertIn('texture_formats',[c[0] for c in G.measure(p,q,True)[0] if not c[3]])
 @unittest.skipUnless(toolbox.find('gltf-transform'),'SKIPPED (gltf-transform not available)')
 def test_another_program_unpacks_the_same_mesh(s):
  p,b=s.file('vram_shipping',3,copies=1,colors=False);o=s.d/'plain.glb';edit(p,lambda j:[j.pop(k) for k in('images','textures')]+[j.update(materials=[dict(name='M')])]+[j[k].remove(G.BASIS) for k in('extensionsUsed','extensionsRequired')])
  code,log=toolbox.sh(toolbox.find('gltf-transform'),'dequantize',p,s.d/'d.glb');s.assertEqual(code,0,log[-300:]);z,_=G.Asset(s.d/'d.glb').size();s.assertAlmostEqual(z,b['size'],3)
if __name__=='__main__':unittest.main()
