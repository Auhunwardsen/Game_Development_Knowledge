"""Round 10: round 9 copied the pair well on the movement it was shown and lost elsewhere (weaving 7%, spiral 7%, vehicle 4% worse). The pair can label any track, so the DATA changes:
three times the tracks, plus random smooth curves with and without position jitter, all answered by the pair. Two widths are compared, 96 and 128; both cost less than the pair.
Validation gets smooth curves too. Held out: all round 9 styles with fresh seeds, plus grappling (pulled hard toward a point, then coasting), which is new.
Same rule as round 9, set before running. Updates double from 64,000 until a doubling gains under 0.5% (at most 512,000); then pairs of seeds until two pairs in a row gain under 0.2%.
Usage: OPENBLAS_NUM_THREADS=1 python3 round10.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r9',H/'round9.py');r9=importlib.util.module_from_spec(s);s.loader.exec_module(r9)
m,g,q4,join,jitter,turning,K,F,T,D,pair,ratio=r9.m,r9.g,r9.q4,r9.join,r9.jitter,r9.turning,r9.K,r9.F,r9.T,r9.D,r9.pair,r9.ratio
def grappling(rng,n):
 """Held out: pulled toward an anchor at 25 to 45 m/s2, released near it, then slowed by drag."""
 x=np.zeros((n,2));v=rng.normal(0,2,(n,2));p=np.zeros((n,T,2));a=rng.uniform(-12,12,(n,2));on=rng.random(n)<.5;pull=rng.uniform(25,45,n)
 for t in range(T):
  d=a-x;l=np.linalg.norm(d,axis=1)+1e-9;off=on&(l<1.5);on[off]=False;new=~on&(rng.random(n)<.8/F);on[new]=True;a[new]=x[new]+rng.uniform(-12,12,(new.sum(),2))
  v=v*(1-1.5/F)+np.where(on,pull,0)[:,None]*d/l[:,None]/F;sp=np.linalg.norm(v,axis=1,keepdims=True);v*=np.minimum(1,14/np.maximum(sp,1e-9));x=x+v/F;p[:,t]=x
 return p
STYLES=dict(r9.STYLES,grappling=grappling)
def run(c):return q4.fit(c)
def label(q):
 o=[pair(tuple(a[i:i+100000] for a in q)) for i in range(0,len(q[0]),100000)];return q[0],np.concatenate(o).astype(np.float32),q[2]
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();j=jitter
 jit=join(q4.mix(34000,12000),g(turning,36000,10000),g(j(m.walk),38000,10000),g(j(turning),38100,10000),g(j(m.varied),38200,6000));more=join(q4.mix(534000,24000),g(turning,536000,20000),g(j(m.walk),538000,12000),g(j(turning),538100,20000),g(j(m.varied),538200,16000),g(m.smooth,539000,30000),g(j(m.smooth),539500,15000))
 D.update(pre=g(m.smooth,31000,4000,False),teacher=label(jit));D['wide']=label(join(jit,more));D['val']=join(q4.mix(35000,1500),g(turning,37000,1500),g(j(m.walk),39000,1200),g(j(turning),39100,1200),g(m.smooth,539900,1500),g(j(m.smooth),539950,800));v=D['val'];base=round(m.rmse(pair(v),v[1]),6);print('pair on validation',base,'samples',len(D['teacher'][0]),len(D['wide'][0]),round(time.time()-t0),flush=True);R=[];avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6);A={}
 with multiprocessing.Pool(2) as P:
  def go(cs):r=P.map(run,cs,1);R.extend(r);return r
  B={k:avg(go([(96,64000,k,s) for s in (0,1)])) for k in ('teacher','wide')};d=min(B,key=B.get);print(B,d,round(time.time()-t0),flush=True);A[64000]=B[d];U=128000;gain=None
  while U<=512000:
   A[U]=x=avg(go([(96,U,d,s) for s in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3);print(U,x,gain,round(time.time()-t0),flush=True)
   if gain<.5:break
   U*=2
  U=min(A,key=A.get);W128=avg(go([(128,U,d,s) for s in (0,1)]));h=128 if W128<A[U]*.998 else 96;print('width 128',W128,'use',h,round(time.time()-t0),flush=True);curve=[min(q[0]['best'] for q in R)];stall=0;b=0
  while stall<2 and b<4 and time.time()-t0<1500:go([(h,U,d,1900+b*2+i) for i in (0,1)]);curve.append(min(q[0]['best'] for q in R));stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best']);h=meta['config']['hidden'];res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,691000+1000*i,8000);N=m.predict(W,q[0],q[2]);G=pair(q);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),student=round(m.rmse(N,q[1]),5)),student_vs_pair_95ci=ratio(N,G,q[1]),student_vs_line_95ci=ratio(N,L,q[1]));print(k,res[k],flush=True)
 cost=lambda h:23*h+h*h+2*h;rep=dict(round=10,test_seed=691000,test_tracks_per_style=8000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),training_samples={k:len(D[k][0]) for k in ('teacher','wide')},validation_pair=base,data_choice=B,updates_curve=A,width_128=W128,seed_curve=curve,updates_plateau=gain<.5,seeds_plateau=stall==2,multiplications=dict(pair=2*cost(96),student=cost(h)),selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(x['student_vs_pair_95ci'][1]<1.005 for x in res.values()),wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R));(out/'model.json').write_text(json.dumps(dict(hidden=h,snapshots=K,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
