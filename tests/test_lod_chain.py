"""LOD grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
import json,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
import grade_lod_chain as G,make_lod_chain as M
write=M.write;FIELDS=['nanite','lod_chain_required','lod_levels_min','lod_keep_ratio','lod_bounds_max_percent','lod_outline_min','lod_triangles_min']
class Lod(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def file(s,k,seed=1,F=None,change=None):
  """One synthetic file marked by names; change(nodes) may spoil it before it is written."""
  b=M.briefs(seed)[k];p=s.d/'x.glb'
  if change:b['style']='names'
  def w(path,nodes,mats,pics=()):
   if change:change(nodes)
   write(path,nodes,mats,pics)
  with mock.patch.object(M,'write',w):M.MAKE[k](p,b,np.random.default_rng([seed,97]),F)
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(4):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_chains_broken_by_hand(s):
  each=lambda i,f:lambda N:[p.update(POSITION=f(p['POSITION'])) for p in N[i][1]]
  def as_box(N): # a block with the right number of triangles and the right bounds
   v=np.concatenate([p['POSITION'] for p in N[0][1]]);n=round((M.tris(N[1][1])/12)**.5);b=M.box(v.min(0),v.max(0),n);k=len(N[0][1]);N[1]=(N[1][0],[dict(material=i,f=b[1][i::k],POSITION=b[0]) for i in range(k)])
  def padded(N): # the first level is the second one plus triangles without area
   P=[dict(p) for p in N[1][1]];P[0]['f']=np.r_[P[0]['f'],np.zeros((M.tris(P),3),int)];N[0]=(N[0][0],P)
  C=dict(turned=(each(1,lambda v:v[:,[2,1,0]]*[-1,1,1]),'bounds_kept'),mirrored=(each(1,lambda v:v*[-1,1,1]+[v[:,0].max()+v[:,0].min(),0,0]),'outline_kept'),a_plain_block=(as_box,'outline_kept'),wrong_unit=(each(1,lambda v:v*100),'bounds_kept'),faked_reduction=(padded,'triangles_fall'),
   level_0_missing=(lambda N:N.pop(0),'levels_complete'),empty_level=(lambda N:N.__setitem__(1,(N[1][0],[dict(material=0,f=np.zeros((1,3),int),POSITION=N[1][1][0]['POSITION'])])),'levels_complete'),second_part_without_levels=(lambda N:N.append(('SK_Door_LOD0',N[0][1])),'levels_complete'),material_renamed=(lambda N:N[1][1][0].pop('material'),'same_slots'),only_hulls_below=(lambda N:N.__setitem__(slice(1,None),[('UCX_'+n,P) for n,P in N[1:]]),'levels_complete'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('lod_chain',2,None,f)),k)
 def test_thin_poles_count(s):
  """A pole thinner than a pixel still draws an outline, and leaving it out is seen."""
  v,f=M.tube(0,1e-5,0,1,8,4);w,h=M.tube(0,1e-5,0,1,4,2);X=G.outlines(v,f,np.array([0,.5,0]),1.05);s.assertTrue(all(x.sum()>50 for x in X[[0,2,3]]));s.assertGreater(min(G.score(X,G.outlines(w,h,np.array([0,.5,0]),1.05))),.99);s.assertLess(max(G.score(X,X*0)),.01)
 def test_not_required_is_visible(s):
  for seed in range(6):s.assertTrue(all(c[3] and c[1].startswith('not required: virtual geometry') for c in G.grade(*s.file('lod_nanite',seed))))
  p,b=s.file('lod_chain',5);b['geometry']['nanite']=True;s.assertIn('levels in the file',G.grade(p,b)[0][1]);b['geometry'].update(nanite=False,lod_chain_required=False);s.assertEqual(s.bad(p,b),[])
  p,b=s.file('lod_chain',5,'chain_stops_early');b['geometry']['lod_chain_required']=False;s.assertEqual(s.bad(p,b),[]);p,b=s.file('lod_chain',5,'level_1_shrunk');b['geometry']['lod_chain_required']=False;s.assertIn('bounds_kept',s.bad(p,b))
  p,b=s.file('lod_nanite',next(i for i in range(9) if not M.briefs(i)['lod_nanite']['extra']));b['geometry'].update(nanite=False);r=G.grade(p,b);s.assertTrue(all(c[3] and c[1].startswith('not required') for c in r));b['geometry'].update(lod_chain_required=True,lod_levels_min=3);s.assertEqual(s.bad(p,b),['levels_complete'])
 def test_a_missing_field_is_named(s):
  p,b=s.file('lod_chain')
  for f in FIELDS:
   c=json.loads(json.dumps(b));del c['geometry'][f];r=[x for x in G.grade(p,c) if not x[3]];s.assertTrue(r and all(f'lacks geometry.{f}' in x[1] for x in r),f)
  for c in ({},dict(geometry=None),dict(geometry=dict(b['geometry'],lod_outline_min=[]))):s.assertFalse(all(x[3] for x in G.grade(p,c)))
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('lod_nanite');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS)
 def test_golden_pack_as_it_is(s):
  """The golden files are older than these rules. The rifle's last step and the truck's last bounds are known misses, kept visible here."""
  g=dict(M.briefs(1)['lod_chain']['geometry'])
  for f,floor,want in (('SK_FragGrenade',200,[]),('SK_Rifle_Carbine',500,['triangles_fall']),('SK_TacticalTruck',800,['bounds_kept'])):s.assertEqual(s.bad(root/f'exams/golden/fps_slice/{f}.glb',dict(geometry=dict(g,lod_triangles_min=floor))),want,f)
if __name__=='__main__':unittest.main()
