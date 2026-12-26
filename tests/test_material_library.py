"""Material library: input checks and packing everywhere; small bakes when Blender is there."""
import json,pathlib,sys,tempfile,unittest
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('tools','exams','lab/lookdev')]
import material_library as L,grade_lookdev as G,make_lookdev as M,proof,toolbox
PRESET=dict(painted='painted_military',metal='tactical_metal',polymer='tactical_polymer',tire='rubber_tire',glass='reflective_glass',toy='toy_plastic')
def spec(body='painted',fuse='metal',**k):return dict(material_mode='single_asset_orm',ao_distance_fraction=.12,geometry=M.briefs(1)['lookdev_orm']['geometry'],slots={n:dict(M.slot(c,'M_'+n),preset=PRESET[c],wear=.5,grime=.3,seed=1,tint_srgb=None,**k) for n,c in(('body',body),('fuse',fuse))})
class Offline(unittest.TestCase):
 def test_presets(s):s.assertEqual(set(L.PRESETS),{'tactical_metal','tactical_polymer','painted_military','rubber_tire','reflective_glass','toy_plastic','stylized_matte'})
 def test_wrong_specs_are_named(s):
  for f in (lambda x:x.update(material_mode='master_material_blend'),lambda x:x['slots']['body'].update(preset='chrome'),lambda x:x['slots']['body'].update(preset=None),lambda x:x['slots']['body'].update(wear=1.5),lambda x:x['slots']['body'].update(material_name='M_fuse')):
   x=spec();f(x)
   with s.assertRaises(L.LookError):L.check(x)
 def test_unity_mask_map_and_png(s):
  o=np.random.default_rng(1).integers(0,256,(32,32,3)).astype('u1');m=L.mask_map(o)
  for i,w in enumerate((o[...,2],o[...,0],np.full((32,32),128),255-o[...,1])):s.assertTrue((m[...,i]==w).all())
  with tempfile.TemporaryDirectory() as d:
   for a in (o,m):L.png(pathlib.Path(d)/'a.png',a);s.assertTrue((np.asarray(Image.open(pathlib.Path(d)/'a.png'))==a).all())
 def test_every_golden_face_finds_its_slot(s):
  for k,(n,_) in proof.JOBS.items():
   g=L.Glb(proof.GOLD/f'{n}.glb');T={v[0]:{} for v in proof.STYLE[k].values()};R=proof.places(n,k)
   for _,p in L.drawn(g):q,_=L.assign(g,p,dict(slots=T),R);s.assertEqual(len(set(q)),len(T))
   with s.assertRaises(L.LookError):L.assign(g,L.drawn(g)[0][1],dict(slots=T),R[:1])
@unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
class Bakes(unittest.TestCase):
 def bake(s,x,px=128):
  t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);d=pathlib.Path(t.name);L.retexture(proof.GOLD/'SK_FragGrenade.glb',x,d,px,proof.places('SK_FragGrenade','grenade'),True);return d
 def pic(s,d,k):return np.asarray(Image.open(d/f'T_FragGrenade_{k}.png')).astype(int)
 def rows(s,d,x):return {c:(v,k) for c,v,_,k in G.grade(d/'SK_FragGrenade.glb',x)}
 def test_painted_and_metal(s):
  x=spec();d=s.bake(x);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);s.assertGreater(r['metal_on_or_off'][0]['body'][1],.005);s.assertEqual(proof.kept(proof.GOLD/'SK_FragGrenade.glb',d/'SK_FragGrenade.glb'),[])
  o=s.pic(d,'ORM');s.assertTrue((s.pic(d,'MaskMap')==np.dstack([o[...,2],o[...,0],o[...,0]*0+128,255-o[...,1]])).all());s.assertEqual(set(np.unique(o[...,2])),{0,255})
  g=L.Glb(d/'SK_FragGrenade.glb')
  for m in g.j['materials']:s.assertEqual(m['occlusionTexture']['index'],m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
  for i in g.j['images']:v=g.j['bufferViews'][i['bufferView']];s.assertEqual(g.bin[v['byteOffset']:v['byteOffset']+v['byteLength']],(d/(i['name']+'.png')).read_bytes())
  e=s.bake(x);[s.assertEqual((d/f'T_FragGrenade_{k}.png').read_bytes(),(e/f'T_FragGrenade_{k}.png').read_bytes(),k) for k in('BC','ORM','N')] # same seed, same picture
  y=spec();[t.update(seed=2) for t in y['slots'].values()];s.assertGreater(abs(s.pic(s.bake(y),'ORM')[...,1]-o[...,1]).mean(),3)
 def test_wear_zero_exposes_no_metal(s):
  x=spec('painted','polymer');[t.update(wear=0,tint_srgb=[60,90,140]) for t in x['slots'].values()];d=s.bake(x);s.assertEqual(s.pic(d,'ORM')[...,2].max(),0);s.assertEqual([c for c,v in s.rows(d,x).items() if not v[1]],[]);c=np.median(s.pic(d,'BC').reshape(-1,3),0);s.assertGreater(c[2],c[0]+30)
 def test_smooth_presets_stay_smooth(s):
  x=spec('toy','glass');d=s.bake(x);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);R=G.measure(d/'SK_FragGrenade.glb',x)[1];s.assertLess(max(float(q['ro'].std()) for q in R.values()),.005)
if __name__=='__main__':unittest.main()
