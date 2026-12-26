"""Three-phase training of a small remote-player movement predictor for multiplayer games (dead reckoning).
Original simulated movement only; no downloads. Usage: OPENBLAS_NUM_THREADS=1 python3 train.py OUT_DIR ROUND RUNS
Round 1 fine-tunes on walking and tests on unseen vehicles. Round 2 (batch 0003) retrains on walking + vehicles after that test failed,
uses new test seeds and a new unseen style (skating), and replaces hard-example post-tuning with low-rate polishing.
Input: last 5 snapshots (20 Hz with jitter, loss and rounding) and a horizon of 50-250 ms. Output: a correction to linear extrapolation."""
import hashlib,itertools,json,multiprocessing,pathlib,sys,time
import numpy as np
K=5;F=120;T=4*F
def walk(rng,n):
 """On-foot controller: acceleration-limited velocity toward changing input directions, including stops and reversals."""
 p=np.zeros((n,T,2));v=np.zeros((n,2));want=np.zeros((n,2));x=np.zeros((n,2))
 for t in range(T):
  c=rng.random(n)<(1.6/F if t else 1);a=rng.uniform(0,2*np.pi,n);s=rng.choice([0,3,6],n,p=[.2,.25,.55]);new=np.stack([np.cos(a),np.sin(a)],1)*s[:,None]
  rev=rng.random(n)<.25;new[rev]=-want[rev];want[c]=new[c];d=want-v;l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;v=v+d/l*np.minimum(l,32/F);x=x+v/F;p[:,t]=x
 return p
def smooth(rng,n):
 """Broad pretraining data: random smooth accelerations."""
 p=np.zeros((n,T,2));v=rng.normal(0,4,(n,2));a=np.zeros((n,2));x=np.zeros((n,2));s=rng.uniform(3,25,(n,1))
 for t in range(T):a+=-a*2/F+s*2/np.sqrt(F)*rng.normal(size=(n,2));v=v*(1-.4/F)+a/F;x=x+v/F;p[:,t]=x
 return p
def drive(rng,n):
 """Held-out style never used in training: car-like steering up to 20 m/s."""
 p=np.zeros((n,T,2));h=rng.uniform(0,6.28,n);v=rng.uniform(2,18,n);st=np.zeros(n);g=np.zeros(n);th=np.zeros(n);x=np.zeros((n,2))
 for t in range(T):
  c=rng.random(n)<1/F;g[c]=rng.uniform(-.5,.5,c.sum());c=rng.random(n)<.7/F;th[c]=rng.uniform(-9,5,c.sum())
  st+=np.clip(g-st,-1.5/F,1.5/F);v=np.clip(v+th/F,0,20);h+=v/2.6*np.tan(st)/F*np.minimum(1,8/np.maximum(v*v/2.6*np.abs(np.tan(st)),1e-6));x=x+np.stack([np.cos(h),np.sin(h)],1)*v[:,None]/F;p[:,t]=x
 return p
def skate(rng,n):
 """Round 2 held-out style: low-friction gliding, never used in training."""
 p=np.zeros((n,T,2));v=np.zeros((n,2));w=np.zeros((n,2));x=np.zeros((n,2))
 for t in range(T):
  c=rng.random(n)<(1/F if t else 1);a=rng.uniform(0,2*np.pi,n);w[c]=(np.stack([np.cos(a),np.sin(a)],1)*rng.uniform(0,10,(n,1)))[c];d=w-v;l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;v=v+d/l*np.minimum(l,9/F);x=x+v/F;p[:,t]=x
 return p
def dash(rng,n):
 """Round 3 held-out style: stop-start bursts at 14 m/s, never used in training."""
 p=np.zeros((n,T,2));a=rng.uniform(0,6.28,n);left=np.zeros(n);x=np.zeros((n,2));v=np.zeros((n,2))
 for t in range(T):
  s=(left<=0)&(rng.random(n)<1.5/F);left[s]=rng.uniform(.15,.35,s.sum());a[s]+=rng.normal(0,1.2,s.sum());sp=np.where(left>0,14,2.);d=np.stack([np.cos(a),np.sin(a)],1)*sp[:,None]-v;l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;v=v+d/l*np.minimum(l,120/F);x=x+v/F;left-=1/F;p[:,t]=x
 return p
