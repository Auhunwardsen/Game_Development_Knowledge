#!/usr/bin/env python3
"""Context learning: find the few concepts and lessons a task needs, instead of loading the whole record.
Usage: context.py "make the character pick up a box" [-n 8]     print the context pack. Add technical words too: "feet skate, foot slide, root motion"
       context.py --learn                                       learn field weights on development tasks, choose on validation, score the sealed test once"""
import collections,hashlib,json,math,pathlib,re,sys
H=pathlib.Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(H));STOP=set('a an the of to in on for and or is it its my i with when that this be are so from as at by not do does how make want need should too game into but'.split())
def words(s):
 o=[]
 for w in re.findall(r'[a-z0-9]+',s.lower()):
  if w in STOP:continue
  for e in ('ing','ies','es','ed','s','ly'):
   if w.endswith(e) and len(w)-len(e)>=3:w=w[:-len(e)]+('y' if e=='ies' else '');break
  o.append(w[:-1] if len(w)>4 and w[-1]=='e' else w)
 return o
FIELDS=('name','path','concept','test','lesson')
class Index:
 def __init__(s):
  c=json.loads((R/'training/suite/concepts.json').read_text());s.c=c;s.P=json.loads((H/'playbook.json').read_text())['lessons'];M=json.loads((R/'exams/map.json').read_text());L=collections.defaultdict(str)
  for l in s.P:
   for k in M.get(l['check'],{}).get('proves',[])+M.get(l['check'],{}).get('partly_tests',[]):L[k]+=f" {l['when']} {l['do']}"
  s.ids=list(c);s.F={}
  for f in FIELDS:
   T=[words({'name':i.split('/')[-1].replace('-',' '),'path':' '.join(i.split('/')[1:-1]).replace('-',' '),'concept':c[i]['concept'],'test':c[i]['test'],'lesson':next((v for k,v in L.items() if i.endswith('/'+k)),'')}[f]) for i in s.ids];D=collections.Counter(w for t in T for w in set(t));a=sum(map(len,T))/len(T) or 1;n=len(T);inv=collections.defaultdict(list)
   for j,t in enumerate(T):
    for w,k in collections.Counter(t).items():inv[w].append((j,math.log(1+(n-D[w]+.5)/(D[w]+.5))*k*2.2/(k+1.2*(.25+.75*len(t)/a))))
   s.F[f]=inv
 def rank(s,q,w,extra=None):
  Q=collections.Counter(words(q))
  for t,k in (extra or {}).items():
   if t in Q:
    for u,v in k.items():Q[u]+=v
  o=collections.defaultdict(float)
  for f in FIELDS:
   if w[f]:
    for t,k in Q.items():
     for j,v in s.F[f].get(t,()):o[j]+=w[f]*k*v
  return [s.ids[j] for j in sorted(o,key=lambda j:(-o[j],s.ids[j]))]
def weights():p=H/'retrieval.json';return json.loads(p.read_text())['weights'] if p.exists() else {f:1. for f in FIELDS}
def pack(q,n=8):
 x=Index();ids=x.rank(q,weights())[:n];Q=set(words(q));L=sorted(((len(Q&set(words(l['when']+' '+l['do']))),l) for l in x.P if l.get('status') in ('adopted','candidate')),key=lambda z:-z[0]);L=[(m,l) for m,l in L if m>=2 and m>=.6*L[0][0]];o=[f'# Context for: {q}','']
 for st,ti in (('adopted','Rules proven on held-out tests'),('candidate','Hints, not proven yet')):
  k=[l for m,l in L if m and l['status']==st][:4]
  if k:o+=[f'## {ti}',*[f"- {l['do']} ({l['came_from']})" for l in k],'']
 o+=['## Concepts',*[f"- {i.split('/')[-1].replace('-',' ')} [{x.c[i]['status']}]: {x.c[i]['concept']} Test: {x.c[i]['test']}" for i in ids],'','A separate grader decides. Do not grade your own work as passed. If you are unsure of a draft concept, test it.']
 return '\n'.join(o)
def score(x,T,w,n=8):return [int(any(i.endswith('/'+g) for i in x.rank(q,w)[:n] for g in G)) for q,G in T]
def split(q):return ('dev','dev','val','test')[int(hashlib.sha256(q.encode()).hexdigest(),16)%4]
def learn():
 import gate,itertools
 x=Index();A=json.loads((H/'retrieval_tasks.json').read_text());bad=[g for _,G in A for g in G if sum(i.endswith('/'+g) for i in x.ids)!=1]
 if bad:raise SystemExit(f'unknown or unclear skills: {bad}')
 S={k:[t for t in A if split(t[0])==k] for k in ('dev','val','test')};flat={f:1. for f in FIELDS};C=[flat];W=dict(flat)
 mr=lambda T,w:sum(1/(1+next((k for k,i in enumerate(x.rank(q,w)) if any(i.endswith('/'+g) for g in G)),999)) for q,G in T)/len(T)
 for _ in range(3): # coordinate search on development tasks only
  for f in FIELDS:W=max((dict(W,**{f:v}) for v in (0,.25,.5,1,1.5,2,3)),key=lambda w:(sum(score(x,S['dev'],w)),mr(S['dev'],w)));C.append(W)
 best=max(C,key=lambda w:(sum(score(x,S['val'],w)),mr(S['val'],w)))
 def old(q): # the previous way: concepts containing every word of the request
  z=q.lower().split();return [i for i in x.ids if all(k in i.replace('-',' ') for k in z)][:8]
 T=S['test'];new=score(x,T,best);base=score(x,T,flat);prev=[int(any(i.endswith('/'+g) for i in old(q) for g in G)) for q,G in T];r=dict(tasks={k:len(v) for k,v in S.items()},weights=best,validation=dict(learned=sum(score(x,S['val'],best)),equal_weights=sum(score(x,S['val'],flat)),of=len(S['val'])),sealed_test=dict(learned=sum(new),equal_weights=sum(base),previous_word_match=sum(prev),of=len(T)),learned_vs_previous=gate.better(prev,new),learned_vs_equal=gate.better(base,new))
 ok=r['learned_vs_equal']['fixed']>=r['learned_vs_equal']['broke'] and r['learned_vs_equal']['p']<.05;r['learned_weights_adopted']=ok
 if not ok:r['weights']=flat
 r['misses']=[q for (q,_),v in zip(T,new if ok else base) if not v];(H/'retrieval.json').write_text(json.dumps(r,indent=1)+'\n');print(json.dumps(r,indent=1))
if __name__=='__main__':
 a=sys.argv[1:]
 if a==['--learn']:learn()
 else:n=int(a[a.index('-n')+1]) if '-n' in a else 8;print(pack(a[0],n))
