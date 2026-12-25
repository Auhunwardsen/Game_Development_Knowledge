"""Round 8: a gate between two experts. Round 7 fixed circling but lost weaving, so no single network was right for both clean and jittery positions.
Keep the clean-movement expert (round 5) and a jitter-trained expert (round 6 or 7) frozen and learn only a small gate that reads how rough the last eight snapshots are.
The gate sees no style names. It is fitted on training tracks; the expert pair is chosen on validation tracks. Two new held-out tests are added: a tightening spiral and strafing with position jitter.
Same adoption rule as before, set before running. The result was close on one style, so the whole test is repeated once with new seeds and more tracks; both must pass. Usage: OPENBLAS_NUM_THREADS=2 python3 round8.py OUT_DIR"""
import importlib.util,json,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r7',H/'round7.py');r7=importlib.util.module_from_spec(s);s.loader.exec_module(r7);m,g,q4,r6,join,jitter,turning,OLD,K,F,T=r7.m,r7.g,r7.q4,r7.r6,r7.join,r7.jitter,r7.turning,r7.OLD,r7.K,r7.F,r7.T
def spiral(rng,n):
 """Held out: running in a circle that steadily tightens or widens."""
 r=np.linspace(0,1,T)[None]*rng.uniform(-6,6,(n,1))+rng.uniform(7,10,(n,1));v=rng.uniform(3,8,(n,1));a=rng.uniform(0,6.28,(n,1))+rng.choice([-1,1],(n,1))*np.cumsum(v/r/F,1);return np.stack([np.cos(a)*r,np.sin(a)*r],2)
STYLES=dict(r7.STYLES,spiral=spiral,jittery_strafing=jitter(r6.strafe))
def feats(q):
 """Roughness of the track: what is left after fitting a line, a parabola and a cubic through the eight snapshots."""
 X=q[0];n=len(X);P=np.concatenate([np.zeros((n,1,2)),X[:,:2*(K-1)].reshape(n,K-1,2)],1);t=np.concatenate([np.zeros((n,1)),X[:,2*(K-1):3*(K-1)]/5],1);t=t/t[:,-1:];o=[]
 for d in (1,2,3):
  V=np.stack([t**k for k in range(d+1)],2);c=np.linalg.solve(np.einsum('nij,nik->njk',V,V),np.einsum('nij,nik->njk',V,P));o.append(np.log(np.sqrt(((P-V@c)**2).sum((1,2))/(2*(K-d-1)))+.003))
 return np.stack(o+[X[:,-1]*6/5,X[:,-2],np.ones(n)],1)
def sig(z):return 1/(1+np.exp(-np.clip(z,-30,30)))
def fit(Z,A,B,Y,steps=3000):
 w=np.zeros(Z.shape[1]);a=np.zeros_like(w);b=np.zeros_like(w);r=np.random.default_rng(5);mu,sd=Z.mean(0),Z.std(0);mu[-1],sd[-1]=0,1;Z=(Z-mu)/sd
 for k in range(1,steps+1):
  i=r.integers(0,len(Z),2048);p=sig(Z[i]@w);d=A[i]+(B[i]-A[i])*p[:,None]-Y[i];l=np.maximum(np.linalg.norm(d,axis=1),.1);G=Z[i].T@(((d*(B[i]-A[i])).sum(1)/l)*p*(1-p))/len(i);a=.9*a+.1*G;b=.999*b+.001*G*G;w-=.03*(1-k/steps)*(a/(1-.9**k))/(np.sqrt(b/(1-.999**k))+1e-9)
 v=w/sd;v[-1]-=(w*mu/sd).sum();return v
def main(out,seed=191000,n=4000):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();E={k:r7.load(p) for k,p in dict(current='0003/round2',round5='0005/round5',round6='0005/round6',round7='0006/round7').items()}
 pr=lambda k,q:m.predict(E[k],q[0] if k=='round7' else q[0][:,OLD],q[2])
 tr=join(q4.mix(134000,3000),g(turning,136000,2500),g(jitter(m.walk),138000,2500),g(jitter(turning),138100,2500),g(jitter(m.varied),138200,1500));va=join(q4.mix(35000,1500),g(turning,37000,1500),g(jitter(m.walk),39000,1200),g(jitter(turning),39100,1200));C={}
 for e in ('round6','round7'):
  w=fit(feats(tr),pr('round5',tr),pr(e,tr),tr[1]);A,B=pr('round5',va),pr(e,va);C[e]=(m.rmse(A+(B-A)*sig(feats(va)@w)[:,None],va[1]),w)
 e=min(C,key=lambda k:C[k][0]);w=C[e][1];val={k:round(m.rmse(pr(k,va),va[1]),5) for k in E};val.update({'gate_round5_'+k:round(v[0],5) for k,v in C.items()});print(val,'chosen',e,w.round(3),flush=True);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,seed+1000*i,n);A,B=pr('round5',q),pr(e,q);z=sig(feats(q)@w);N=A+(B-A)*z[:,None];P=dict(straight_line=m.lin(q[2]),**{n:pr(n,q) for n in E},gate=N)
  def ci(b,N=N,q=q):
   a=((N-q[1])**2).sum(1).reshape(6,-1).mean(0);c=((b-q[1])**2).sum(1).reshape(6,-1).mean(0);r=np.random.default_rng(1);n=len(a);o=[]
   for _ in range(1000):j=r.integers(0,n,n);o.append(np.sqrt(a[j].mean()/c[j].mean()))
   return [round(float(x),4) for x in np.quantile(o,[.025,.975])]
  res[k]=dict(rmse_m={n:round(m.rmse(p,q[1]),5) for n,p in P.items()},mean_gate=round(float(z.mean()),3),new_vs_current_95ci=ci(P['current']),new_vs_line_95ci=ci(P['straight_line']));print(k,res[k],flush=True)
 rep=dict(round=8,test_seed=seed,test_tracks_per_style=n,frozen_experts=['round5',e],gate_weights=[round(float(x),6) for x in w],gate_inputs=['log line residual','log parabola residual','log cubic residual','speed m/s over 5','horizon s times 4','one'],gate_updates=6000,validation_rmse_m=val,tests=res,adopt=all(v['new_vs_current_95ci'][1]<1.005 for v in res.values()) and any(v['new_vs_current_95ci'][1]<1 for v in res.values()),seconds=round(time.time()-t0))
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');print('adopt',rep['adopt'],rep['seconds'],'s')
if __name__=='__main__':[main(pathlib.Path(sys.argv[1])),main(pathlib.Path(sys.argv[1])/'confirm',391000,10000)]
