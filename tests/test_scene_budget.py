"""Scene grader: good files, every twin, files broken by hand in other ways, specs with holes, and the golden pack."""
import copy,json,pathlib,sys,tempfile,unittest
from unittest import mock
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_scene_budget as G,make_scene_budget as M
save=M.save
class Scene(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,change=None,scene=None):
  """One synthetic file; change(primitives) or scene(table) may spoil it before it is written."""
  b=M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}'
  def w(path,nodes,mats=(),pics=()):
   if change:change([n['P'][0] for n in nodes])
   save(path,nodes,mats,pics)
  with mock.patch.object(M,'save',w):M.MAKE[k](p,b,np.random.default_rng([seed,123]),F)
  if scene:q=p/'scene.json' if p.is_dir() else p;j=json.loads(q.read_text());scene(j);q.write_text(json.dumps(j))
  return p,b
 def bad(s,p,b):return [c[0] for c in G.grade(p,b) if not c[3]]
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(5):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_lightmaps_broken_by_hand(s):
  uv=lambda f:lambda P:P[0].update(TEXCOORD_1=f(P[0]['TEXCOORD_1'].copy()))
  def fold(u):q=u[:9];x=q[:,0].min()+.6*np.ptp(q[:,0]);u[:9,0]=np.where(q[:,0]>x,2*x-q[:,0],q[:,0]);return u
  C=dict(second_set_is_the_tiling_one=(lambda P:P[0].update(TEXCOORD_1=P[0]['TEXCOORD_0']),'lightmap_overlap'),half_outside=(uv(lambda u:u+[.5,0]),'lightmap_overlap'),folded_onto_itself=(uv(fold),'lightmap_overlap'),all_in_one_point=(uv(lambda u:u*0),'lightmap_density'),a_tenth_of_the_sheet=(uv(lambda u:u*.004),'lightmap_density'),one_face_without_area=(uv(lambda u:np.r_[u[:1]*np.ones((9,1)),u[9:]]),'lightmap_density'),not_a_number=(uv(lambda u:u*np.nan),'lightmap_padding'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('baked_asset',2,None,f)),k)
 def test_scenes_broken_by_hand(s):
  up=lambda k,**v:lambda j:j[k].update(v);item=lambda k,i,**v:lambda j:j[k][i].update(v)
  C=dict(luminance_units=(up('exposure',unit='cd/m2'),'exposure_clamp'),range_as_text=(up('exposure',min='8'),'exposure_clamp'),not_a_number=(up('exposure',max=float('nan')),'exposure_clamp'),whole_range_open=(up('exposure',min=-10,max=20),'exposure_clamp'),no_tone_curve=(lambda j:j.pop('tonemap'),'tone_mapping'),operator_null=(up('tonemap',operator=None),'tone_mapping'),cascades_as_text=(up('shadows',cascades='4'),'shadow_cascades'),far_shadows=(up('shadows',distance_m=5000),'shadow_cascades'),one_split_missing=(lambda j:j['shadows']['splits'].pop(),'shadow_cascades'),two_equal_splits=(lambda j:j['shadows'].update(splits=[.2]*len(j['shadows']['splits'])),'shadow_cascades'),
   no_probes=(lambda j:j.update(probes=[]),'probe_cover'),probe_of_size_zero=(item('probes',0,half_size=[0,1,1]),'probe_cover'),small_probe_picture=(item('probes',0,resolution=16),'probe_cover'),probes_far_away=(lambda j:[p.update(center=[500,0,0]) for p in j['probes']],'probe_cover'),box_turned_inside_out=(lambda j:j['play_boxes'][0].update(min=[9,9,99],max=[0,0,0]),'probe_cover'),
   child_unknown=(lambda j:j['hlod'][0]['children'].append('ghost'),'hlod_tree'),kind_unknown=(item('hlod',0,kind='magic'),'hlod_tree'),two_objects_one_name=(lambda j:j['objects'][1].update(name=j['objects'][0]['name']),'hlod_tree'),holds_itself=(lambda j:j['hlod'][0]['children'].append(j['hlod'][0]['name']),'hlod_tree'),one_level_missing=(lambda j:j['hlod'].pop(),'hlod_tree'),flag_missing=(lambda j:j['objects'][0].pop('occluder'),'occluders'),flag_is_a_number=(item('objects',0,occluder=1),'occluders'),block_unknown=(lambda j:j.update(tone_mapping={}),'scene_keys'),negative_bloom=(up('bloom',intensity=-1),'post_budget'),low_threshold=(up('bloom',threshold=.2,intensity=.1),'post_budget'),other_lut=(lambda j:j.update(lut=dict(size=17)),'post_budget'))
  for k,(f,c) in C.items():s.assertIn(c,s.bad(*s.file('scene_look',3,None,None,f)),k)
  seed=next(i for i in range(99) if M.briefs(i)['scene_look']['indoor']);s.assertEqual(s.bad(*s.file('scene_look',seed,None,None,lambda j:[p.pop('box_projection') for p in j['probes']])),['probe_cover'])
 def test_switched_off_and_not_required(s):
  def off(j):j.update(bloom=None,occlusion=None,lut=None)
  s.assertEqual(s.bad(*s.file('scene_look',2,None,None,off)),[])
  p,b=s.file('scene_look',2,None,None,lambda j:[j.pop(k) for k in('probes','play_boxes','shadows','hlod','objects')]);s.assertEqual(s.bad(p,b),['probe_cover','shadow_cascades','hlod_tree','hlod_bounds','occluders']);r=s.rows(p,b);s.assertTrue(all('nothing found' in r[k][1] for k in('probe_cover','shadow_cascades','hlod_tree','hlod_bounds','occluders')))
  e=b['rendering'];e['probes']['required']=False;e['shadows']['cascades']=0;e['hlod'].update(levels=0,kinds=None);e['culling']['occluders_flagged']=False;r=s.rows(p,b);s.assertTrue(all(c[3] for c in r.values()));s.assertTrue(all('not required' in r[k][1] for k in('probe_cover','hlod_tree','hlod_bounds','occluders')))
  p,b=s.file('baked_asset');r=s.rows(p,b);s.assertTrue(all('not in this file' in r[k][1] for k in G.SCENE));b['rendering']['lightmap']['baked']=False;s.assertTrue(all('not required' in s.rows(p,b)[k][1] for k in G.MAP))
  p,b=s.file('scene_look');b['rendering']['lightmap']['baked']=True;s.assertTrue(all('not in this file' in s.rows(p,b)[k][1] for k in G.MAP));p,b=s.file('baked_scene');next(p.glob('*.glb')).unlink();s.assertEqual(s.bad(p,b),G.MAP)
 def test_a_missing_field_is_named(s):
  for k,part,F in (('baked_asset','lightmap',['baked','uv_set','size_px','texels_per_m_min']),('scene_look','exposure',['mode','ev100','span_max_ev']),('scene_look','bloom',['threshold_min','intensity_max']),('scene_look','occlusion',['radius_m','intensity_max']),('scene_look','lut',['size']),('scene_look','probes',['required','size_px','blend_m','box_projection_indoors']),('scene_look','shadows',['cascades','distance_m']),('scene_look','hlod',['levels','kinds']),('scene_look','culling',['occluders_flagged'])):
   p,b=s.file(k)
   for f in F:c=copy.deepcopy(b);del c['rendering'][part][f];s.assertTrue(any(f'lacks rendering.{part}.{f}' in str(x[1]) for x in G.grade(p,c) if not x[3]),(part,f))
  p,b=s.file('baked_asset');del b['geometry']['uv_padding_ratio'];s.assertEqual(s.bad(p,b),['lightmap_padding'])
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('baked_asset');p.write_bytes(p.read_bytes()[:900]);s.assertEqual(s.bad(p,b),G.CHECKS);e=s.d/'empty';e.mkdir();s.assertEqual(s.bad(e,b),G.CHECKS);q=s.d/'list.json';q.write_text('[1]');s.assertEqual(s.bad(q,b),G.CHECKS)
 def test_golden_pack_and_real_specs(s):
  import resolve_spec as R
  spec=lambda a,**k:R.plain(R.resolve(dict(asset=a,**k)));q=spec('crate')
  for f in ('SK_FragGrenade','SK_Rifle_Carbine','SK_TacticalTruck'):r=G.grade(root/f'exams/golden/fps_slice/{f}.glb',q);s.assertTrue(all(c[3] and 'not ' in str(c[1]) for c in r),r)
  w=spec('wall',genre='tactical_fps');v=w['rendering'];seed=next(i for i in range(999) if (b:=M.briefs(i)['baked_scene'])['style']=='tactical' and b['rendering']['probes']['size_px']==v['probes']['size_px'] and b['rendering']['shadows']==dict(cascades=v['shadows']['cascades'],distance_m=100) and b['rendering']['lightmap']['size_px']==512);p,_=s.file('baked_scene',seed);r=s.rows(p,w);s.assertTrue(all(c[3] and 'not ' not in str(c[1]) for c in r.values()),r)
if __name__=='__main__':unittest.main()
