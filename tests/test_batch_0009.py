import json,pathlib,sys,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness')]
j=lambda p:json.loads((root/p).read_text())
class Batch0009(unittest.TestCase):
 def test_applications(self):
  """Every check of a real program passed the recommended way and failed the common wrong way."""
  r=j('lab/report_apps.json');self.assertEqual(r['failures'],[]);self.assertEqual(r['skipped'],[]);C=[x for v in r.values() if isinstance(v,dict) for x in v.values()];self.assertGreaterEqual(len(C),30);self.assertTrue(all(x['recommended'] and not x['wrong_way'] for x in C))
 def test_copied_models_follow_the_rule(self):
  for n in (9,10):
   r=j(f'training/suite/batches/0009/round{n}/report.json');self.assertEqual(r['adopt'],all(v['student_vs_pair_95ci'][1]<1.005 for v in r['tests'].values()));self.assertFalse(r['adopt']);self.assertTrue(r['updates_plateau'])
  self.assertEqual(j('lab/godot/assets/movement_gate.json')['gate'],j('training/suite/batches/0006/round8/report.json')['gate_weights']) # the pair stays in use
 def test_everyday_words_do_not_leak(self):
  from context import words
  r=j('harness/phrases.json');known={w for q,_ in r['phrases'] for w in words(q)};self.assertFalse({w for k in r['words'] for w in words(k)}-known);sealed={q for q,_ in j('harness/'+r['sealed']['file'])};self.assertFalse(sealed&{q for q,_ in r['phrases']})
  if r['adopted']:self.assertEqual(r['sealed']['broke'],0);self.assertLess(r['sealed']['p'],.05);self.assertEqual(r['used_requests']['shipped_broke'],0)
  self.assertFalse(r['earlier_try']['adopted'])
 def test_newest_drill_round_passes(self):
  d=j('training/suite/drills.json');self.assertEqual(d['rounds'][-1]['passed'],d['rounds'][-1]['concepts']);self.assertTrue(all(v['pass'] for v in d['latest'].values()))
 def test_talks_read_as_text(self):
  r=[x for x in j('training/suite/batches/0009/references.json') if x['status']=='inspected'];self.assertGreaterEqual(sum('slides' in x['source_type'] or 'transcript' in x['source_type'] for x in r),5);self.assertGreaterEqual(len({x['category_id'].split('/')[1] for x in r}),10)
if __name__=='__main__':unittest.main()
