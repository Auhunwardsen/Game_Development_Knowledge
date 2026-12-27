"""The prompt picker: modes, weights, cooldown and the text of every prompt. The loop runner has its own tests in test_loop_runner.py."""
import collections,contextlib,importlib,io,json,pathlib,re,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parent.parent;sys.path[:0]=[str(root/'tools'),str(root/'exams'),str(root/'exams/twins')]
import pick_random_prompt as P
NONE=pathlib.Path('/no/such/history')
class Picker(unittest.TestCase):
 @classmethod
 def setUpClass(k):k.data=P.load()
 def log(s,rows):t=tempfile.NamedTemporaryFile('w',suffix='.jsonl',delete=False);s.addCleanup(pathlib.Path(t.name).unlink);t.write('\n'.join(x if isinstance(x,str) else json.dumps(x) for x in rows)+'\n');t.close();return pathlib.Path(t.name)
 def row(s,skill,outcome='pass'):return dict(skill=skill,mode='harden_draft',outcome=outcome)
 def draw(s,seed,**k):return P.draw(seed,**{'path':NONE,'data':s.data,**k})[1:3]
 def build(s,seed,**k):return P.build(seed,**{'path':NONE,'data':s.data,**k})
 def test_same_seed_same_prompt(s):
  h=s.log([s.row(P.candidates()[0][0],'timeout')]);A=[s.build(i,path=h) for i in range(12)];s.assertEqual(A,[P.build(i,path=h) for i in range(12)]);s.assertGreater(len({a[0] for a in A}),6)
 def test_every_mode_is_a_complete_prompt(s):
  Q={}
  for m in P.MODES:
   for seed in range(25):
    i,k,t=s.build(seed,mode=m);Q[m]=Q.get(m,'')+t;s.assertEqual(k,m);s.assertIn(i,s.data[1]);s.assertEqual(t.split('\n')[:3],['Skill: '+i,'Action: '+m,'']);s.assertNotRegex(t,r'\{\w+\}|  +\(|: \n');s.assertLess(len(t),6500)
    for w in ('exactly 1 read-only sub-agent','.claude/agents/skill-researcher.md','start no other','only one who edits files','Do not open or change harness/benchmarks.json','Tier A','--sync','Do not commit, push','about 12 minutes','never make a filler edit','exams/*.py','.gitignore','harness/verify.py','Skip the whole suite'):s.assertIn(w,t)
    for x in re.findall(r'(?<![\w./])(?:tools|harness|exams|training|docs|agents|tests)/[\w/.-]+\.(?:py|md|json)',t):s.assertTrue('NAME' in x or (root/x).exists(),x)
    for x in re.findall(r'tests\.(\w+)',t):s.assertTrue((root/f'tests/{x}.py').exists(),x)
  for m,W in dict(harden_draft=('units and axis','pass or fail limit','Top 3 Failure Modes'),dirty_repair=('_dirty.py','repair()','candidate','answer key'),style_triple_engine=('UCX_','-col','DirectX','left-handed','scale 1.0','R metal, G occlusion, B detail, A smoothness','no Mask Map slot','notify','variations','chain',*P.STYLES),adversarial_twin=("EXPECT = 'missed'",'just past the limit'),retrieval_drill=('--brief','drill.py --write','said_as','undo')).items():
   for w in W:s.assertIn(w,Q[m],m)
 def test_picks_only_work_that_is_left(s):
  C=P.candidates();s.assertTrue(C);t=s.data[0];kids={n['parent'] for n in t['nodes']}
  for m in P.MODES:x=P.candidates(mode=m,data=s.data);s.assertTrue(x);s.assertEqual(x,sorted(x));s.assertFalse({i for i,_ in x}&kids)
  for b,x in (('rigging','rigging-and-animation'),('Audio and music','audio-and-music')):s.assertTrue(all(i.split('/')[1]==x for i,_ in P.candidates(b)) and P.candidates(b))
  i=C[0][0];s.assertNotIn(i,[k for k,_ in P.candidates(exclude=[i])]);s.assertIsNone(P.shallow(dict(status='verified',concept='Under 5 cm.',test=''),True))
  for k in (dict(branch='no such branch'),dict(mode='style_triple_engine',branch='multiplayer'),dict(mode='dirty_repair',exclude=['game-dev/'+x for x in P.FAULTS.values()])):
   with s.assertRaisesRegex(SystemExit,'no skill left'):s.draw(1,**k)
  s.assertNotIn('style_triple_engine',{s.draw(i,branch='multiplayer')[0] for i in range(60)})
 def test_mode_weights(s):
  s.assertEqual(sum(P.MODES.values()),100);n=collections.Counter(s.draw(i)[0] for i in range(400))
  for m,w in P.MODES.items():s.assertAlmostEqual(n[m]/400,w/100,delta=.08,msg=m)
 def test_cooldown_and_its_limits(s):
  D=[i for i,_ in P.candidates(mode='dirty_repair',data=s.data)];h=s.log([s.row(i) for i in D[:10]]);got={s.draw(i,mode='dirty_repair',path=h)[1] for i in range(80)};s.assertEqual(got,set(D[10:]))
  few=s.log([s.row(D[0]),s.row(D[1]),s.row(D[2])]);left={s.draw(i,mode='dirty_repair',path=few,exclude=D[3:])[1] for i in range(20)};s.assertEqual(left,{D[0]}) # the window shrinks to 2; --exclude never gives way
  s.assertEqual({s.draw(i,mode='dirty_repair',path=few,exclude=D[1:])[1] for i in range(5)},{D[0]})
  free=s.log([s.row(D[0],o) for o in P.UNCOUNTED]);s.assertIn(D[0],{s.draw(i,mode='dirty_repair',path=free)[1] for i in range(80)})
 def test_weak_branches_come_up_more(s):
  a='game-dev/audio-and-music/x/y';share=lambda h:sum(P.domain(s.draw(i,mode='retrieval_drill',path=h)[1])=='audio-and-music' for i in range(300))
  weak,strong=share(s.log([s.row(a,'gate_fail')]*50)),share(s.log([s.row(a)]*50));s.assertGreater(weak,strong*1.8);s.assertGreater(share(s.log([s.row(a,'timeout')]*50+[s.row(a)]*50)),0)
 def test_bad_history_lines_are_ignored(s):
  h=s.log(['','{','[]','3','null','{"skill":5,"mode":"x","outcome":"pass"}','{"skill":"a/b","mode":"x","outcome":"new"}','{"skill":"odd","mode":"x","outcome":"timeout"}','{"skill":"a","mode":["x"],"outcome":"pass"}','[' *100000]);H,bad=P.history(h);s.assertEqual((len(H),bad),(1,8));s.build(1,path=h);s.assertEqual(P.history(NONE),([],0))
 def test_command_line(s):
  def run(*a):
   with contextlib.redirect_stdout(io.StringIO()) as o:P.main(['--seed','3','--history',str(NONE),*a])
   return o.getvalue()
  for old,new in P.ALIAS.items():s.assertEqual(run('--action',old,'--id'),run('--mode',new,'--id'));s.assertTrue(run('--action',old,'--id').strip().endswith(' '+new))
  x=run('--id').split()[0];s.assertNotEqual(run('--exclude',x,'--id').split()[0],x);s.assertNotEqual(run('--exclude',x,'--exclude','y','--id').split()[0],x);s.assertEqual(run().split('\n')[0],'Skill: '+x)
  with s.assertRaises(SystemExit),contextlib.redirect_stderr(io.StringIO()):run('--mode','other')
 def test_tables_match_the_graders(s):
  import run,_dirty
  for a,K in P.OFFLINE.items():s.assertEqual(set(K),set(importlib.import_module('grade_'+a).GRADE),a)
  s.assertFalse({'models','animations','audio','video'}&set(P.OFFLINE));s.assertFalse(set(run.AREAS)-set(P.OFFLINE)-{'models','animations','audio','video'},'a new area is missing in OFFLINE')
  s.assertEqual(set(P.FAULTS),set(_dirty.POOL));s.assertEqual({'game-dev/'+x for x in P.FAULTS.values()},{i for i,_ in P.candidates(mode='dirty_repair',data=s.data)})
 def test_researcher_can_only_read(s):
  t=(root/'.claude/agents/skill-researcher.md').read_text();tools=next(l for l in t.split('\n') if l.startswith('tools:'));s.assertFalse(set(tools[6:].replace(' ','').split(','))-{'Read','Grep','Glob','WebSearch','WebFetch'});s.assertLessEqual(len(t),900);s.assertIn('agents/roles/',t)
if __name__=='__main__':unittest.main()
