import json,os,pathlib,subprocess,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'exams')]
import gate
class Harness(unittest.TestCase):
 def test_gate_is_strict(self):
  w=lambda f,b,n=20:gate.better([0]*f+[1]*b+[1]*(n-f-b),[1]*f+[0]*b+[1]*(n-f-b))
  self.assertTrue(gate.accept(w(5,0),w(5,0),0)[0]);self.assertFalse(gate.accept(w(5,0),w(4,0),0)[0]) # 4 fixes can be luck
  self.assertFalse(gate.accept(w(9,0),w(9,1),0)[0]);self.assertFalse(gate.accept(w(9,1),w(9,0),0)[0]);self.assertFalse(gate.accept(w(9,0),w(9,0),1)[0])
  self.assertAlmostEqual(gate.reliability(8),.688,3);self.assertGreaterEqual(gate.reliability(59),.95);self.assertLess(gate.reliability(58),.95)
  self.assertLess(gate.two_groups(9,10,2,10),.01);self.assertGreater(gate.two_groups(6,10,5,10),.05)
 def test_records_hold(self):
  import verify
  self.assertEqual(verify.problems(),[])
 def test_context_pack(self):
  import context
  p=context.pack('footsteps sound the same, compare takes',8);self.assertIn('/non-repeating-footsteps',p);self.assertIn('Do not grade your own work',p);self.assertLess(len(p),7000)
  r=json.loads((root/'harness/retrieval.json').read_text());self.assertEqual(sum(r['tasks'].values()),len(json.loads((root/'harness/retrieval_tasks.json').read_text())))
  if r['learned_weights_adopted']:self.assertLess(r['learned_vs_equal']['p'],.05)
 def test_loop_refuses_bad_work_and_second_tries(self):
  with tempfile.TemporaryDirectory() as d:
   env=dict(os.environ,HARNESS_LOG=d+'/log.jsonl');run=lambda *a:subprocess.run([sys.executable,str(root/'harness/loop.py'),*a],env=env,capture_output=True,text=True)
   sys.path.insert(0,str(root/'exams'));import make_audio,numpy as np
   for good in (True,False):
    o=run('next','footsteps',sys.executable);self.assertEqual(o.returncode,0,o.stderr);self.assertNotIn('under 0.8',o.stdout);n=o.stdout.split()[2].rstrip(':');f=pathlib.Path(d)/f'{good}.wav';make_audio.save(f,make_audio.footsteps(np.random.default_rng(3),dict(takes=6),None if good else 'same_take_repeated'))
    r=run('submit',n,str(f),'test');self.assertEqual(r.returncode==0,good,r.stdout);self.assertNotEqual(run('submit',n,str(f),'test').returncode,0)
 def test_sync_pulls_first_and_never_promotes_failures(self):
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);g=lambda w,*a:subprocess.run(['git','-C',str(w),'-c','user.name=t','-c','user.email=t@t',*a],check=True,capture_output=True,text=True).stdout.strip()
   subprocess.run(['git','init','-q','--bare',str(d/'r')],check=True)
   def clone(n):
    subprocess.run(['git','clone','-q',str(d/'r'),str(d/n)],check=True,capture_output=True);return d/n
   a=clone('a')
   for p in ('tests','tools','harness'):(a/p).mkdir()
   (a/'harness/sync.py').write_text((root/'harness/sync.py').read_text());(a/'tools/audit_repository.py').write_text('');(a/'harness/verify.py').write_text('');(a/'harness/gate.py').write_text('');ok='import unittest\nclass T(unittest.TestCase):\n def test(self):self.assertTrue(%s)\n';(a/'tests/test_x.py').write_text(ok%'True')
   (a/'.gitignore').write_text('__pycache__/\n');g(a,'add','-A');g(a,'commit','-qm','x');g(a,'push','-q','origin','HEAD:refs/heads/learned/latest','HEAD:refs/heads/main');b=clone('b');s=lambda w,*q:subprocess.run([sys.executable,str(w/'harness/sync.py'),*q],capture_output=True,text=True)
   (a/'reviewed.txt').write_text('merged');g(a,'add','reviewed.txt');g(a,'commit','-qm','review');g(a,'push','-q','origin','HEAD:refs/heads/main')
   for w,n in ((a,'run-a'),(b,'run-b')):
    if w==b:g(b,'checkout','-q','-B','learned/latest','origin/learned/latest')
    r=s(w,'start',n);self.assertEqual(r.returncode,0,r.stderr);self.assertTrue((w/'reviewed.txt').is_file());(w/(n+'.txt')).write_text(n)
   self.assertEqual(s(a,'finish','a').returncode,0);r=s(b,'finish','b');self.assertEqual(r.returncode,0,r.stdout+r.stderr);files=g(d/'r','ls-tree','--name-only','learned/latest').split();self.assertIn('run-a.txt',files);self.assertIn('run-b.txt',files) # both runs kept
   top=g(d/'r','rev-parse','learned/latest');self.assertEqual(s(a,'start','run-c').returncode,0);(a/'tests/test_x.py').write_text(ok%'False');self.assertNotEqual(s(a,'finish','c').returncode,0);self.assertEqual(g(d/'r','rev-parse','learned/latest'),top);self.assertIn('run-c',g(d/'r','branch'))
if __name__=='__main__':unittest.main()
