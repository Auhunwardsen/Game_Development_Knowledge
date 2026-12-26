#!/usr/bin/env python3
"""Everyday wording to recorded concepts, second method: stored requests with their concepts plus a word list. Every key in the list must occur in a request used before, so nothing leaks from the sealed file.
The sealed file is written and pushed before this runs, and is opened once. Usage: learn_phrases.py WORDS.json SEALED.json --write"""
import json,pathlib,sys
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import gate
from context import Index,Everyday,words,FIELDS
def main(a):
 x=Index();W=json.loads(pathlib.Path(a[0]).read_text());U=[t for f in ('retrieval_tasks.json','sealed_requests_2.json','sealed_requests_3.json') if f!=a[1].split('/')[-1] for t in json.loads((H/f).read_text())];known={w for q,_ in U for w in words(q)};leak=sorted({w for k in W for w in words(k)}-known)
 if leak:raise SystemExit(f'words that no used request contains: {leak}')
 flat={f:1. for f in FIELDS};d=dict(strength=dict(phrases=20.,words=1.,keep=3),words=W,phrases=U);hit=lambda r,G:int(any(i.endswith('/'+g) for i in r[:8] for g in G))
 used=[hit(Everyday(x,d,skip=(q,)).rank(q,flat),G) for q,G in U];before=[hit(x.rank(q,flat),G) for q,G in U] # each used request is scored without its own stored copy; the word list was still written with it in view
 S=json.loads(pathlib.Path(a[1]).read_text());E=Everyday(x,d);old=[hit(x.rank(q,flat),G) for q,G in S];new=[hit(E.rank(q,flat),G) for q,G in S];g=gate.better(old,new);ship=[hit(E.rank(q,flat),G) for q,G in U];dev=gate.better(before,ship);ok,why=gate.accept(dev,g,0) # compared as shipped, with every stored request in place
 r=dict(adopted=bool(ok),decision=why,used_requests=dict(before=sum(before),after_without_own_copy=sum(used),as_shipped=sum(ship),shipped_broke=dev['broke'],of=len(U)),sealed=dict(file=a[1].split('/')[-1],before=sum(old),after=sum(new),of=len(S),**g),misses=[q for (q,_),v in zip(S,new) if not v],broken=[q for (q,_),a_,b in zip(S,old,new) if a_>b],**d);print(json.dumps({k:v for k,v in r.items() if k not in ('words','phrases')},indent=1))
 if '--write' in a:(H/'phrases.json').write_text(json.dumps(r,indent=1,ensure_ascii=False)+'\n')
if __name__=='__main__':main(sys.argv[1:])
