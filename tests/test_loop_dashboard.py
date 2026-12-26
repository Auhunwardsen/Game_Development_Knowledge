"""The loop dashboard: right counts, no history, bad lines, and it changes nothing."""
import contextlib,io,json,pathlib,sys,tempfile,unittest
root=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(root/'tools'))
import loop_dashboard as L
def row(skill,mode,outcome,s):return json.dumps(dict(v=1,skill=skill,mode=mode,outcome=outcome,duration_s=s))
class Dashboard(unittest.TestCase):
 def setUp(s):s.t=tempfile.TemporaryDirectory();s.addCleanup(s.t.cleanup);s.p=pathlib.Path(s.t.name)/'h.jsonl'
 def out(s,*a):
  with contextlib.redirect_stdout(io.StringIO()) as o:L.main(['--history',str(s.p),*a])
  return o.getvalue()
 def test_counts(s):
  s.p.write_text('\n'.join([row('g/a/1','harden_draft','pass',100),row('g/a/1','harden_draft','gate_fail',200),row('g/a/2','harden_draft','timeout',720),row('g/a/1','dirty_repair','noop',50),row('g/b/3','dirty_repair','violation',30),row('g/b/4','dirty_repair','agent_error',10),row('g/a/1','harden_draft','quota',5),row('g/a/1','harden_draft','interrupted',5),row('g/a/9','harden_draft','rate_limited',5),row('g/c/5','retrieval_drill','pass','slow'),'{broken','','[1]'])+'\n')
  before=s.p.read_bytes();r=json.loads(s.out('--json'));s.assertEqual([r[k] for k in ('runs','pass','fail','timeout','other','skipped_lines')],[10,2,4,1,3,2]);s.assertEqual(r['pass_rate'],.286);s.assertEqual(r['modes']['harden_draft'],dict(runs=3,passed=1,pass_rate=.333,average_s=340.0));s.assertEqual(r['modes']['dirty_repair']['average_s'],30.0);s.assertIsNone(r['modes']['retrieval_drill']['average_s']);s.assertEqual(r['modes']['adversarial_twin'],dict(runs=0,passed=0,pass_rate=None,average_s=None))
  s.assertEqual(r['failing_skills'],[dict(skill='g/a/1',failures=2),dict(skill='g/a/2',failures=1),dict(skill='g/b/3',failures=1),dict(skill='g/b/4',failures=1)]);t=s.out();s.assertIn('pass 2, fail 4, timeout 1, other 3. Pass rate 29%',t);s.assertIn('n/a',t);s.assertIn('Skipped 2 unusable lines',t);s.assertEqual(s.p.read_bytes(),before)
 def test_top_five_only(s):s.p.write_text('\n'.join(row(f'g/a/{i}','harden_draft','timeout',1) for i in range(8)));s.assertEqual(len(L.report(s.p)['failing_skills']),5)
 def test_no_history(s):
  r=json.loads(s.out('--json'));s.assertEqual((r['found'],r['runs'],r['pass_rate']),(False,0,None));s.assertIn('No history yet',s.out());s.assertFalse(s.p.exists())
 def test_skill_counts(s):
  c=json.loads((root/'training/suite/concepts.json').read_text());r=L.report(s.p);s.assertEqual(r['verified'],sum(v['status']=='verified' for v in c.values()));s.assertEqual(r['verified']+r['draft'],len(c));s.assertEqual(r['skills'],len(json.loads((root/'training/suite/tree.json').read_text())['nodes'])-1)
if __name__=='__main__':unittest.main()