def varied(rng,n):
 """Domain randomization: each track gets its own top speed, acceleration, turn rate and direction-change habits."""
 p=np.zeros((n,T,2));v=np.zeros((n,2));w=np.zeros((n,2));x=np.zeros((n,2));top=rng.uniform(2,16,n);acc=np.exp(rng.uniform(np.log(5),np.log(60),n))[:,None];rate=rng.uniform(.3,2.5,n);spread=rng.uniform(.3,3.1,n);h=rng.uniform(0,6.28,n)
 for t in range(T):
  c=rng.random(n)<(rate/F if t else 1);h[c]+=(rng.uniform(-1,1,n)*spread)[c];s=top*rng.uniform(0,1,n)**.5;w[c]=(np.stack([np.cos(h),np.sin(h)],1)*s[:,None])[c];d=w-v;l=np.linalg.norm(d,axis=1,keepdims=True)+1e-9;v=v+d/l*np.minimum(l,acc/F);x=x+v/F;p[:,t]=x
 return p
def samples(rng,p,noise,per=6):
 n=len(p);X=[];Y=[];M=[]
 for _ in range(per):
  end=rng.integers(int(1.5*F),T-32,n);gap=np.full((n,K-1),6.)
  if noise:gap=6+rng.integers(-1,2,(n,K-1))+6*(rng.random((n,K-1))<.05)
  back=np.concatenate([np.zeros((n,1)),np.cumsum(gap,1)],1).astype(int);i=np.arange(n)[:,None];s=p[i,end[:,None]-back]
  if noise:s=np.round((s+rng.normal(0,.004,s.shape))*100)/100
  h=rng.integers(6,31,n);y=p[np.arange(n),end+h]-s[:,0];r=s-s[:,:1];age=back/F;H=h/F;V=-r[:,1]/age[:,1:2]
  l=np.linalg.norm(V,axis=1);a=np.where(l>.2,np.arctan2(V[:,1],V[:,0]),0);R=np.stack([np.stack([np.cos(a),np.sin(a)],1),np.stack([-np.sin(a),np.cos(a)],1)],1)
  r=np.einsum('nij,nkj->nki',R,r);y=np.einsum('nij,nj->ni',R,y);X.append(np.concatenate([r[:,1:].reshape(n,-1),age[:,1:]*5,H[:,None]*4,l[:,None]/6],1));Y.append(y);M.append(np.concatenate([np.einsum('nij,nj->ni',R,V),H[:,None]],1))
 return tuple(np.concatenate(q).astype(np.float32) for q in (X,Y,M))
def lin(M,d=1.):return M[:,:2]*M[:,2:]*d
def init(rng,h):return [w for a,b in ((14,h),(h,h),(h,2)) for w in ((rng.normal(size=(a,b))*np.sqrt(2/a)*(.01 if b==2 else 1)).astype(np.float32),np.zeros(b,np.float32))]
def fwd(W,X):
 a=[X]
 for i in (0,2):a.append(np.maximum(a[-1]@W[i]+W[i+1],0))
 return a,a[-1]@W[4]+W[5]
