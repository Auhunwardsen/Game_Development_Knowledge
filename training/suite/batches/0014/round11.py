"""Round 11: rounds 9 and 10 copied the adopted pair of networks into one and lost on weaving, because one network cannot see how rough a track is while the pair's gate can.
So the INPUT changes: the student also receives the gate's three roughness numbers (what is left after fitting a line, a parabola and a cubic). Data, target and width stay as in round 10.
A control with the old inputs is trained with the same seeds and updates, so the inputs are the only difference.
Held out: every round 10 style with fresh seeds, plus wall sliding (run into a wall, then slide along it), which no round has used.
Rule, set before running and unchanged: the student replaces the pair only if no style is more than 0.5% worse (upper 95% bound under 1.005). All choices use validation data only.
Updates double from 64,000 until a doubling gains under 0.5% (at most 256,000); then pairs of seeds until two pairs in a row gain under 0.2%, within 50 minutes.
Usage: OPENBLAS_NUM_THREADS=1 python3 round11.py OUT_DIR"""
import ctypes,importlib.util,json,multiprocessing,pathlib,subprocess,sys,tempfile,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r10',H.parent/'0009/round10.py');r10=importlib.util.module_from_spec(s);s.loader.exec_module(r10)
r9,m,g,q4,join,jitter,turning,K,F,T,D,pair,ratio=r10.r9,r10.m,r10.g,r10.q4,r10.join,r10.jitter,r10.turning,r10.K,r10.F,r10.T,r10.D,r10.pair,r10.ratio;r8=r9.r8;OLDC=q4._c;OLDINIT=m.init
NI=3*(K-1)+2+3;so=pathlib.Path(tempfile.gettempdir())/f'gdk_fast_{NI}.so';subprocess.run(['gcc','-O3','-march=native','-fno-math-errno','-fassociative-math','-fno-signed-zeros','-fno-trapping-math',f'-DNI={NI}','-shared','-fPIC','-o',str(so),str(H.parent/'0006/fast.c'),'-lm'],check=True);NEWC=ctypes.CDLL(str(so))
NEWINIT=lambda rng,h:[w for a,b in ((NI,h),(h,h),(h,2)) for w in ((rng.normal(size=(a,b))*np.sqrt(2/a)*(.01 if b==2 else 1)).astype(np.float32),np.zeros(b,np.float32))]
def rough(q):
 o=[r8.feats(tuple(a[i:i+100000] for a in q))[:,:3] for i in range(0,len(q[0]),100000)];return np.concatenate([q[0],((np.concatenate(o)+4)/2).astype(np.float32)],1),q[1],q[2]
def wall_slide(rng,n):
 """Held out: walking toward a wall 2 to 8 m away; on contact the speed into the wall is lost at once and the runner slides along it, turning away at random moments."""
 a=rng.uniform(0,6.28,n);v=rng.uniform(3,7,n);d=rng.uniform(2,8,n);x=np.zeros((n,2));p=np.zeros((n,T,2))
 for t in range(T):
  k=rng.random(n)<.7/F;a=np.where(k,rng.uniform(0,6.28,n),a);u=np.stack([np.cos(a),np.sin(a)],1)*v[:,None];x=x+u/F;x[:,0]=np.minimum(x[:,0],d);p[:,t]=x
 return p
STYLES=dict(r10.STYLES,wall_slide=wall_slide)
def run(c):
 new=c[2]=='rough';q4._c,m.init=(NEWC,NEWINIT) if new else (OLDC,OLDINIT);old=dict(D);D.update({k:old[k+('_rough' if new else '_plain')] for k in ('pre','val')});D[c[2]]=old['wide_'+c[2]]
 try:return q4.fit(c)
 finally:D.clear();D.update(old)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();j=jitter
 tr=join(q4.mix(34000,12000),g(turning,36000,10000),g(j(m.walk),38000,10000),g(j(turning),38100,10000),g(j(m.varied),38200,6000),q4.mix(534000,24000),g(turning,536000,20000),g(j(m.walk),538000,12000),g(j(turning),538100,20000),g(j(m.varied),538200,16000),g(m.smooth,539000,30000),g(j(m.smooth),539500,15000))
 wide=r10.label(tr);pre=g(m.smooth,31000,4000,False);v=join(q4.mix(35000,1500),g(turning,37000,1500),g(j(m.walk),39000,1200),g(j(turning),39100,1200),g(m.smooth,539900,1500),g(j(m.smooth),539950,800))
 D.update(wide_plain=wide,wide_rough=rough(wide),pre_plain=pre,pre_rough=rough(pre),val_plain=v,val_rough=rough(v));base=round(m.rmse(pair(v),v[1]),6);print('pair on validation',base,'samples',len(wide[0]),round(time.time()-t0),flush=True);R=[];avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6);A={}
 with multiprocessing.Pool(2) as P:
  def go(cs):r=P.map(run,cs,1);R.extend(r);return r
  C={k:avg(go([(96,64000,k,s) for s in (0,1)])) for k in ('plain','rough')};print(C,round(time.time()-t0),flush=True);A[64000]=C['rough'];U=128000;gain=None
  while U<=256000 and time.time()-t0<1800:
   A[U]=x=avg(go([(96,U,'rough',s) for s in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3);print(U,x,gain,round(time.time()-t0),flush=True)
   if gain<.5:break
   U*=2
  U=min(A,key=A.get);best=lambda:min(q[0]['best'] for q in R if q[0]['config']['data']=='rough');curve=[best()];stall=0;b=0
  while stall<2 and b<5 and time.time()-t0<2700:go([(96,U,'rough',2900+b*2+i) for i in (0,1)]);curve.append(best());stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min((q for q in R if q[0]['config']['data']=='rough'),key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,791000+1000*i,8000);N=m.predict(W,rough(q)[0],q[2]);G=pair(q);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),student=round(m.rmse(N,q[1]),5)),student_vs_pair_95ci=ratio(N,G,q[1]),student_vs_line_95ci=ratio(N,L,q[1]));print(k,res[k],flush=True)
 rep=dict(round=11,inputs=NI,test_seed=791000,test_tracks_per_style=8000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),training_samples=len(wide[0]),validation_pair=base,input_choice=C,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(x['student_vs_pair_95ci'][1]<1.005 for x in res.values()),wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R));(out/'model.json').write_text(json.dumps(dict(hidden=96,snapshots=K,inputs=NI,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
