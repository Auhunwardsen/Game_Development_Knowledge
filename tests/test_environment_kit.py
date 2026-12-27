"""World piece grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
import copy,io,json,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
from PIL import Image
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_environment_kit as G,make_environment_kit as M
save=M.save
class Kit(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,change=None):
  """One synthetic piece; change(nodes, materials) may spoil it before it is written, or return other nodes."""
  b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}'
  def w(path,nodes,mats=(),pics=()):
   mats=copy.deepcopy(list(mats));x=change(nodes,mats) if change else None;save(path,x if isinstance(x,list) and x and isinstance(x[0],dict) and 'name' in x[0] else nodes,mats,pics)
  with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,113]),F)
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def pick(s,k,f):return next(i for i in range(999) if f(M.briefs(i)[k]))
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(4):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_kits_broken_by_hand(s):
  seed=s.pick('kit_2m',lambda b:b['pieces']==1 and not b['caps']);at=lambda f:lambda N,m:N[0]['P'][0].update(POSITION=f(N[0]['P'][0]['POSITION'].copy()))
  def one_side(N,m):p=N[0]['P'][0];n=(p['POSITION'][p['f']][:,:,2]).mean(1);p['f']=p['f'][n>=n.max()-1e-6]
  def slit(N,m):p=N[0]['P'][0];v=p['POSITION'];k=len(v)//2;v=v.copy();v[2*len(v)//6:3*len(v)//6,1]+=.002;p['POSITION']=v
  C=dict(in_centimeters=(at(lambda v:v*100+.4),'length_on_grid'),half_a_centimeter_long=(at(lambda v:v*[1.0025,1,1]),'length_on_grid'),line_beside_the_wall=(at(lambda v:v+[0,0,2]),'pivot_bottom_corner'),floats_over_the_floor=(at(lambda v:v+[0,.01,0]),'pivot_bottom_corner'),node_moved=(lambda N,m:N[0].update(translation=[.3,0,0]),'pivot_bottom_corner'),only_the_front_face=(one_side,'no_light_leak'),slit_along_the_wall=(slit,'no_light_leak'),not_a_number=(at(lambda v:v*np.nan),'no_light_leak'),
   strips_overlap=(lambda N,m:m[0]['extras'].update(trim_strips=[[0,.5],[.4,1]]),'trim_strips'),strips_are_text=(lambda N,m:m[0]['extras'].update(trim_strips='0,1'),'trim_strips'),uvs_in_one_point=(lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']*0),'trim_strips'),v_runs_up=(lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']*[1,.5]+[0,.33]),'trim_strips'),no_uvs=(lambda N,m:N[0]['P'][0].pop('TEXCOORD_0'),'trim_strips'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('kit_2m',seed,None,f)),k)
 def test_good_kit_variants_pass(s):
  """A wall in two nodes at one origin, points shared instead of split, whole-tile UVs, and no trim strips."""
  seed=s.pick('kit_2m',lambda b:b['pieces']==1 and b['caps'])
  def two(N,m):p=N[0]['P'][0];k=len(p['f'])//2;return [dict(N[0],P=[dict(p,f=p['f'][:k])]),dict(N[0],name='SM_Wall_Back',P=[dict(p,f=p['f'][k:])])]
  s.assertEqual(s.bad(*s.file('kit_2m',seed,None,two)),[]);s.assertEqual(s.bad(*s.file('kit_2m',seed,None,lambda N,m:N[0]['P'][0].update(TEXCOORD_0=N[0]['P'][0]['TEXCOORD_0']+[3,-2]))),[])
  r=s.rows(*s.file('kit_2m',seed,None,lambda N,m:m[0].pop('extras')));s.assertIn('not required',r['trim_strips'][1]);s.assertTrue(all(c[3] for c in r.values()))
 def test_foliage_broken_by_hand(s):
  seed=s.pick('foliage_card',lambda b:b['two_nodes']);leaf=lambda f:lambda N,m:f(N[1]['P'][0]);both=lambda f:lambda N,m:[f(n['P'][0]) for n in N] and None
  C=dict(white_first_wind_second=(both(lambda p:p.update(COLOR_1=p['COLOR_0'],COLOR_0=p['COLOR_0']*0+255)),'wind_trunk'),all_black=(both(lambda p:p.update(COLOR_0=p['COLOR_0']*0)),'wind_trunk'),stiff_leaves=(leaf(lambda p:p.update(COLOR_0=p['COLOR_0']*np.array([1,0,1,1],np.uint8))),'wind_leaf'),same_flutter_everywhere=(leaf(lambda p:p.update(COLOR_0=np.maximum(p['COLOR_0'],np.array([0,200,0,0],np.uint8)))),'wind_leaf'),phase_from_place=(leaf(lambda p:p.update(COLOR_0=np.c_[p['COLOR_0'][:,:2],np.uint8(np.arange(len(p['f'])*2)*61%256),p['COLOR_0'][:,3]])),'wind_phase'),normals_inward=(leaf(lambda p:p.update(NORMAL=-p['NORMAL'])),'crown_normals'),normals_all_up=(leaf(lambda p:p.update(NORMAL=p['NORMAL']*0+[0,1,0])),'crown_normals'),no_normals=(leaf(lambda p:p.pop('NORMAL')),'crown_normals'),blended=(lambda N,m:m[1].update(alphaMode='BLEND'),'foliage_alpha'),leaves_opaque=(lambda N,m:m[1].update(alphaMode='OPAQUE'),'card_layers'),whole_picture_clear=(lambda N,m:m[1]['pbrMetallicRoughness'].update(baseColorFactor=[1,1,1,0]),'foliage_alpha'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('foliage_card',seed,None,f)),k)
 def test_terrain_broken_by_hand(s):
  seed=s.pick('terrain_map',lambda b:b['raw'] and b['layers']<4 and b['environment']['terrain']['size_px']==129);n=129
  def go(f,b=None):
   p,q=s.file('terrain_map',seed);j=json.loads((p/'terrain.json').read_text());h=np.frombuffer((p/'height.raw').read_bytes(),'<u2').reshape(n,n).copy();f(p,j,h);(p/'terrain.json').write_text(json.dumps(j));return p,q
  raw=lambda f:lambda p,j,h:(p/'height.raw').write_bytes(f(h).tobytes());pic=lambda a:lambda p,j,h:(Image.fromarray(a(h)).save(p/'height.png'),j['height'].update(file='height.png'))
  def weights(f):return lambda p,j,h:Image.fromarray(f(np.asarray(Image.open(p/'weights_0.png')).copy())).save(p/'weights_0.png')
  def fourth(a):a[...,3]=9;return a
  C=dict(bytes_swapped=(raw(lambda h:h.astype('>u2')),'height_spikes'),flat=(raw(lambda h:h*0+900),'height_range'),floats=(raw(lambda h:h.astype('<f4')),'height_format'),colored=(pic(lambda h:np.dstack([(h>>8).astype(np.uint8)]*3)),'height_format'),four_bit_steps=(raw(lambda h:h//4096*4096),'height_steps'),file_outside=(lambda p,j,h:j['height'].update(file='../x.raw'),'height_format'),no_range=(lambda p,j,h:j['height'].pop('range_m'),'height_range'),no_weights=(lambda p,j,h:j.pop('splat'),'splat_sum'),weight_without_a_name=(weights(fourth),'splat_sum'),weights_twice=(lambda p,j,h:j['splat'].update(files=['weights_0.png']*2),'splat_sum'),unknown_cliff=(lambda p,j,h:j.update(cliff_layer='lava'),'cliff_follows_slope'),a_row_of_holes=(raw(lambda h:np.where((np.mgrid[:n,:n][0]==40)&(np.mgrid[:n,:n][1]%9==4),0,h).astype('<u2')),'height_spikes'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*go(f)),k)
  s.assertEqual(s.bad(*go(lambda p,j,h:None)),[]);r=s.rows(*go(lambda p,j,h:j.pop('cliff_layer')));s.assertIn('not required',r['cliff_follows_slope'][1]);s.assertTrue(all(c[3] for c in r.values()))
 def test_chunks_broken_by_hand(s):
  def shrink(N,m):
   for n in N[1:]:
    v=np.concatenate([p['POSITION'] for p in n['P']]).mean(0)
    for p in n['P']:p['POSITION']=v+(p['POSITION']-v)*.97
  def swap(N,m):
   for n in N[1:]:
    for p in n['P']:p['material']=1-p['material']
  C=dict(gaps_between_the_chunks=(shrink,'volumes_add_up'),inside_out=(lambda N,m:[p.update(f=p['f'][:,::-1]) for p in N[2]['P']] and None,'chunks_closed'),all_in_one_heap=(lambda N,m:[n.update(translation=[.2,0,0]) for n in N[1:4]] and None,'chunks_do_not_overlap'),no_intact_mesh=(lambda N,m:N[1:],'volumes_add_up'),slots_exchanged=(swap,'inner_faces'),no_interior_material=(lambda N,m:m[1].update(name='M_Other'),'inner_faces'),no_uvs=(lambda N,m:[p.pop('TEXCOORD_0') for n in N for p in n['P']] and None,'inner_faces'),names_say_nothing=(lambda N,m:[n.update(name=f'Cube_{i}') for i,n in enumerate(N)] and None,'chunk_count'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('fracture_prop',2,None,f)),k)
 def test_decals_broken_by_hand(s):
  e=dict(name='a',center=[0,0,0],normal=[0,0,1],up=[0,1,0],size_m=[1,1],lift_m=.005);b=M.briefs(1)['decal_spots'];b['environment']['decals'].update(layers_max=2);p=s.d/'d.json'
  def go(*D):p.write_text(json.dumps(dict(decals=[dict(e,**d) for d in D])));return s.bad(p,b)
  s.assertEqual(go({},{},dict(center=[1,0,0]),dict(center=[0,0,-1]),dict(normal=[0,0,-1])),[]);s.assertEqual(go({},dict(center=[.4,.4,0]),dict(center=[-.4,.4,0]),dict(center=[0,.9,0])),['decal_layers'])
  s.assertEqual(go(*[dict(up=[np.sin(a),np.cos(a),0],size_m=[2,.1]) for a in(0,1,2)]),['decal_layers']);s.assertEqual(go(dict(lift_m=.5)),['decal_lift']);s.assertEqual(go(dict(lift_m=None)),['decal_lift']);s.assertEqual(go(dict(projected=True,lift_m=0)),[])
  for d in(dict(size_m=[0,1]),dict(center=[0,0]),dict(center=[0,0,float('nan')]),dict(normal=[0,1,0]),dict(size_m='large')):s.assertIn('decal_layers',go(d),d)
  p.write_text('{"decals": []}');s.assertEqual(s.bad(p,b),G.DECAL);p.write_text('[]');s.assertEqual(s.bad(p,b),G.CHECKS)
 def test_wrong_kind_of_file_and_not_required(s):
  p,b=s.file('kit_2m');d,t=s.file('terrain_map');s.assertEqual(s.bad(p,t),G.LAND);s.assertEqual(s.bad(d,b),G.KIT)
  b['environment'].update(piece=None,pivot=None);r=s.rows(p,b);s.assertTrue(all(c[3] and 'not required' in c[1] for c in r.values()));t['environment']['piece']=None;r=s.rows(d,t);s.assertTrue(all(c[3] for c in r.values()));s.assertNotIn('not required',str(r['height_steps'][1]))
  p,b=s.file('fracture_prop');b['environment']['piece']=None;r=s.rows(p,b);s.assertNotIn('not required',str(r['chunk_count'][1]));p,b=s.file('foliage_card');b['environment']['foliage']['normal_angle_max_deg']=None;s.assertIn('not required',s.rows(p,b)['crown_normals'][1])
 def test_a_missing_field_is_named(s):
  for k,part,F in (('kit_2m','kit',['grid_m','height_step_m','snap_tolerance_m']),('kit_2m','trim',['strips_from','strips','tile_axis']),('foliage_card','foliage',['card_layers_max','alpha_modes','wind_channels','root_sway_max','normal_angle_max_deg','normal_share_min']),('terrain_map','terrain',['bits','size_px','height_range_m','layers_max','weight_sum_error_max','cliff_blend_deg']),('decal_spots','decals',['in_view_max','layers_max','lift_m']),('fracture_prop','destruction',['chunks','interior_material','interior_uv_required'])):
   p,b=s.file(k)
   for f in F:c=copy.deepcopy(b);del c['environment'][part][f];s.assertTrue(any(f'lacks environment.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
  s.assertFalse(any(x[3] for x in G.grade(p,{})))
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('kit_2m');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS)
 def test_golden_pack_and_real_specs(s):
  import resolve_spec as R
  spec=lambda a,**k:R.plain(R.resolve(dict(asset=a,**k)));q=spec('crate')
  for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not required' in str(c[1]) for c in r),r)
  seed=s.pick('kit_2m',lambda b:b['environment']['kit']['grid_m']==2 and b['geometry']['texture_px']<=2048 and b['style']=='tactical');p,_=s.file('kit_2m',seed);s.assertEqual(s.bad(p,spec('wall',genre='tactical_fps')),[])
  seed=s.pick('foliage_card',lambda b:b['style']=='tactical');p,_=s.file('foliage_card',seed);s.assertEqual(s.bad(p,spec('tree',genre='tactical_fps')),[]);p,_=s.file('kit_floor',2);s.assertEqual(s.bad(p,spec('floor',genre='tactical_fps')),[])
  seed=s.pick('fracture_prop',lambda b:b['style']=='tactical');p,_=s.file('fracture_prop',seed);r=s.rows(p,spec('breakable crate',genre='tactical_fps'));s.assertTrue(all(c[3] for c in r.values()),r);s.assertNotIn('not required',str(r['inner_faces'][1]))
if __name__=='__main__':unittest.main()