def predict(W,X,M):return lin(M)+fwd(W,X)[1]*M[:,2:]*6
def rmse(p,Y):return float(np.sqrt(((p-Y)**2).sum(1).mean()))
def fit(W,D,rng,steps,lr,anchor=0.,hard=False):
 X,Y,M=D;W0=[w.copy() for w in W];m=[np.zeros_like(w) for w in W];s=[np.zeros_like(w) for w in W];log=[]
 pr=None
 if hard:e=np.linalg.norm(lin(M)-Y,axis=1);pr=.5/len(X)+.5*e/e.sum();pr=np.cumsum(pr/pr.sum())
 for t in range(1,steps+1):
  i=rng.integers(0,len(X),256) if pr is None else np.minimum(np.searchsorted(pr,rng.random(256)),len(X)-1);a,o=fwd(W,X[i]);q=M[i,2:]*6;d=lin(M[i])+o*q-Y[i]
  l=np.linalg.norm(d,axis=1,keepdims=True);g=d/np.maximum(l,.1)*q/256;G=[None]*6
  for k in (4,2,0):
   G[k]=a[k//2].T@g;G[k+1]=g.sum(0)
   if k:g=(g@W[k].T)*(a[k//2]>0)
  r=lr*.5*(1+np.cos(np.pi*t/steps))
  for k in range(6):
   z=G[k]+anchor*(W[k]-W0[k]);m[k]=.9*m[k]+.1*z;s[k]=.999*s[k]+.001*z*z;W[k]=W[k]-(r*(m[k]/(1-.9**t))/(np.sqrt(s[k]/(1-.999**t))+1e-8)).astype(np.float32)
  if t%200==0:log.append([t,float(l.mean())])
 return W,log
DATA=None;ROUND=1
def data():
 g=lambda f,s,n,z:samples(np.random.default_rng(s),f(np.random.default_rng(s+1),n),z)
 if ROUND==3:
  mix=lambda s,n:tuple(np.concatenate(q) for q in zip(g(walk,s,n,True),g(drive,s+50,n,True),g(varied,s+90,n,True)))
  return dict(pre=g(smooth,1000,6000,False),fine=mix(22000,4000),val=mix(23000,1000),test_walk=g(walk,24000,3000,True),test_vehicle=g(drive,25000,3000,True),test_skate=g(skate,26000,3000,True),test_unseen_dash=g(dash,27000,3000,True))
 if ROUND==2:
  mix=lambda s,n:tuple(np.concatenate(q) for q in zip(g(walk,s,n,True),g(drive,s+50,n,True)))
  return dict(pre=g(smooth,1000,6000,False),fine=mix(12000,5000),val=mix(13000,1500),test_walk=g(walk,14000,3000,True),test_vehicle=g(drive,15000,3000,True),test_unseen_skate=g(skate,16000,3000,True))
 return dict(pre=g(smooth,1000,6000,False),fine=g(walk,2000,6000,True),val=g(walk,3000,1500,True),test_walk=g(walk,4000,3000,True),test_vehicle=g(drive,5000,3000,True))
def digest(W):return hashlib.sha256(b''.join(w.astype('<f4').tobytes() for w in W)).hexdigest()
def run(c):
 h,lr,seed=c;rng=np.random.default_rng(seed*7919+h);W=init(rng,h);ph=[];st=dict(random=None);prev=digest(W)
 for name,D,steps,l,an,hard in (('pretraining','pre',2500,lr,0,False),('fine_tuning','fine',4000,lr,0,False),('post_tuning','fine',1500,lr*.2,1e-3,ROUND==1)):
  W,log=fit(W,DATA[D],rng,steps,l,an,hard);k=digest(W);ph.append(dict(phase=name,optimizer_updates=steps,input_checkpoint_sha256=prev,output_checkpoint_sha256=k,val_rmse_m=round(rmse(predict(W,*DATA['val'][::2]),DATA['val'][1]),5),loss_log=[[a,round(b,5)] for a,b in log[::5]]));prev=k;st[name]=[w.copy() for w in W]
 # control: same total task updates without pretraining
 return dict(config=dict(hidden=h,learning_rate=lr,seed=seed),phases=ph),st
def control(c):
 h,lr,seed=c;rng=np.random.default_rng(seed*7919+h);W,_=fit(init(rng,h),DATA['fine'],rng,8000,lr);return round(rmse(predict(W,*DATA['val'][::2]),DATA['val'][1]),5)
def boot(W,B,D,base):
 X,Y,M=D;a=((predict(W,X,M)-Y)**2).sum(1);b=((base-Y)**2).sum(1);n=len(X)//6;a=a.reshape(6,n).mean(0);b=b.reshape(6,n).mean(0);r=np.random.default_rng(1);z=[]
 for _ in range(1000):i=r.integers(0,n,n);z.append(np.sqrt(a[i].mean())/np.sqrt(b[i].mean()))
 return [round(float(q),4) for q in np.quantile(z,[.025,.975])]
def main(out,runs):
 global DATA
 out.mkdir(parents=True,exist_ok=True);t0=time.time();DATA=data();v=DATA['val'];A=np.linspace(0,1.2,25);al=float(A[np.argmin([rmse(lin(v[2],a),v[1]) for a in A])])
 X,Y,M=DATA['fine'];Z=np.concatenate([X,X*M[:,2:],np.ones((len(X),1),np.float32)],1);C=np.linalg.solve(Z.T@Z+1e-2*np.eye(Z.shape[1]),Z.T@Y);ridge=lambda D:np.concatenate([D[0],D[0]*D[2][:,2:],np.ones((len(D[0]),1))],1)@C
 base={k:dict(hold=rmse(0*D[1],D[1]),linear=rmse(lin(D[2]),D[1]),damped_linear=rmse(lin(D[2],al),D[1]),ridge=rmse(ridge(D),D[1])) for k,D in DATA.items() if k in('val',) or k.startswith('test')}
 cfg=[(h,l,s) for s in range(1000) for h in (24,48) for l in (1e-3,3e-3)][:runs]
 with multiprocessing.Pool(2) as P:R=P.map(run,cfg,1);ctl=P.map(control,cfg[:16],1)
 best=min(((i,k) for i in range(len(R)) for k in ('pretraining','fine_tuning','post_tuning')),key=lambda q:next(p['val_rmse_m'] for p in R[q[0]][0]['phases'] if p['phase']==q[1]));W=R[best[0]][1][best[1]]
 sc={k:dict(model=rmse(predict(W,*DATA[k][::2]),DATA[k][1]),**base[k]) for k in base}
 by={p:[next(q['val_rmse_m'] for q in r[0]['phases'] if q['phase']==p) for r in R] for p in ('pretraining','fine_tuning','post_tuning')}
 ci={k:dict(model_vs_linear=boot(W,None,DATA[k],lin(DATA[k][2])),model_vs_ridge=boot(W,None,DATA[k],ridge(DATA[k]))) for k in base if k!='val'}
 rep=dict(round=ROUND,task='remote player position prediction, 50-250 ms',runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),control_updates=8000*len(ctl),damping=round(al,3),selected=dict(R[best[0]][0]['config'],phase=best[1],sha256=digest(W)),rmse_m={k:{a:round(b,5) for a,b in q.items()} for k,q in sc.items()},rmse_ratio_95ci=ci,
  val_by_phase={k:dict(mean=round(float(np.mean(q)),5),best=min(q),worst=max(q)) for k,q in by.items()},post_tuning_improved_runs=sum(a<b for a,b in zip(by['post_tuning'],by['fine_tuning'])),no_pretraining_control_first16=dict(control_mean=round(float(np.mean(ctl)),5),pretrained_then_fine_tuned_mean=round(float(np.mean(by['fine_tuning'][:16])),5),note='control used 8000 task updates; fine tuning used 4000 after 2500 pretraining updates'))
 old=json.loads((pathlib.Path(__file__).resolve().parent.parent/'0003/round2/model.json').read_text());o=old['hidden'];OW=[np.array(w,np.float32).reshape(q) for w,q in zip(old['weights'],((14,o),(o,),(o,o),(o,),(o,2),(2,)))]
 rep['round2_model_rmse_m']={k:round(rmse(predict(OW,*DATA[k][::2]),DATA[k][1]),5) for k in base};rep['ratio_95ci_vs_round2_model']={k:boot(W,None,DATA[k],predict(OW,*DATA[k][::2])) for k in base if k!='val'}
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R))
 mdl=dict(hidden=R[best[0]][0]['config']['hidden'],weights=[np.round(w.astype(float),6).ravel().tolist() for w in W],parity=[dict(x=[float(a) for a in DATA['test_walk'][0][i]],m=[float(a) for a in DATA['test_walk'][2][i]],y=[float(a) for a in predict(W,DATA['test_walk'][0][i:i+1],DATA['test_walk'][2][i:i+1])[0]]) for i in range(20)]);(out/'model.json').write_text(json.dumps(mdl,separators=(',',':'))+'\n')
 print(json.dumps(rep,indent=1));print('seconds',round(time.time()-t0,1))
if __name__=='__main__':ROUND=int(sys.argv[2]);main(pathlib.Path(sys.argv[1]),int(sys.argv[3]))
