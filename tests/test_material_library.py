"""Material library: input checks, sizes in meters and packing everywhere; small bakes when Blender is there."""
import copy,pathlib,sys,tempfile,unittest
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/x) for x in('tools','exams','lab/lookdev')]
import material_library as L,grade_lookdev as G,make_lookdev as M,proof,resolve_spec as S,toolbox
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
  for k,(n,*_) in proof.JOBS.items():
   g=L.Glb(proof.GOLD/f'{n}.glb');T={v[0]:{} for v in proof.STYLE[k].values()};R=proof.places(n,k)
   for _,p in L.drawn(g):q,_=L.assign(g,p,dict(slots=T),R);s.assertEqual(len(set(q)),len(T))
   with s.assertRaises(L.LookError):L.assign(g,L.drawn(g)[0][1],dict(slots=T),R[:1])
 def test_class_defaults_equal_the_ontology(s):
  n=0
  for q in(dict(asset='tactical_truck',genre='tactical_fps'),dict(asset='tactical_truck',genre='tactical_fps',reality='toy'),dict(asset='rifle',genre='tactical_fps'),dict(asset='temple_wall',genre='tactical_fps'),dict(asset='old_crate',genre='tactical_fps'),dict(asset='knight',genre='stylized_rpg'),dict(asset='frag_grenade',genre='tactical_fps')):
   p=S.plain(S.resolve(q));a,_,x=L.fabrication(p);b,least,y=L.fabrication({k:v for k,v in p.items() if k!='reality_alignment'});s.assertIn('reality_alignment of',x);s.assertIn('class defaults for a real object',y);s.assertEqual(least,p['reality_alignment']['fabrication']['breakup_min_texels'])
   for k in a:
    if p['reality_alignment']['fabrication']['slots'][k]['archetype']!='cast_iron':n+=1;s.assertEqual({f:a[k][f] for f in L.FIELDS},b[k],(q,k)) # casting is known from the part name, never from the class
  s.assertGreaterEqual(n,15)
 def test_layers_are_meters_not_a_share_of_the_model(s):
  d=L.fabrication(S.plain(S.resolve(proof.request('truck'))))[0]['hull']
  for size,dens,want in((4.85,162,['smudge','patch']),(4.85,81,['smudge','patch']),(4.85,3000,['smudge','patch','scuff','chip']),(.1,4500,['scuff','chip'])):
   keep,drop=L.split(d,dens,size,4);s.assertEqual(list(keep),want);s.assertEqual(len(keep)+len(drop),5);s.assertTrue(all(keep[k]==d[f'breakup_{k}_m'] for k in keep) and all(x['why'] for x in drop))
  s.assertIsNone(L.edge_width(dict(bevel_mm=[5,15]),162,4));s.assertEqual(L.edge_width(dict(bevel_mm=[5,15]),500,4),.01);s.assertAlmostEqual(L.depth(d,'patch',.06),.00021);s.assertAlmostEqual(L.depth(dict(d,cast=True),'grain',.001),.000012)
 def test_broken_fabrication_is_named(s):
  p=S.plain(S.resolve(proof.request('truck')))
  for f in(lambda F:F['slots'].pop('hull'),lambda F:F['slots']['hull'].pop('breakup_patch_m'),lambda F:F['slots']['hull'].update(wear_top=3),lambda F:F['slots']['hull'].update(breakup_patch_m='6 cm'),lambda F:F.update(up_axis='+Z')):
   q=copy.deepcopy(p);f(q['reality_alignment']['fabrication'])
   with s.assertRaises(L.LookError):L.check(q)
  p['reality_alignment']['fabrication']['up_axis']=None;s.assertTrue(all(d['wear_bottom']==d['wear_top']==0 for d in L.fabrication(p)[0].values()))
 def test_wheels_with_and_without_names(s):
  a=np.arange(24)*np.pi/12;ring=np.array([(x,.4*np.sin(b),.4*np.cos(b)) for x in(-.13,.13) for b in a]);F=np.array([f for i in range(24) for j in((i+1)%24,) for f in((i,j,i+24),(j,j+24,i+24))]);C=np.array([(x,.4,z) for x in(-.8,.8) for z in(-1.4,1.4)]);V=np.concatenate([ring+c for c in C]);T=np.concatenate([F+48*i for i in range(4)])
  for names in(C,np.zeros((0,3))):
   W=L.wheels(V,T,np.ones(len(T),bool),names);s.assertEqual(len(W),4)
   for c,a_,r,w in W:s.assertLess(np.linalg.norm(C-c,axis=1).min(),.01);s.assertGreater(abs(a_[0]),.99);s.assertAlmostEqual(r,.4,2);s.assertAlmostEqual(w,.13,2)
