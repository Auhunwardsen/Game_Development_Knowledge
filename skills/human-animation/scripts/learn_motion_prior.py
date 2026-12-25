#!/usr/bin/env python3
"""Train/evaluate a compact short-horizon human motion prior on authorized BVH clips.
Requires NumPy and scikit-learn for training; inference requires only NumPy.
"""
import argparse
import json
from pathlib import Path
import numpy as np
from analyze_bvh import read_bvh, fk

NAMES = ('Head','Neck','LeftArm','LeftForeArm','LeftHand',
         'RightArm','RightForeArm','RightHand','LeftLeg','LeftFoot','RightLeg','RightFoot')
RATE=10
HORIZON=2  # 0.2 seconds
EPOCHS=30

def canonical_windows(path, scale, up, expected_sha=None, include_target=True):
    joints,channels,values,dt,sha=read_bvh(path)
    if expected_sha and sha!=expected_sha:
        raise ValueError(f'Source digest mismatch for {path.name}')
    names={j[0]:i for i,j in enumerate(joints)}
    hip=names.get('Hips',names.get('Pelvis'))
    if hip is None: raise ValueError('No pelvis joint')
    # Resample source using nearest frame; minimum source frame rate 10 Hz.
    if 1/dt<RATE: raise ValueError('Source frame rate below analysis rate')
    ids=np.rint(np.arange(0,(len(values)-1)*dt+1e-9,1/RATE)/dt).astype(int)
    ids=np.unique(np.minimum(ids,len(values)-1))
    pos,_=fk(joints,channels,values[ids],scale)
    # Use rest bone lengths for scale to avoid per-frame or future leakage.
    size=np.mean([sum(np.linalg.norm(joints[names[side+part]][2])*scale for part in ('Leg','Foot')) for side in ('Left','Right')])
    if not .2<size<2: raise ValueError(f'Unexpected leg length {size}; check units')
    root=pos[:,hip]
    relative=pos[:,[names[n] for n in NAMES]]-root[:,None,:]
    upvec=np.eye(3)['XYZ'.index(up)]
    lateral=pos[:,names['RightUpLeg']]-pos[:,names['LeftUpLeg']]
    lateral-=np.outer(lateral@upvec,upvec)
    norm=np.linalg.norm(lateral,axis=1)
    if np.any(norm<1e-6): raise ValueError('Degenerate heading basis')
    lateral/=norm[:,None]
    forward=np.cross(lateral,upvec)
    # right, up, forward; fixed current frame for all history and future points.
    basis=np.stack([lateral,np.broadcast_to(upvec,lateral.shape),forward],axis=2)
    t=np.arange(2,len(ids)-HORIZON if include_target else len(ids))
    if len(t)==0: raise ValueError("Insufficient history for motion prior")
    def rel(k): return np.einsum('fji,fkj->fki',basis[t],relative[t+k])/size
    def dr(k): return np.einsum('fji,fj->fi',basis[t],root[t+k]-root[t])/size
    a,b,c=rel(-2),rel(-1),rel(0)
    v1=np.concatenate([-dr(-1), (c-b).reshape(len(t),-1)],axis=1)
    v0=np.concatenate([dr(-1)-dr(-2),(b-a).reshape(len(t),-1)],axis=1)
    x=np.concatenate([c.reshape(len(t),-1),v1,v0],axis=1)
    cv=HORIZON*v1
    target=np.concatenate([dr(HORIZON),(rel(HORIZON)-c).reshape(len(t),-1)],axis=1) if include_target else None
    if not all(np.isfinite(q).all() for q in (x,cv) if q is not None) or (target is not None and not np.isfinite(target).all()): raise ValueError('Nonfinite feature')
    return {'x':x,'cv':cv,'y':target,'size':size,'frames':len(values),'sha256':sha,'t':t/RATE,'basis':basis[t],'root':root[t],'pose':relative[t]}

