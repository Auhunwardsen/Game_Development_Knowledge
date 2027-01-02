"""Concept record for every skill in the tree. Usage: python3 tools/concepts.py [--write]
training/suite/concepts.json maps node id -> {concept, test, status, sources, updated}.
status: verified (an inspected source, a lab check, a drill or an exam supports it) or draft (general knowledge, not yet checked).
Brief a sub-agent: python3 tools/concepts.py --brief "vehicles" [-n 6]     words from a skill, category, tree branch or a whole request
  prints Root > Branch > Sub-branch > Leaf for the matching skills only: parent rule, status, rule, test, linked exam and drill IDs.
Count verified and hollow leaves: python3 tools/concepts.py --density
Prints coverage per branch and the next skills due; --write also refreshes docs/CONCEPTS.md."""
import collections,json,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;S=R/'training/suite'
def load():return json.loads((S/'tree.json').read_text(encoding='utf-8')),json.loads((S/'concepts.json').read_text(encoding='utf-8')),json.loads((S/'ledger.json').read_text(encoding='utf-8')) if (S/'ledger.json').exists() else {'references':[]} # a game's copy has no ledger
def validate(t,c,l):
 ids={n['id'] for n in t['nodes'] if n['parent']};ref={r['canonical_source_id']:r for r in l['references'] if r['status']=='inspected'};src=set(ref);talk={k for k,r in ref.items() if 'conference' in r['source_type'] or 'forum' in r['uri'] or r['source_type']=='industry article'};e=[]
 for n in t['nodes']:
  if 'source_ref' not in n:continue
  kind,_,x=n['source_ref'].partition(':')
  if not {'source':x in src,'batch':(S/'batches'/x).is_dir(),'exam':x in json.loads((R/'exams/map.json').read_text(encoding='utf-8')),'drill':x in json.loads((S/'drills.json').read_text(encoding='utf-8'))['latest'],'lab':(R/'lab'/x).exists(),'worker':(S/'batches'/x).is_file()}.get(kind):e.append('source_ref does not resolve '+n['id'])
  if c.get(n['id'],{}).get('concept')!=n.get('concept'):e.append('tree and concept record disagree '+n['id'])
 for k,v in c.items():
  if k not in ids:e.append('unknown skill '+k)
  if not v.get('concept') or v.get('status') not in ('verified','draft') or not re.fullmatch(r'\d{4}-\d\d-\d\d',v.get('updated','')):e.append('incomplete '+k)
  if set(v.get('sources',[]))-src:e.append('source not inspected '+k)
  if v.get('status')=='verified' and not(v.get('sources') or v.get('check')):e.append('verified without evidence '+k)
  if v.get('status')=='verified' and v.get('sources') and not v.get('check') and set(v['sources'])<=talk:e.append('verified by talks or forum posts only '+k)
 return e
def branches(t):return [(n['id'],n['title']) for n in t['nodes'] if n['parent']==t['root']]
def due(t,c,b,n=3):
 """Missing first, then drafts, then the oldest verified."""
 k=[x['id'] for x in t['nodes'] if x['id'].startswith(b+'/')];return sorted(k,key=lambda i:(i in c,c.get(i,{}).get('status')=='verified',c.get(i,{}).get('updated',''),i))[:n]
def render(t,c):
 title={n['id']:n['title'] for n in t['nodes']};L=['# Concepts by branch','',f"{len(c)} of {len(t['nodes'])-1} skills have a recorded concept. Verified means a source was read or a check ran. Draft means not checked yet.",'']
 for b,ti in branches(t):
  k=[n['id'] for n in t['nodes'] if (n['id']==b or n['id'].startswith(b+'/')) and n['id'] in c];tot=sum(n['id'].startswith(b) for n in t['nodes']);L+=[f'## {ti} ({len(k)} of {tot})','']
  L+=[f"- **{title[i]}** ({c[i]['status']}, {c[i]['updated']}): {c[i]['concept']}"+(f" Test: {c[i]['test']}" if c[i].get('test') else '')+(f" Exam: {', '.join(c[i]['exams'])}." if c[i].get('exams') else '') for i in k]+['']
 return '\n'.join(L)
def tests_for():
 """Skill id -> the exam checks and drills that exercise it."""
 m=json.loads((R/'exams/map.json').read_text(encoding='utf-8'));D=json.loads((S/'drills.json').read_text(encoding='utf-8'))['latest'];return m,D
