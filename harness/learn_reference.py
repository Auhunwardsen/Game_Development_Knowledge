#!/usr/bin/env python3
"""Train the reference finder on the checked example set: given a question whose source sentence is hidden, rank the right entry first among every entry.
Whole classes and pages stay on one side of the split. Settings and the word model learn from train and are chosen on validation; the test side is scored once per
data version, and harness/gate.py decides. Usage: learn_reference.py --write"""
import collections,hashlib,json,pathlib,re,sys
import numpy as np,scipy.sparse as sp
H=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H/'datasets')]
import gate,build
from context import words
def toks(s):return words(re.sub(r'(?<=[a-z0-9])(?=[A-Z])|[_.:/<>()]',' ',s))
class Space:
 def __init__(s,X):
  s.X=X;s.V={};s.F={}
  for f,g in (('name',lambda x:toks(x['answer'].split('.')[-1].split('::')[-1] if x['kind']!='section' else x['answer'])),('owner',lambda x:toks(x['answer'].split('.')[0].split('::')[0]+' '+pathlib.Path(x['path']).stem if x['kind']!='section' else x['path'])),('text',lambda x:toks(x['text']))):s.F[f]=[g(x) for x in X]
  for L in s.F.values():
   for t in L:
    for w in t:s.V.setdefault(w,len(s.V))
 def mat(s,f,k1,b):
  L=s.F[f];n=len(L);avg=sum(map(len,L))/n or 1;df=collections.Counter(w for t in L for w in set(t));r=[];c=[];v=[]
  for i,t in enumerate(L):
   for w,k in collections.Counter(t).items():r.append(s.V[w]);c.append(i);v.append(np.log(1+(n-df[w]+.5)/(df[w]+.5))*k*(k1+1)/(k+k1*(1-b+b*len(t)/avg)))
  return sp.csr_matrix((v,(r,c)),(len(s.V),n))
 def queries(s,Q):
  r=[];c=[];v=[]
  for i,q in enumerate(Q):
   for w,k in collections.Counter(toks(q)).items():
    if w in s.V:r.append(i);c.append(s.V[w]);v.append(min(k,2))
  return sp.csr_matrix((v,(r,c)),(len(Q),len(s.V)),dtype=float)
def translation(S,Q,ids,keep=6,least=3):
 """Which entry words tend to answer a question word, counted on training pairs only (normalized pointwise association)."""
 A=(S.queries(Q)>0).astype(float);n=len(Q);r=[];c=[]
 for i,j in enumerate(ids):
  for w in {*S.F['name'][j],*S.F['owner'][j]}:r.append(i);c.append(S.V[w])
 E=sp.csr_matrix((np.ones(len(r)),(r,c)),(n,len(S.V)));C=(A.T@E).tocoo();a=np.asarray(A.sum(0)).ravel();e=np.asarray(E.sum(0)).ravel();m=(C.data>=least)&(C.row!=C.col);x=C.data[m];R,K=C.row[m],C.col[m];pm=np.log(x*n/(a[R]*e[K]))/-np.log(x/n);o=pm>.15;R,K,pm=R[o],K[o],pm[o]
 T=collections.defaultdict(list)
 for q,w,p in zip(R,K,pm):T[q].append((p,w))
 r=[];c=[];v=[]
 for q,L in T.items():
  for p,w in sorted(L,reverse=True)[:keep]:r.append(q);c.append(w);v.append(p)
 return sp.csr_matrix((v,(r,c)),(len(S.V),len(S.V)))
def ranks(S,M,Q,gold,W,T=None,t=0.):
 q=S.queries(Q);q=q+t*(q>0).astype(float)@T if t else q;o=[];D=sum(W[f]*M[f] for f in M).tocsr()
 for i in range(0,len(Q),500):
  z=np.asarray((q[i:i+500]@D).todense());g=z[np.arange(len(z)),gold[i:i+500]][:,None];o+=list(((z>g).sum(1)+((z==g).sum(1)-1)/2+1).astype(float)*np.where(g[:,0]>0,1,1e9))
 return np.array(o)
