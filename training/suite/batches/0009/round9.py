"""Round 9: copy the adopted pair of networks and its gate (round 8) into one network. Earlier rounds reached the plateau for more updates and more seeds, so the TARGET changes:
the student learns from the gated pair's answer, from the true position, or from the middle of both. Inputs, width and training tracks stay as in round 7.
The target is chosen on validation data. Held out: every style of round 8 with fresh seeds, plus peeking (step out from cover, pause, step back), which no round has used.
Rule set before running: the student replaces the pair only if no style is more than 0.5% worse than the pair (upper 95% bound under 1.005). It costs half as much, so being equal is enough.
CPU limit 60 minutes: updates double from 32,000 to at most 256,000, then up to two more pairs of seeds. Usage: OPENBLAS_NUM_THREADS=1 python3 round9.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r8',H.parent/'0006/round8.py');r8=importlib.util.module_from_spec(s);s.loader.exec_module(r8)
r7,m,g,q4,join,jitter,turning,OLD,K,F,T=r8.r7,r8.m,r8.g,r8.q4,r8.join,r8.jitter,r8.turning,r8.OLD,r8.K,r8.F,r8.T;D=q4.D
E={k:r7.load(p) for k,p in dict(round5='0005/round5',round7='0006/round7').items()};GW=np.array(json.loads((H.parent/'0006/round8/report.json').read_text())['gate_weights'])
def pair(q):
 A=m.predict(E['round5'],q[0][:,OLD],q[2]);B=m.predict(E['round7'],q[0],q[2]);return A+(B-A)*r8.sig(r8.feats(q)@GW)[:,None]
def peeking(rng,n):
 """Held out: step sideways out of cover, wait a moment, step back; uneven waits."""
 x=np.zeros(n);v=np.zeros(n);out=np.zeros(n,bool);left=rng.uniform(.2,1.2,n);w=rng.uniform(.6,1.6,n);s=rng.uniform(3,6,n);h=rng.uniform(0,6.28,n);p=np.zeros((n,T,2))
 for t in range(T):
  left-=1/F;k=left<=0;out[k]=~out[k];left[k]=rng.uniform(.3,1.2,k.sum());d=np.where(out,w,0)-x;v+=np.clip(np.clip(d*10,-s,s)-v,-40/F,40/F);x+=v/F;p[:,t]=np.stack([np.cos(h),np.sin(h)],1)*x[:,None]
 return p
STYLES=dict(r8.STYLES,peeking=peeking)
def ratio(N,B,Y):
 a=((N-Y)**2).sum(1).reshape(6,-1).mean(0);c=((B-Y)**2).sum(1).reshape(6,-1).mean(0);r=np.random.default_rng(1);n=len(a);o=[]
 for _ in range(1000):j=r.integers(0,n,n);o.append(np.sqrt(a[j].mean()/c[j].mean()))
 return [round(float(x),4) for x in np.quantile(o,[.025,.975])]
def run(c):return q4.fit(c)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();tr=join(q4.mix(34000,12000),g(turning,36000,10000),g(jitter(m.walk),38000,10000),g(jitter(turning),38100,10000),g(jitter(m.varied),38200,6000));t=pair(tr).astype(np.float32)
 D.update(pre=g(m.smooth,31000,4000,False),truth=tr,half=(tr[0],(tr[1]+t)/2,tr[2]),teacher=(tr[0],t,tr[2]),val=join(q4.mix(35000,1500),g(turning,37000,1500),g(jitter(m.walk),39000,1200),g(jitter(turning),39100,1200)));v=D['val'];base=round(m.rmse(pair(v),v[1]),6);print('pair on validation',base,flush=True);R=[];avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6);A={}
 with multiprocessing.Pool(2) as P:
  def go(cs):r=P.map(run,cs,1);R.extend(r);return r
  B={k:avg(go([(96,32000,k,s) for s in (0,1)])) for k in ('truth','half','teacher')};d=min(B,key=B.get);print(B,d,round(time.time()-t0),flush=True);A[32000]=B[d];U=64000;gain=None
  while U<=256000:
   A[U]=x=avg(go([(96,U,d,s) for s in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3);print(U,x,gain,round(time.time()-t0),flush=True)
   if gain<.5:break
   U*=2
  U=min(A,key=A.get);curve=[min(q[0]['best'] for q in R)];stall=0
  for b in range(2):
   go([(96,U,d,900+b*2+i) for i in (0,1)]);curve.append(min(q[0]['best'] for q in R));stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,591000+1000*i,8000);N=m.predict(W,q[0],q[2]);G=pair(q);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),student=round(m.rmse(N,q[1]),5)),student_vs_pair_95ci=ratio(N,G,q[1]),student_vs_line_95ci=ratio(N,L,q[1]));print(k,res[k],flush=True)
 rep=dict(round=9,test_seed=591000,test_tracks_per_style=8000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),validation_pair=base,target_choice=B,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(x['student_vs_pair_95ci'][1]<1.005 for x in res.values()),wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R));(out/'model.json').write_text(json.dumps(dict(hidden=96,snapshots=K,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