def outline(t,c,ids):
 """The given skills in tree order, Root > Branch > Sub-branch > Leaf. Each parent's rule appears once; no siblings."""
 N={n['id']:n for n in t['nodes']};M,D=tests_for();ids=[i for i in ids if i in c];best={};direct={N[i]['parent'] for i in ids}
 kids={n['parent'] for n in t['nodes']}
 def chain(i):
  o=[]
  while i:o.append(i);i=N[i]['parent']
  return o[::-1]
 for r,i in enumerate(ids):
  for a in chain(i):best.setdefault(a,r)
 L=[];seen=set()
 for i in sorted(ids,key=lambda i:[(best[a],a) for a in chain(i)]):
  C=chain(i)
  for d,a in enumerate(C[:-1]):
   if a in seen:continue
   seen.add(a);x=f"{'  '*d}{N[a]['title']}"
   if a in c and a not in ids and a in direct:x+=f" [{c[a]['status']}] parent rule: {c[a]['concept']}"
   if a not in ids:L.append(x)
  seen.add(i);v=c[i];e='  '*(len(C)-1);ex=v.get('exams',[]) or sorted(k for k,m in M.items() if any(i.endswith('/'+z) for z in m['proves']+m['partly_tests']))
  L.append(f"{e}- [{v['status']}] {N[i]['title']}{'' if i not in kids else ' (group)'} ({i})");L.append(f"{e}  Rule: {v['concept']}")
  if N[i].get('failure_mode'):L.append(f"{e}  Fails as: {N[i]['failure_mode']}")
  if v.get('test'):L.append(f"{e}  Test: {v['test']}")
  more=len(ex)-4;L.append(f"{e}  Linked: exams {', '.join(ex[:4]) or 'none'}{f' and {more} more' if more>0 else ''}; drill {i if i in D else 'none'}")
 return L
def find(t,c,words,n=6):
 """Skills for a query, and how many more matched. Names first: every word in the skill's own title or its group's. Otherwise the ranked search of harness/context.py."""
 sys.path.insert(0,str(R/'harness'));import context
 x=find.__dict__.setdefault('index',None) or context.Index();find.index=x;rank={i:k for k,i in enumerate(x.rank(words,context.weights()))};norm=lambda z:set(context.words(z.replace('-',' ')));w=norm(words);N={k['id']:k for k in t['nodes']};kids={k['parent'] for k in t['nodes']}
 order=lambda i:(i in kids,c[i]['status']!='verified',rank.get(i,9999),i)
 own=[i for i in c if w and w<=norm(N[i]['title'])];exact=[i for i in own if norm(N[i]['title'])==w]
 if own:
  top=exact or own;leaf=sorted({i for i in c for o in top if i==o or (o in kids and i.startswith(o+'/'))},key=order)
  lead=[i for i in top if i not in kids];leaf=lead+[i for i in leaf if i not in lead and i not in kids];return leaf[:n],max(0,len(leaf)-n)
 near=[i for i in c if w and w<=norm(i)]
 if near:near.sort(key=order);return near[:n],max(0,len(near)-n)
 top=x.ranked(words,context.weights());k=len([i for i,v in top if v>=.6*top[0][1]][:n]);y=context.everyday(x);return (y.rank(words,context.weights())[:max(k,min(n,3))] if y else [i for i,_ in top[:k]]),0 # same order as the context pack
def brief(t,c,words,n=6):
 ids,more=find(t,c,words,n)
 if not ids:return f"No skill matches '{words}'. Try other technical words."
 return '\n'.join([f"Skills for '{words}'. Follow verified rules. Check drafts before relying on them.",*outline(t,c,ids)]+([f"{more} more match. Name a narrower skill, or add -n {n+more}."] if more else []))
def density(t,c):
 """Leaves per tree branch: verified, and hollow (still a draft). A leaf has no children."""
 kids={n['parent'] for n in t['nodes']};L=['| Tree branch | Leaves | Verified | Hollow (draft) | Verified share |','|---|---|---|---|---|'];tot=[0,0]
 for b,ti in branches(t):
  k=[n['id'] for n in t['nodes'] if n['id'].startswith(b+'/') and n['id'] not in kids];v=sum(c.get(i,{}).get('status')=='verified' for i in k);tot[0]+=len(k);tot[1]+=v;L.append(f'| {ti} | {len(k)} | {v} | {len(k)-v} | {100*v/len(k):.0f}% |')
 return '\n'.join(L+[f'| **Total** | {tot[0]} | {tot[1]} | {tot[0]-tot[1]} | {100*tot[1]/tot[0]:.0f}% |'])
if __name__=='__main__':
 if '--brief' in sys.argv:
  a=sys.argv[sys.argv.index('--brief')+1:];n=6
  if '-n' in a:
   k=a.index('-n')
   if len(a)<k+2 or not a[k+1].isdigit() or int(a[k+1])<1:raise SystemExit('-n needs a whole number of 1 or more')
   n=int(a[k+1]);del a[k:k+2]
  if not a:raise SystemExit('--brief needs words, for example --brief "vehicles"')
  t,c,l=load();print(brief(t,c,' '.join(a),n));raise SystemExit
 if '--density' in sys.argv:t,c,l=load();print(density(t,c));raise SystemExit
 t,c,l=load();e=validate(t,c,l)
 if '--write' in sys.argv:(R/'docs/CONCEPTS.md').write_text(render(t,c))
 print(json.dumps(dict(skills=len(t['nodes'])-1,with_concept=len(c),status=dict(collections.Counter(v['status'] for v in c.values())),errors=e,next_due={ti:due(t,c,b) for b,ti in branches(t)}),indent=1));raise SystemExit(bool(e))
