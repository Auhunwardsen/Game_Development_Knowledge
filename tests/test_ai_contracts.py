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
  for seed in range(6):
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
if __name__=='__main__':unittest.main()
