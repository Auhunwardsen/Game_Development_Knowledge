"""Round 13: rounds 11 and 12 beat the adopted pair on rough, turning movement and lost up to 5% on slow, smooth movement. Two levers, set before running:
1. DATA: 30,000 gentle tracks (random smooth curves slowed to 10 to 50% speed) are added to the round 12 training data. Inputs, width 128 and target stay.
2. A SWITCH: one small linear rule on the pair's own roughness numbers sends each case to the pair or to the new network, never to a mix, so the cost never exceeds the pair's plus six multiplications.
   The rule is fitted on fresh training-type tracks. How sure it must be before it leaves the pair is chosen on validation data, half of it gentle.
The switch is the candidate. The network alone is reported too, and may be adopted only by the same rule.
Rule, unchanged: no style more than 0.5% worse than the pair (upper 95% bound under 1.005), and for the switch at least one style better (upper bound under 1).
Held out: every round 12 style with new seeds, plus hopping, which no round has used. Updates double from 64,000 until a doubling gains under 0.5%; then pairs of seeds until two pairs in a row gain under 0.2%.
Usage: OPENBLAS_NUM_THREADS=1 python3 round13.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r12',H.parent/'0014/round12.py');r12=importlib.util.module_from_spec(s);s.loader.exec_module(r12);r=r12.r;m,g,q4,join,jitter,turning,D,r8=r.m,r.g,r.q4,r.join,r.jitter,r.turning,r.D,r.r8
def gentle(rng,n):return m.smooth(rng,n)*rng.uniform(.1,.5,(n,1,1))
def hopping(rng,n):
 """Held out: long jumps. In the air (0.4 to 0.8 s) direction and speed cannot change; on landing the runner loses half the speed and sets off in a new direction."""
 p=np.zeros((n,r.T,2));x=np.zeros((n,2));a=rng.uniform(0,6.28,n);v=rng.uniform(4,9,n);left=rng.uniform(0,.8,n);top=v.copy()
 for t in range(r.T):
  left-=1/r.F;land=left<=0;a=np.where(land,a+rng.normal(0,.7,n),a);v=np.where(land,.5*v,np.minimum(top,v+20/r.F));left=np.where(land,rng.uniform(.4,.8,n),left);x=x+np.stack([np.cos(a),np.sin(a)],1)*v[:,None]/r.F;p[:,t]=x
 return p
STYLES=dict(r12.STYLES,hopping=hopping)
def run(c):return r.run(c)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();j=jitter
 tr=join(q4.mix(34000,12000),g(turning,36000,10000),g(j(m.walk),38000,10000),g(j(turning),38100,10000),g(j(m.varied),38200,6000),q4.mix(534000,24000),g(turning,536000,20000),g(j(m.walk),538000,12000),g(j(turning),538100,20000),g(j(m.varied),538200,16000),g(m.smooth,539000,30000),g(j(m.smooth),539500,15000),g(gentle,540000,30000))
 wide=r.r10.label(tr);pre=g(m.smooth,31000,4000,False);v=join(q4.mix(35000,1500),g(turning,37000,1500),g(j(m.walk),39000,1200),g(j(turning),39100,1200),g(m.smooth,539900,1500),g(j(m.smooth),539950,800));vg=g(gentle,540900,3000)
 D.update(wide_plain=wide,wide_rough=r.rough(wide),pre_plain=pre,pre_rough=r.rough(pre),val_plain=v,val_rough=r.rough(v));base=round(m.rmse(r.pair(v),v[1]),6);print('pair',base,len(wide[0]),round(time.time()-t0),flush=True);R=[];avg=lambda q:round(float(np.mean([x[0]['best'] for x in q])),6);A={};U=64000;gain=None
 with multiprocessing.Pool(2) as P:
  def go(cs):q=P.map(run,cs,1);R.extend(q);return q
  while U<=256000 and time.time()-t0<1500:
   A[U]=x=avg(go([(128,U,'rough',q) for q in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3) if U//2 in A else None;print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   U*=2
  U=min(A,key=A.get);best=lambda:min(q[0]['best'] for q in R);curve=[best()];stall=b=0
  while stall<2 and b<6 and time.time()-t0<2300:go([(128,U,'rough',4900+b*2+i) for i in (0,1)]);curve.append(best());stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best']);net=lambda q:m.predict(W,r.rough(q)[0],q[2])
 f=join(q4.mix(541000,8000),g(turning,542000,5000),g(j(m.walk),543000,4000),g(j(turning),544000,4000),g(m.smooth,545000,4000),g(gentle,546000,8000));S=r8.fit(r8.feats(f),r.pair(f),net(f),f[1]);z=lambda q:r8.feats(q)@S
 def switch(q,c):return np.where((z(q)>c)[:,None],net(q),r.pair(q))
 grid=[-1,-.5,0,.5,1,1.5,2,3];ck={c:[round(m.rmse(switch(q,c),q[1])/m.rmse(r.pair(q),q[1]),5) for q in (v,vg)] for c in grid};ok=[c for c in grid if ck[c][1]<=1.0005] or [3];cut=min(ok,key=lambda c:ck[c][0]);print('switch',ck,'chosen',cut,flush=True);res={}
 for i,(k,fn) in enumerate(STYLES.items()):
  q=g(fn,1291000+1000*i,8000);N=net(q);G=r.pair(q);Q=switch(q,cut);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),student=round(m.rmse(N,q[1]),5),switch=round(m.rmse(Q,q[1]),5)),share_to_new_network=round(float((z(q)>cut).mean()),3),student_vs_pair_95ci=r.ratio(N,G,q[1]),switch_vs_pair_95ci=r.ratio(Q,G,q[1]),switch_vs_line_95ci=r.ratio(Q,L,q[1]));print(k,res[k],flush=True)
 cost=lambda n,h:n*h+h*h+2*h;up=lambda k:[x[k][1] for x in res.values()];rep=dict(round=13,inputs=r.NI,test_seed=1291000,test_tracks_per_style=8000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for q in R for p in q[0]['phases']),training_samples=len(wide[0]),validation_pair=base,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,switch=dict(inputs=['log line residual','log parabola residual','log cubic residual','speed m/s over 5','horizon s times 4','one'],weights=[round(float(x),6) for x in S],cut=cut,validation_ratio_mixed_and_gentle=ck),multiplications=dict(pair=2*cost(23,96),student=cost(r.NI,128)),selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,student_passes=max(up('student_vs_pair_95ci'))<1.005,adopt=max(up('switch_vs_pair_95ci'))<1.005 and min(up('switch_vs_pair_95ci'))<1,wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(q[0],separators=(',',':'))+'\n' for q in R));(out/'model.json').write_text(json.dumps(dict(hidden=128,snapshots=r.K,inputs=r.NI,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'student',rep['student_passes'],'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
