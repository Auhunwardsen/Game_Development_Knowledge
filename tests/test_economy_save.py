"""Balance and save grader: good files, every twin, files broken by hand in other ways, and the formulas against known answers."""
import copy,shutil,json,math,pathlib,sys,tempfile,unittest
import numpy as np
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
import grade_economy_save as G,make_economy_save as M
class Money(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
 def file(s,k,seed=1,F=None,change=None,brief=None):
  """One made-up file; change(table) may spoil it afterwards."""
  b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,153]),F)
  if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
  return p,b
 def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
 def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
 def hand(s,k,C,seed=3):
  for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
 def test_good_files_pass_and_each_twin_fails_its_check(s):
  for seed in range(5):
   for k in G.GRADE:
    s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
    for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
 def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
 def test_a_missing_limit_is_named(s):
  for k,sec,F in (('economy_balance_sheet','economy',['ttk_s','ttk_spread_max','loot_weight_sum_tolerance','rare_wait_p95_max','income_growth_max_per_day','sink_share','xp_step_ratio_max','sim_seeds','sim_confidence']),('save_folder','economy',['save.version_required','save.checksum','save.migrations_from'])):
   p,b=s.file(k)
   for f in F:
    c=copy.deepcopy(b);*a,z=(sec+'.'+f).split('.');q=c
    for x in a:q=q[x]
    del q[z];s.assertTrue(any(f'lacks {sec}.{f}' in str(r[1]) for r in G.grade(p,c) if not r[3]),f)
 def test_files_made_for_real_specs_pass(s):
  import resolve_spec as R
  for q in (dict(asset='tactical_truck',genre='tactical_fps'),dict(asset='hero',kind='character',genre='stylized_rpg'),dict(asset='hero',kind='character',genre='retro_ps1')):
   spec=R.resolve(q);v=G.plain(spec)
   for k in G.GRADE:
    b={**M.briefs(5)[k],**{x:v[x] for x in ('economy',)}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
    for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
 def test_balance_broken_by_hand(s):
  w=lambda **v:lambda j:j['weapons'][0].update(v);e=lambda f:lambda j:f(j['loot'][0]['entries']);m=lambda **v:lambda j:j['economy'].update(v)
  s.hand('economy_balance_sheet',dict(never_hits=(w(accuracy=0),'ttk_in_range'),hits_more_than_always=(w(accuracy=1.2),'ttk_in_range'),magazine_of_zero=(w(magazine=0),'ttk_in_range'),rate_as_text=(w(rate_hz='9'),'ttk_in_range'),no_damage=(w(damage=0),'ttk_in_range'),perfect_armor=(lambda j:j['targets'][0].update(armor=1),'ttk_in_range'),falls_at_once=(w(damage=9999),'ttk_in_range'),no_targets=(lambda j:j.update(targets=[]),'ttk_no_dominant'),
   all_weights_zero=(e(lambda E:[x.update(weight=0) for x in E]),'loot_weights'),weight_not_a_number=(e(lambda E:E[0].update(weight=float('nan'))),'loot_weights'),weight_without_end=(e(lambda E:E[0].update(weight=float('inf'))),'loot_weights'),empty_chest=(e(lambda E:E.clear()),'loot_weights'),no_rolls=(lambda j:j['loot'][0].update(rolls=0),'loot_weights'),rare_not_said=(e(lambda E:E[0].pop('rare')),'loot_rare_wait'),promise_without_a_rare=(lambda j:(j['loot'][0].update(pity=9),[x.update(rare=False) for x in j['loot'][0]['entries']]),'loot_rare_wait'),late_promise=(lambda j:(j['loot'][0].update(pity=5000),j['loot'][0].pop('weight_total',0),j['loot'][0]['entries'][-1].update(weight=1e-6)),'loot_rare_wait'),
   no_income=(m(sources=[dict(name='x',per_hour=0)]),'economy_balance'),no_sinks=(m(sinks=[]),'economy_balance'),debt_at_the_start=(m(start=-5),'economy_balance'),sinks_cost_nothing=(m(sinks=[dict(name='x',per_hour=0)]),'economy_balance'),no_time=(m(hours=0),'economy_balance'),beyond_numbers=(m(sources=[dict(name='x',per_hour=1,growth_per_day=99)],hours=24*3000),'economy_balance'),two_levels_alike=(lambda j:j.update(xp=dict(levels=[0,100,100,300])),'xp_curve'),falling=(lambda j:j['xp']['levels'].reverse(),'xp_curve'),two_numbers=(lambda j:j.update(xp=dict(levels=[1,2])),'xp_curve'),sudden_discount=(lambda j:j.update(xp=dict(levels=[0,100,200,230])),'xp_curve')))
 def test_saves_broken_by_hand(s):
  def js(n,f):
   def g(d):j=json.loads((d/n).read_text());f(j);(d/n).write_text(json.dumps(j))
   return g
  sc=lambda f:js('schema.json',f);main=lambda d:next(q for q in d.iterdir() if q.stem=='save')
  def raw(f):
   def g(d):q=main(d);q.write_bytes(f(q.read_bytes()))
   return g
  C=dict(half_a_save=(raw(lambda b:b[:len(b)//2]),'corruption_found'),empty_save=(raw(lambda b:b''),'round_trip'),no_save=(lambda d:main(d).unlink(),'unknown_fields_kept'),two_saves=(lambda d:shutil.copy(main(d),d/('save.json' if main(d).suffix=='.bin' else 'save.bin')),'round_trip'),other_checksum=(sc(lambda j:j['checksum'].update(algorithm='sha999')),'corruption_found'),checksum_of_nothing=(sc(lambda j:j['checksum'].update(covers=[])),'corruption_found'),newer_not_said=(sc(lambda j:j.update(newer_version='load')),'corruption_found'),drops_unknown=(sc(lambda j:j.update(unknown_fields='drop')),'unknown_fields_kept'),no_unknown_to_see=(sc(lambda j:j['fields'].update(mod_note=dict(type='table',since=j['version'],default={}))),'unknown_fields_kept'),
   version_lies=(js('v1.json',lambda j:j.update(version=2)),'migrates_forward'),default_of_another_type=(sc(lambda j:j['fields']['quests'].update(default='none')),'migrates_forward'),type_unknown=(sc(lambda j:j['fields']['hp'].update(type='float')),'migrates_forward'),no_fields=(sc(lambda j:j.update(fields={})),'migrates_forward'),two_old_names=(lambda d:(sc(lambda j:j['fields']['gold'].update(renamed_from=['coins','cash']))(d),js('v1.json',lambda j:j['data'].update(cash=5))(d)),'migrates_forward'),dropped_without_a_word=(sc(lambda j:j['fields'].pop('old_map')),'migrates_forward'),schema_key=(sc(lambda j:j['fields']['gold'].update(renamed='x')),'economy_keys'),not_a_number=(lambda d:(d/'v1.json').write_text((d/'v1.json').read_text().replace('"hp": ','"hp": NaN, "x": ')),'migrates_forward'))
  for seed in(1,2,3,4):
   for n,(f,c) in C.items():p,b=s.file('save_folder',seed);f(p);s.assertIn(c,s.bad(p,b),(seed,n))
 def test_time_to_defeat_matches_known_answers(s):
  w=lambda **v:dict(dict(name='w',damage=10,rate_hz=4,accuracy=1,reload_s=0,magazine=99,headshot=None),**v);t=dict(name='t',health=100,armor=0)
  for v,g,want in ((w(),t,9/4),(w(magazine=5,reload_s=2),t,9/4+2),(w(magazine=1,reload_s=1),t,9/4+9),(w(accuracy=.5),t,19/4),(w(),dict(t,armor=.5),19/4),(w(headshot=dict(share=1,multiplier=2)),t,1.),(w(damage=33.4),t,.5),(w(damage=100/3),t,.5),(w(damage=100,accuracy=.25),t,3/4)):s.assertAlmostEqual(G.exact(v,g)[0],want,8)
  a=M.shots(w(accuracy=.7,magazine=7,headshot=dict(share=.3,multiplier=2)),100);s.assertAlmostEqual(G.exact(w(accuracy=.7,magazine=7,reload_s=.9,headshot=dict(share=.3,multiplier=2)),t)[0],a[0]/4+.9*a[1],8)
 def test_the_verdict_never_depends_on_chance(s):
  """A mean right at the limit passes and one a millionth above fails, with any number of seeds."""
  b=M.briefs(1)['economy_at_limits'];hi=b['economy']['ttk_s'][1]
  for seeds in(1,4,32):
   b['economy']['sim_seeds']=seeds
   for k,ok in((1,True),(1+1e-6,False)):
    p,_=s.file('economy_at_limits',1,None,lambda j:j.update(weapons=[dict(name='w',damage=10,rate_hz=19/(hi*k),accuracy=.5,reload_s=0,magazine=99,headshot=None)],targets=[dict(name='t',health=100,armor=0)]),b);s.assertEqual(s.rows(p,b)['ttk_in_range'][3],ok)
 def test_rare_wait_is_exact(s):
  b=M.briefs(1)['economy_at_limits']
  for p,rolls,pity,want in((.5,1,None,5),(.5,1,3,3),(.1,1,None,29),(.1,3,None,10),(1,1,None,1)):
   E=[dict(item='r',weight=p,rare=True)]+([dict(item='c',weight=1-p,rare=False)] if p<1 else []);q,_=s.file('economy_at_limits',1,None,lambda j:j.update(loot=[dict(table='t',rolls=rolls,entries=E,pity=pity)]),b);s.assertEqual(s.rows(q,b)['loot_rare_wait'][1]['t']['pulls'],want)
 def test_what_is_not_there_is_named(s):
  p,b=s.file('economy_balance_sheet');r=s.rows(p,b);s.assertTrue(all('not in this file' in r[c][1] for c in G.SAVE));q,_=s.file('save_folder');r=s.rows(q,b);s.assertTrue(all('not in this file' in r[c][1] for c in G.MONEY));shutil.copy(p,q/'economy.json');r=s.rows(q,b);s.assertTrue(all(c[3] and 'not in this file' not in str(c[1]) for c in r.values()));s.assertIn('not graded',r['corruption_found'][1]['atomic_write'])
  p,b=s.file('economy_balance_sheet',1,None,lambda j:j.update(loot=None,xp=None));s.assertEqual(s.bad(p,b),[]);p,b=s.file('economy_balance_sheet',1,None,lambda j:j.update(loot=None,xp=None,weapons=None,targets=None,economy=None));s.assertIn('economy_keys',s.bad(p,b))
 def test_damaged_files_fail_every_check(s):
  p,b=s.file('economy_balance_sheet');p.write_text(p.read_text()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);(s.d/'empty').mkdir();s.assertEqual(s.bad(s.d/'empty',b),G.CHECKS)
if __name__=='__main__':unittest.main()
