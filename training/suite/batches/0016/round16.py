"""Round 16: round 15 was refused. Its radius was better on 12 of 17 styles and worse on dashes, weaving, skating, wandering and peeking, where movement is outside what it had seen.
Two levers, set before running:
1. DATA: walking, turning and varied tracks blown up 1 to 3 times in space, so the network sees faster and rougher movement than before. No held-out style is used.
2. HINDSIGHT: for each older snapshot, how wrong a straight line would have been about the next one. The radius is learned as a multiple of that size, grown with the square of the horizon, not as plain meters.
The linear rule and both simple rules get the same data, and the linear rule the same inputs and the same scaling. Phases, sizes, plateau rules and the rule for adoption are those of round 15.
Held out: all round 15 styles with new seeds, and zipline (hang, speed up along a line, drop off), which no round has used. This is the second look at the style list of round 15.
Usage: OPENBLAS_NUM_THREADS=1 python3 round16.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r15',H/'round15.py');R=importlib.util.module_from_spec(s);s.loader.exec_module(R);r,m,g,r14,q4,join,j=R.r,R.m,R.g,R.r14,R.q4,R.join,R.j
def big(f):return lambda rng,n:(lambda p:(p-p[:,:1])*rng.uniform(1,3,(n,1,1)))(f(rng,n))
def zipline(rng,n):
 """Held out: hang still, speed up along a line to 6 to 12 m/s, drop off at the end and stop within a few steps."""
 t=np.arange(r.T)/r.F;a=rng.uniform(0,6.28,(n,1));go=rng.uniform(.3,1.5,(n,1));top=rng.uniform(6,12,(n,1));acc=rng.uniform(3,8,(n,1));end=go+rng.uniform(1.5,3.5,(n,1));v=np.clip((t-go)*acc,0,top);ve=np.minimum((end-go)*acc,top);v=np.where(t>end,np.maximum(0,ve-(t-end)*25),v);x=np.cumsum(v,1)/r.F;return np.stack([np.cos(a)*x,np.sin(a)*x],2)
STYLES=dict(R.STYLES,zipline=zipline)
def hind(q):
 """Log size of past surprises, carried to this horizon."""
 X=q[0];n=len(X);K=8;P=np.concatenate([np.zeros((n,1,2)),X[:,:14].reshape(n,7,2)],1);t=np.concatenate([np.zeros((n,1)),X[:,14:21]/5],1);dt=np.diff(t,axis=1);v=(P[:,:-1]-P[:,1:])/dt[:,:,None];e=np.hypot(*np.moveaxis(P[:,:6]-(P[:,1:7]+v[:,1:7]*dt[:,:6,None]),2,0));A=e/(dt[:,:6]*(dt[:,:6]+dt[:,1:7])/2) # as an acceleration
 h=q[2][:,-1];f=lambda a:np.log(a*h*(h+.05)/2+.004);return f(np.sqrt((A**2).mean(1))),f(A[:,0]),f(A.max(1))
def prep(q):
 X,Y=R.prep(q);a,b,c=hind(q);return np.concatenate([X,np.stack([a,b,c],1)],1).astype(np.float32),(Y-a).astype(np.float32),a
def run(c):return R.run(c)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();b=2500000;T3=R.r.turning
 tr=join(q4.mix(b,10000),g(T3,b+2000,8000),g(j(m.walk),b+3000,8000),g(j(T3),b+4000,8000),g(j(m.varied),b+5000,8000),g(m.smooth,b+6000,6000),g(r14.r13.gentle,b+7000,6000),g(r14.carried,b+8000,6000),g(big(m.walk),b+9000,10000),g(big(T3),b+10000,10000),g(big(m.varied),b+11000,10000),g(j(big(T3)),b+12000,8000))
 va=join(q4.mix(b+20000,1500),g(T3,b+22000,1500),g(j(m.walk),b+23000,1500),g(j(T3),b+24000,1500),g(m.smooth,b+26000,1500),g(r14.carried,b+28000,1500),g(big(m.walk),b+29000,1500),g(big(T3),b+30000,1500),g(j(big(m.varied)),b+31000,1500))
 X,Y,Sx=prep(tr);PX,PY,_=prep(g(m.smooth,b+40000,8000,False));VX,VY,VS=prep(va);mu,sd=X.mean(0),X.std(0)+1e-6;n=lambda q:np.clip((q-mu)/sd,-6,6).astype(np.float32);D=R.D
 # the loss counts meters, so every case is weighted by its own size inside the training step through a plain copy: larger cases are drawn more often
 w=np.exp(Sx);w=w/w.mean();pick=np.random.default_rng(16).choice(len(Y),len(Y),p=np.minimum(w,6)/np.minimum(w,6).sum());D.update(X=n(X)[pick],Y=Y[pick],PX=n(PX),PY=PY,VX=n(VX),VY=VY)
 real=R.pin;R.pin=lambda y,p:real(y+VS,p+VS) if len(y)==len(VS) else real(y,p) # validation in meters
 print('data',X.shape,len(VY),round(time.time()-t0),flush=True);lh=lambda q:np.stack([np.log(np.maximum(q[2][:,-1],1e-3)),np.ones(len(q[0]))],1);one=lambda q:np.c_[q,np.ones(len(q))].astype(float);TAU=R.TAU
 def quant(Z,Y):
  w=np.linalg.lstsq(Z,Y,rcond=None)[0]
  for _ in range(60):e=Y-Z@w;k=np.where(e>0,TAU,1-TAU)/np.maximum(np.abs(e),1e-3);w=np.linalg.solve(Z.T@(Z*k[:,None])+1e-6*np.eye(Z.shape[1]),Z.T@(k*Y))
  return w
 wl=quant(one(D['X']),D['Y']);wh=quant(lh(tr),Y+Sx);base=dict(horizon=lambda x,q,a:lh(q)@wh,hindsight=lambda x,q,a:a,linear=lambda x,q,a:one(x)@wl+a);Z={k:R.shift(VY+VS,f(D['VX'],va,VS)) for k,f in base.items()};bv={k:round(float(real(VY+VS,f(D['VX'],va,VS)+Z[k]).mean()),6) for k,f in base.items()};print('baselines',bv,flush=True)
 Q=[];A={};U=32000;gain=None;avg=lambda q:round(float(np.mean([x[0]['best'] for x in q])),6)
 with multiprocessing.get_context('fork').Pool(2) as P:
  def go(cs):q=P.map(run,cs,1);Q.extend(q);return q
  while U<=256000 and time.time()-t0<900:
   A[U]=x=avg(go([(48,U,q) for q in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3) if U//2 in A else None;print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   U*=2
  U=min(A,key=A.get);best=lambda:min(q[0]['best'] for q in Q);curve=[best()];stall=k=0
  while stall<2 and k<5 and time.time()-t0<1500:go([(48,U,100+k*2+i) for i in (0,1)]);curve.append(best());stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;k+=1;print(curve[-1],round(time.time()-t0),flush=True)
 R.pin=real;meta,W,z=min(Q,key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,2700000+1000*i,6000);x,y,a=prep(q);x=n(x);y=y+a;P={c:f(x,q,a)+Z[c] for c,f in base.items()};P['network']=R.fwd(W,x)[2]+z+a;L={c:real(y,p) for c,p in P.items()};res[k]=dict(pinball_m={c:round(float(v.mean()),5) for c,v in L.items()},holds={c:round(float((y<=p).mean()),3) for c,p in P.items()},mean_radius_m=round(float(np.exp(P['network']).mean()),3),network_vs_linear_95ci=R.ratio(L['network'],L['linear']),linear_vs_horizon_95ci=R.ratio(L['linear'],L['horizon']),network_vs_horizon_95ci=R.ratio(L['network'],L['horizon']));print(k,res[k]['pinball_m'],res[k]['holds'],res[k]['network_vs_linear_95ci'],flush=True)
 up=[v['network_vs_linear_95ci'][1] for v in res.values()];hold=[v['holds']['network'] for v in res.values()];rep=dict(round=16,question='radius that holds the true position 9 times out of 10',frozen=['rounds 5, 7 and 13 with the round 14 switch'],inputs=X.shape[1],training_samples=len(Y),test_seed=2700000,test_tracks_per_style=6000,runs=len(Q),optimizer_updates=sum(p['optimizer_updates'] for q in Q for p in q[0]['phases']),validation_baselines=bv,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_pinball_m=meta['best'],shift=round(z,5),sha256=R.digest(W)),tests=res,worst_upper_bound=max(up),lowest_share_held=min(hold),adopt=max(up)<1.005 and min(up)<1 and min(hold)>=.8,wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(q[0],separators=(',',':'))+'\n' for q in Q));(out/'model.json').write_text(json.dumps(dict(hidden=48,inputs=X.shape[1],tau=TAU,shift=round(z,6),mean=[round(float(v),6) for v in mu],std=[round(float(v),6) for v in sd],weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'worst',max(up),'holds',min(hold),'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
