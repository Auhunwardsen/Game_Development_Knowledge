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
  for seed in range(25):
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
if __name__=='__main__':unittest.main()