@unittest.skipUnless(toolbox.find('blender'),toolbox.missing('blender'))
class Bakes(unittest.TestCase):
 def bake(s,x,px=128):
  t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);d=pathlib.Path(t.name);L.retexture(proof.GOLD/'SK_FragGrenade.glb',x,d,px,proof.places('SK_FragGrenade','grenade'),True);return d
 def pic(s,d,k):return np.asarray(Image.open(d/f'T_FragGrenade_{k}.png')).astype(int)
 def rows(s,d,x):return {c:(v,k) for c,v,_,k in G.grade(d/'SK_FragGrenade.glb',x)}
 def test_painted_and_metal(s):
  x=spec(bevel_mm=[1,4]);d=s.bake(x,512);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);s.assertGreater(r['metal_on_or_off'][0]['body'][1],.001);s.assertEqual(proof.kept(proof.GOLD/'SK_FragGrenade.glb',d/'SK_FragGrenade.glb'),[])
  o=s.pic(d,'ORM');s.assertTrue((s.pic(d,'MaskMap')==np.dstack([o[...,2],o[...,0],o[...,0]*0+128,255-o[...,1]])).all());s.assertEqual(set(np.unique(o[...,2])),{0,255})
  g=L.Glb(d/'SK_FragGrenade.glb')
  for m in g.j['materials']:s.assertEqual(m['occlusionTexture']['index'],m['pbrMetallicRoughness']['metallicRoughnessTexture']['index'])
  for i in g.j['images']:v=g.j['bufferViews'][i['bufferView']];s.assertEqual(g.bin[v['byteOffset']:v['byteOffset']+v['byteLength']],(d/(i['name']+'.png')).read_bytes())
  x=spec();d,e=s.bake(x),s.bake(x);[s.assertEqual((d/f'T_FragGrenade_{k}.png').read_bytes(),(e/f'T_FragGrenade_{k}.png').read_bytes(),k) for k in('BC','ORM','N')] # same seed, same picture
  y=spec();[t.update(seed=2) for t in y['slots'].values()];s.assertGreater(abs(s.pic(s.bake(y),'ORM')[...,1]-s.pic(d,'ORM')[...,1]).mean(),3)
 def test_worn_edges_leave_out_inward_corners(s):
  from scipy.spatial import cKDTree
  x=S.plain(S.resolve(proof.request('grenade')));x['slots']['body'].update(bevel_mm=[2,4],wear=1);d=s.bake(x,512);g=L.Glb(d/'SK_FragGrenade.glb');R=G.Look(d/'SK_FragGrenade.glb');i=next(i for i,m in enumerate(R.mats()) if m['name']==x['slots']['body']['material_name']);q=[r['rect'] for r in proof.places('SK_FragGrenade','grenade') if r['color']==(186,152,48)]
  T=np.concatenate([p['t'] for p in R.prims[i]]);U=np.concatenate([g.acc(p['a']['TEXCOORD_0'])[p['f']] for p in R.prims[i]]);c=U.mean(1);band=np.any([(c[:,0]>=a)&(c[:,0]<=e)&(c[:,1]>=b)&(c[:,1]<=f) for a,b,e,f in q],0);r=np.random.default_rng(1)
  def points(m,n):t,u=T[m],U[m];a=np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1);k=r.choice(len(t),n,p=a/a.sum());w=r.dirichlet((1,1,1),n)[...,None];return (t[k]*w).sum(1),(u[k]*w).sum(1)
  P,uv=points(~band,60000);near=cKDTree(points(band,60000)[0]).query(P)[0];metal=proof.orm(d,uv)[:,2]>.5;seam=near<.0008;s.assertGreater(seam.sum(),300);s.assertLess(metal[seam].mean(),max(.02,2*metal[~seam].mean())) # a line of bare metal along the band would fill this strip
 def test_dirt_follows_its_direction_and_turned_masks_do_not(s):
  x=spec('polymer','polymer',**{'class':'painted'});x['kind']='prop';H=.04;n='M_body'
  for t in x['slots'].values():t.update(wear=0,grime=.6)
  F=L.fabrication(x)[0];x['reality_alignment']=dict(fabrication=dict(up_axis='+Y',slots={k:dict(v,grime_height_m=H,wear_bottom=.6,wear_top=.6,wear_cavity=.6) for k,v in F.items()}))
  def bake(off=None,turn=None):
   q=copy.deepcopy(x);[t.update({off:0}) for t in q['reality_alignment']['fabrication']['slots'].values() if off];t=tempfile.TemporaryDirectory();s.addCleanup(t.cleanup);L.retexture(proof.GOLD/'SK_FragGrenade.glb',q,t.name,128,proof.places('SK_FragGrenade','grenade'),True,turn);return pathlib.Path(t.name)
  on=bake();g=on/'SK_FragGrenade.glb'
  for k in proof.WANT:c,_,ok=proof.direction(k,on,bake('wear_'+k),g,n,H);s.assertTrue(ok,(k,c))
  down=bake(turn='upside_down')
  for k in('bottom','top'):c,_,ok=proof.direction(k,down,bake('wear_'+k,'upside_down'),g,n,H);s.assertFalse(ok,(k,c))
  c,_,ok=proof.direction('cavity',bake(turn='inside_out'),bake('wear_cavity','inside_out'),g,n,H);s.assertFalse(ok,c)
 def test_tire_and_hub_have_their_own_roughness(s):
  x=S.plain(S.resolve(proof.request('truck',256)))
  with tempfile.TemporaryDirectory() as d:
   m=L.retexture(proof.GOLD/'SK_TacticalTruck.glb',x,d,256,proof.places('SK_TacticalTruck','truck'),True);s.assertEqual(m['scale']['wheels'],4);s.assertEqual(m['scale']['zones'],dict(tires=['tread','sidewall','shoulder'],trim=['hub']));s.assertIn('worn edges',[q['layer'] for q in m['scale']['detail_handoff']])
   g=L.Glb(pathlib.Path(d)/'SK_TacticalTruck.glb');R=G.Look(pathlib.Path(d)/'SK_TacticalTruck.glb');C=np.array([g.world()[i][:3,3] for i,n in enumerate(g.nodes) if n.get('name','').startswith('wheel')]);q=R.slot(next(i for i,m in enumerate(R.mats()) if m['name'].endswith('tires')));P=q['P'];r=np.linalg.norm(P[:,None,1:]-C[None,:,1:],axis=2).min(1);w=abs(P[:,None,0]-C[None,:,0]).min(1);s.assertGreater(np.median(q['ro'][r>.98*r.max()]),np.median(q['ro'][(r>.3)&(r<.38)&(w>.12)])+.03)
 def test_wear_zero_exposes_no_metal(s):
  x=spec('painted','polymer');[t.update(wear=0,tint_srgb=[60,90,140]) for t in x['slots'].values()];d=s.bake(x);s.assertEqual(s.pic(d,'ORM')[...,2].max(),0);s.assertEqual([c for c,v in s.rows(d,x).items() if not v[1]],[]);c=np.median(s.pic(d,'BC').reshape(-1,3),0);s.assertGreater(c[2],c[0]+30)
 def test_smooth_presets_stay_smooth(s):
  x=spec('toy','glass');d=s.bake(x);r=s.rows(d,x);s.assertEqual([c for c,v in r.items() if not v[1]],[]);R=G.measure(d/'SK_FragGrenade.glb',x)[1];s.assertLess(max(float(q['ro'].std()) for q in R.values()),.005)
if __name__=='__main__':unittest.main()
