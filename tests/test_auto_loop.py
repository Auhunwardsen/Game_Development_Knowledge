"""The prompt picker, and the loop runner in a throwaway repository with a stand-in agent and stand-in gates."""
import json,os,pathlib,subprocess,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'tools'))
import pick_random_prompt as P
class Picker(unittest.TestCase):
 def test_same_seed_same_prompt(self):
  A=[P.build(s) for s in range(12)];self.assertEqual(A,[P.build(s) for s in range(12)]);self.assertGreater(len({a[0] for a in A}),6)
 def test_every_action_is_a_complete_prompt(self):
  c=json.loads((root/'training/suite/concepts.json').read_text())
  for a in P.ACTIONS:
   i,k,t=P.build(5,action=a);self.assertEqual(k,a);self.assertIn(i,c);self.assertGreater(len(t),1500);self.assertNotIn('{seed}',t);self.assertEqual(t.split('\n')[0],'Skill: '+i)
   for w in ('exactly 1 read-only sub-agent','.claude/agents/skill-researcher.md','start no other','only one who edits files','Do not open or change harness/benchmarks.json','Tier A','--sync','Do not commit, push'):self.assertIn(w,t)
 def test_picks_only_work_that_is_left(self):
  C=P.candidates();self.assertTrue(C);t=json.loads((root/'training/suite/tree.json').read_text());kids={n['parent'] for n in t['nodes']};self.assertFalse({i for i,_ in C}&kids)
  for b,x in (('rigging','rigging-and-animation'),('Audio and music','audio-and-music')):self.assertTrue(all(i.split('/')[1]==x for i,_ in P.candidates(b)) and P.candidates(b))
  i=C[0][0];self.assertNotIn(i,[k for k,_ in P.candidates(exclude=[i])]);self.assertIsNone(P.shallow(dict(status='verified',concept='Under 5 cm.',test=''),True))
  with self.assertRaises(SystemExit):P.build(1,'no such branch')
 def test_researcher_can_only_read(self):
  t=(root/'.claude/agents/skill-researcher.md').read_text();tools=next(l for l in t.split('\n') if l.startswith('tools:'));self.assertFalse(set(tools[6:].replace(' ','').split(','))-{'Read','Grep','Glob','WebSearch','WebFetch'})
