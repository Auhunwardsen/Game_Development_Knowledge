"""Round 14: the round 13 switch won on rough movement but sent fast, smooth curves (vehicle, spiral) to the new network and lost 1 to 2% there. Its validation data had slow smooth tracks and no fast ones.
Both networks stay frozen. The lever is the switch and how it is chosen:
- The rule is one number: what is left of the last eight positions after fitting a cubic. Above the cut the new network answers, below it the pair does. No fitted weights.
- The cut is chosen on validation groups that must EACH stay safe (upper 95% bound at most 1.002 against the pair), not on their average. New groups: random smooth curves carried along at 0 to 14 m/s.
Same rule for adoption as round 13. All styles get new seeds; orbiting (a circle around a moving point) is new. This is the second look at the same style list, so a win near the limit would need another round.
Usage: OPENBLAS_NUM_THREADS=1 python3 round14.py OUT_DIR"""
import importlib.util,json,pathlib,sys,time
import numpy as np
H=pathlib.Path(__file__).resolve().parent;s=importlib.util.spec_from_file_location('r13',H/'round13.py');r13=importlib.util.module_from_spec(s);s.loader.exec_module(r13);r,m,g,r8,j=r13.r,r13.m,r13.g,r13.r8,r13.jitter
def carried(rng,n):
 a=rng.uniform(0,6.28,(n,1));v=rng.uniform(0,14,(n,1));t=np.arange(r.T)/r.F;return m.smooth(rng,n)*rng.uniform(.1,1,(n,1,1))+np.stack([np.cos(a)*v*t,np.sin(a)*v*t],2)
def orbiting(rng,n):
 """Held out: circling a point that itself walks in a straight line."""
 t=np.arange(r.T)/r.F;R=rng.uniform(1.5,6,(n,1));v=rng.uniform(3,8,(n,1));q=rng.uniform(0,6.28,(n,1))+rng.choice([-1,1],(n,1))*v/R*t;a=rng.uniform(0,6.28,(n,1));w=rng.uniform(1,4,(n,1));return np.stack([R*np.cos(q)+np.cos(a)*w*t,R*np.sin(q)+np.sin(a)*w*t],2)
STYLES=dict(r13.STYLES,orbiting=orbiting);GROUPS=dict(walk=m.walk,turning=r13.turning,varied=m.varied,smooth=m.smooth,gentle=r13.gentle,carried=carried)
def main(out):
 out.mkdir(parents=True,exist_ok=True);t0=time.time();M=json.loads((H/'round13/model.json').read_text());h,n=M['hidden'],M['inputs'];W=[np.array(w,np.float32).reshape(q) for w,q in zip(M['weights'],[(n,h),(h,),(h,h),(h,),(h,2),(2,)])];net=lambda q:m.predict(W,r.rough(q)[0],q[2]);z=lambda q:r8.feats(q)[:,2]
 V={k+x:g(f,1600000+1000*i+500*(x!=''),4000) for i,(k,f0) in enumerate(GROUPS.items()) for x,f in (('',f0),(' shaky',j(f0)))};K={k:(z(q),net(q),r.pair(q)) for k,q in V.items()};tab={}
 for c in np.round(np.arange(-5.8,-1.,.2),2):
  tab[float(c)]={k:r.ratio(np.where((K[k][0]>c)[:,None],K[k][1],K[k][2]),K[k][2],V[k][1]) for k in V}
 safe=[c for c,t in tab.items() if max(x[1] for x in t.values())<=1.002];mean=lambda c:float(np.mean([np.mean(x) for x in tab[c].values()]));cut=min(safe,key=mean) if safe else None;print('safe cuts',safe,'chosen',cut,cut and round(mean(cut),5),flush=True);res={}
 if cut is not None:
  for i,(k,f) in enumerate(STYLES.items()):
   q=g(f,1791000+1000*i,8000);Z=z(q);G=r.pair(q);Q=np.where((Z>cut)[:,None],net(q),G);L=m.lin(q[2]);res[k]=dict(rmse_m=dict(straight_line=round(m.rmse(L,q[1]),5),pair=round(m.rmse(G,q[1]),5),switch=round(m.rmse(Q,q[1]),5)),share_to_new_network=round(float((Z>cut).mean()),3),switch_vs_pair_95ci=r.ratio(Q,G,q[1]));print(k,res[k],flush=True)
 up=[x['switch_vs_pair_95ci'][1] for x in res.values()];rep=dict(round=14,frozen=['adopted pair (rounds 5 and 7)','round 13 network'],rule='log cubic residual above the cut goes to the round 13 network',cut=cut,validation={str(c):t for c,t in tab.items() if c in safe},validation_mean_ratio=cut and round(mean(cut),5),test_seed=1791000,test_tracks_per_style=8000,tests=res,runs=0,optimizer_updates=0,adopt=bool(up) and max(up)<1.005 and min(up)<1,wall_seconds=round(time.time()-t0))
 (out/'report.json').write_text(json.dumps(rep,indent=1)+'\n');print('adopt',rep['adopt'],rep['wall_seconds'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]))
