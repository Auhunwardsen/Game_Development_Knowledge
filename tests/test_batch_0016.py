import json,pathlib,sys,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'lab')]
j=lambda p:json.loads((root/p).read_text())
class Batch0016(unittest.TestCase):
 def test_sources_are_new_and_used(self):
  c=j('training/suite/concepts.json');used={s for v in c.values() for s in v.get('sources',[])};R=[x for x in j('training/suite/batches/0016/references.json') if x['status']=='inspected'];self.assertGreaterEqual(len({x['uri'] for x in R}),50);self.assertGreaterEqual(len({x['category_id'].split('/')[1] for x in R}),10);self.assertFalse({x['canonical_source_id'] for x in R}-used)
  u=[x['uri'] for x in j('training/suite/ledger.json')['references']];self.assertEqual(len(u),len(set(u)));self.assertGreaterEqual(sum(x.get('last_checked')=='2026-12-27' for x in j('training/suite/ledger.json')['references']),len(R)+10)
 def test_recordings_measured(self):
  r=j('lab/report_capture.json');self.assertEqual(r['failures'],[]);self.assertEqual(len(r['checks']),5);self.assertTrue(all(x['recommended'] and not x['wrong_way'] for x in r['checks'].values()))
 def test_radius_networks_refused_by_their_own_rule(self):
  for n in (15,16):
   r=j(f'training/suite/batches/0016/round{n}/report.json');up=[v['network_vs_linear_95ci'][1] for v in r['tests'].values()];hold=[v['holds']['network'] for v in r['tests'].values()];self.assertFalse(r['adopt']);self.assertEqual(r['adopt'],max(up)<1.005 and min(up)<1 and min(hold)>=.8);self.assertTrue(r['updates_plateau'] and r['seeds_plateau'])
 def test_third_network_runs_in_the_engine(self):
  g=j('lab/godot/assets/movement_gate.json');self.assertEqual(g['cut'],j('training/suite/batches/0015/round14/report.json')['cut'])
  for f in ('jolt','godot_physics'):r=j(f'lab/report_{f}.json')['gated'];self.assertLess(r['max_difference_from_training_code_m'],.001);self.assertTrue(0<r['answered_by_third_network']<r['cases'])
 def test_everyday_rule_only_adds_the_last_place(self):
  import context
  x=context.Index();d=j('harness/phrases.json');self.assertEqual(d['strength']['near'],3);old=dict(d,strength={k:v for k,v in d['strength'].items() if k!='near'});f={k:1. for k in context.FIELDS}
  for q in ('my horse walks like a table','the shop music stops too early','trees grass forest lag'):
   a,b=(context.Everyday(x,z).rank(q,f)[:8] for z in (old,d));self.assertEqual(a[:7],b[:7]);self.assertEqual(len(set(b)),8)
if __name__=='__main__':unittest.main()
