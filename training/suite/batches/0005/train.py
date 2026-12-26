"""Round 4: train until it stops improving, and show where the plateau is. Usage: OPENBLAS_NUM_THREADS=1 python3 train.py OUT_DIR
A: double the updates per run until a doubling gains under 0.5%, for two model sizes. B: amount of data. C: keep adding batches of 4 seeds until the best validation error
improves by less than 0.2% across 2 batches in a row. Choices use validation data only; test seeds and one style are fresh."""
import ctypes,importlib.util,json,multiprocessing,pathlib,pickle,subprocess,sys,tempfile,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r3',H.parent/'0004/train.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
F,T=m.F,m.T
_so=pathlib.Path(tempfile.gettempdir())/'gdk_fast_trainer.so';subprocess.run(['gcc','-O3','-march=native','-fno-math-errno','-fassociative-math','-fno-signed-zeros','-fno-trapping-math','-shared','-fPIC','-o',str(_so),str(H/'fast.c'),'-lm'],check=True);_c=ctypes.CDLL(str(_so))
def fast(W,D,steps,lr,anchor,seed):
 h=W[1].size;v=np.concatenate([w.ravel() for w in W]).astype(np.float32);X,Y,M=(np.ascontiguousarray(a,np.float32) for a in D);f=lambda a:a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
 _c.train(f(v),h,f(X),f(Y),f(M),len(X),ctypes.c_long(steps),ctypes.c_double(lr),ctypes.c_double(anchor),ctypes.c_uint64(seed));o=[];k=0
 for w in W:o.append(v[k:k+w.size].reshape(w.shape).copy());k+=w.size
 return o
def orbit(rng,n):
 """Held-out style: circling a target, with radius drift and sudden direction reversals. Never used in training."""
 p=np.zeros((n,T,2));th=rng.uniform(0,6.28,n);r=rng.uniform(2,9,n);sg=rng.choice([-1.,1.],n);sp=rng.uniform(3,7,n);v=sg*sp;c=rng.uniform(-20,20,(n,2))
 for t in range(T):
  f=rng.random(n)<.5/F;sg[f]*=-1;v+=np.clip(sg*sp-v,-30/F,30/F);r=np.clip(r+rng.normal(0,.03,n),1.5,10);th+=v/r/F;p[:,t]=c+np.stack([np.cos(th),np.sin(th)],1)*r[:,None]
 return p
g=lambda f,s,n,z=True:m.samples(np.random.default_rng(s),f(np.random.default_rng(s+1),n),z)
def mix(s,n):return tuple(np.concatenate(q) for q in zip(g(m.walk,s,2*n),g(m.drive,s+50,n),g(m.varied,s+90,n)))
D={}
def saved(c):
 """Keep every finished run on disk, so an interrupted session resumes instead of starting over."""
 f=pathlib.Path(tempfile.gettempdir())/'gdk_runs_0005';f.mkdir(exist_ok=True);f=f/('_'.join(map(str,c))+'.pkl')
 if f.exists():return pickle.loads(f.read_bytes())
 r=fit(c);f.write_bytes(pickle.dumps(r));return r
