"""Round 15: the movement predictor is at its plateau, so the target changes. New question: how far off may this prediction be?
A small network gives a radius that should hold the true position 9 times out of 10. A game uses it to choose between trusting the prediction and waiting, to size server checks, and to decide when to correct.
The predictor is frozen (rounds 5, 7 and 13 with the round 14 switch). Its errors on training-type movement are the data; nothing here changes the prediction.
Inputs: the round 13 inputs, the roughness numbers, and how far the straight line, the pair and the round 13 network disagree.
Phases: pre-training fits the average log error on smooth movement; fine-tuning fits the 90% mark on mixed movement; post-tuning repeats that at a low rate and then shifts the result by one number so that validation holds 90%.
Baselines, all fitted on the same data and shifted the same way: one constant; a line on the log of the horizon; a linear rule on all inputs.
Rule, set before running: adopt only if the network's 90% score (pinball loss, meters) is no worse than the linear rule on every held-out style (upper 95% bound under 1.005), better on at least one (upper bound under 1), and its radius holds 80% or more on every style.
Held out: the round 14 styles with new seeds, and peeking (step out of cover, stop, step back), which no round has used.
Updates double from 16,000 until a doubling gains under 0.5% on validation; then pairs of seeds until two pairs in a row gain under 0.2%.
Usage: OPENBLAS_NUM_THREADS=1 python3 round15.py OUT_DIR"""
import hashlib,importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r14',H.parent/'0015/round14.py');r14=importlib.util.module_from_spec(s);s.loader.exec_module(r14);r,m,g,r8,j=r14.r,r14.m,r14.g,r14.r8,r14.j;q4,join=r.q4,r.join
TAU=.9;CUT=json.loads((H.parent/'0015/round14/report.json').read_text())['cut'];_M=json.loads((H.parent/'0015/round13/model.json').read_text());_h,_n=_M['hidden'],_M['inputs'];NET=[np.array(w,np.float32).reshape(q) for w,q in zip(_M['weights'],[(_n,_h),(_h,),(_h,_h),(_h,),(_h,2),(2,)])]
def peeking(rng,n):
 """Held out: step out of cover, stop, step back along the same line, wait, and again."""
 p=np.zeros((n,r.T,2));a=rng.uniform(0,6.28,n);d=np.stack([np.cos(a),np.sin(a)],1);w=rng.uniform(.8,2,n);top=rng.uniform(2.5,5,n);x=np.zeros(n);v=np.zeros(n);goal=w.copy();wait=rng.uniform(0,.5,n)
 for t in range(r.T):
  wait-=1/r.F;gap=goal-x;want=np.where(wait>0,0,np.sign(gap)*np.minimum(top,np.sqrt(2*25*np.abs(gap))));v+=np.clip(want-v,-30/r.F,30/r.F);x+=v/r.F;there=(np.abs(goal-x)<.05)&(wait<=0);goal=np.where(there,w-goal,goal);wait=np.where(there,rng.uniform(.15,1.,n),wait);p[:,t]=d*x[:,None]
 return p
STYLES=dict(r14.STYLES,peeking=peeking)
def prep(q):
 """Inputs and the length of the error the frozen predictor makes, in meters."""
 Z=r8.feats(q);R=r.rough(q)[0];pair=r.pair(q);new=m.predict(NET,R,q[2]);line=m.lin(q[2]);out=np.where((Z[:,2]>CUT)[:,None],new,pair);far=lambda a,b:np.log(np.hypot(*(a-b).T)+.002)
 X=np.concatenate([R,Z[:,:-1],np.stack([far(line,pair),far(new,pair),far(line,new)],1)],1).astype(np.float32);return X,np.log(np.hypot(*(out-q[1]).T)+1e-3).astype(np.float32)
def pin(y,p):
 """Pinball loss in meters for each case."""
 e=np.exp(y)-np.exp(p);return np.maximum(TAU*e,(TAU-1)*e)
def fwd(W,X):
 a=np.maximum(X@W[0]+W[1],0);b=np.maximum(a@W[2]+W[3],0);return a,b,(b@W[4]+W[5])[:,0]
