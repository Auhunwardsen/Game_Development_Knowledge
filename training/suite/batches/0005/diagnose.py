"""Where does the round 5 model lose on circling? Splits error by turn rate and by whether speed is changing."""
import importlib.util,json,pathlib,sys
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r5',H/'round5.py');r5=importlib.util.module_from_spec(s);s.loader.exec_module(r5);m,g=r5.m,r5.g
def load(p):
 o=json.loads((H.parent/p/'model.json').read_text());k=o['hidden'];return [np.array(w,np.float32).reshape(q) for w,q in zip(o['weights'],((14,k),(k,),(k,k),(k,),(k,2),(2,)))]
W={'current':load('0003/round2'),'round5':load('0005/round5')}
def feats(q):
 P=q[0][:,:8].reshape(-1,4,2);P=np.concatenate([np.zeros((len(P),1,2)),P],1);t=np.concatenate([np.zeros((len(P),1)),q[0][:,8:12]/5],1);V=-np.diff(P,axis=1)/np.diff(t,axis=1)[:,:,None];sp=np.linalg.norm(V,axis=2);an=np.arctan2(V[...,1],V[...,0]);d=(an[:,0]-an[:,3]+np.pi)%(2*np.pi)-np.pi;T=(t[:,3]+t[:,4]-t[:,1])/2;return abs(d/T),(sp[:,0]-sp[:,3])/T,sp[:,0]
out={}
for name,f in (('circling',r5.q4.orbit),('turning',r5.turning)):
 q=g(f,61000,4000);w,a,sp=feats(q);e={k:np.linalg.norm(p-q[1],axis=1)**2 for k,p in dict(line=m.lin(q[2]),**{k:m.predict(v,*q[::2]) for k,v in W.items()}).items()}
 for lab,k in (('steady speed, turn <1 rad/s',(abs(a)<8)&(w<1)),('steady speed, turn 1-2.5',(abs(a)<8)&(w>=1)&(w<2.5)),('steady speed, turn >2.5',(abs(a)<8)&(w>=2.5)),('braking hard',a<-8),('speeding up hard',a>8)):
  out[f'{name}: {lab}']=dict(share=round(float(k.mean()),3),**{n:round(float(np.sqrt(v[k].mean())),4) for n,v in e.items()})
(H/'round5/diagnosis.json').write_text(json.dumps(out,indent=1)+'\n')
for k,v in out.items():print(k,v)
# Is position jitter the cause? Same circling, with the random radius change scaled down.
F,T=r5.F,r5.T
def circle(j):
 def f(rng,n):
  p=np.zeros((n,T,2));th=rng.uniform(0,6.28,n);r=rng.uniform(2,9,n);sg=rng.choice([-1.,1.],n);sp=rng.uniform(3,7,n);v=sg*sp
  for t in range(T):
   k=rng.random(n)<.5/F;sg[k]*=-1;v+=np.clip(sg*sp-v,-30/F,30/F);r=np.clip(r+rng.normal(0,.03,n)*j,1.5,10);th+=v/r/F;p[:,t]=np.stack([np.cos(th),np.sin(th)],1)*r[:,None]
  return p
 return f
res={}
for j in (0,.1,.25,.5,1):
 q=g(circle(j),62000,4000);res[f'{j*3:.2g} cm per tick']={k:round(m.rmse(p,q[1]),4) for k,p in dict(line=m.lin(q[2]),**{k:m.predict(v,*q[::2]) for k,v in W.items()}).items()};print(j,res[f'{j*3:.2g} cm per tick'])
out['jitter_sweep']=res;(H/'round5/diagnosis.json').write_text(json.dumps(out,indent=1)+'\n')
