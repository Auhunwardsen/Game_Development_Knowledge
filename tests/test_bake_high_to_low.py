"""Baker: the direction of a real bake on known slopes, exact saving, honest refusals, made-up relief, and the finished file in front of the grader. Real bakes need Blender's Python and are skipped without it."""
import json,pathlib,sys,tempfile,unittest
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import bake_high_to_low as B,grade_bake_fidelity as G,make_bake_fidelity as M,material_library as ML,toolbox
from glb import Glb
from make_lookdev import write
bpy=unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
MORE=dict(cage_extrusion_ratio=.02,ray_distance_ratio=.06,bake_samples=8)
def brief(k,seed=1):b=M.briefs(seed)[k];b['ingestion'].update(MORE);b['ao_distance_fraction']=.12;return b
class Numbers(unittest.TestCase):
 def test_the_cage_is_closed_at_hard_edges(s):
  from make_lookdev import box
  v,f,_=box((0,0,0),(1,2,3));c=B.cage(v,f,.1);_,i=np.unique(v,axis=0,return_inverse=True)
  for k in range(8):q=c[i.ravel()==k];s.assertLess(np.ptp(q,axis=0).max(),1e-9)
  s.assertTrue(np.allclose(c.min(0),[-.1]*3,atol=1e-6) and np.allclose(c.max(0),[1.1,2.1,3.1],atol=1e-6))
 def test_laying_flat_normals_changes_nothing(s):
  r=np.random.default_rng(1);n=r.normal(size=(8,8,3))*[.2,.2,0]+[0,0,1];n/=np.linalg.norm(n,axis=2,keepdims=True);z=np.zeros_like(n);z[...,2]=1;s.assertTrue(np.allclose(B.lay(n,z),n));s.assertTrue(np.allclose(B.lay(z,n),n));s.assertTrue(np.allclose(np.linalg.norm(B.lay(n,n),axis=2),1))
 def test_a_dome_is_bright_and_a_bowl_dark_in_the_curvature(s):
  y,x=np.mgrid[-1:1:64j,-1:1:64j]
  for k in(1,-1):n=np.dstack([k*.3*x,-k*.3*y,np.ones_like(x)]);s.assertGreater(k*B.curvature(n,np.ones((64,64),bool))[8:-8,8:-8].min(),0)
 def test_a_missing_or_wild_number_is_named(s):
  for S in({},dict(ingestion={}),dict(ingestion=dict(ray_distance_ratio=0)),dict(ingestion=dict(ray_distance_ratio=True))):
   with s.assertRaisesRegex(B.BakeError,'ingestion.ray_distance_ratio'):B.number(S,'ingestion.ray_distance_ratio',1e-5,2)