def scores(pred, target):
    d=(pred-target).reshape(-1,len(NAMES)+1,3)
    return {'mean_joint_error_leg_lengths':float(np.linalg.norm(d[:,1:],axis=-1).mean()),
            'mean_root_error_leg_lengths':float(np.linalg.norm(d[:,0],axis=-1).mean()),
            'combined_mean_error_leg_lengths':float(np.linalg.norm(d,axis=-1).mean())}

def fit(train, test=None, epochs=EPOCHS):
    from sklearn.neural_network import MLPRegressor
    x=np.concatenate([d['x'] for d in train]); y=np.concatenate([d['y'] for d in train]); cv=np.concatenate([d['cv'] for d in train])
    # Equal clip contribution to reduce dominance of a long repeated task.
    rng=np.random.default_rng(73)
    offsets=np.cumsum([0]+[len(d['x']) for d in train])
    per_clip=int(np.median(np.diff(offsets)))
    def balanced_indices():
        return np.concatenate([rng.choice(np.arange(a,b),size=per_clip,replace=b-a<per_clip) for a,b in zip(offsets[:-1],offsets[1:])])
    initial=balanced_indices()
    # Standardize using training only. Fit residual correction to constant velocity.
    residual=y-cv
    xm=x[initial].mean(0); xs=np.maximum(x[initial].std(0),.01)
    ym=residual[initial].mean(0); ys=np.maximum(residual[initial].std(0),.005)
    X=(x-xm)/xs; Y=(residual-ym)/ys
    model=MLPRegressor(hidden_layer_sizes=(48,32),activation='tanh',solver='adam',alpha=.001,batch_size=256,learning_rate_init=.002,random_state=73)
    log=[]
    for i in range(epochs):
        ix=balanced_indices(); model.partial_fit(X[ix],Y[ix])
        if i==0 or (i+1)%5==0 or i+1==epochs:
            log.append({'epoch':i+1,'training_standardized_loss':float(model.loss_)})
    weights={'feature_names':list(NAMES),'sample_rate_hz':RATE,'forecast_horizon_s':HORIZON/RATE,
             'epochs':epochs,'training_sampling':'equal windows sampled per recording each epoch','residual_blend':0.5,'x_mean':xm.tolist(),'x_scale':xs.tolist(),'residual_mean':ym.tolist(),'residual_scale':ys.tolist(),
             'weights':[v.tolist() for v in model.coefs_],'biases':[v.tolist() for v in model.intercepts_],
             'activation':'tanh','output':'residual correction to constant velocity, normalized by rest leg length',
             'limitations':['Short-horizon proposal only; no contact or physics constraints, no mesh or joint rotations','Not a complete action generator; must be IK-projected and validated','Six source recordings; no subject-independent claims']}
    result=None
    if test is not None:
        pred=predict(weights,test['x'],test['cv']); full=predict(weights,test['x'],test['cv'],blend=1.0)
        result={'windows':len(test['y']),'zero_motion':scores(np.zeros_like(pred),test['y']),
                'constant_velocity':scores(test['cv'],test['y']),
                'learned_prior':scores(pred,test['y']),'unblended_prior':scores(full,test['y']),'training_progress':log}
    return weights,log,result

def predict(weights,x,cv,blend=None):
    z=(np.asarray(x)-weights['x_mean'])/weights['x_scale']
    for i,(w,b) in enumerate(zip(weights['weights'],weights['biases'])):
        z=z@np.asarray(w)+np.asarray(b)
        if i<len(weights['weights'])-1: z=np.tanh(z)
    strength=weights.get('residual_blend',1.0) if blend is None else blend
    return np.asarray(cv)+strength*(z*np.asarray(weights['residual_scale'])+np.asarray(weights['residual_mean']))

