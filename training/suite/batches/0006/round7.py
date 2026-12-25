"""Round 7: one predictor for clean and jittery positions. Rounds 5 and 6 showed that five snapshots cannot tell noise from turning, so change the INPUT:
the last eight snapshots instead of five. Training data, network width, loss and update budget stay as in round 6, so the input is the only change.
Held-out styles: circling, weaving, npc wander, strafing (known from earlier reports, fresh seeds) and knockback (new, never used by any round).
Rule set before running: adopt only if no style is more than 0.5% worse than the current model (95% interval) and at least one is better.
Usage: OPENBLAS_NUM_THREADS=1 python3 round7.py OUT_DIR"""
import ctypes,importlib.util,json,multiprocessing,pathlib,pickle,subprocess,sys,tempfile,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r6',H.parent/'0005/round6.py');r6=importlib.util.module_from_spec(s);s.loader.exec_module(r6);q4,m=r6.q4,r6.m;F,T=q4.F,q4.T
K=8;m.K=K;NI=3*(K-1)+2;OLD=list(range(8))+list(range(2*(K-1),2*(K-1)+4))+[NI-2,NI-1] # columns the five-snapshot models use
so=pathlib.Path(tempfile.gettempdir())/f'gdk_fast_{NI}.so';subprocess.run(['gcc','-O3','-march=native','-fno-math-errno','-fassociative-math','-fno-signed-zeros','-fno-trapping-math',f'-DNI={NI}','-shared','-fPIC','-o',str(so),str(H/'fast.c'),'-lm'],check=True);q4._c=ctypes.CDLL(str(so))
m.init=lambda rng,h:[w for a,b in ((NI,h),(h,h),(h,2)) for w in ((rng.normal(size=(a,b))*np.sqrt(2/a)*(.01 if b==2 else 1)).astype(np.float32),np.zeros(b,np.float32))]
g,D,join,jitter,turning=q4.g,q4.D,r6.join,r6.jitter,r6.turning
def knockback(rng,n):
 """Held out: walking, with sudden shoves of 6 to 12 m/s that fade in about a quarter of a second."""
 p=m.walk(rng,n);k=np.zeros((n,2));x=np.zeros((n,2));out=np.zeros_like(p)
 for t in range(T):
  c=rng.random(n)<.8/F;a=rng.uniform(0,6.28,n);k[c]=(np.stack([np.cos(a),np.sin(a)],1)*rng.uniform(6,12,(n,1)))[c];k*=np.exp(-8/F);x=x+k/F;out[:,t]=p[:,t]+x
 return out
def saved(c):
 f=pathlib.Path(tempfile.gettempdir())/'gdk_runs_0006';f.mkdir(exist_ok=True);f=f/('_'.join(map(str,c))+'.pkl')
 if f.exists():return pickle.loads(f.read_bytes())
 r=q4.fit(c);f.write_bytes(pickle.dumps(r));return r
def load(p):
 o=json.loads((H.parent/p/'model.json').read_text());k=o['hidden'];n=len(o['weights'][0])//k;return [np.array(w,np.float32).reshape(q) for w,q in zip(o['weights'],((n,k),(k,),(k,k),(k,),(k,2),(2,)))]
