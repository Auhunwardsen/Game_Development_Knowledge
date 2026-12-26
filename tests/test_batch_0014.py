import json,pathlib,sys,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'harness/datasets'),str(root/'lab')]
j=lambda p:json.loads((root/p).read_text())
class Batch0014(unittest.TestCase):
 def test_real_files_measured(self):
  """Files made in Blender and measured without it: the recommended way holds, the common wrong way fails."""
  r=j('lab/report_assets.json');self.assertEqual((r['failures'],r['skipped']),([],[]));self.assertEqual(len(r['checks']),4);self.assertTrue(all(x['recommended'] and not x['wrong_way'] for x in r['checks'].values()))
  used={v['check'].split()[1] for v in j('training/suite/concepts.json').values() if v.get('check','').startswith('lab/asset_checks.py ')};self.assertTrue(used);self.assertFalse(used-set(r['checks']))
 def test_every_source_supports_a_concept(self):
  c=j('training/suite/concepts.json');used={s for v in c.values() for s in v.get('sources',[])};R=[x for x in j('training/suite/batches/0014/references.json') if x['status']=='inspected'];self.assertGreaterEqual(len({x['uri'] for x in R}),50);self.assertGreaterEqual(len({x['category_id'].split('/')[1] for x in R}),10);self.assertFalse({x['canonical_source_id'] for x in R}-used)
 def test_models_follow_the_rule(self):
  for n in (11,12):
   r=j(f'training/suite/batches/0014/round{n}/report.json');self.assertEqual(r['adopt'],all(v['student_vs_pair_95ci'][1]<1.005 for v in r['tests'].values()));self.assertFalse(r['adopt'])
 def test_refused_word_list_was_not_shipped(self):
  p=j('harness/phrases.json');self.assertNotEqual(p['sealed']['file'],'sealed_requests_6.json');self.assertFalse({q for q,_ in j('harness/sealed_requests_6.json')}&{q for q,_ in p['phrases']})
 def test_packages_are_parsed_not_run(self):
  """A docstring becomes an example with its own name hidden; code in the file is never executed."""
  import tempfile,extract
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d);(d/'arcade').mkdir();(d/'arcade/sound.py').write_text('raise SystemExit("ran")\ndef load_tone(path):\n """Load a short tone from disk so that load_tone can play it back later."""\n');x=[v for v in extract.wheel('arcade',d) if v];self.assertEqual(len(x),1);self.assertEqual(x[0]['branch'],'audio-and-music');self.assertNotIn('load_tone',x[0]['q'])
if __name__=='__main__':unittest.main()
