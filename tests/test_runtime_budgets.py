"""Scene plan grader: good plans, every twin, plans broken by hand in other ways, and specs with holes."""
import copy,json,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_runtime_budgets as G,make_runtime_budgets as M
class Runtime(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.p=pathlib.Path(s.t.name)/'scene.json'
 def rows(s,j,b):s.p.write_text(json.dumps(j));return {c[0]:c for c in G.grade(s.p,b)}
 def bad(s,j,b):return [k for k,c in s.rows(j,b).items() if not c[3]]
 def make(s,k,seed=1,F=None):b=M.briefs(seed)[k];return M.scene(b,np.random.default_rng([seed,153]),F),b
 def test_good_plans_pass_and_each_twin_fails_its_check(s):
  for seed in range(40):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.make(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.make(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_shared_things_count_once(s):
  j,b=s.make('runtime_shared');o=b['optimization'];per_row=sum(a['texture_mb'] for a in j['assets']);per_copy=sum(a['texture_mb']*a['copies'] for a in j['assets']);s.assertGreater(per_row,o['texture_pool_mb']);s.assertGreater(per_copy,20*o['vram_pool_mb']);s.assertLess(s.rows(j,b)['scene_memory'][1]['declared_texture_mb'],o['texture_pool_mb'])
 def test_plans_broken_by_hand(s):
  up=lambda k,i,**v:lambda j:j[k][i].update(v)
  C=dict(memory_as_text=(up('assets',0,texture_mb='5'),'scene_memory'),memory_not_a_number=(up('assets',0,mesh_mb=float('nan')),'scene_memory'),negative_memory=(up('assets',0,texture_mb=-5000),'scene_memory'),no_copies=(up('assets',0,copies=0),'triangles_in_view'),half_a_copy=(up('assets',0,copies=1.5),'triangles_in_view'),instanced_as_text=(up('assets',0,instanced='yes'),'draw_calls'),no_assets=(lambda j:j.update(assets=[]),'draw_calls'),no_mesh_name=(up('assets',0,mesh=None),'repeated_meshes'),same_name_twice=(up('assets',1,name='row_0'),'keys'),no_tier=(lambda j:j.pop('tier'),'keys'),pass_missing=(lambda j:j['passes'].pop(),'frame_split'),pass_twice=(lambda j:j['passes'].append(dict(j['passes'][0],ms=0)),'frame_split'),negative_pass=(up('passes',0,ms=-3),'frame_split'),no_cpu=(lambda j:j.pop('cpu'),'frame_split'),render_thread_over=(lambda j:j['cpu'].update(render_ms=99),'frame_split'),no_effects_block=(lambda j:j.pop('transparent'),'overdraw'),streamed_missing=(lambda j:j['sounds'][0].pop('streamed'),'audio_memory'),huge_rate=(up('sounds',3,sample_rate=10**9),'audio_memory'),no_voices=(up('sounds',0,voices=0),'voices'),no_pso=(lambda j:j.pop('pso'),'pso_coverage'),nothing_used=(lambda j:j['pso'].update(used=[]),'pso_coverage'),extra_prewarm=(lambda j:j['pso']['prewarmed'].append('PSO_Old'),'pso_coverage'),prewarmed_twice=(lambda j:j['pso']['prewarmed'].append(j['pso']['used'][0]),'pso_coverage'))
  for k,(f,c) in C.items():j,b=s.make('runtime_scene',3);f(j);s.assertIn(c,s.bad(j,b),k)
 def test_edges(s):
  j,b=s.make('runtime_scene',3);a=j['assets'][0];a.update(copies=3,instanced=False);s.assertEqual(s.bad(j,b),[]) # three loose copies are fine
  j['sounds']=[];j['transparent']=[];s.assertEqual(s.bad(j,b),[]);j['hlod']=[dict(name='x')];s.assertEqual(s.bad(j,b),[])
  j['sounds']=[dict(name='x',seconds=b['optimization']['stream_over_s'],channels=1,sample_rate=48000,format='wav',streamed=False,voices=1)];s.assertEqual(s.bad(j,b),[])
  b['optimization']['pso_manifest_required']=False;del j['pso'];r=s.rows(j,b);s.assertTrue(r['pso_coverage'][3]);s.assertIn('not required',r['pso_coverage'][1])
 def test_values_say_that_they_are_declared(s):
  r=s.rows(*s.make('runtime_scene',3));s.assertTrue(all('declared' in str(r[k][1:3]) for k in('scene_memory','draw_calls','triangles_in_view','overdraw','frame_split','audio_memory','voices')))
 def test_a_missing_field_is_named(s):
  j,b=s.make('runtime_scene',3)
  for f in('tier','texture_pool_mb','vram_pool_mb','draw_calls_max','instancing_min_copies','triangles_in_view_max','gpu_passes_ms','gpu_ms','frame_ms','cpu_game_ms','cpu_render_ms','decompressed_audio_mb_max','stream_over_s','voices_max','pso_manifest_required','pso_coverage_min'):c=copy.deepcopy(b);del c['optimization'][f];s.assertTrue(any(f'lacks optimization.{f}' in str(x[1]) for x in s.rows(j,c).values() if not x[3]),f)
  c=copy.deepcopy(b);del c['vfx'];s.assertEqual(s.bad(j,c),['overdraw'])
 def test_unreadable_input_fails_every_check(s):
  b=M.briefs(1)['runtime_scene'];s.assertEqual(s.bad([1],b),G.CHECKS);s.p.write_text('{');s.assertEqual([c[0] for c in G.grade(s.p,b) if not c[3]],G.CHECKS);s.assertEqual([c[0] for c in G.grade(s.p.with_name('none'),b) if not c[3]],G.CHECKS)
 def test_with_a_real_spec_of_every_tier(s):
  import resolve_spec as R
  T=set(M.TIER)
  for seed in range(60):
   j,b=s.make('runtime_scene',seed);t=b['optimization']['tier']
   if t in T:T.remove(t);r=s.rows(j,R.plain(R.resolve(dict(asset='crate',hardware=t))));s.assertEqual([c for c in r.values() if 'not checkable' in str(c[1]) or 'unreadable' in str(c[1])],[]);s.assertTrue(r['keys'][3])
  s.assertEqual(T,set())
if __name__=='__main__':unittest.main()