@bpy
class Real(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
 def plate(s,name,slope=(0,0),size=1.,part=1.,node=None,mats=('M_Demo_body',)):
  """A square facing +Z that rises by slope (degrees along +X and +Y); the picture's top is +Y."""
  u,v=np.array([0,1,1,0.]),np.array([0,0,1,1.]);a,b=np.tan(np.radians(slope));o=(1-size)/2;x,y=(o+u*size)*part,o+v*size;n=np.array([-a,-b,1]);n/=np.linalg.norm(n);p=s.d/name
  write(p,[('SM_P',[dict(material=0,f=np.array([[0,1,2],[0,2,3]]),POSITION=np.c_[x,y,a*(x-.5)+b*(y-.5)],NORMAL=np.tile(n,(4,1)),TEXCOORD_0=np.c_[.1+.8*u,.9-.8*v])])],[dict(name=m) for m in mats])
  if node:M.edit(p,lambda j:j['nodes'][0].update(node))
  return p,n
 def spec(s,**k):b=brief('bake_relief');b['ingestion'].update(bake_px=64,margin_px=2,cage_extrusion_ratio=.15,ray_distance_ratio=.4,**k);return b
 def test_normals_of_known_slopes(s):
  low,_=s.plate('low.glb')
  for slope in((0,10),(15,0),(-8,-12)):
   high,n=s.plate('high.glb',slope,1.2);r=B.bake(low,high,s.spec(),s.d/'out',quick=True);a=np.asarray(Image.open(r['pictures']['N'])).astype(float);s.assertLessEqual(abs(a[8:56,8:56]-(n+1)*127.5).max(),1,(slope,a[32,32]));s.assertEqual(set(r['largest_saving_difference'].values()),{0})
  s.assertGreater(a[32,32,1],128) # this one falls toward +Y, so the normal leans up: green is bright
 def test_transforms_are_applied_first(s):
  low,_=s.plate('low.glb');high,n=s.plate('high.glb',(0,10),.6,node=dict(scale=[2,2,2],translation=[-.5,-.5,0]));r=B.bake(low,high,s.spec(),s.d/'out',quick=True);s.assertEqual(r['applied_transforms_high'],['SM_P']);a=np.asarray(Image.open(r['pictures']['N'])).astype(float);s.assertLessEqual(abs(a[32,32]-(n+1)*127.5).max(),1)
 def test_rays_that_miss_stop_the_bake(s):
  low,_=s.plate('low.glb');high,_=s.plate('high.glb',(0,3),1.2,.8)
  with s.assertRaisesRegex(B.BakeError,'missed by the rays'):B.bake(low,high,s.spec(),s.d/'out',quick=True)
 def test_refusals(s):
  low,_=s.plate('low.glb');high,_=s.plate('high.glb',(0,3),1.2);far,_=s.plate('far.glb',node=dict(translation=[3,0,0]));other,_=s.plate('other.glb',mats=('Paint',));flat,_=s.plate('flat.glb',node=dict(scale=[1,0,1]));cage=s.d/'cage.glb'
  write(cage,[('C',[dict(material=0,f=np.array([[0,1,2]]),POSITION=np.eye(3),NORMAL=np.eye(3))])],[dict(name='x')]);T=[(low,far,{},'do not lie on each other'),(other,high,{},'not in the spec'),(low,flat,{},'scale of zero'),(low,high,dict(cage_file=cage),'the same points'),(s.d/'x.obj',high,{},'only .glb')];(s.d/'x.obj').write_text('v 0 0 0')
  for a,b,k,text in T:
   with s.assertRaisesRegex(B.BakeError,text):B.bake(a,b,s.spec(),s.d/'out',quick=True,**k)
  with s.assertRaisesRegex(B.BakeError,'no ray would reach'):S=s.spec();S['ingestion']['ray_distance_ratio']=.1;B.bake(low,high,S,s.d/'out',quick=True)
  with s.assertRaisesRegex(B.BakeError,'overwritten'):B.bake(low,high,s.spec(),s.d)
 def test_a_wrong_tag_is_refused_and_a_changed_file_is_noticed(s):
  f=s.d/'t.py';f.write_text(f"""import sys,json
sys.path.insert(0,{str(root/'tools')!r})
import bpy,numpy as np,bake_high_to_low as B
a=np.random.default_rng(1).integers(0,256,(64,64,3)).astype('u1');out=[B.write(a,{str(s.d/'a.png')!r})]
im=bpy.data.images.new('x',64,64,is_data=True);im.colorspace_settings.name='Linear Rec.709'
for f in(lambda:B.store(im,a,{str(s.d/'b.png')!r}),lambda:(setattr(im.colorspace_settings,'name','Non-Color'),B.store(im,a.astype(float),{str(s.d/'c.png')!r}))):
 try:f();out.append('nothing')
 except B.BakeError as e:out.append(str(e))
print('\\nRESULT='+json.dumps(out))""");r=ML.in_blender(f);s.assertEqual(r[0],0);s.assertIn('not Non-Color',r[1]);s.assertIn('differs from the bake',r[2]);want=np.random.default_rng(1).integers(0,256,(64,64,3));s.assertTrue(np.array_equal(np.asarray(Image.open(s.d/'a.png')),want)) # read by another program
 def test_a_panel_baked_from_its_dense_mesh_passes_the_grader(s):
  b=brief('bake_panel',3);p=s.d/'SM_P.glb';M.baked(p,b,np.random.default_rng(1),'flat_normal_map');s.assertIn('normal_relief',[c[0] for c in G.grade(p,b) if not c[3]]);high=s.d/'SM_P_high.glb';r=B.bake(p,high,b,s.d/'out',quick=True);O,_=G.measure(r['file'],b,high);s.assertEqual([c for c in O if not c[3]],[]);s.assertEqual(r['rays'],'slot to slot');s.assertEqual(Glb(r['file']).j['asset']['extras']['bake']['normal_source'],'high_poly');s.assertEqual(sorted(r['detail_maps']),['body','hardware'])
 def test_made_up_relief_is_called_that(s):
  b=brief('bake_relief',2);p=s.d/'SM_R.glb';M.baked(p,b,np.random.default_rng(1),'flat_normal_map');r=B.bake(p,None,b,s.d/'out',quick=True);s.assertIn('NO detail was transferred',r['normal_source']);e=Glb(r['file']).j['asset']['extras'];s.assertEqual((e['bake']['normal_source'],e['bake']['transferred_detail']),('made_up_relief',False));O={c[0]:c for c in G.grade(r['file'],b)};s.assertEqual([c for c in O.values() if not c[3]],[]);s.assertIn('height picture',str(O['normal_green_up'][1]))
if __name__=='__main__':unittest.main()
