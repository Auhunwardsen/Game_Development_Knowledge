"""UV grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
import json,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
import grade_uv_forensics as G,make_uv_forensics as M
write=M.write;FIELDS=['texture_px','uv_padding_ratio','uv_padding_px_min','uv_shared_charts','uv_stretch_p95_max','uv_stretch_face_max','uv_stretch_area_share_max','uv_density_ratio_max','uv_density_override_slots']
class UV(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def file(s,k,seed=1,F=None,change=None):
  """One synthetic file; change(primitives, materials) may spoil it before it is written."""
  b=M.briefs(seed)[k];p=s.d/'x.glb'
  def w(path,nodes,mats,pics=()):
   if change:change(nodes[0][1],mats)
   write(path,nodes,mats,pics)
  with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,93]),F)
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(3):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_layouts_broken_by_hand(s):
  def uv(f,i=0,name='TEXCOORD_0'):return lambda P,m:P[i].update({name:f(P[i][name].copy())})
  def one(f):
   def g(u):u[:16]=f(u[:16]);return u # the first chart has 16 points
   return uv(g)
  def fold(u):x=u[:,0].min()+.6*np.ptp(u[:,0]);u[:,0]=np.where(u[:,0]>x,2*x-u[:,0],u[:,0]);return u
  def turn(u):c=u.mean(0);return (u-c)@np.array([[.8,-.6],[.6,.8]])*1.6+c
  def soup(P,m): # every triangle shrinks toward its own middle
   p=P[0];f=p['f'];u=p['TEXCOORD_0'][f];u=u+(u.mean(1,keepdims=True)-u)*.1;P[0]=dict(material=0,f=np.arange(f.size).reshape(-1,3),POSITION=p['POSITION'][f].reshape(-1,3),TEXCOORD_0=u.reshape(-1,2))
  C=dict(folded_onto_itself=(one(fold),'no_partial_overlap'),turned_into_the_next=(one(turn),'no_partial_overlap'),too_large_for_the_sheet=(uv(lambda u:u*1.4),'island_padding'),all_in_one_point=(uv(lambda u:u*0),'stretch'),sheared=(uv(lambda u:u@np.array([[1,0],[2,1]])),'stretch'),every_triangle_alone=(soup,'island_padding'),moved_half_a_sheet=(uv(lambda u:u+[.5,0]),'island_padding'),tiled_a_thousand_times=(uv(lambda u:u*1000),'no_partial_overlap'),no_uv=(lambda P,m:P[0].pop('TEXCOORD_0'),'even_texel_density'),not_a_number=(uv(lambda u:u*np.nan),'stretch'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('uv_unique',2,None,f)),k)
  C=dict(second_set_missing=(lambda P,m:P[0].pop('TEXCOORD_1'),'island_padding'),second_set_outside=(uv(lambda u:u+1,0,'TEXCOORD_1'),'no_partial_overlap'),second_set_is_the_first=(lambda P,m:P[0].update(TEXCOORD_1=P[0]['TEXCOORD_0']),'no_partial_overlap'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('uv_tiling',2,None,f)),k)
 def test_texture_transform_and_shared_pictures(s):
  """A retro brief carries a real picture; a half-size transform halves every gap. The same picture stored twice is still one sheet."""
  k='uv_unique';seed=next(i for i in range(99) if M.briefs(i)[k]['style']=='retro' and len(M.briefs(i)[k]['slots'])==2);tex=lambda m:m['pbrMetallicRoughness']['baseColorTexture']
  half=lambda P,m:[tex(x).update(extensions=dict(KHR_texture_transform=dict(scale=[.5,.5]))) for x in m]
  s.assertEqual(s.bad(*s.file(k,seed)),[]);s.assertIn('island_padding',s.bad(*s.file(k,seed,None,half)))
  p,b=s.d/'y.glb',M.briefs(seed)[k];pic=np.full((64,64,3),9,np.uint8);v,f=np.random.default_rng(1).random((3,3)),np.array([[0,1,2]]);u=np.array([[.1,.1],[.9,.1],[.1,.9]]);P=[dict(material=i,f=f,POSITION=v+i,TEXCOORD_0=u[:,::-1]*(1-.1*i)) for i in(0,1)]
  for other,want in((pic,True),(pic+1,False)):write(p,[('A',P)],[dict(name=f'm{i}',pbrMetallicRoughness=dict(baseColorTexture=dict(index=i))) for i in(0,1)],[('a',pic),('b',other)]);s.assertEqual('no_partial_overlap' in s.bad(p,b),want)
 def test_copies_and_the_strict_option(s):
  p,b=s.file('uv_mirrored',3);b['geometry']['uv_shared_charts']='forbid';s.assertEqual(s.bad(p,b),['no_partial_overlap']);v={c[0]:c[1] for c in G.grade(p,b)}['no_partial_overlap'];s.assertGreater(next(iter(v.values()))['shared'],0)
 def test_not_required_is_visible_and_tiling_passes(s):
  p,b=s.file('uv_tiling',4);r=G.grade(p,b);s.assertTrue(all('not required' in str(c[1]) for c in r[:2]));b['geometry']['uv_sets_required']=['TEXCOORD_0'];r=G.grade(p,b);s.assertTrue(all(c[3] and c[1].startswith('not required') for c in r[:2]))
  b['material_mode']='single_asset_orm';s.assertIn('no_partial_overlap',s.bad(p,b))
  p,b=s.file('uv_hero',4);s.assertIn('not judged',str(G.grade(p,b)[3][1]));b['geometry']['uv_density_override_slots']=None;s.assertEqual(s.bad(p,b),['even_texel_density']);b['geometry']['uv_density_override_slots']=['screen','wing'];s.assertEqual(s.bad(p,b),['even_texel_density'])
 def test_a_missing_field_is_named(s):
  p,b=s.file('uv_unique')
  for f in FIELDS:
   c=json.loads(json.dumps(b));del c['geometry'][f];r=[x for x in G.grade(p,c) if not x[3]];s.assertTrue(r and all(f'lacks geometry.{f}' in x[1] for x in r),f)
  for c in ({},dict(b,material_mode='other'),dict(b,geometry=None)):s.assertFalse(all(x[3] for x in G.grade(p,c)))
  s.assertIn('lacks material_mode',G.grade(p,{k:v for k,v in b.items() if k!='material_mode'})[0][1])
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('uv_unique');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);write(p,[('UCX_A',[dict(f=np.array([[0,1,2]]),POSITION=np.eye(3))])],[]);s.assertEqual(s.bad(p,b),G.CHECKS)
 def test_golden_pack(s):
  g=dict(M.briefs(1)['uv_unique']['geometry'],texture_px=2048,uv_stretch_p95_max=1.5,uv_stretch_face_max=2.5,uv_stretch_area_share_max=.001,uv_density_ratio_max=1.25)
  for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):s.assertEqual(s.bad(root/f'exams/golden/fps_slice/{f}.glb',dict(material_mode='single_asset_orm',geometry=g)),[],f)
if __name__=='__main__':unittest.main()
