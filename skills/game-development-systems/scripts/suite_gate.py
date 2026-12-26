"""Structural gate, not a substitute for independent data, source or model audit."""
import argparse, collections, hashlib, json, pathlib, re
STAGES=('pretraining','fine_tuning','post_tuning')
LEAF_CONTRACT_FROM=11 # tree version from which every added skill must be complete
OLDER_SKILLS='af06f44cd16a4ad32097d997aadb6eb2aa851541b56e0a19b1df99c9bb94408a' # hash of the 769 IDs of tree version 10, the only ones allowed without the new fields
def hollow(n):
 """What a new skill still lacks. Add skills only for an uncovered worker failure or an inspected batch source."""
 text=lambda k:isinstance(n.get(k),str) and len(n[k].split())>=4
 e=[] if n.get('parent_id') or n.get('parent') else ['parent_id']
 e+=[k for k in ('concept','failure_mode') if not text(k)]
 if not (text('test') or text('verification_check')):e.append('verification_check')
 if not re.fullmatch(r'(source|batch|exam|drill|lab|worker):\S+',str(n.get('source_ref',''))):e.append('source_ref')
 return e
def validate_tree(t, previous=None):
 if t['new_node_minimum_sessions']<1000:raise ValueError('new node minimum below 1000')
 nodes={x['id']:x for x in t['nodes']}
 if len(nodes)!=len(t['nodes']):raise ValueError('duplicate node')
 root=t['root']
 if root not in nodes or nodes[root]['parent'] is not None:raise ValueError('bad root')
 old=[k for k,n in nodes.items() if n.get('added_in_version',0)<LEAF_CONTRACT_FROM]
 if t['version']>=LEAF_CONTRACT_FROM-1 and hashlib.sha256('\n'.join(sorted(old)).encode()).hexdigest()!=OLDER_SKILLS:raise ValueError('hollow or removed skill: every skill added after tree version 10 needs added_in_version and the full contract')
 for k,n in nodes.items():
  if k==root:continue
  if n.get('added_in_version',0)>t['version']:raise ValueError('raise the tree version before adding '+k)
  p=n['parent']
  if p not in nodes or k.rsplit('/',1)[0]!=p or not k.startswith(root+'/'):raise ValueError('bad parent '+k)
  if type(n['session_target']) is not int or n['session_target']<t['new_node_minimum_sessions']:raise ValueError('bad target '+k)
  if n['reference_increment']<10000 or n['reference_wave']<1:raise ValueError('reference quota '+k)
  if n.get('added_in_version',0)>=LEAF_CONTRACT_FROM and hollow(n):raise ValueError(f"hollow skill {k} lacks {', '.join(hollow(n))}")
  if n['status'] not in ('planned','active','review','retired'):raise ValueError('status is not evidence')
 if sum(n['session_target'] for k,n in nodes.items() if k!=root)<t['target_sessions_minimum'] or t['target_sessions_minimum']<=5000000:raise ValueError('minimum session target')
 if set(t['legacy_mapping'].values())-nodes.keys():raise ValueError('broken aliases')
 for l in t['integration_links']:
  if l['a'] not in nodes or l['b'] not in nodes:raise ValueError('broken integration link')
 if previous:
  before={n['id']:n for n in previous['nodes']}
  if set(before)-nodes.keys():raise ValueError('do not delete historical nodes')
  if t['version']<=previous['version']:raise ValueError('advance version')
  added=nodes.keys()-before.keys()
  if t['target_sessions_minimum']<previous['target_sessions_minimum']+sum(nodes[k]['session_target'] for k in added):raise ValueError('global target did not grow with additions')
  if t['new_node_minimum_sessions']<previous['new_node_minimum_sessions']:raise ValueError('new-node minimum decreased')
  for k,n in before.items():
   if k==root:continue
   x=nodes[k]
   if x['parent']!=n['parent'] or any(x[f]<n[f] for f in ('session_target','reference_wave','reference_increment')):raise ValueError('nonmonotonic node '+k)
  for k in nodes.keys()-before.keys():
   if nodes[k]['session_target']<t['new_node_minimum_sessions']:raise ValueError('new node target too low')
   if t['version']>=LEAF_CONTRACT_FROM:
    if hollow(nodes[k]):raise ValueError(f"hollow skill {k} lacks {', '.join(hollow(nodes[k]))}")
    if nodes[k].get('added_in_version')!=t['version'] and previous['version']==t['version']-1:raise ValueError('new skill needs added_in_version '+k)
 return nodes