def train_main(args):
    metadata=json.loads(args.profiles.read_text())['profiles']
    clips=[]
    for p in metadata:
        path=args.directory/p['filename']
        data=canonical_windows(path,p['scale_to_m'],p['up_axis'],p['sha256'])
        clips.append(data)
        print('Extracted',path.name,len(data['x']),'windows',flush=True)
    folds=[]
    for i,p in enumerate(metadata):
        _,_,result=fit([d for j,d in enumerate(clips) if i!=j],clips[i],args.epochs)
        result['held_out_recording']=p['filename']
        folds.append(result)
        print(p['filename'],{k:round(result[k]['combined_mean_error_leg_lengths'],4) for k in ('zero_motion','constant_velocity','learned_prior')},flush=True)
    weights,log,_=fit(clips,epochs=args.epochs)
    keys=('zero_motion','constant_velocity','learned_prior','unblended_prior')
    macro={k:{m:float(np.mean([f[k][m] for f in folds])) for m in folds[0][k]} for k in keys}
    metrics={'method':'Repeated supervised residual MLP optimization; leave-one-recording-out, no held-out windows in training; fixed epochs, balanced per-recording sampling and 50% residual blend',
             'sample_rate_hz':RATE,'horizon_s':HORIZON/RATE,'source_frames':sum(d['frames'] for d in clips),
             'training_windows':sum(len(d['x']) for d in clips),'epochs_per_fold':args.epochs,
             'folds':folds,'macro_average_equal_recording_weight':macro,'final_fit_training_progress':log,
             'limitations':['Six source recordings, not subject-independent','Forecast error is not an animation realism score','Unseen action intent and physical contact require a separate planner and solver']}
    weights['sources']=[{k:p[k] for k in ('filename','sha256','source_url','license','attribution')} for p in metadata]
    weights['evaluation_summary']=macro
    args.output.mkdir(parents=True,exist_ok=True)
    (args.output/'motion-prior.json').write_text(json.dumps(weights,separators=(',',':'))+'\n')
    (args.output/'motion-learning-evaluation.json').write_text(json.dumps(metrics,indent=2)+'\n')
    print(json.dumps(macro,indent=2),flush=True)

def forecast_main(args):
    w=json.loads(args.model.read_text())
    d=canonical_windows(args.clip,args.scale_to_m,args.up,include_target=False)
    i=len(d['t'])-1 if args.time is None else int(np.argmin(np.abs(d['t']-args.time)))
    pred=predict(w,d['x'][i:i+1],d['cv'][i:i+1])[0].reshape(-1,3)
    root=d['root'][i]+d['basis'][i]@pred[0]*d['size']
    relative=d['pose'][i]+(d['basis'][i]@pred[1:].T).T*d['size']
    output={'time_s':float(d['t'][i]),'forecast_time_s':float(d['t'][i]+w['forecast_horizon_s']),
            'predicted_hips_m':root.tolist(),'predicted_joint_positions_m':{n:(root+p).tolist() for n,p in zip(NAMES,relative)},
            'warning':'Unconstrained kinematic proposal; apply IK, bone length, joint limit and contact checks. Not a full pose or animation.'}
    args.output.write_text(json.dumps(output,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); modes=p.add_subparsers(dest='mode',required=True)
    q=modes.add_parser('train');q.add_argument('profiles',type=Path);q.add_argument('directory',type=Path);q.add_argument('output',type=Path);q.add_argument('--epochs',type=int,default=EPOCHS)
    q=modes.add_parser('forecast');q.add_argument('model',type=Path);q.add_argument('clip',type=Path);q.add_argument('output',type=Path);q.add_argument('--scale-to-m',type=float,required=True);q.add_argument('--up',choices=['X','Y','Z'],required=True);q.add_argument('--time',type=float,help='Defaults to final available sample; forecasts beyond observed clip')
    a=p.parse_args()
    if a.mode=='train':
        if not 5<=a.epochs<=200:p.error('Epochs must be 5–200')
        train_main(a)
    else:forecast_main(a)