def main(write):
 D=build.load();X=[dict(x,branch=b) for b,v in D.items() for x in v if x['kind']!='fact'];S=Space(X);sd=np.array([build.split(x) for x in X]);I={k:np.flatnonzero(sd==k) for k in ('train','val','test')};Q=lambda k:[X[i]['q'] for i in I[k]];hit=lambda r,n=8:(r<=n).astype(int)
 base=dict(w=dict(name=1.,owner=1.,text=1.),k1=1.2,b=.75,t=0.);cache={}
 def M(k1,b):
  if (k1,b) not in cache:cache[k1,b]={f:S.mat(f,k1,b) for f in S.F}
  return cache[k1,b]
 T=translation(S,Q('train'),I['train']);r0=np.random.default_rng(0);sub=r0.choice(I['train'],min(2000,len(I['train'])),False);qs=[X[i]['q'] for i in sub]
 # word weights and lengths learn on train without the word model, which has already seen those pairs; the word model's strength is chosen on validation
 sc=lambda c,Qq,g:(lambda r:(hit(r).mean()+(1/r).mean()))(ranks(S,M(c['k1'],c['b']),Qq,g,c['w'],T,c['t']));best=dict(base)
 for _ in range(2):
  for f in S.F:best=max((dict(best,w=dict(best['w'],**{f:v})) for v in (.25,.5,1.,1.5,2.,3.,4.)),key=lambda c:sc(c,qs,sub))
  best=max((dict(best,k1=k,b=b) for k in (.4,.8,1.2,1.8) for b in (.2,.5,.75)),key=lambda c:sc(c,qs,sub))
 cand=[base,best]+[dict(best,t=t) for t in (.1,.2,.35,.5,.8)];val=[sc(c,Q('val'),I['val']) for c in cand];pick=cand[int(np.argmax(val))]
 g=I['test'];old=ranks(S,M(base['k1'],base['b']),Q('test'),g,base['w']);new=ranks(S,M(pick['k1'],pick['b']),Q('test'),g,pick['w'],T,pick['t']);B=np.array([X[i]['branch'] for i in g]);c=gate.better(hit(old).tolist(),hit(new).tolist())
 # with thousands of tasks some answers will always move, so the rule is: clearly more fixed than broken overall, and no tree branch measurably worse
 worse=[b for b in D if gate.better(hit(new)[B==b].tolist(),hit(old)[B==b].tolist())['p']<.05/len(D)];ok=c['p']<.01 and not worse
 v=lambda r:dict(top1=round(float((r<=1).mean()),4),top8=round(float(hit(r).mean()),4),mean_reciprocal_rank=round(float((1/r).mean()),4));z=np.random.default_rng(1).permutation(g)
 rep=dict(entries=len(X),split={k:len(v) for k,v in I.items()},data=hashlib.sha256(''.join(sorted(x['id'] for x in X)).encode()).hexdigest()[:16],plain_search=v(old),learned=v(new),chance_top8=round(8/len(X),5),wrong_answers_control=v(ranks(S,M(pick['k1'],pick['b']),Q('test'),z,pick['w'],T,pick['t'])),settings=pick,fixed=c['fixed'],broke=c['broke'],p=float(f"{c['p']:.3g}"),branches_worse=worse,adopted=bool(ok),per_branch={b:dict(plain=round(float(hit(old)[B==b].mean()),3),learned=round(float(hit(new)[B==b].mean()),3),tested=int((B==b).sum())) for b in D})
 print(json.dumps(rep,indent=1))
 if write:
  (H/'reference_finder.json').write_text(json.dumps(rep,indent=1)+'\n') # the word model is rebuilt from the data if it is ever chosen
if __name__=='__main__':main('--write' in sys.argv)
