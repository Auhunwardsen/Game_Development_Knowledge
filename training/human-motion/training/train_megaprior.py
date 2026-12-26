"""Reproduce exactly one million readout SGD updates + 10k contact-proxy updates.
Usage: python train_megaprior.py --data /path/to/recordings --out /path/to/output
Recordings resolved by relative_path in the provenance manifest. Requires NumPy, C compiler.
"""
import argparse, ctypes, hashlib, json, subprocess, time
from pathlib import Path
import numpy as np
import sys;sys.path.insert(0,str(__import__('pathlib').Path(__file__).resolve().parents[3]/'skills/human-animation/scripts')) # the one shared copy
from learn_motion_prior import canonical_windows, scores, predict, NAMES
BASE=Path(__file__).resolve().parent.parent
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('--data',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
 a.out.mkdir(parents=True,exist_ok=True)
 rec=json.loads((BASE/'references/recording-manifest.json').read_text())['recordings']
 model=json.loads((BASE/'models/starting-prior.json').read_text())
 start=time.time(); groups={k:[] for k in ['train','validation','test']}
 for r in rec:
  data=canonical_windows(a.data/r['relative_path'],r['scale_to_m'],r['up_axis'],r['sha256'])
  groups[r['split']].append((r,data)); print(r['split'],r['filename'],len(data['x']),flush=True)
 def h(x):
  H=np.tanh(((x-np.array(model['x_mean']))/np.array(model['x_scale']))@np.array(model['weights'][0])+np.array(model['biases'][0]))
  return np.ascontiguousarray(np.c_[H,np.ones(len(H))],dtype=np.float32)
 def pack(w):
  z=json.loads(json.dumps(model));z['weights'][1]=w[:-1].astype(float).tolist();z['biases'][1]=w[-1].astype(float).tolist();return z
 def evaluate(w,split):
  q=pack(w);rows=[]
  for r,d in groups[split]:
   yp=predict(q,d['x'],d['cv']); contact=[]
   for j in (NAMES.index('LeftFoot'),NAMES.index('RightFoot')):
    ix=3*(j+1);mask=(np.linalg.norm(d['y'][:,:3]+d['y'][:,ix:ix+3],axis=1)<.03)&(d['x'][:,3*j+1]<-.5)
    if mask.any():contact.extend(np.linalg.norm(yp[mask,:3]+yp[mask,ix:ix+3],axis=1))
   rows.append(dict(filename=r['filename'],windows=len(d['y']),learned=scores(yp,d['y']),constant_velocity=scores(d['cv'],d['y']),quiet_foot_proxy=float(np.mean(contact)) if contact else None))
  return dict(recordings=rows,macro=float(np.mean([r['learned']['combined_mean_error_leg_lengths'] for r in rows])),cv_macro=float(np.mean([r['constant_velocity']['combined_mean_error_leg_lengths'] for r in rows])),quiet_foot_proxy_macro=float(np.mean([r['quiet_foot_proxy'] for r in rows if r['quiet_foot_proxy'] is not None])))
 rng=np.random.default_rng(822);X=[];Y=[];CV=[]
 for _,d in groups['train']:
  ix=rng.choice(len(d['x']),size=768,replace=len(d['x'])<768)
  X.append(d['x'][ix]);Y.append(d['y'][ix]);CV.append(d['cv'][ix])
 X,Y,CV=map(np.concatenate,(X,Y,CV));H=h(X);blend=model['residual_blend'];mu=np.array(model['residual_mean']);scale=np.array(model['residual_scale'])
 def standard(y):return np.ascontiguousarray(((y-CV)/blend-mu)/scale,dtype=np.float32)
 target=standard(Y); adjusted=Y.copy(); count=0
 for j in (NAMES.index('LeftFoot'),NAMES.index('RightFoot')):
  ix=3*(j+1);mask=(np.linalg.norm(Y[:,:3]+Y[:,ix:ix+3],axis=1)<.03)&(X[:,3*j+1]<-.5)
  adjusted[mask,ix:ix+3]=.5*Y[mask,ix:ix+3]-.5*Y[mask,:3];count+=int(mask.sum())
 post=standard(adjusted)
 w0=np.ascontiguousarray(np.vstack([model['weights'][1],model['biases'][1]]),dtype=np.float32); w=w0.copy()
 so=a.out/'optimizer.so';subprocess.run(['gcc','-O3','-shared','-fPIC',str(BASE/'training/optimizer.c'),'-o',str(so)],check=True)
 f=ctypes.CDLL(str(so)).update;ptr=np.ctypeslib.ndpointer(dtype=np.float32,flags='C_CONTIGUOUS')
 f.argtypes=[ptr,ptr,ptr,ptr,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_float,ctypes.c_float,ctypes.c_uint64];f.restype=ctypes.c_uint64
 seed=822;hist=[];initial=evaluate(w,'validation');best=w.copy();bestscore=initial['macro'];beststep=0
 for i in range(10):
  seed=f(w,w0,H,target,len(H),H.shape[1],target.shape[1],100000,i*100000,.007,.0002,seed)
  val=evaluate(w,'validation');hist.append(dict(step=(i+1)*100000,validation=val))
  if val['macro']<bestscore:best=w.copy();bestscore=val['macro'];beststep=(i+1)*100000
  print('completed', (i+1)*100000,'validation',val['macro'],flush=True)
 candidate=best.copy();seed=f(candidate,best,H,post,len(H),H.shape[1],target.shape[1],10000,0,.002,.0002,seed)
 vbest=evaluate(best,'validation');vpost=evaluate(candidate,'validation')
 accepted=bool(vpost['macro']<=vbest['macro']*1.005 and vpost['quiet_foot_proxy_macro']<=vbest['quiet_foot_proxy_macro'])
 selected=candidate if accepted else best
 report=dict(fine_tuning_updates=1000000,post_tuning_updates=10000,update_definition='single-example normalized SGD on frozen-hidden-layer residual readout; not independent end-to-end retrains',seed=822,training_pool_windows=len(H),distinct_source_windows=sum(len(d['x']) for _,d in groups['train']),contact_proxy_pairs=count,recording_counts={k:len(v) for k,v in groups.items()},initial_validation=initial,checkpoints=hist,selected_prepost_step=beststep,prepost_validation=vbest,post_validation=vpost,post_accepted=accepted,initial_test=evaluate(w0,'test'),selected_test=evaluate(selected,'test'),elapsed_seconds=time.time()-start)
 out=pack(selected);out['mega_training']={k:report[k] for k in ['fine_tuning_updates','post_tuning_updates','selected_prepost_step','post_accepted','update_definition']};out['sources']=[r for r,_ in groups['train']];out['limitations']+=['10 Hz 0.2 s prediction; not full 3D rotations or action synthesis','No subject-independent split or measured contact forces','Catalog data were not used in optimization']
 (a.out/'selected-prior.json').write_text(json.dumps(out,separators=(',',':'))+'\n');(a.out/'final-step-prior.json').write_text(json.dumps(pack(w),separators=(',',':'))+'\n');(a.out/'post-candidate-prior.json').write_text(json.dumps(pack(candidate),separators=(',',':'))+'\n');(a.out/'training-report.json').write_text(json.dumps(report,indent=2)+'\n')
 print(json.dumps({k:report[k] for k in ['fine_tuning_updates','post_tuning_updates','selected_prepost_step','post_accepted','elapsed_seconds']}),flush=True)
if __name__=='__main__':main()
