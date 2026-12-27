#!/usr/bin/env python3
"""Do everyday words stored with each skill (said_as in concepts.json) help the finder? Compares the shipped record with a new one, on used requests and once on a sealed file.
Usage: learn_said_as.py NEW_CONCEPTS.json SEALED.json USED.json... [--near N] [--write]     the two records may differ in said_as only; the sealed file is written and committed first
--near N also tries the rule that a skill whose everyday words share N word beginnings with the request takes the eighth place"""
import json,pathlib,sys
H=pathlib.Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(H))
import gate
from context import Index,Everyday,FIELDS
CO=R/'training/suite/concepts.json'
def main(a):
 write='--write' in a;near=int(a[a.index('--near')+1]) if '--near' in a else 0;a=[v for i,v in enumerate(a) if v!='--near' and (i==0 or a[i-1]!='--near')];a=[v for v in a if v!='--write'];A,B=(json.loads(pathlib.Path(p).read_text()) for p in (CO,a[0]));bare=lambda c:{k:{q:w for q,w in v.items() if q!='said_as'} for k,v in c.items()}
 if bare(A)!=bare(B):raise SystemExit('the records differ in more than said_as')
 d=json.loads((H/'phrases.json').read_text());flat={f:1. for f in FIELDS};X=Index(CO),Index(a[0]);hit=lambda r,G,n=8:int(any(i.endswith('/'+g) for i in r[:n] for g in G));S=json.loads((H/a[1]).read_text());U=[t for f in a[2:] for t in json.loads((H/f).read_text())]
 if {q for q,_ in U}&{q for q,_ in S}:raise SystemExit('a sealed request was already used')
 D=[d,dict(d,strength=dict(d['strength'],near=near or d['strength'].get('near',0)))];run=lambda x,T,n=8,skip=False:[hit(Everyday(x,D[X.index(x)],skip=(q,) if skip else ()).rank(q,flat),G,n) for q,G in T]
 u=[run(x,U,skip=True) for x in X];s=[run(x,S) for x in X];first=[sum(run(x,S,3)) for x in X];dev,held=gate.better(*u),gate.better(*s);ok,why=gate.accept(dev,held,0)
 r=dict(adopted=bool(ok),decision=why,near=near,skills_with_words=[sum(bool(v.get('said_as')) for v in c.values()) for c in (A,B)],used_requests=dict(before=sum(u[0]),after=sum(u[1]),of=len(U),**dev),sealed=dict(file=a[1],before=sum(s[0]),after=sum(s[1]),of=len(S),first_three=first,plain_search=sum(hit(X[0].rank(q,flat),G) for q,G in S),**held),misses=[q for (q,_),v in zip(S,s[1]) if not v],broken_used=[q for (q,_),b,c in zip(U,*u) if b>c],broken_sealed=[q for (q,_),b,c in zip(S,*s) if b>c]);print('ACCEPTED' if ok else 'REFUSED',json.dumps(r,indent=1,ensure_ascii=False))
 if write:
  (H/'said_as.json').write_text(json.dumps(r,indent=1,ensure_ascii=False)+'\n')
  if ok and near:(H/'phrases.json').write_text(json.dumps(D[1],indent=1,ensure_ascii=False)+'\n')
  if ok:CO.write_text(pathlib.Path(a[0]).read_text().rstrip('\n')+'\n')
 return not ok
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