def train(W,X,Y,steps,lr,rng,mean=False):
 A=[np.zeros_like(w) for w in W];B=[np.zeros_like(w) for w in W];n=len(X)
 for t in range(1,steps+1):
  i=rng.integers(0,n,256);x,y=X[i],Y[i];a,b,o=fwd(W,x);d=(np.clip(o-y,-1,1) if mean else np.where(y>o,-TAU,1-TAU)).astype(np.float32)[:,None]/256;db=(d@W[4].T)*(b>0);da=(db@W[2].T)*(a>0);G=[x.T@da,da.sum(0),a.T@db,db.sum(0),b.T@d,d.sum(0)];q=lr*(.5+.5*np.cos(np.pi*t/steps))+lr*.02
  for k in range(6):A[k]=.9*A[k]+.1*G[k];B[k]=.999*B[k]+.001*G[k]**2;W[k]=W[k]-(q/(1-.9**t))*A[k]/(np.sqrt(B[k]/(1-.999**t))+1e-8)
 return [w.astype(np.float32) for w in W]
digest=lambda W:hashlib.sha256(b''.join(w.astype(np.float32).tobytes() for w in W)).hexdigest()
shift=lambda y,p:float(np.quantile(y-p,TAU))
D={}
def run(c):
 h,U,seed=c;rng=np.random.default_rng(seed*7919+h*31+U);n=D['X'].shape[1];W=[rng.normal(0,np.sqrt(2/a),(a,b)).astype(np.float32) if b else np.zeros(a,np.float32) for a,b in ((n,h),(h,0),(h,h),(h,0),(h,1),(1,0))];ph=[];prev=digest(W);best=None
 for name,X,Y,steps,lr,mean in (('pretraining',D['PX'],D['PY'],4000,3e-3,True),('fine_tuning',D['X'],D['Y'],U,3e-3,False),('post_tuning',D['X'],D['Y'],max(2000,U//4),3e-4,False)):
  W=train(W,X,Y,steps,lr,rng,mean);p=fwd(W,D['VX'])[2];z=shift(D['VY'],p);v=float(pin(D['VY'],p+z).mean());k=digest(W);ph.append(dict(phase=name,optimizer_updates=steps,input_checkpoint_sha256=prev,output_checkpoint_sha256=k,val_pinball_m=round(v,6)));prev=k
  if best is None or v<best[0]:best=(v,name,[w.copy() for w in W],z)
 return dict(config=dict(hidden=h,fine_updates=U,seed=seed),phases=ph,best=round(best[0],6),best_phase=best[1]),best[2],best[3]
def ratio(a,b,tracks=6000,seed=5):
 """95% interval of the ratio of mean losses. Every track gives six cases, stored one round after the other; whole tracks are drawn."""
 A,B=(q.reshape(-1,tracks).mean(0) for q in (a,b));I=np.random.default_rng(seed).integers(0,tracks,(2000,tracks));k=A[I].mean(1)/B[I].mean(1);return [round(float(x),4) for x in np.quantile(k,[.025,.975])]
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();b=2100000 # seeds no round has used
 tr=join(q4.mix(b,12000),g(r.turning,b+2000,10000),g(j(m.walk),b+3000,10000),g(j(r.turning),b+4000,10000),g(j(m.varied),b+5000,8000),g(m.smooth,b+6000,8000),g(r14.r13.gentle,b+7000,8000),g(r14.carried,b+8000,8000));va=join(q4.mix(b+20000,2000),g(r.turning,b+22000,2000),g(j(m.walk),b+23000,1500),g(j(r.turning),b+24000,1500),g(m.smooth,b+26000,1500),g(r14.carried,b+28000,1500))
 X,Y=prep(tr);PX,PY=prep(g(m.smooth,b+40000,8000,False));VX,VY=prep(va);mu,sd=X.mean(0),X.std(0)+1e-6;n=lambda q:((q-mu)/sd).astype(np.float32);D.update(X=n(X),Y=Y,PX=n(PX),PY=PY,VX=n(VX),VY=VY);print('data',X.shape,len(VY),round(time.time()-t0),flush=True)
 lh=lambda q:np.stack([np.log(np.maximum(q[2][:,-1],1e-3)),np.ones(len(q[0]))],1)
 def quant(Z,Y):
  w=np.linalg.lstsq(Z,Y,rcond=None)[0]
  for _ in range(60):e=Y-Z@w;k=np.where(e>0,TAU,1-TAU)/np.maximum(np.abs(e),1e-3);w=np.linalg.solve(Z.T@(Z*k[:,None])+1e-6*np.eye(Z.shape[1]),Z.T@(k*Y))
  return w
 one=lambda q:np.c_[q,np.ones(len(q))].astype(float);wl=quant(one(D['X']),Y);wh=quant(lh(tr),Y);base=dict(constant=(lambda x,q:np.zeros(len(x))),horizon=(lambda x,q:lh(q)@wh),linear=(lambda x,q:one(x)@wl));Z={k:shift(VY,f(D['VX'],va)) for k,f in base.items()};bv={k:round(float(pin(VY,f(D['VX'],va)+Z[k]).mean()),6) for k,f in base.items()};print('baselines',bv,flush=True)
 R=[];A={};U=16000;gain=None;avg=lambda q:round(float(np.mean([x[0]['best'] for x in q])),6)
 with multiprocessing.Pool(2) as P:
  def go(cs):q=P.map(run,cs,1);R.extend(q);return q
  while U<=512000 and time.time()-t0<1500:
   A[U]=x=avg(go([(48,U,q) for q in (0,1)]));gain=round((A[U//2]-x)/A[U//2]*100,3) if U//2 in A else None;print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   U*=2
  U=min(A,key=A.get);best=lambda:min(q[0]['best'] for q in R);curve=[best()];stall=k=0
  while stall<2 and k<6 and time.time()-t0<2400:go([(48,U,100+k*2+i) for i in (0,1)]);curve.append(best());stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;k+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W,z=min(R,key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,2300000+1000*i,6000);x,y=prep(q);x=n(x);P={a:f(x,q)+Z[a] for a,f in base.items()};P['network']=fwd(W,x)[2]+z;L={a:pin(y,p) for a,p in P.items()};res[k]=dict(pinball_m={a:round(float(v.mean()),5) for a,v in L.items()},holds={a:round(float((y<=p).mean()),3) for a,p in P.items()},mean_radius_m=round(float(np.exp(P['network']).mean()),3),network_vs_linear_95ci=ratio(L['network'],L['linear']),network_vs_horizon_95ci=ratio(L['network'],L['horizon']));print(k,res[k],flush=True)
 up=[v['network_vs_linear_95ci'][1] for v in res.values()];hold=[v['holds']['network'] for v in res.values()];rep=dict(round=15,question='radius that holds the true position 9 times out of 10',frozen=['rounds 5, 7 and 13 with the round 14 switch'],inputs=X.shape[1],training_samples=len(Y),test_seed=2300000,test_tracks_per_style=6000,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for q in R for p in q[0]['phases']),validation_baselines=bv,updates_curve=A,seed_curve=curve,updates_plateau=gain is not None and gain<.5,seeds_plateau=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_pinball_m=meta['best'],shift=round(z,5),sha256=digest(W)),tests=res,worst_upper_bound=max(up),lowest_share_held=min(hold),adopt=max(up)<1.005 and min(up)<1 and min(hold)>=.8,wall_seconds=round(time.time()-t0),processes=2)
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(q[0],separators=(',',':'))+'\n' for q in R));(out/'model.json').write_text(json.dumps(dict(hidden=48,inputs=X.shape[1],tau=TAU,shift=round(z,6),mean=[round(float(v),6) for v in mu],std=[round(float(v),6) for v in sd],weights=[np.round(w.astype(float),6).ravel().tolist() for w in W]),separators=(',',':'))+'\n');print('adopt',rep['adopt'],'worst',max(up),'holds',min(hold),'plateau',rep['updates_plateau'],rep['seeds_plateau'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
