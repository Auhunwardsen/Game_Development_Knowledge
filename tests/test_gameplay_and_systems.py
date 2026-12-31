"""Game feel/input buffering/recoil, NPC behavior trees/GOAP/nav, economy/atomic saves, netcode and narrative story ops.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_game_feel():
    """Game feel grader: good files, every twin, files broken by hand in other ways, and specs with holes."""
    import copy,json,math,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_game_feel as G,make_game_feel as M
    class Feel(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,change=None,brief=None):
      """One made-up file; change(table) may spoil it afterwards."""
      b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,133]),F)
      if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
      return p,b
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
     def hand(s,k,C,seed=3):
      for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(12 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_a_missing_limit_is_named(s):
      for k,sec,F in (('feel_shooter','gameplay',['input_buffer_ms','coyote_ms','hit_stop_ms_max','hit_stop_share_max','recoil.kick_s_max','recoil.recover_s','haptic_amplitude','haptic_ms_max','haptic_duty_max']),):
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
        b={**M.briefs(5)[k],**{x:v[x] for x in ('gameplay',)}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
        for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
     def test_broken_by_hand(s):
      up=lambda k,**v:lambda j:j[k][0].update(v)
      def curve(f):
       def g(j):q=j['recoil'][0];q['pitch_deg']=f(np.array(q['pitch_deg'])).tolist()
       return g
      def drift(p):a=int(p.argmax());return np.r_[p[:a+1],p.max()*(.5+np.arange(len(p)-a-1)*.001)] # each step is tiny, the sum is not
      s.hand('feel_shooter',dict(buffer_as_text=(lambda j:j.update(input_buffer_ms='100'),'input_buffer'),no_buffer=(lambda j:j.pop('input_buffer_ms'),'input_buffer'),ticks_zero=(lambda j:j.update(tick_hz=0),'coyote_time'),coyote_null=(lambda j:j.update(coyote_ms=None),'coyote_time'),
       not_a_number=(curve(lambda p:np.where(np.arange(len(p))==3,np.nan,p)),'recoil_curve'),flat=(curve(lambda p:p*0),'recoil_curve'),upside_down=(curve(lambda p:-p),'recoil_curve'),backwards=(curve(lambda p:p[::-1]),'recoil_curve'),slow_drift_up=(curve(drift),'recoil_curve'),jumps_back_at_once=(curve(lambda p:np.where(np.arange(len(p))<=p.argmax(),p,0)),'recoil_curve'),swings_below_rest=(curve(lambda p:np.where((np.arange(len(p))>len(p)*.7)&(np.arange(len(p))<len(p)*.8),-.2*p.max(),p)),'recoil_curve'),times_stand_still=(lambda j:j['recoil'][0].update(t_ms=[0]*len(j['recoil'][0]['t_ms'])),'recoil_curve'),yaw_shorter=(lambda j:j['recoil'][0]['yaw_deg'].pop(),'recoil_curve'),yaw_never_returns=(lambda j:j['recoil'][0].update(yaw_deg=[3+x for x in j['recoil'][0]['yaw_deg']]),'recoil_curve'),no_curves=(lambda j:j.update(recoil=[]),'recoil_curve'),same_name_twice=(lambda j:j['recoil'].extend(j['recoil'][:1]),'recoil_curve'),
       freeze_negative=(up('hit_stop',ms=-5),'hit_stop'),freeze_without_rate=(lambda j:j['hit_stop'][0].pop('per_s'),'hit_stop'),constant_fire=(up('hit_stop',per_s=60,ms=20),'hit_stop'),buzz_without_end=(up('haptics',per_s=100),'haptics'),one_key=(lambda j:j['haptics'][0].update(keys=[dict(t_ms=0,low=1,high=1)]),'haptics'),negative_strength=(lambda j:j['haptics'][0]['keys'][0].update(low=-.1),'haptics'),keys_out_of_order=(lambda j:j['haptics'][0]['keys'].reverse(),'haptics'),silent=(lambda j:[k.update(low=0,high=0) for k in j['haptics'][0]['keys']],'haptics'),key_inside=(up('recoil',pitch=[1]),'feel_keys')))
     def test_switched_off_is_said_and_everything_off_fails(s):
      p,b=s.file('feel_brawler',2,None,lambda j:j.update(recoil=None,haptics=None));r=s.rows(p,b);s.assertEqual(s.bad(p,b),[]);s.assertIn('switched off',r['recoil_curve'][1]);s.assertIn('recoil, haptics',r['feel_keys'][1])
      p,b=s.file('feel_brawler',2,None,lambda j:j.update(recoil=None,haptics=None,hit_stop=None));s.assertEqual(s.bad(p,b),['feel_keys'])
     def test_recovery_is_read_between_samples(s):
      """A triangle that is at rest .3 s after its peak comes inside 2% after .98 of that time, whatever the sample rate."""
      for hz in (50,60,144):
       k=3;t=np.arange(int(.5*hz))/hz;v=np.where(t<=k/hz,t*hz/k,np.maximum(0,1-(t-k/hz)/.3));a,z,bad=G.phases(t*1000,v,0);s.assertEqual(bad,[]);s.assertAlmostEqual(a,k/hz,9);s.assertAlmostEqual(z,.294,6)

     def test_damaged_files_fail_every_check(s):
      p,b=s.file('feel_shooter');p.write_text(p.read_text()[:200]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('[1]');s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('{"tick_hz":60,"tick_hz":30}');s.assertEqual(s.bad(p,b),G.CHECKS);s.assertEqual(s.bad(s.d/'none.json',b),G.CHECKS);p,b=s.file('feel_plain');(s.d/'f').mkdir();p.rename(s.d/'f/feel.json');s.assertEqual(s.bad(s.d/'f',b),[])
    return {'Feel': Feel}

for _cls_name, _cls_obj in _section_game_feel().items():
    _export = {'Feel': 'Feel'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_ai_contracts():
    """NPC plan grader: good files, every twin, files broken by hand in other ways, and the planner against a plain search."""
    import copy,itertools,json,math,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_ai_contracts as G,make_ai_contracts as M
    class Npc(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,change=None,brief=None):
      """One made-up file; change(table) may spoil it afterwards."""
      b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,143]),F)
      if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
      return p,b
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
     def hand(s,k,C,seed=3):
      for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(6 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_a_missing_limit_is_named(s):
      for k,sec,F in (('ai_at_limits','ai',['agent_radius_m','agent_height_m','doorway_clearance_m','step_height_m','slope_max_deg','vision_half_angle_deg','vision_range_m','hearing_range_m','reaction_s']),('ai_at_limits','gameplay',['doorway_min_m'])):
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
        b={**M.briefs(5)[k],**{x:v[x] for x in ('ai','gameplay')}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
        for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
     def test_broken_by_hand(s):
      T=lambda j:j['behavior_tree'];leaf=lambda j:next(n for n in T(j)['nodes'] if n['type']=='action');top=lambda j:next(n for n in T(j)['nodes'] if n['id']==T(j)['root'])
      s.hand('ai_guard',dict(holds_itself=(lambda j:leaf(j).update(type='sequence',children=[leaf(j)['id']]),'tree_shape'),child_unknown=(lambda j:top(j)['children'].append('ghost'),'tree_shape'),root_unknown=(lambda j:T(j).update(root='x'),'tree_shape'),leaf_with_children=(lambda j:leaf(j).update(children=[top(j)['children'][0]]),'tree_shape'),same_child_twice=(lambda j:top(j)['children'].append(top(j)['children'][0]),'tree_shape'),same_id_twice=(lambda j:T(j)['nodes'].append(dict(leaf(j))),'tree_shape'),type_unknown=(lambda j:leaf(j).update(type='magic'),'tree_shape'),root_has_a_parent=(lambda j:top(j)['children'].append(T(j)['root']),'tree_shape'),no_nodes=(lambda j:T(j).update(nodes=[]),'tree_can_fail'),mark_unknown=(lambda j:leaf(j).update(always='maybe'),'tree_can_fail'),
       nothing_at_all=(lambda j:j.update(behavior_tree=None),'tree_shape'),no_planner_either=(lambda j:j.update(behavior_tree=None),'goap_plans'),low_door=(lambda j:j['level']['doorways_m'].append([3,1.7]),'nav_fits'),turned_stair=(lambda j:j['level']['stairs'][0].update(run_m=-.3),'nav_fits'),empty_level=(lambda j:j['level'].update(doorways_m=[],stairs=[]),'nav_fits'),steep_slope=(lambda j:j['level'].update(slopes_deg=[60]),'nav_fits'),no_body=(lambda j:j.pop('agent'),'nav_fits'),door_as_text=(lambda j:j['level'].update(doorways_m=[['1',2]]),'nav_fits'),
       link_to_itself=(lambda j:j['level']['links'][0].update(to=j['level']['links'][0]['from']),'links_valid'),two_way_drop=(lambda j:j['level']['links'][1].update(both_ways=True),'links_valid'),teleport=(lambda j:j['level']['links'][0].update(kind='teleport'),'links_valid'),no_links=(lambda j:j['level'].update(links=[]),'links_valid'),not_a_number=(lambda j:j['level']['links'][0].update(to=[0,float('nan'),0]),'links_valid'),
       eyes_all_round=(lambda j:j['perception'][0].update(half_angle_deg=180),'perception_valid'),hears_everything=(lambda j:j['perception'][-1].update(range_m=500,lose_range_m=600),'perception_valid'),no_reaction=(lambda j:j['perception'][0].pop('reaction_s'),'perception_valid'),no_senses=(lambda j:j.update(perception=[]),'perception_valid'),sixth_sense=(lambda j:j['perception'][0].update(sense='smell'),'perception_valid')))
      g=lambda j:j['goap'];s.hand('ai_planner',dict(unknown_fact=(lambda j:g(j)['goals'][0]['want'].update(ghost=True),'goap_plans'),cost_as_text=(lambda j:g(j)['actions'][0].update(cost='1'),'goap_plans'),negative_cost=(lambda j:g(j)['actions'][0].update(cost=-1),'goap_plans'),empty_goal=(lambda j:g(j)['goals'][0].update(want={}),'goap_plans'),idle_action=(lambda j:g(j)['actions'].append(dict(name='wait',cost=1,needs={},gives={})),'goap_plans'),no_goals=(lambda j:g(j).update(goals=[]),'goap_plans'),number_for_true=(lambda j:g(j)['actions'][0].update(needs={g(j)['facts'][0]:1}),'goap_plans')))
     def test_planner_agrees_with_a_plain_search(s):
      """Small random planners: the same answer as trying every state, loops and dead ends included."""
      r=np.random.default_rng(7);f=['a','b','c','d'];yes=no=0
      for _ in range(400):
       pick=lambda n:{str(x):bool(r.integers(2)) for x in r.choice(f,n,replace=False)}
       A=[(f'x{i}',int(r.integers(1,5)),pick(int(r.integers(0,3))),pick(int(r.integers(1,3)))) for i in range(4)];st={x:bool(r.integers(2)) for x in f};want=pick(2);D={tuple(sorted(st.items())):0}
       for _ in range(16):
        for k,c in list(D.items()):
         for _,w,q,g in A:
          z=dict(k)
          if all(z[x]==v for x,v in q.items()):z=tuple(sorted({**z,**g}.items()));D[z]=min(D.get(z,1e9),c+w)
       cost=min((c for k,c in D.items() if all(dict(k)[x]==v for x,v in want.items())),default=None);P,c,_=G.plan(st,want,A);s.assertEqual(c,cost);yes+=P is not None;no+=P is None
       if P:
        z=dict(st)
        for n in P:q,g=next(a[2:] for a in A if a[0]==n);s.assertTrue(all(z[x]==v for x,v in q.items()));z.update(g)
        s.assertTrue(all(z[x]==v for x,v in want.items()))
      s.assertGreater(min(yes,no),40)
     def test_more_states_than_the_limit(s):
      """24 switches make 16 million states: a plan is still found, and a goal that excludes itself is refused, not passed."""
      j=M.switches(dict(facts=24),None);A=[(a['name'],a['cost'],a['needs'],a['gives']) for a in j['actions']];st=dict.fromkeys(j['facts'],False);P,c,n=G.plan(st,j['goals'][0]['want'],A);s.assertEqual(len(P),24);s.assertGreater(n,G.NODES)
      A=[a if a[0]!='on_s1' else (*a[:3],{'s1':True,'won':False}) for a in A]+[('end',1,{'s0':True},{'won':True,'s1':False})];P,_,_=G.plan({**st,'won':False},{**j['goals'][0]['want'],'won':True},A);s.assertNotIsInstance(P,list)
     def test_a_deep_tree_and_a_certain_branch(s):
      N=[dict(id=f'n{i}',type='sequence',children=[f'n{i+1}']) for i in range(3000)]+[dict(id='n3000',type='action',always='success')];p,b=s.file('ai_guard',1,None,lambda j:j.update(behavior_tree=dict(root='r',nodes=N+[dict(id='r',type='selector',children=['n0','late']),dict(id='late',type='action')])));r=s.rows(p,b);s.assertTrue(r['tree_shape'][3]);s.assertEqual(r['tree_can_fail'][1]['never_runs'],['late'])
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('ai_guard');p.write_text(p.read_text()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('7');s.assertEqual(s.bad(p,b),G.CHECKS)
    return {'Npc': Npc}

for _cls_name, _cls_obj in _section_ai_contracts().items():
    _export = {'Npc': 'Npc'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_economy_save():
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
    return {'Money': Money}

for _cls_name, _cls_obj in _section_economy_save().items():
    _export = {'Money': 'Money'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_netcode_contracts():
    """Network plan grader: good files, every twin, files broken by hand in other ways, bytes counted by hand, and a small network that shows how long inputs must be kept."""
    import copy,json,math,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'exams'),str(root/'tools')]
    import grade_netcode_contracts as G,make_netcode_contracts as M
    class Net(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name);s.i=0
     def file(s,k,seed=1,F=None,change=None,brief=None):
      """One made-up file; change(table) may spoil it afterwards."""
      b=brief or M.briefs(seed)[k];s.i+=1;p=s.d/f'x{s.i}{G.EXT[k]}';M.MAKE[k](p,b,np.random.default_rng([seed,163]),F)
      if change:j=json.loads(p.read_text());change(j);p.write_text(json.dumps(j))
      return p,b
     def rows(s,p,b):return {c[0]:c for c in G.grade(p,b)}
     def bad(s,p,b):return [c for c,r in s.rows(p,b).items() if not r[3]]
     def hand(s,k,C,seed=3):
      for n,(f,c) in C.items():s.assertIn(c,s.bad(*s.file(k,seed,None,f)),n)
     def test_good_files_pass_and_each_twin_fails_its_check(s):
      for seed in range(8 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(*s.file(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertIn(c,s.bad(*s.file(k,seed,F)),(k,seed,F))
     def test_every_check_has_a_twin(s):s.assertEqual({c for v in G.FAULTS.values() for c in v.values()},set(G.CHECKS))
     def test_a_missing_limit_is_named(s):
      for k,sec,F in (('net_shooter','netcode',['tick_hz','snapshot_hz','bytes_down_per_s_max','bytes_up_per_s_max','payload_max_bytes','header_bytes','priority_tiers_min','lag_compensation_ms_max','history_margin_ms','reconcile_history_ticks_min']),):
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
        b={**M.briefs(5)[k],**{x:v[x] for x in ('netcode',)}};p,_=s.file(k,5,None,None,b);s.assertEqual(s.bad(p,spec),[],(q,k))
        for F,c in list(G.FAULTS[k].items())[:4]:s.assertIn(c,s.bad(s.file(k,5,F,None,b)[0],spec),(k,F))
     def test_broken_by_hand(s):
      up=lambda **v:lambda j:j.update(v);e=lambda **v:lambda j:j['entities'][0].update(v);f=lambda **v:lambda j:j['entities'][0]['fields'][0].update(v)
      s.hand('net_shooter',dict(no_entities=(up(entities=[]),'bandwidth'),half_a_bit=(f(bits=.5),'bandwidth'),negative_count=(e(count=-3),'bandwidth'),count_as_text=(e(count='3'),'bandwidth'),rate_zero=(f(rate_hz=0),'bandwidth'),no_input=(lambda j:j.pop('input'),'bandwidth'),a_thousand_players=(e(count=1000),'bandwidth'),split_at_jumbo=(up(payload_bytes=9000),'packet_size'),split_as_text=(up(payload_bytes='1200'),'packet_size'),huge_input=(lambda j:j['input'].update(bits=20000),'packet_size'),no_tiers=(up(tiers=[]),'tiers_ordered'),two_tiers=(lambda j:(j['tiers'].pop(),j['entities'][-1].update(tier='far')),'tiers_ordered'),tier_faster_than_snapshots=(lambda j:j['tiers'][0].update(rate_hz=500),'tiers_ordered'),never_relevant=(e(relevancy_m=0),'tiers_ordered'),priority_missing=(lambda j:j['tiers'][0].pop('priority'),'tiers_ordered'),
       ack_as_text=(lambda j:j['snapshot'].update(ack='true'),'prediction_schema'),sequence_as_number=(lambda j:j['input'].update(seq=1),'prediction_schema'),owner_unknown=(f(owner='host'),'prediction_schema'),predicted_not_said=(lambda j:j['entities'][0]['fields'][0].pop('predicted'),'prediction_schema'),no_history=(up(history_ticks=0),'history_covers_rtt'),delay_zero=(up(rtt_ms_design=0),'history_covers_rtt'),history_not_a_number=(up(history_ticks=float('nan')),'history_covers_rtt'),rewind_negative=(up(lag_compensation_ms=-1),'lag_compensation'),rewind_null=(up(lag_compensation_ms=None),'lag_compensation'),key_inside=(lambda j:j['snapshot'].update(akc=True),'net_keys'),snapshots_faster=(up(snapshot_hz=60),'tick_rates')))
     def test_bytes_counted_by_hand(s):
      """Two things of 100 bits at 10 Hz and one of 9600 bits at 1 Hz, 10 snapshots a second, split at 1000 bytes: nine of 25 bytes, one of 1225 bytes in two packets."""
      fl=lambda n,b,r:dict(name=n,bits=b,owner='server',predicted=True,rate_hz=r);j=dict(tick_hz=20,snapshot_hz=10,players=2,payload_bytes=1000,entities=[dict(name='a',count=2,tier='t',relevancy_m=None,fields=[fl('x',100,10)]),dict(name='b',count=1,tier='t',relevancy_m=5,fields=[fl('y',9600,1)])],tiers=[dict(name='t',priority=1,rate_hz=10)],input=dict(bits=33,redundancy=2,seq=True,tick=True),snapshot=dict(ack=True,tick=True),history_ticks=20,rtt_ms_design=100,lag_compensation_ms=0)
      b=M.briefs(1)['net_shooter'];p=s.d/'n.json';p.write_text(json.dumps(j));v=s.rows(p,b)['bandwidth'][1];s.assertEqual((v['down'],v['up'],v['largest_snapshot'],v['packets_in_it']),(9*(25+28)+1225+56,20*(9+28),1225,2));s.assertEqual(len(v['not_counted']),3)
      for lim,ok in((v['down'],True),(v['down']-1,False)):b['netcode']['bytes_down_per_s_max']=lim;s.assertEqual(s.rows(p,b)['bandwidth'][3],ok)
      j['entities'][1]['fields'][0].update(rate_hz=.5);p.write_text(json.dumps(j));s.assertEqual(s.rows(p,b)['bandwidth'][1]['down'],v['down']) # the busiest second counts, not the average
     def test_how_long_inputs_must_be_kept(s):
      """Inputs every tick, snapshots at their own rate, a fixed delay: the oldest input still unanswered. The margin of 50 ms is too short at 15 snapshots a second; one snapshot gap and one tick is enough at every offset."""
      def oldest(hz,snap,rtt,shift):
       T=np.arange(0,4,1/hz);S=np.arange(0,4,1/snap)+shift;seen=S[np.minimum(np.searchsorted(S,T+rtt/2),len(S)-1)]+rtt/2;return float((seen-T)[T<2].max())
      for hz,snap in((60,30),(30,15),(60,20)):
       w=max(oldest(hz,snap,.12,x) for x in np.linspace(0,1/snap,41)[:-1]);s.assertLessEqual(w,.12+1/snap+1/hz+1e-9)
       if snap<20:s.assertGreater(w,.12+.05)
     def test_damaged_files_fail_every_check(s):
      p,b=s.file('net_shooter');p.write_text(p.read_text()[:300]);s.assertEqual(s.bad(p,b),G.CHECKS);p.write_text('{}');s.assertEqual(s.bad(p,b),G.CHECKS)
    return {'Net': Net}

for _cls_name, _cls_obj in _section_netcode_contracts().items():
    _export = {'Net': 'Net'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_story_ops():
    """Story and play log grader: good files, every twin, and files broken by hand in other ways."""
    import csv,io,json,pathlib,sys,tempfile,unittest
    import numpy as np
    root=pathlib.Path(__file__).resolve().parents[1];sys.path.insert(0,str(root/'exams'))
    import grade_story_ops as G,make_story_ops as M
    class StoryOps(unittest.TestCase):
     def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name)
     def bad(s,k,text,b):p=s.d/('x'+G.EXT[k]);p.write_text(text);return [c[0] for c in G.GRADE[k](p,b) if not c[3]]
     def make(s,k,seed,F=None):b=M.briefs(seed)[k];return M.MAKE[k](np.random.default_rng([seed,1]),b,F),b
     def test_good_files_pass_and_each_twin_fails_only_its_check(s):
      for seed in range(25 if _DEEP_FUZZ else 3):
       for k in G.GRADE:
        s.assertEqual(s.bad(k,*s.make(k,seed)),[],(k,seed))
        for F,c in G.FAULTS[k].items():s.assertEqual(s.bad(k,*s.make(k,seed,F)),[c],(k,seed,F))
     def test_every_check_has_a_twin(s):
      for k in G.GRADE:
       t,b=s.make(k,1);p=s.d/('y'+G.EXT[k]);p.write_text(t);s.assertEqual({c[0] for c in G.GRADE[k](p,b)},set(G.FAULTS[k].values()))
     def test_stories_broken_by_hand(s):
      sc=lambda i,**k:dict(id=i,**k);go=lambda *S:s.bad('story_graph',json.dumps(dict(start='a',scenes=list(S))),{})
      s.assertEqual(go(sc('a',next=[dict(to='b')]),sc('b',end=True)),[]);s.assertEqual(go(sc('a',next=[dict(to='a')])),['story_can_always_end']) # a circle without an end
      s.assertEqual(go(sc('a',next=[dict(to='b'),dict(to='c')]),sc('b',sets=['x'],next=[dict(to='c')]),sc('c',reads=['x'],end=True)),['nothing_is_mentioned_too_early']) # one short cut is enough
      s.assertEqual(go(sc('a',next=[dict(to='b',choice=True)]),sc('b',end=True)),['every_choice_leaves_a_trace']) # a choice with one option
      s.assertEqual(len(go(sc('a',next=[dict(to='nowhere')]))),5);s.assertEqual(len(go(sc('a',end=True),sc('a',end=True))),5)
     def test_too_many_states_or_junk_fails_everything(s):
      n=20;S=[dict(id='a',next=[dict(to='a',sets=[f'f{i}']) for i in range(n)],end=True)]
      s.assertEqual(len(s.bad('story_graph',json.dumps(dict(start='a',scenes=S)),{})),5);s.assertEqual(len(s.bad('story_graph','junk',{})),5);s.assertEqual(len(s.bad('event_log','junk',{})),6)
     def test_logs_broken_by_hand(s):
      b=dict(today=100,keep_days=30,minors=['kid'],real_names=['Ana']);H='day,player,session,step,event,detail\n';go=lambda *R:s.bad('event_log',H+''.join(r+'\n' for r in R),b);ok=['80,p1,,0,consent_yes,','80,p1,s,0,session_start,','80,p1,s,1,jump,banana','80,p1,s,2,session_end,']
      s.assertEqual(go(*ok),[]);s.assertEqual(go(*ok,'81,p1,,0,opt_out,','82,p1,,0,consent_yes,','82,p1,t,0,session_start,','82,p1,t,1,session_end,'),[]) # a new yes counts, and banana is not Ana
      s.assertIn('quiet_after_opt_out',go(*ok,'81,p1,,0,opt_out,','82,p1,t,0,crash,'));s.assertIn('no_personal_details',go(*ok,'81,p1,u,0,crash,at 10.0.0.7'));s.assertIn('no_personal_details',go(*ok,'81,p1,u,0,crash,ANA lost'))
      s.assertIn('sessions_are_whole',go(*ok[:-1]));s.assertIn('sessions_are_whole',go(ok[0],ok[2],ok[1],ok[3]));s.assertIn('nothing_before_yes',go(*ok,'90,p2,z,0,crash,'));s.assertIn('minors_send_only_crashes',go(*ok,'90,kid,,0,consent_yes,','90,kid,z,0,session_start,','90,kid,z,1,session_end,'));s.assertIn('old_days_are_gone',go(*[r.replace('80,','69,',1) for r in ok]));s.assertEqual(len(go()),6)
    return {'StoryOps': StoryOps}

for _cls_name, _cls_obj in _section_story_ops().items():
    _export = {'StoryOps': 'StoryOps'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
