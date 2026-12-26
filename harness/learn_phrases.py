#!/usr/bin/env python3
"""Everyday wording to recorded concepts: stored requests with their concepts plus a word list. Every key in the list must occur in a request used before, so nothing leaks from the sealed file.
The new list is compared with the one now shipped. The sealed file is written and committed before this runs, and is opened once.
Usage: learn_phrases.py NEW_WORDS.json SEALED.json USED.json... [--write]     USED are request files opened in earlier runs; their requests are stored"""
import json,pathlib,sys
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import gate
from context import Index,Everyday,words,FIELDS
def main(a):
 write='--write' in a;a=[v for v in a if v!='--write'];x=Index();old_=json.loads((H/'phrases.json').read_text());seen={q for q,_ in old_['phrases']};U=old_['phrases']+[t for f in a[2:] for t in json.loads((H/f).read_text()) if t[0] not in seen];S=json.loads((H/a[1]).read_text())
 if {q for q,_ in U}&{q for q,_ in S}:raise SystemExit('a sealed request was already used')
 W={**old_['words'],**json.loads(pathlib.Path(a[0]).read_text())};known={w for q,_ in U for w in words(q)};leak=sorted({w for k in W for w in words(k)}-known)
 if leak:raise SystemExit(f'words that no used request contains: {leak}')
 flat={f:1. for f in FIELDS};d=dict(strength=old_['strength'],words=W,phrases=U);hit=lambda r,G:int(any(i.endswith('/'+g) for i in r[:8] for g in G))
 B=Everyday(x,old_);E=Everyday(x,d);used=[hit(Everyday(x,d,skip=(q,)).rank(q,flat),G) for q,G in U];before=[hit(B.rank(q,flat),G) for q,G in U];ship=[hit(E.rank(q,flat),G) for q,G in U];old=[hit(B.rank(q,flat),G) for q,G in S];new=[hit(E.rank(q,flat),G) for q,G in S]
 g=gate.better(old,new);dev=gate.better(before,ship);ok,why=gate.accept(dev,g,0)
 r=dict(adopted=bool(ok),decision=why,used_requests=dict(before=sum(before),after_without_own_copy=sum(used),as_shipped=sum(ship),shipped_broke=dev['broke'],of=len(U)),sealed=dict(file=a[1],before=sum(old),after=sum(new),of=len(S),plain_search=sum(hit(x.rank(q,flat),G) for q,G in S),**g),misses=[q for (q,_),v in zip(S,new) if not v],broken=[q for (q,_),a_,b in zip(S,old,new) if a_>b],**d,earlier_try=old_['earlier_try']);print('ACCEPTED' if ok else 'REFUSED',json.dumps({k:v for k,v in r.items() if k not in ('words','phrases','earlier_try')},indent=1))
 if write and ok:(H/'phrases.json').write_text(json.dumps(r,indent=1,ensure_ascii=False)+'\n')
 return not ok
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
