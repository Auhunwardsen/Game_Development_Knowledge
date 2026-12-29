"""Skill tree monotonicity, ledger checkpoint chains and frozen research batches 0001-0016.

Set GDK_DEEP_FUZZ=1 (or run `python tools/run_test_group.py tier3`) for deep soak fuzz counts.
"""
import os
import unittest

_DEEP_FUZZ = os.environ.get('GDK_DEEP_FUZZ') == '1'

def _section_full_suite():
    import copy,importlib.util,json,pathlib,unittest
    root=pathlib.Path(__file__).resolve().parent.parent
    spec=importlib.util.spec_from_file_location('suite_gate',root/'training/suite/suite_gate.py')
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    class FullSuiteTests(unittest.TestCase):
     def setUp(self):
      self.t=json.loads((root/'training/suite/tree.json').read_text())
     def test_initial(self):
      r=m.assess(self.t,[],[])
      self.assertGreaterEqual(r['categories'],671)
      self.assertGreaterEqual(r['reference_assignment_target'],6710000)
      self.assertGreaterEqual(r['sessions_target'],5102000)
      self.assertFalse(r['root_gate_pass']);self.assertEqual(r['sessions_completed'],0)
      self.assertGreaterEqual(len(self.t['legacy_mapping']),43)
     def test_expansion_monotonic(self):
      t=copy.deepcopy(self.t);t['version']+=1;t['target_sessions_minimum']+=1000
      p=t['nodes'][1]['id']
      t['nodes'].append({'id':p+'/new-skill','parent':p,'title':'New skill','kind':'competency','status':'planned','reference_increment':10000,'reference_wave':1,'session_target':1000,'added_in_version':t['version'],'concept':'Keep the step fixed at 60 Hz.','failure_mode':'Springs explode when frames are slow.','verification_check':'Energy stays flat; a variable step fails.','source_ref':'batch:0002'})
      m.validate_tree(t,self.t)
      for k in ('concept','failure_mode','verification_check','source_ref'): # a hollow leaf is refused, with and without the previous tree
       h=copy.deepcopy(t);del h['nodes'][-1][k]
       for prev in (self.t,None):
        with self.assertRaisesRegex(ValueError,'hollow'):m.validate_tree(h,prev)
      h=copy.deepcopy(t);del h['nodes'][-1]['added_in_version'];u=copy.deepcopy(t);u['version']-=1
      for x,why in ((h,'hollow'),(u,'raise the tree version')): # leaving out the marker or the version bump does not help
       for prev in (self.t,None):
        with self.assertRaises(ValueError):m.validate_tree(x,prev)
       with self.assertRaisesRegex(ValueError,why):m.validate_tree(x)
      self.assertEqual(m.assess(t,[],[])['sessions_target'],m.assess(self.t,[],[])['sessions_target']+1000)
      t['nodes'][1]['session_target']-=1
      with self.assertRaises(ValueError):m.validate_tree(t,self.t)
     def test_duplicate_and_uninspected(self):
      k=self.t['nodes'][1]['id'];r={'category_id':k,'canonical_source_id':'lead','wave':1,'status':'indexed'}
      self.assertEqual(m.assess(self.t,[r],[])['reference_assignments_inspected'],0)
      with self.assertRaises(ValueError):m.assess(self.t,[r,r],[])
     def test_completed_without_references_rejected(self):
      k=self.t['nodes'][1]['id']
      with self.assertRaisesRegex(ValueError,'references gate'):m.assess(self.t,[],[{'category_id':k,'session_id':'bad','status':'completed','experiment_fingerprint':m.experiment_fingerprint({})}])
     def test_phase_and_fingerprint_gate(self):
      # Synthetic declaration fixture only: never written into actual research ledger.
      k=self.t['nodes'][1]['id'];refs=[{'category_id':k,'canonical_source_id':str(i),'wave':1,'status':'inspected','uri':'fixture:'+str(i),'edition':'1','rights':'fixture','inspection_evidence':'fixture','author_or_publisher':'fixture','source_type':'fixture'} for i in range(10000)]
      s=dict(category_id=k,session_id='s',status='completed',experiment_fingerprint='a'*64,holdout_isolated=True,training_rights_verified=True,regression_gate_pass=True)
      for f in ('model_id','configuration','dataset_manifest','rights_review','holdout_manifest','baseline_evidence','reproduction_command','quality_review','asset_gate_evidence','compute_record'):s[f]='fixture'
      s['experiment_fingerprint']=m.experiment_fingerprint(s)
      s['phases']=[{'run_id':str(i),'phase':phase,'input_checkpoint_sha256':str(i)*64,'output_checkpoint_sha256':str(i+1)*64,'log_sha256':'b'*64,'evidence_uri':'fixture','optimizer_updates':1,'evaluation_pass':True} for i,phase in enumerate(m.STAGES)]
      r=m.assess(self.t,refs,[s]);self.assertEqual(r['sessions_completed'],1);self.assertEqual(sum(r['completed_phase_runs'].values()),3);self.assertFalse(r['root_gate_pass'])
      x=copy.deepcopy(s);x['session_id']='s2'
      with self.assertRaisesRegex(ValueError,'fingerprint'):m.assess(self.t,refs,[s,x])
      x=copy.deepcopy(s);x['phases'][1]['input_checkpoint_sha256']='e'*64
      with self.assertRaisesRegex(ValueError,'checkpoint chain'):m.assess(self.t,refs,[x])
     def test_batch_0001(self):
      import hashlib
      d=json.loads((root/'training/suite/ledger.json').read_text())
      r=m.assess(self.t,d['references'],d['sessions'])
      self.assertGreaterEqual(r['reference_assignments_inspected'],17)
      p=root/'training/suite/batches/0001/pilot'
      v=json.loads((p/'report.json').read_text());self.assertEqual(v['total_optimizer_updates'],320)
      self.assertEqual(v['selection'],'analytic_hermite')
      prev=p/'initial.json'
      for a in v['phases']:
       f=p/(a['stage']+'.json');g=p/(a['stage']+'-log.json')
       self.assertEqual(hashlib.sha256(prev.read_bytes()).hexdigest(),a['input_checkpoint_sha256'])
       self.assertEqual(hashlib.sha256(f.read_bytes()).hexdigest(),a['output_checkpoint_sha256'])
       self.assertEqual(hashlib.sha256(g.read_bytes()).hexdigest(),a['log_sha256'])
       prev=f
     def test_batch_0002(self):
      b=root/'training/suite/batches/0002';s=importlib.util.spec_from_file_location('ts',b/'timestep_check.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
      for z in (0,.3,.7):self.assertAlmostEqual(c.limit('semi_implicit',z),c.analytic_limit(z),delta=.02)
      self.assertIsNone(c.limit('implicit',.3))
      self.assertEqual(c.tunnel(100,60,.1,.1,True,500),0);self.assertGreater(c.tunnel(100,60,.1,.1,False,500),.7)
      self.assertEqual(c.main(),json.loads((b/'report.json').read_text()))
     def test_batch_0003(self):
      import hashlib
      b=root/'training/suite/batches/0003';r1,r2=[json.loads((b/f'round{i}/report.json').read_text()) for i in (1,2)]
      self.assertGreater(r1['rmse_m']['test_vehicle']['model'],r1['rmse_m']['test_vehicle']['linear'])
      for k in ('test_walk','test_vehicle','test_unseen_skate'):self.assertLess(r2['rmse_ratio_95ci'][k]['model_vs_linear'][1],1)
      for i,r in ((1,r1),(2,r2)):
       rows=[json.loads(x) for x in (b/f'round{i}/runs.jsonl').read_text().splitlines()];self.assertEqual(len(rows),r['runs'])
       for x in rows:
        self.assertEqual([p['phase'] for p in x['phases']],list(m.STAGES))
        for p,q in zip(x['phases'],x['phases'][1:]):self.assertEqual(p['output_checkpoint_sha256'],q['input_checkpoint_sha256'])
      self.assertEqual(json.loads((root/'lab/godot/assets/movement_model.json').read_text())['weights'],json.loads((b/'round2/model.json').read_text())['weights'])
     def test_tree_history_and_branch_evidence(self):
      h=sorted((root/'training/suite/history').glob('tree-v*.json'),key=lambda p:int(p.stem.split('v')[-1]));m.validate_tree(self.t,json.loads(h[-1].read_text()))
      refs=json.loads((root/'training/suite/ledger.json').read_text())['references'];text=(root/'docs/SCIENTIFIC_EVIDENCE.md').read_text()
      for n in self.t['nodes']:
       if n['parent']==self.t['root']:
        self.assertTrue(any(r['status']=='inspected' and r['category_id'].startswith(n['id']) for r in refs),n['id']);self.assertIn('## '+n['title'],text)
     def test_lab_reports(self):
      for f in ('jolt','godot_physics'):
       r=json.loads((root/f'lab/report_{f}.json').read_text());self.assertEqual(r['failures'],[]);self.assertEqual(r['network']['commits'],1);self.assertLess(r['predictor']['max_difference_from_training_code_m'],.001)
     def test_retraining_brings_50_sources(self):
      led={(r['category_id'],r['canonical_source_id']):r['status'] for r in json.loads((root/'training/suite/ledger.json').read_text())['references']}
      for b in sorted((root/'training/suite/batches').iterdir()):
       if b.name<'0004' or not (list(b.glob('*/report.json'))+list(b.glob('report.json'))) or (b/'shortfall.md').is_file():continue
       refs=[r for r in json.loads((b/'references.json').read_text()) if r['status']=='inspected'];self.assertGreaterEqual(len({r['uri'] for r in refs}),50,b.name)
       for r in refs:self.assertTrue(r['finding'] and r['applied']);self.assertEqual(led[r['category_id'],r['canonical_source_id']],'inspected')
     def test_batch_0005_plateau(self):
      """Training stopped at a measured plateau, and no model that loses on any style was adopted."""
      b=root/'training/suite/batches/0005'
      for n in (4,5,6):
       r=json.loads((b/f'round{n}/report.json').read_text());self.assertTrue(r['plateau_reached']);worst=max(v['new_vs_current_95ci'][1] for v in r['tests'].values());self.assertEqual(r['adopt'],worst<1.005)
     def test_batch_0004(self):
      b=root/'training/suite/batches/0004';r=json.loads((b/'round3/report.json').read_text());self.assertGreater(r['ratio_95ci_vs_round2_model']['test_walk'][0],1);self.assertLess(r['rmse_ratio_95ci']['test_skate']['model_vs_ridge'][1],1)
      s=importlib.util.spec_from_file_location('sc',b/'substep_check.py');c=importlib.util.module_from_spec(s);s.loader.exec_module(c)
      for x in json.loads((b/'substep_report.json').read_text()):self.assertLess(x['substeps_only_stretch_pct']*5,x['iterations_only_stretch_pct'])
      self.assertLess(c.chain(10,1,1,seconds=2)*5,c.chain(1,10,1,seconds=2))
     def test_batch_0006_gate(self):
      """Round 7 lost on a style and was refused; the gated model passed the same rule on two separate test sets and is what the lab ships."""
      b=root/'training/suite/batches/0006';r=json.loads((b/'round7/report.json').read_text());self.assertFalse(r['adopt']);self.assertGreater(r['tests']['weaving']['new_vs_current_95ci'][0],1);self.assertTrue(r['updates_plateau']);self.assertFalse(r['seeds_plateau'])
      g=[json.loads((b/p/'report.json').read_text()) for p in ('round8','round8/confirm')];self.assertNotEqual(g[0]['test_seed'],g[1]['test_seed'])
      for x in g:self.assertTrue(x['adopt']);self.assertEqual(len(x['tests']),11);self.assertTrue(all(v['new_vs_current_95ci'][1]<1.005 for v in x['tests'].values()))
      self.assertEqual(json.loads((root/'lab/godot/assets/movement_gate.json').read_text())['gate'],g[0]['gate_weights'])
      self.assertEqual(json.loads((root/'lab/report_tools.json').read_text())['failures'],[])
      for f in ('jolt','godot_physics'):self.assertLess(json.loads((root/f'lab/report_{f}.json').read_text())['gated']['max_difference_from_training_code_m'],.001)
    return {'FullSuiteTests': FullSuiteTests}

for _cls_name, _cls_obj in _section_full_suite().items():
    _export = {'FullSuiteTests': 'FullSuiteTests'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_batch_0009():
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
    return {'Batch0009': Batch0009}

for _cls_name, _cls_obj in _section_batch_0009().items():
    _export = {'Batch0009': 'Batch0009'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_batch_0014():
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
    return {'Batch0014': Batch0014}

for _cls_name, _cls_obj in _section_batch_0014().items():
    _export = {'Batch0014': 'Batch0014'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_batch_0015():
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
    return {'Batch0015': Batch0015}

for _cls_name, _cls_obj in _section_batch_0015().items():
    _export = {'Batch0015': 'Batch0015'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

def _section_batch_0016():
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
    return {'Batch0016': Batch0016}

for _cls_name, _cls_obj in _section_batch_0016().items():
    _export = {'Batch0016': 'Batch0016'}[_cls_name]
    if isinstance(_cls_obj, type) and issubclass(_cls_obj, unittest.TestCase):
        _cls_obj.__name__ = _export
        _cls_obj.__qualname__ = _export
        _cls_obj.__module__ = __name__
    globals()[_export] = _cls_obj
del _cls_name, _cls_obj, _export

if __name__ == '__main__':
    unittest.main()
