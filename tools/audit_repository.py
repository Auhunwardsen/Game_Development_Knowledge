"""Validate known local files and claims; not visual, legal or game-engine acceptance."""
import csv,json,hashlib,pathlib,re
R=pathlib.Path(__file__).resolve().parent.parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()

ROLES={'game-specialist':'scoped-write','asset-toolchain':'scoped-write','human-animation':'scoped-write','qa-grader':'read-only','retrain-curator':'retrain-write'}
FIRST_BATCH_WITH_RECORDS='0010' # older batches keep their original form
def tree_page_check():
 import package_skills as P
 e=[]
 if (R/'docs/FULL_SKILL_TREE.md').read_text(encoding='utf-8')!=P.tree_page(json.loads((R/'training/suite/tree.json').read_text(encoding='utf-8'))):e.append('docs/FULL_SKILL_TREE.md is out of date; run tools/package_skills.py --sync')
 return e
def conform(v,s,at='record'):
 """The parts of JSON Schema that harness/schemas/ uses, without a dependency."""
 T={'object':dict,'array':list,'string':str,'boolean':bool};e=[]
 if s.get('type') in T and not isinstance(v,T[s['type']]):return [f"{at} is not {s['type']}"]
 if 'enum' in s and v not in s['enum']:e.append(f'{at}: {v!r} not allowed')
 if isinstance(v,str):
  if len(v)<s.get('minLength',0):e.append(f'{at} is empty')
  if 'pattern' in s and not re.search(s['pattern'],v):e.append(f'{at} has the wrong form')
 if isinstance(v,list):
  if s.get('uniqueItems') and len({json.dumps(x,sort_keys=True) for x in v})!=len(v):e.append(f'{at} repeats an item')
  for i,x in enumerate(v):e+=conform(x,s.get('items',{}),f'{at}[{i}]')
 if isinstance(v,dict):
  e+=[f'{at} lacks {k}' for k in s.get('required',[]) if k not in v]
  for k,x in s.get('properties',{}).items():
   if k in v:e+=conform(v[k],x,f'{at}.{k}')
 return e
def schemas():
 """Every file named reference-records.json or asset-records.json must match its schema; new batches must have one."""
 e=[]
 for kind in ('reference','asset'):
  S=json.loads((R/f'harness/schemas/{kind}-record.schema.json').read_text(encoding='utf-8'))
  for p in sorted(R.rglob(f'{kind}-records.json')):
   rows=json.loads(p.read_text(encoding='utf-8'));n=p.relative_to(R).as_posix()
   if not isinstance(rows,list) or not rows or not all(isinstance(x,dict) for x in rows):e.append(n+' is not a non-empty list of records');continue
   ids=[x.get('id') for x in rows]
   if len(set(ids))!=len(ids):e.append(n+' repeats an id')
   for x in rows:e+=[f"{n} {x.get('id')}: {m}" for m in conform(x,S)]
 for b in sorted((R/'training/suite/batches').iterdir()):
  if b.name>=FIRST_BATCH_WITH_RECORDS and (b/'references.json').exists():
   if not (b/'reference-records.json').exists():e.append(f'batch {b.name} has no reference-records.json');continue
   if {x['canonical_source_id'] for x in json.loads((b/'references.json').read_text(encoding='utf-8'))}!={x['id'] for x in json.loads((b/'reference-records.json').read_text(encoding='utf-8'))}:e.append(f'batch {b.name}: records and references differ')
 return e
def neutral():
 """One set of instructions for every agent: small root file, five roles, thin adapters, no vendor identity in the tools."""
 e=[];a=(R/'AGENTS.md').read_text(encoding='utf-8')
 if len(a.encode())>=20480:e.append('AGENTS.md is 20 KiB or more')
 if 'Current task > Role file (agents/roles/*.md) > Scoped AGENTS.md > Root AGENTS.md' not in a:e.append('AGENTS.md lacks the precedence block')
 if 'agents/ROUTING.md' not in a[:600]:e.append('AGENTS.md does not link ROUTING near the top')
 have={p.stem for p in (R/'agents/roles').glob('*.md')}
 if 'unreal-cpp-multiplayer' not in have:e.append('missing Unreal C++ overlay')
 have.discard('unreal-cpp-multiplayer')
 if have!=set(ROLES):e.append('roles differ: '+', '.join(sorted(have^set(ROLES))))
 for r,perm in ROLES.items():
  p=R/f'agents/roles/{r}.md';t=p.read_text(encoding='utf-8') if p.exists() else ''
  for w in ('--brief','`'+perm+'`','## Stop and report','300 s','**10**'):
   if w not in t:e.append(f'role {r} lacks {w}')
  if perm=='scoped-write' and ('Retrain candidates' not in t or '**3**' not in t):e.append(f'role {r} lacks the retry limit or Retrain candidates')
 for p in [*(R/'.claude/agents').glob('*.md'),*R.glob('skills/*/agents/openai.yaml')]:
  t=p.read_text(encoding='utf-8');m=re.findall(r'agents/roles/([a-z-]+)\.md',t);n=p.relative_to(R).as_posix()
  if not m or set(m)-set(ROLES):e.append(n+' does not point to a role')
  if len(t)>900:e.append(n+' is not a thin adapter')
 for d in ('harness','exams','tools','lab','agents','skills','skills-combined','.claude','.githooks','README.md','AGENTS.md','docs/MAINTENANCE.md','docs/INDEX.md','docs/GAME_CREATION_TOOLCHAIN.md'):
  for p in [R/d] if (R/d).is_file() else (R/d).rglob('*'):
   if p.is_file() and (p.suffix in ('.py','.sh','.gd','.md','.yaml') or p.parent.name=='.githooks') and not {'experiments','datasets'}&set(p.parts) and re.search('noreply@'+'anthropic|user.name=C'+'laude|(?<![./])\\b(C'+'laude Code|Chat'+'GPT|private Git'+'Hub)',p.read_text(errors='replace')):e.append(p.relative_to(R).as_posix()+' has vendor-only or outdated wording')
 return e
