"""Round 6: diagnose.py showed that round 5 lost on circling because positions jittered, not because of turning.
Adds movement with random position wander (0 to 3 cm per 120 Hz tick) to training. Every test uses new seeds, and strafing is a style no model has seen.
Same rule as round 5, set before running: adopt only if no style is more than 0.5% worse than the current model (95% interval) and one is better.
Usage: OPENBLAS_NUM_THREADS=1 python3 round6.py OUT_DIR"""
import importlib.util,json,multiprocessing,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r4',H/'train.py');q4=importlib.util.module_from_spec(s);s.loader.exec_module(q4);m,g,D,F,T=q4.m,q4.g,q4.D,q4.F,q4.T
def turning(rng,n):
 """Training: heading turns at a held rate that changes now and then; speed changes and sometimes flips to backing up."""
 p=np.zeros((n,T,2));x=np.zeros((n,2));h=rng.uniform(0,6.28,n);w=rng.uniform(-4,4,n);wv=w.copy();s=rng.uniform(1,9,n);v=s.copy();acc=np.exp(rng.uniform(np.log(5),np.log(50),n))
 for t in range(T):
  c=rng.random(n)<.7/F;w[c]=rng.uniform(-4,4,c.sum());c=rng.random(n)<.6/F;s[c]=(rng.uniform(1,9,n)*rng.choice([-1,1],n,p=[.35,.65]))[c]
  wv+=np.clip(w-wv,-20/F,20/F);v+=np.clip(s-v,-acc/F,acc/F);h+=wv/F;x=x+np.stack([np.cos(h),np.sin(h)],1)*v[:,None]/F;p[:,t]=x
 return p
def weave(rng,n):
 """Held out: moving forward while weaving side to side."""
 t=np.arange(T)/F;a=rng.uniform(.4,2.5,(n,1));f=rng.uniform(.3,1.1,(n,1));u=rng.uniform(2,8,(n,1))*t;y=a*np.sin(2*np.pi*f*t+rng.uniform(0,6.28,(n,1)));h=rng.uniform(0,6.28,(n,1));return np.stack([np.cos(h)*u-np.sin(h)*y,np.sin(h)*u+np.cos(h)*y],2)
def wander(rng,n):
 """Held out: an NPC walks to random points, slows down on arrival and waits."""
 p=np.zeros((n,T,2));x=np.zeros((n,2));v=np.zeros((n,2));go=rng.uniform(-6,6,(n,2));wait=np.zeros(n);sp=rng.uniform(1.5,4,n)
 for t in range(T):
  d=go-x;l=np.linalg.norm(d,axis=1)+1e-9;a=(l<.25)&(wait<=0);wait[a]=rng.uniform(.3,1.5,a.sum());done=(wait>0)&(wait<=1/F);go[done]=x[done]+rng.uniform(-6,6,(done.sum(),2));wait=np.maximum(0,wait-1/F)
  w=d/l[:,None]*np.where(wait>0,0,np.minimum(sp,l*4))[:,None]-v;k=np.linalg.norm(w,axis=1,keepdims=True)+1e-9;v=v+w/k*np.minimum(k,12/F);x=x+v/F;p[:,t]=x
 return p
def strafe(rng,n):
 """Held out: quick left-right strafing with uneven timing."""
 p=np.zeros((n,T,2));x=np.zeros(n);v=np.zeros(n);d=rng.choice([-1.,1.],n);left=rng.uniform(.2,.9,n);h=rng.uniform(0,6.28,n);s=rng.uniform(3,6,n)
 for t in range(T):
  left-=1/F;k=left<=0;d[k]*=-1;left[k]=rng.uniform(.2,.9,k.sum());v+=np.clip(d*s-v,-35/F,35/F);x+=v/F;p[:,t]=np.stack([np.cos(h),np.sin(h)],1)*x[:,None]
 return p
def jitter(f):
 """Any style plus a random walk whose size differs per track."""
 def j(rng,n):
  p=f(rng,n);return p+np.cumsum(rng.normal(size=p.shape),1)*rng.uniform(0,.03,(n,1,1))
 return j
def join(*a):return tuple(np.concatenate(q) for q in zip(*a))
def saved(c):return q4.saved(c)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time()
 D.update(pre=g(m.smooth,31000,4000,False),jit=join(q4.mix(34000,12000),g(turning,36000,10000),g(jitter(m.walk),38000,10000),g(jitter(turning),38100,10000),g(jitter(m.varied),38200,6000)),val=join(q4.mix(35000,1500),g(turning,37000,1500),g(jitter(m.walk),39000,1200),g(jitter(turning),39100,1200)));R=[]
 avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6);A={}
 with multiprocessing.Pool(2) as P:
  def go(cs):
   r=P.map(saved,cs,1);R.extend(r);return r
  U=128000;prev=None
  while U<=512000:
   A[U]=x=avg(go([(96,U,'jit',s) for s in (0,1)]));gain=None if prev is None else round((prev-x)/prev*100,3);print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   prev=x;U*=2
  U=min(A,key=A.get);curve=[min(q[0]['best'] for q in R)];stall=0;b=0
  while stall<2 and b<4:go([(96,U,'jit',300+b*2+i) for i in (0,1)]);curve.append(min(q[0]['best'] for q in R));stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best'])
 def load(p):
  o=json.loads((H.parent/p/'model.json').read_text());k=o['hidden'];return [np.array(w,np.float32).reshape(q) for w,q in zip(o['weights'],((14,k),(k,),(k,k),(k,),(k,2),(2,)))]
 cur=load('0003/round2');r4=load('0005/round5');res={}
 for i,(k,f) in enumerate(dict(walk=m.walk,vehicle=m.drive,skate=m.skate,dash=m.dash,circling=q4.orbit,weaving=weave,npc_wander=wander,strafing=strafe).items()):
  q=g(f,71000+1000*i,4000);P={'straight_line':m.lin(q[2]),'current_model':m.predict(cur,*q[::2]),'round5_model':m.predict(r4,*q[::2]),'new_model':m.predict(W,*q[::2])}
  res[k]=dict(rmse_m={a:round(m.rmse(p,q[1]),5) for a,p in P.items()},new_vs_current_95ci=m.boot(W,None,q,P['current_model']),new_vs_line_95ci=m.boot(W,None,q,P['straight_line']))
 rep=dict(round=6,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),updates_curve=A,seed_curve=curve,plateau_reached=stall==2,selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(v['new_vs_current_95ci'][1]<1.005 for v in res.values()) and any(v['new_vs_current_95ci'][1]<1 for v in res.values()),seconds=round(time.time()-t0))
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R));q=g(m.walk,71000,4000)
 (out/'model.json').write_text(json.dumps(dict(hidden=96,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W],parity=[dict(x=[float(a) for a in q[0][i]],m=[float(a) for a in q[2][i]],y=[float(a) for a in m.predict(W,q[0][i:i+1],q[2][i:i+1])[0]]) for i in range(20)]),separators=(',',':'))+'\n')
 for k,v in res.items():print(k,v)
 print('adopt',rep['adopt'],'plateau',rep['plateau_reached'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
