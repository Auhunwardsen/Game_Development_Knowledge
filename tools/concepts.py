"""Concept record for every skill in the tree. Usage: python3 tools/concepts.py [--write]
training/suite/concepts.json maps node id -> {concept, test, status, sources, updated}.
status: verified (an inspected source, a lab check, a drill or an exam supports it) or draft (general knowledge, not yet checked).
Brief a sub-agent: python3 tools/concepts.py --brief "vehicles" (words from a skill, category or tree branch).
Prints coverage per branch and the next skills due; --write also refreshes docs/CONCEPTS.md."""
import collections,json,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;S=R/'training/suite'
def load():return json.loads((S/'tree.json').read_text()),json.loads((S/'concepts.json').read_text()),json.loads((S/'ledger.json').read_text())
def validate(t,c,l):
 ids={n['id'] for n in t['nodes'] if n['parent']};ref={r['canonical_source_id']:r for r in l['references'] if r['status']=='inspected'};src=set(ref);talk={k for k,r in ref.items() if 'conference' in r['source_type'] or 'forum' in r['uri'] or r['source_type']=='industry article'};e=[]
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
def brief(t,c,words):
 """Recorded concepts whose skill path or title contains every word; verified first."""
 w=words.lower().replace('-',' ').split();m=[n for n in t['nodes'] if n['id'] in c and all(x in (n['id'].replace('-',' ')+' '+n['title']).lower() for x in w)]
 m.sort(key=lambda n:c[n['id']]['status']!='verified')
 return '\n'.join([f"Concepts for '{words}' ({len(m)} recorded). Follow verified ones. Check drafts before relying on them."]+[f"- [{c[n['id']]['status']}] {n['title']} ({n['id']}): {c[n['id']]['concept']}"+(f" Test: {c[n['id']]['test']}" if c[n['id']].get('test') else '') for n in m])
if __name__=='__main__':
 if '--brief' in sys.argv:t,c,l=load();print(brief(t,c,' '.join(sys.argv[sys.argv.index('--brief')+1:])));raise SystemExit
 t,c,l=load();e=validate(t,c,l)
 if '--write' in sys.argv:(R/'docs/CONCEPTS.md').write_text(render(t,c))
 print(json.dumps(dict(skills=len(t['nodes'])-1,with_concept=len(c),status=dict(collections.Counter(v['status'] for v in c.values())),errors=e,next_due={ti:due(t,c,b) for b,ti in branches(t)}),indent=1));raise SystemExit(bool(e))
