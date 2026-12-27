import json,pathlib,sys,unittest
root=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(root/'harness'),str(root/'lab')]
j=lambda p:json.loads((root/p).read_text())
class Batch0015(unittest.TestCase):
 def test_sources_are_new_and_used(self):
  c=j('training/suite/concepts.json');used={s for v in c.values() for s in v.get('sources',[])};A=j('training/suite/batches/0015/references.json');R=[x for x in A if x['status']=='inspected'];self.assertGreaterEqual(len({x['uri'] for x in R}),50);self.assertGreaterEqual(len({x['category_id'].split('/')[1] for x in R}),10);self.assertFalse({x['canonical_source_id'] for x in R}-used)
  u=[x['uri'] for x in j('training/suite/ledger.json')['references']];self.assertEqual(len(u),len(set(u)))
 def test_real_files_measured(self):
  r=j('lab/report_files.json');self.assertEqual((r['failures'],r['skipped']),([],[]));self.assertEqual(len(r['checks']),5);self.assertTrue(all(x['recommended'] and not x['wrong_way'] for x in r['checks'].values()))
 def test_round_13_refused_and_14_adopted_by_the_same_rule(self):
  for n,want in ((13,False),(14,True)):
   r=j(f'training/suite/batches/0015/round{n}/report.json');up=[v['switch_vs_pair_95ci'][1] for v in r['tests'].values()];self.assertEqual(max(up)<1.005 and min(up)<1,want);self.assertEqual(r['adopt'],want)
  k=[v[1] for v in r['confirmation']['switch_vs_pair_95ci'].values()];self.assertTrue(max(k)<1.005 and min(k)<1)
 def test_everyday_words_passed_the_gate(self):
  import gate
  r=j('harness/said_as.json');self.assertEqual(r['adopted'],gate.accept({k:r['used_requests'][k] for k in ('fixed','broke','p')},{k:r['sealed'][k] for k in ('fixed','broke','p')},0)[0]);self.assertTrue(r['adopted'])
  self.assertEqual(sum(bool(v.get('said_as')) for v in j('training/suite/concepts.json').values()),r['skills_with_words'][1])
 def test_catalog_reader(self):
  """Joined lines are read, unfinished and plural entries are left out."""
  import file_checks
  t='msgid "Save"\nmsgstr "Spei"\n"chern"\n\n#, fuzzy\nmsgid "Load"\nmsgstr "x"\n\nmsgid "One"\nmsgid_plural "Many"\nmsgstr[0] "y"\n';self.assertEqual(list(file_checks.catalog(t)),[('Save','Speichern')])
if __name__=='__main__':unittest.main()
