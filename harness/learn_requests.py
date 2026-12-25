#!/usr/bin/env python3
"""Everyday words to recorded concepts. Synonyms come from WordNet 3.1, not from us. Settings are chosen on the 92 used requests; the sealed file is opened once.
Usage: learn_requests.py WORDNET_DICT_DIR SEALED.json --write"""
import collections,itertools,json,pathlib,re,sys
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import gate
from context import Index,words,FIELDS,score
def wordnet(d,vocab):
 """Word (stem) -> concept-vocabulary stems that share a meaning, weighted down for words with many meanings."""
 L=collections.defaultdict(dict);d=pathlib.Path(d)
 for p in ('noun','verb','adj','adv'):
  D=[l.split('|')[0].split() for l in (d/f'data.{p}').read_text(encoding='latin-1').splitlines() if l[0]!=' '];S={x[0]:[w.lower() for w in x[4:4+2*int(x[3],16):2]] for x in D};up={}
  for x in D:
   k=4+2*int(x[3],16);n=int(x[k]);R=x[k+1:k+1+4*n];up[x[0]]=[R[i+1] for i in range(0,len(R),4) if R[i] in ('@','&') and R[i+2]==dict(noun='n',verb='v',adj='a',adv='r')[p]]
  for l in (d/f'index.{p}').read_text(encoding='latin-1').splitlines():
   if l[0]==' ':continue
   x=l.split();w=x[0]
   if '_' in w or not w.isalpha():continue
   s=words(w);o=x[-int(x[2]):]
   if not s:continue
   for r,y in enumerate(o[:4]): # first four meanings, most common first
    for m,wt in [(m,1.) for m in S[y]]+[(m,.5) for u in up[y] for m in S[u]]:
     for t in words(m.replace('_',' ')) if '_' not in m else []:
      if t in vocab and t!=s[0]:L[s[0]][t]=max(L[s[0]].get(t,0),round(wt/(1+r),3))
 return {k:dict(sorted(v.items(),key=lambda q:-q[1])[:8]) for k,v in L.items()}
def main(a):
 x=Index();V={w for f in FIELDS for w in x.F[f]};N=wordnet(a[0],V);D=json.loads((H/'retrieval_tasks.json').read_text());flat={f:1. for f in FIELDS};lead={**flat,'name':3.,'path':.25}
 def run(T,w,t):return [int(any(i.endswith('/'+g) for i in x.rank(q,w,{k:{b:c*t for b,c in v.items()} for k,v in N.items()} if t else None)[:8] for g in G)) for q,G in T]
 def mrr(T,w,t):
  s=0
  for q,G in T:
   r=x.rank(q,w,{k:{b:c*t for b,c in v.items()} for k,v in N.items()} if t else None);s+=next((1/(k+1) for k,i in enumerate(r) if any(i.endswith('/'+g) for g in G)),0)
  return s/len(T)
 C=[(n,w,t) for n,w in (('equal',flat),('reference finder weights',lead),('name 2',{**flat,'name':2.}),('no test text',{**flat,'test':0.}),('name 2, path .5',{**flat,'name':2.,'path':.5})) for t in (0,.15,.3,.5,.8)];R=[(sum(run(D,w,t)),mrr(D,w,t)) for n,w,t in C]
 for c,r in zip(C,R):print(c[0],c[2],r[0],'/',len(D),round(r[1],3))
 n,w,t=C[max(range(len(C)),key=lambda i:R[i])];S=json.loads(pathlib.Path(a[1]).read_text());old,new=run(S,flat,0),run(S,w,t);g=gate.better(old,new);ok=g['p']<.05 and g['fixed']>g['broke'];r=dict(chosen=dict(name=n,weights=w,wordnet=t),used_requests=dict(before=R[0][0],after=max(R)[0],of=len(D)),sealed=dict(file=a[1].split('/')[-1],before=sum(old),after=sum(new),of=len(S),**g),adopted=ok,misses=[q for (q,_),v in zip(S,new if ok else old) if not v]);print(json.dumps(r,indent=1))
 if '--write' in a:
  (H/'requests.json').write_text(json.dumps(r,indent=1)+'\n')
  if ok:(H/'synonyms.json').write_text(json.dumps(dict(strength=t,links=N),separators=(',',':'),sort_keys=True)+'\n')
if __name__=='__main__':main(sys.argv[1:])