STYLES=dict(walk=m.walk,vehicle=m.drive,skate=m.skate,dash=m.dash,circling=q4.orbit,weaving=r6.weave,npc_wander=r6.wander,strafing=r6.strafe,knockback=knockback)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time()
 D.update(pre=g(m.smooth,31000,4000,False),jit=join(q4.mix(34000,12000),g(turning,36000,10000),g(jitter(m.walk),38000,10000),g(jitter(turning),38100,10000),g(jitter(m.varied),38200,6000)),val=join(q4.mix(35000,1500),g(turning,37000,1500),g(jitter(m.walk),39000,1200),g(jitter(turning),39100,1200)));R=[]
 avg=lambda r:round(float(np.mean([q[0]['best'] for q in r])),6);A={};old=load('0005/round6');v=D['val'];base={k:round(m.rmse(m.predict(load(p),v[0][:,OLD],v[2]),v[1]),6) for k,p in dict(current='0003/round2',round5='0005/round5',round6='0005/round6').items()};print('validation, earlier models',base,flush=True)
 with multiprocessing.Pool(2) as P:
  def go(cs):
   r=P.map(saved,cs,1);R.extend(r);return r
  U=32000;prev=None
  while U<=512000:
   A[U]=x=avg(go([(96,U,'jit',s) for s in (0,1)]));gain=None if prev is None else round((prev-x)/prev*100,3);print(U,x,gain,round(time.time()-t0),flush=True)
   if gain is not None and gain<.5:break
   prev=x;U*=2
  updates_plateau=gain is not None and gain<.5;U=min(A,key=A.get);curve=[min(q[0]['best'] for q in R)];stall=0;b=0;cost=lambda u:u/512000*24;spent=sum(cost(u) for u in A) # CPU minutes for a pair of runs, measured on 2 cores; the session limit is 60
  while stall<2 and b<4 and spent+cost(U)<=60:spent+=cost(U);go([(96,U,'jit',300+b*2+i) for i in (0,1)]);curve.append(min(q[0]['best'] for q in R));stall=stall+1 if (curve[-2]-curve[-1])/curve[-2]<.002 else 0;b+=1;print(curve[-1],round(time.time()-t0),flush=True)
 meta,W=min(R,key=lambda q:q[0]['best']);res={}
 for i,(k,f) in enumerate(STYLES.items()):
  q=g(f,91000+1000*i,4000);o=q[0][:,OLD];P=dict(straight_line=m.lin(q[2]),current_model=m.predict(load('0003/round2'),o,q[2]),round5_model=m.predict(load('0005/round5'),o,q[2]),round6_model=m.predict(old,o,q[2]),new_model=m.predict(W,*q[::2]))
  res[k]=dict(rmse_m={a:round(m.rmse(p,q[1]),5) for a,p in P.items()},new_vs_current_95ci=m.boot(W,None,q,P['current_model']),new_vs_round6_95ci=m.boot(W,None,q,P['round6_model']),new_vs_line_95ci=m.boot(W,None,q,P['straight_line']))
 rep=dict(round=7,snapshots=K,inputs=NI,runs=len(R),optimizer_updates=sum(p['optimizer_updates'] for r in R for p in r[0]['phases']),validation_earlier_models=base,updates_curve=A,seed_curve=curve,updates_plateau=updates_plateau,seeds_plateau=stall==2,seeds_note=None if stall==2 else 'not tested: another pair of runs would pass the 60 CPU minute limit',cpu_minutes_estimate=round(spent),runs_by_updates={u:[q[0]['best'] for q in R if q[0]['config']['fine_updates']==u] for u in A},selected=dict(meta['config'],phase=meta['best_phase'],val_rmse_m=meta['best'],sha256=m.digest(W)),tests=res,adopt=all(v['new_vs_current_95ci'][1]<1.005 for v in res.values()) and any(v['new_vs_current_95ci'][1]<1 for v in res.values()),seconds=round(time.time()-t0))
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');(out/'runs.jsonl').write_text(''.join(json.dumps(r[0],separators=(',',':'))+'\n' for r in R));q=g(m.walk,91000,4000)
 (out/'model.json').write_text(json.dumps(dict(hidden=96,snapshots=K,weights=[np.round(w.astype(float),6).ravel().tolist() for w in W],parity=[dict(x=[float(a) for a in q[0][i]],m=[float(a) for a in q[2][i]],y=[float(a) for a in m.predict(W,q[0][i:i+1],q[2][i:i+1])[0]]) for i in range(20)]),separators=(',',':'))+'\n')
 for k,v in res.items():print(k,v)
 print('adopt',rep['adopt'],'plateau',rep['updates_plateau'],rep['seeds_plateau'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
