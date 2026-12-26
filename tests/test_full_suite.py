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
if __name__=='__main__':unittest.main()