def sha(x):return isinstance(x,str) and bool(re.fullmatch(r'[0-9a-f]{64}',x))
def experiment_fingerprint(session):
 fields={k:session.get(k) for k in ('model_id','configuration','dataset_manifest')}
 return hashlib.sha256(json.dumps(fields,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def assess(t,refs,sessions):
 nodes=validate_tree(t); refsets=collections.defaultdict(set); wave_sets=collections.defaultdict(set); ref_seen=set(); identities=set(); urls=set()
 for r in refs:
  k=r.get('category_id'); identity=r.get('canonical_source_id')
  if k not in nodes or k==t['root'] or not identity:raise ValueError('bad reference')
  wave=r.get('wave')
  if type(wave) is not int or not 1<=wave<=nodes[k]['reference_wave']:raise ValueError('invalid reference wave')
  pair=(k,identity)
  if pair in ref_seen:raise ValueError('duplicate category assignment')
  ref_seen.add(pair)
  if r.get('status')=='inspected' and all(r.get(f) for f in ('uri','source_type','edition','rights','inspection_evidence','author_or_publisher')):
   edition_key=(k,r['uri'].strip(),r['edition'])
   if edition_key in urls:raise ValueError('duplicate URI/edition assignment')
   urls.add(edition_key)
   refsets[k].add(identity);wave_sets[k,wave].add(identity);identities.add(identity)
 def refs_pass(k):
  n=nodes[k]
  return all(len(wave_sets[k,w])>=n['reference_increment'] for w in range(1,n['reference_wave']+1))
 # Same configuration / dataset / seed cannot count repeatedly within a category or under another category.
 seen=set(); fingerprints=set(); phase_ids=set(); checkpoint_chains=set(); completed=collections.Counter(); stages=collections.Counter(); blockers=collections.Counter()
 for s in sessions:
  k=s.get('category_id');i=s.get('session_id')
  if k not in nodes or k==t['root'] or not i or i in seen:raise ValueError('invalid or duplicate session')
  seen.add(i)
  if s.get('status') not in ('completed','planned','in_progress','blocked','failed'):raise ValueError('invalid session status')
  if s.get('status')!='completed':blockers[k]+=1;continue
  fp=s.get('experiment_fingerprint')
  if not sha(fp) or fp in fingerprints or fp!=experiment_fingerprint(s):raise ValueError('duplicate or invalid experiment fingerprint')
  fingerprints.add(fp)
  n=nodes[k]
  if not refs_pass(k):raise ValueError('references gate '+k)
  if not all(s.get(f) for f in ('model_id','configuration','dataset_manifest','rights_review','holdout_manifest','baseline_evidence','reproduction_command','quality_review','asset_gate_evidence','compute_record')):raise ValueError('missing experiment evidence')
  if s.get('holdout_isolated') is not True or s.get('training_rights_verified') is not True or s.get('regression_gate_pass') is not True:raise ValueError('quality/rights gate')
  phases=s.get('phases',[])
  if [p.get('phase') for p in phases]!=list(STAGES):raise ValueError('stage order')
  last=None
  for p in phases:
   pid=p.get('run_id')
   if not pid or pid in phase_ids:raise ValueError('duplicate/missing phase')
   phase_ids.add(pid)
   if not all(sha(p.get(f)) for f in ('input_checkpoint_sha256','output_checkpoint_sha256','log_sha256')) or not p.get('evidence_uri') or type(p.get('optimizer_updates')) is not int or p['optimizer_updates']<=0 or p.get('evaluation_pass') is not True:raise ValueError('phase evidence missing')
   if p['input_checkpoint_sha256']==p['output_checkpoint_sha256']:raise ValueError('unchanged checkpoint')
   if last and last!=p['input_checkpoint_sha256']:raise ValueError('checkpoint chain broken')
   last=p['output_checkpoint_sha256'];stages[p['phase']]+=1
  chain=tuple(p['output_checkpoint_sha256'] for p in phases)
  if chain in checkpoint_chains:raise ValueError('duplicate checkpoint chain')
  checkpoint_chains.add(chain)
  completed[k]+=1
 children=collections.defaultdict(list)
 for k,n in nodes.items():
  if n['parent']:children[n['parent']].append(k)
 rows={}
 for k in sorted(nodes,key=lambda x:-x.count('/')):
  if k==t['root']:continue
  n=nodes[k];need=n['reference_increment']*n['reference_wave']
  own=refs_pass(k) and completed[k]>=n['session_target']
  rows[k]={'references_inspected':len(refsets[k]),'references_target':need,'sessions_completed':completed[k],'sessions_target':n['session_target'],'own_gate_pass':own,'subtree_gate_pass':own and all(rows[c]['subtree_gate_pass'] for c in children[k]),'blocked_or_incomplete_sessions':blockers[k]}
 return {'categories':len(rows),'reference_assignment_target':sum(x['references_target'] for x in rows.values()),'reference_assignments_inspected':sum(x['references_inspected'] for x in rows.values()),'global_unique_inspected_source_ids':len(identities),'sessions_target':sum(x['sessions_target'] for x in rows.values()),'sessions_completed':sum(completed.values()),'completed_phase_runs':dict(stages),'closed_subtrees':sum(x['subtree_gate_pass'] for x in rows.values()),'root_gate_pass':all(rows[c]['subtree_gate_pass'] for c in children[t['root']]),'scope':'Declared structural evidence; verify actual files, rights, and independent tests before credit.','nodes':rows}
def load(p):return json.loads(pathlib.Path(p).read_text())
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('tree');a.add_argument('ledger');a.add_argument('--summary',action='store_true');a.add_argument('--previous');args=a.parse_args()
 t=load(args.tree);validate_tree(t,load(args.previous) if args.previous else None);d=load(args.ledger);r=assess(t,d['references'],d['sessions'])
 if args.summary:r.pop('nodes')
 print(json.dumps(r,indent=2))