def fit(c):
 h,U,data,seed=c;rng=np.random.default_rng(seed*104729+h*31+U);W=m.init(rng,h);ph=[];prev=m.digest(W);st={}
 for name,ds,steps,lr,an in (('pretraining','pre',1000,3e-3,0),('fine_tuning',data,U,3e-3,0),('post_tuning',data,max(500,U//4),4e-4,1e-4)):
  W=fast(W,D[ds],steps,lr,an,int(rng.integers(1,2**62)));k=m.digest(W);st[name]=[w.copy() for w in W]
  ph.append(dict(phase=name,optimizer_updates=steps,input_checkpoint_sha256=prev,output_checkpoint_sha256=k,val_rmse_m=round(m.rmse(m.predict(W,*D['val'][::2]),D['val'][1]),6)));prev=k
 b=min(ph,key=lambda p:p['val_rmse_m']);return dict(config=dict(hidden=h,fine_updates=U,data=data,seed=seed),phases=ph,best=b['val_rmse_m'],best_phase=b['phase']),st[b['phase']]
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time()
 D.update(pre=g(m.smooth,31000,4000,False),small=mix(32000,500),medium=mix(33000,2000),large=mix(34000,12000),val=mix(35000,1500));R=[]
 def go(P,cs):
  r=P.map(saved,cs,1);R.extend(q[0] for q in r);return r
 avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6)
 with multiprocessing.Pool(2) as P:
  log=H/'curve_log.txt' # update and data curves finished before the first process was stopped; their run files were not kept
  if log.exists():
   L=[l.split() for l in log.read_text().splitlines() if l[:1].isdigit()];A={f'{a[0]}_{a[1]}':float(a[2]) for a in L};c=[l for l in log.read_text().splitlines() if l.startswith('chosen')][0];h,U=map(int,c.split()[1:3]);B=json.loads(c[c.index('{'):].replace("'",'"'));d=min(B,key=B.get)
  else:
    A={}
    for h in (48,96):
     U=8000;prev=None
     while U<=1024000:
      A[f'{h}_{U}']=x=avg(go(P,[(h,U,'large',s) for s in range(2)]));gain=None if prev is None else round((prev-x)/prev*100,3);print(h,U,x,gain,round(time.time()-t0),flush=True)
      if gain is not None and gain<.5:break
      prev=x;U*=2
    lo=min(A.values());h,U=min((k for k in A if A[k]<=lo*1.005),key=lambda k:int(k.split('_')[0])**2*int(k.split('_')[1])).split('_');h,U=int(h),int(U)
    B={d:avg(go(P,[(h,min(U,32000),d,s) for s in range(2)])) for d in ('small','medium','large')};d=min(B,key=B.get);print('chosen',h,U,B,flush=True)
  best=None;curve=[];stall=0;W=None
  for b in range(6):
   r=go(P,[(h,U,d,100+b*4+i) for i in range(4)]);x=min(r,key=lambda q:q[0]['best']);old=best[0]['best'] if best else None
   if best is None or x[0]['best']<old:best=x
   gain=None if old is None else round((old-best[0]['best'])/old*100,3);curve.append(dict(runs=(b+1)*4,best=best[0]['best'],gain_pct=gain));stall=stall+1 if gain is not None and gain<.2 else 0;print(curve[-1],round(time.time()-t0),flush=True)
   if stall==2:break
 meta,W=best;X,Y,M=D['large'];Z=lambda q:np.concatenate([q[0],q[0]*q[2][:,2:],np.ones((len(q[0]),1),np.float32)],1);z=Z((X,Y,M));C=np.linalg.solve(z.T@z+1e-2*np.eye(z.shape[1]),z.T@Y)
 def load(p):
  o=json.loads((H.parent/p/'model.json').read_text());k=o['hidden'];return [np.array(w,np.float32).reshape(q) for w,q in zip(o['weights'],((14,k),(k,),(k,k),(k,),(k,2),(2,)))]
 cur=load('0003/round2');r3=load('0004/round3')
 tests=dict(walk=g(m.walk,41000,4000),vehicle=g(m.drive,42000,4000),skate=g(m.skate,43000,4000),dash=g(m.dash,44000,4000),unseen_orbit=g(orbit,45000,4000));res={}
 for k,q in tests.items():
  P={'straight_line':m.lin(q[2]),'ridge':Z(q)@C,'current_model':m.predict(cur,*q[::2]),'round3_model':m.predict(r3,*q[::2]),'new_model':m.predict(W,*q[::2])}
  res[k]=dict(rmse_m={a:round(m.rmse(p,q[1]),5) for a,p in P.items()},new_vs_current_95ci=m.boot(W,None,q,P['current_model']),new_vs_line_95ci=m.boot(W,None,q,P['straight_line']),new_vs_ridge_95ci=m.boot(W,None,q,P['ridge']))
 rep=dict(round=4,runs_kept=len(R),runs_only_in_curve_log=2*(len(A)+len(B)) if log.exists() else 0,optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r['phases']),updates_curve=A,data_curve=B,seed_curve=curve,plateau_reached=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(v['new_vs_current_95ci'][1]<1.005 for v in res.values()) and any(v['new_vs_current_95ci'][1]<1 for v in res.values()),seconds=round(time.time()-t0))
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in R))
 q=tests['walk'];(out/'model.json').write_text(json.dumps(dict(hidden=meta['config']['hidden'],weights=[np.round(w.astype(float),6).ravel().tolist() for w in W],parity=[dict(x=[float(a) for a in q[0][i]],m=[float(a) for a in q[2][i]],y=[float(a) for a in m.predict(W,q[0][i:i+1],q[2][i:i+1])[0]]) for i in range(20)]),separators=(',',':'))+'\n');print(json.dumps(rep,indent=1))
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