class Loop(unittest.TestCase):
 def setUp(s):
  s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.d=pathlib.Path(s.t.name).resolve();s.r=s.d/'repo';s.bin=s.d/'bin';s.bin.mkdir()
  F={'tools/run_auto_loop.sh':(root/'tools/run_auto_loop.sh').read_text(),'tools/pick_random_prompt.py':"import sys\nn=sys.argv[sys.argv.index('--seed')+1]\nprint(f'Skill: game-dev/b/s{n}\\nAction: spec\\ntext')\n",'tools/audit_repository.py':"import pathlib,sys\nsys.exit(pathlib.Path('bad').exists())\n",'harness/verify.py':'','harness/gate.py':'','harness/sync.py':'','harness/benchmarks.json':'{}\n','tests/__init__.py':'','tests/test_x.py':'import unittest\nclass T(unittest.TestCase):\n def test_a(s):pass\n','.gitignore':'__pycache__/\n'}
  for k,v in F.items():p=s.r/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(v)
  s.git('init','-q','-b','work');s.git('add','-A');s.git('commit','-qm','start')
 def git(s,*a):return subprocess.run(['git','-c','user.name=t','-c','user.email=t@localhost',*a],cwd=s.r,check=True,capture_output=True,text=True).stdout
 def loop(s,agent,*a):
  for n in ('codex','claude','gemini'):p=s.bin/n;p.write_text('#!/usr/bin/env bash\ncat > /dev/null\nn=$(cat ../n 2>/dev/null || echo 0); echo $((n+1)) > ../n\n'+agent+'\n');p.chmod(0o755)
  r=subprocess.run(['bash','tools/run_auto_loop.sh','--seed','1',*a],cwd=s.r,capture_output=True,text=True,env={**os.environ,'PATH':f"{s.bin}:{os.environ['PATH']}",'HOME':str(s.d)});return r.returncode,r.stdout+r.stderr
 def runs(s):return int((s.d/'n').read_text()) if (s.d/'n').exists() else 0
 def branches(s):return [b.strip(' *+') for b in s.git('branch').splitlines() if 'auto-loop/' in b]
 def clean_home(s,h):s.assertEqual((s.git('rev-parse','HEAD'),s.git('symbolic-ref','--short','HEAD').strip()),(h,'work'));s.assertEqual(s.git('status','--porcelain'),'');s.assertEqual(list(s.d.glob('repo-auto-loop-*')),[])
 def test_good_changes_are_committed_on_their_own_branch(s):
  h=s.git('rev-parse','HEAD')
  for a in ('codex','claude','gemini'):
   n=len(s.branches());c,o=s.loop('echo $RANDOM$n >> note; sleep 1','--runs','2','--agent',a);s.assertEqual(c,0,o);s.assertIn('kept 2, undone 0',o);B=s.branches();s.assertEqual(len(B),n+1);s.clean_home(h)
  s.assertEqual(len(s.git('log','--oneline',s.branches()[0]).splitlines()),3)
 def test_failures_are_undone_and_stop_the_loop(s):
  h=s.git('rev-parse','HEAD')
  for bad in ('touch bad','touch junk; exit 1','echo x > harness/benchmarks.json','echo x >> tests/test_x.py; touch new','echo pass > harness/gate.py','touch y; git add y; git -c user.name=t -c user.email=t@localhost commit -qm own'):
   n=s.runs();c,o=s.loop(bad+'; sleep .4');s.assertEqual((c,s.runs()-n),(1,3),o);s.assertIn('stopped after 3 failures',o);s.clean_home(h)
 def test_a_success_resets_the_count(s):
  c,o=s.loop('if [ $((n%3)) = 2 ]; then echo $n >> note; else touch bad; fi','--runs','7');s.assertEqual((c,s.runs()),(0,7),o);s.assertIn('kept 2, undone 5',o)
 def test_no_change_is_not_a_failure(s):c,o=s.loop('true','--runs','4');s.assertEqual(c,0);s.assertIn('unchanged 4',o);s.assertEqual(s.branches(),[])
 def test_the_users_files_survive(s):
  """Work saved before or during the loop stays, whatever Git is told to show, and switching branches in the user's folder moves nothing."""
  h=s.git('rev-parse','HEAD');s.git('config','status.showUntrackedFiles','no');(s.r/'before.txt').write_text('keep');(s.r/'tests/test_x.py').write_text('edited')
  c,o=s.loop(f'echo keep > "{s.r}/during$n.txt"; git -C "{s.r}" switch -q main 2>/dev/null || git -C "{s.r}" switch -q -c main; touch bad');s.assertEqual(c,1,o);s.assertIn('undone 3',o)
  for f in ('before.txt','during0.txt','during2.txt'):s.assertTrue((s.r/f).exists(),f)
  s.assertEqual((s.r/'tests/test_x.py').read_text(),'edited');s.assertEqual(s.git('rev-parse','main'),h);s.assertEqual(s.git('rev-parse','work'),h)
 def test_a_changed_branch_stops_without_undo(s):
  c,o=s.loop('touch mine; git switch -q -c other');s.assertEqual((c,s.runs()),(1,1),o);s.assertIn('Nothing was undone',o);s.assertTrue(list(s.d.glob('repo-auto-loop-*/mine')))
 def test_refusals(s):
  s.assertEqual(s.loop('true','--agent','other')[0],2);s.assertEqual(s.loop('true','--runs','x')[0],2)
  for b in ('main','master'):s.git('switch','-qc',b);c,o=s.loop('true');s.assertEqual(c,1);s.assertIn('refused',o)
  s.assertEqual(s.runs(),0)
 def test_dry_run_changes_nothing(s):
  (s.r/'mine.txt').write_text('keep');c,o=s.loop('touch bad','--dry-run','--runs','3');s.assertEqual((c,s.runs()),(0,0),o);s.assertEqual(o.count('Skill: '),3);s.assertEqual(s.git('status','--porcelain').strip(),'?? mine.txt')
if __name__=='__main__':unittest.main()
