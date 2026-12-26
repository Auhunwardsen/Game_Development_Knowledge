"""Round 12: the roughness inputs of round 11 fixed weaving and beat the pair on validation, but five smooth styles were still 0.4 to 5% worse. The lever is now WIDTH: 128 instead of 96, which still needs fewer multiplications than the pair.
Data, inputs and target as in round 11. Test seeds are new, and rope swinging is a new held-out style. Same rule: no style more than 0.5% worse than the pair.
Usage: OPENBLAS_NUM_THREADS=1 python3 round12.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r11',H/'round11.py');r=importlib.util.module_from_spec(s);s.loader.exec_module(r);m,g,q4,join,jitter,turning,D=r.m,r.g,r.q4,r.join,r.jitter,r.turning,r.D
def swinging(rng,n):
 """Held out: seen from above, a character on a rope swings back and forth along one direction that slowly turns."""
 t=np.arange(r.T)/r.F;w=np.sqrt(9.81/rng.uniform(3,9,(n,1)));a=rng.uniform(1.5,4,(n,1));p=rng.uniform(0,6.28,(n,1));h=rng.uniform(0,6.28,(n,1))+rng.uniform(-.2,.2,(n,1))*t;x=a*np.sin(w*t+p);return np.stack([np.cos(h)*x,np.sin(h)*x],2)
STYLES=dict(r.STYLES,swinging=swinging)
def run(c):return r.run(c)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();j=jitter
 tr=join(q4.mix(34000,12000),g(turning,36000,10000),g(j(m.walk),38000,10000),g(j(turning),38100,10000),g(j(m.varied),38200,6000),q4.mix(534000,24000),g(turning,536000,20000),g(j(m.walk),538000,12000),g(j(turning),538100,20000),g(j(m.varied),538200,16000),g(m.smooth,539000,30000),g(j(m.smooth),539500,15000))
 wide=r.r10.label(tr);pre=g(m.smooth,31000,4000,False);v=join(q4.mix(35000,1500),g(turning,37000,1500),g(j(m.walk),39000,1200),g(j(turning),39100,1200),g(m.smooth,539900,1500),g(j(m.smooth),539950,800))
 D.update(wide_plain=wide,wide_rough=r.rough(wide),pre_plain=pre,pre_rough=r.rough(pre),val_plain=v,val_rough=r.rough(v));base=round(m.rmse(r.pair(v),v[1]),6);R=[];avg=lambda q:round(float(np.mean([x[0]['best'] for x in q])),6);A={};U=64000;gain=None
 with multiprocessing.Pool(2) as P:
  def go(cs):q=P.map(run,cs,1);R.extend(q);return q
  while U<=256000 and time.time()-t0<1000:
   A[U]=x=avg(go([(128,U,'rough',s) for s in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3) if U//2 in A else None;print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   U*=2
  U=min(A,key=A.get);best=lambda:min(q[0]['best'] for q in R);curve=[best()];stall=b=0
  while stall<2 and b<4 and time.time()-t0<1100:go([(128,U,'rough',3900+b*2+i) for i in (0,1)]);curve.append(best());stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,891000+1000*i,8000);N=m.predict(W,r.rough(q)[0],q[2]);G=r.pair(q);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),student=round(m.rmse(N,q[1]),5)),student_vs_pair_95ci=r.ratio(N,G,q[1]),student_vs_line_95ci=r.ratio(N,L,q[1]));print(k,res[k],flush=True)
 cost=lambda n,h:n*h+h*h+2*h;rep=dict(round=12,inputs=r.NI,test_seed=891000,test_tracks_per_style=8000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for q in R for p in q[0]['phases']),training_samples=len(wide[0]),validation_pair=base,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,multiplications=dict(pair=2*cost(23,96),student=cost(r.NI,128)),selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(x['student_vs_pair_95ci'][1]<1.005 for x in res.values()),wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(q[0],separators=(',',':'))+'\n' for q in R));(out/'model.json').write_text(json.dumps(dict(hidden=128,snapshots=r.K,inputs=r.NI,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