def checksums():
 """Finished batches are frozen: every file listed in their SHA256SUMS.txt must be unchanged."""
 e=[]
 for s in sorted(R.glob('lab/batches/*/SHA256SUMS.txt')):
  for l in s.read_text(encoding='utf-8').splitlines():
   d,n=l.split(maxsplit=1);f=s.parent/n.lstrip('*')
   if not f.is_file() or digest(f)!=d:e.append(f'{s.parent.name}/{n} differs from its checksum')
 return e
def audit():
 import sys
 if str(R/'harness') not in sys.path:sys.path.insert(0,str(R/'harness'))
 import training_guard,handoff
 errors=[*handoff.check(R),*tree_page_check(),*checksums(),*schemas(),*neutral(),*training_guard.audit(R)]
 def assert_(ok,msg):
  if not ok:errors.append(msg)
 reg=json.loads((R/'research/category-registry.json').read_text(encoding='utf-8'));cats={x['id'] for x in reg['categories']}
 index=json.loads((R/'research/domain-index.json').read_text(encoding='utf-8'))
 assert_(len(cats)==len(reg['categories']),'duplicate category IDs')
 assert_(cats=={x['id'] for x in index},'registry/index mismatch')
 for x in index:assert_((R/x['path']).is_file(),'missing domain: '+x['id'])
 for dup in ('skills/game-development-systems/references/category-registry.json','skills/game-creation-toolchain/references/tool-registry.json','skills/game-creation-toolchain/references/training-plan.json','skills/multimodal-modeling/references/training-plan.json'):
  assert_(not (R/dup).exists(),'duplicate registry copy in skills/: '+dup)
 import tool_registry
 tracks={x['id'] for x in json.loads((R/'research/toolchain-registry.json').read_text(encoding='utf-8'))['tracks']}
 for item in tool_registry.read():
  if 'track' in item:assert_(item['track'] in tracks,'unknown toolbox track '+item['track']+' on '+item['id'])
 for p in R.rglob('*.json'):
  if '.git' in p.parts:continue
  try:json.loads(p.read_text(encoding='utf-8'))
  except Exception as e:errors.append(str(p)+': '+str(e))
 p=R/'lab/batches/human-0001';m=json.loads((p/'batch-manifest.json').read_text(encoding='utf-8'));ids=set();hashes=set()
 for a in m['clips']:
  f=p/a['file'];assert_(f.is_file() and digest(f)==a['sha256'],'clip checksum '+a['id'])
  assert_(a['id'] not in ids and a['sha256'] not in hashes,'duplicate asset '+a['id']);ids.add(a['id']);hashes.add(a['sha256'])
 assert_(len(ids)==m['counts']['exported'],'exported count mismatch')
 assert_(sum(x['training_approved'] for x in m['clips'])==m['counts']['training_approved'],'approval count mismatch')
 d=R/'training/human-motion/references';s=json.loads((d/'catalog-summary.json').read_text(encoding='utf-8'));f=d/'humanml3d-index.csv'
 with f.open() as fp:rows=list(csv.DictReader(fp))
 assert_(len(rows)==s['entries'] and len({x['new_name'] for x in rows})==s['unique_clip_ids'],'catalog count mismatch')
 assert_(digest(f)==s['sha256'],'catalog checksum mismatch')
 report=json.loads((R/'training/human-motion/evaluation/training-report.json').read_text(encoding='utf-8'))
 assert_(report['fine_tuning_updates']==1000000 and report['post_tuning_updates']==10000,'historical update count mismatch')
 return dict(category_count=len(cats),indexed_motion_metadata_records=len(rows),known_batch_exported=len(ids),known_batch_training_approved=m['counts']['training_approved'],historical_optimizer_updates=report['fine_tuning_updates'],historical_post_updates=report['post_tuning_updates'],errors=errors,scope='local structural checks; not independent rights, quality, or engine validation')
if __name__=='__main__':
 result=audit();print(json.dumps(result,indent=2));raise SystemExit(bool(result['errors']))
