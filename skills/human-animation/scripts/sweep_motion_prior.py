#!/usr/bin/env python3
"""Fit 1000 independent lightweight residual motion models, with grouped holdouts.
Uses tanh random-feature networks and independently retrained ridge output layers.
Dependencies: numpy; existing canonical BVH processing. Not 1000 deep-model fine-tunes.
"""
import argparse,csv,hashlib,json,math,os,time
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from learn_motion_prior import canonical_windows, predict, scores, NAMES, RATE, HORIZON

TRAIN=VALID=None
def load_clip(item,base):
    path=base/item['relative_path']
    d=canonical_windows(path,item['scale_to_m'],item['up_axis'],item['sha256'])
    return {k:d[k] for k in ('x','cv','y','frames','sha256')}

def error(pred,target):
    return scores(pred,target)['combined_mean_error_leg_lengths']

def init_worker(train, valid):
    global TRAIN,VALID
    TRAIN=train;VALID=valid

def config(i):
    rng=np.random.default_rng(20261225+i)
    return {'id':i+1,'seed':20261225+i,'width':int(rng.choice([16,24,32,40,48,64,80,96])),
            'windows_per_recording':int(rng.choice([64,96,128,192,256])),
            'ridge':float(10**rng.uniform(-2.0,1.2)),
            'feature_gain':float(10**rng.uniform(-.8,.18)),
            'blend':float(rng.choice([.25,.4,.5,.65,.8,1.])),
            'feature_dropout':float(rng.choice([0.,.1,.2,.3])),
            'emphasis':str(rng.choice(['balanced','pose','velocity','recent']))}

def fit_one(cfg,train,valid=None,return_model=False):
    rng=np.random.default_rng(cfg['seed'])
    xs=[];ys=[];cvs=[]
    for d in train:
        n=cfg['windows_per_recording'];ix=rng.choice(len(d['x']),n,replace=len(d['x'])<n)
        xs.append(d['x'][ix]); ys.append(d['y'][ix]); cvs.append(d['cv'][ix])
    x=np.concatenate(xs); y=np.concatenate(ys); cv=np.concatenate(cvs)
    residual=y-cv; xm=x.mean(0); xscale=np.maximum(x.std(0),.01)
    ym=residual.mean(0); yscale=np.maximum(residual.std(0),.005)
    z=(x-xm)/xscale; target=(residual-ym)/yscale
    # Randomized nonlinear feature projection; the output layer is fitted anew via ridge.
    gain=np.ones(z.shape[1])
    if cfg['emphasis']=='pose': gain[:36]*=1.65
    elif cfg['emphasis']=='velocity': gain[36:]*=1.65
    elif cfg['emphasis']=='recent': gain[36:75]*=1.65
    W=rng.normal(0,cfg['feature_gain']/math.sqrt(z.shape[1]),(z.shape[1],cfg['width']))*gain[:,None]
    W[rng.random(len(W))<cfg['feature_dropout']]=0.
    b=rng.uniform(-1,1,cfg['width'])
    hidden=np.tanh(z@W+b)
    hmean=hidden.mean(0); tmean=target.mean(0)
    h=hidden-hmean; t=target-tmean
    coef=np.linalg.solve(h.T@h+cfg['ridge']*np.eye(h.shape[1]),h.T@t)
    bias=tmean-hmean@coef
    model={'feature_names':list(NAMES),'sample_rate_hz':RATE,'forecast_horizon_s':HORIZON/RATE,
           'x_mean':xm.tolist(),'x_scale':xscale.tolist(),'residual_mean':ym.tolist(),'residual_scale':yscale.tolist(),
           'weights':[W.tolist(),coef.tolist()],'biases':[b.tolist(),bias.tolist()],
           'activation':'tanh','output':'ridge-fitted random tanh feature residual to constant velocity; normalized leg lengths',
           'residual_blend':cfg['blend'],'configuration':cfg}
    result={'config':cfg,'train_windows':len(x)}
    if valid is not None:
        errs=[error(predict(model,d['x'],d['cv']),d['y']) for d in valid]
        result['validation_errors']=errs;result['validation_macro']=float(np.mean(errs))
    return (result,model) if return_model else result

def worker(i):
    return fit_one(config(i),TRAIN,VALID)

def full_evaluate(model,clips):
    return [error(predict(model,d['x'],d['cv']),d['y']) for d in clips]

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('manifest',type=Path);p.add_argument('capture_directory',type=Path);p.add_argument('previous_model',type=Path);p.add_argument('output',type=Path);p.add_argument('--runs',type=int,default=1000);p.add_argument('--workers',type=int,default=6);a=p.parse_args()
    if a.runs!=1000: p.error('This benchmark requires exactly 1,000 independent fits')
    a.output.mkdir(parents=True,exist_ok=True)
    manifest=json.loads(a.manifest.read_text())['recordings']; groups={s:[] for s in ('train','validation','test')}
    specs={s:[] for s in groups};start=time.time()
    # Do not load the test samples until validation selection is complete.
    for item in manifest:
        specs[item['split']].append(item)
        if item['split']!='test':
            d=load_clip(item,a.capture_directory);groups[item['split']].append(d)
            print('Extracted',item['split'],item['filename'],len(d['x']),flush=True)
    train=groups['train'];valid=groups['validation']
    # Deterministic validation subsets for model selection, fixed before sweep.
    valid_sub=[]
    for d in valid:
        ix=np.linspace(0,len(d['x'])-1,min(256,len(d['x']))).round().astype(int)
        valid_sub.append({k:d[k][ix] for k in ('x','y','cv')})
    existing=json.loads(a.previous_model.read_text())
    baseline_valid=[error(d['cv'],d['y']) for d in valid_sub]
    prior_valid=full_evaluate(existing,valid_sub)
    ledger=[]
    with (a.output/'sweep-ledger.jsonl').open('w') as f:
        with ProcessPoolExecutor(max_workers=a.workers, initializer=init_worker,initargs=(train,valid_sub)) as pool:
            for row in pool.map(worker,range(a.runs),chunksize=8):
                if not math.isfinite(row['validation_macro']):raise ValueError('nonfinite validation score')
                ledger.append(row);f.write(json.dumps(row,separators=(',',':'))+'\n')
                if len(ledger)%100==0:
                    f.flush();print(f'{len(ledger)}/1000 fits finished; best validation {min(r["validation_macro"] for r in ledger):.6f}',flush=True)
    if len(ledger)!=1000 or len({x['config']['seed'] for x in ledger})!=1000: raise RuntimeError('Incomplete run ledger')
    ranked=sorted(ledger,key=lambda r:r['validation_macro'])
    # Select 5 highest ranked distinct configurations before untouched test; fit exactly
    # reproducibly from recorded seeds. These materialization reruns are not counted in 1000.
    top=[]
    for row in ranked[:5]:
        r,m=fit_one(row['config'],train,valid_sub,return_model=True)
        assert abs(r['validation_macro']-row['validation_macro'])<1e-9
        m['sources']=[{k:p[k] for k in ('filename','sha256','source_url','license','attribution')} for p in specs['train']]
        top.append(m)
    candidates=[('previous',existing)]+[(f'candidate_{m["configuration"]["id"]}',m) for m in top]
    # Full validation selection distinct from subsampled ranking.
    full_val={n:full_evaluate(m,valid) for n,m in candidates}
    cv_val=[error(d['cv'],d['y']) for d in valid]
    winner=min(full_val,key=lambda n:np.mean(full_val[n]))
    if np.mean(full_val[winner])>=np.mean(cv_val): winner='constant_velocity'
    # Selection is now frozen, before opening test set.
    for item in specs['test']:
        d=load_clip(item,a.capture_directory);groups['test'].append(d)
        print('Untouched test',item['filename'],len(d['x']),flush=True)
    test=groups['test']
    cv_test=[error(d['cv'],d['y']) for d in test]
    prev_test=full_evaluate(existing,test)
    chosen=dict(candidates).get(winner)
    winner_test=full_evaluate(chosen,test) if chosen else cv_test
    # Gate model promotion vs both baseline and existing prior. Do not retune using the test set.
    accepted=winner.startswith('candidate_') and np.mean(winner_test)<min(np.mean(cv_test),np.mean(prev_test))
    summary={'method':'1000 independent randomized tanh feature networks, ridge-fitted output weights; group-disjoint file split; test opened only after selection',
             'requested_runs':1000,'completed_runs':len(ledger),'unique_seeds':len({r['config']['seed'] for r in ledger}),
             'source_recordings':len(manifest),'split_counts':{k:len(v) for k,v in groups.items()},
             'source_frames':sum(d['frames'] for g in groups.values() for d in g),
             'training_windows':sum(len(d['x']) for d in train),'validation_windows':sum(len(d['x']) for d in valid),'test_windows':sum(len(d['x']) for d in test),
             'validation_recordings':[p['filename'] for p in specs['validation']],'test_recordings':[p['filename'] for p in specs['test']],
             'validation_full':{**full_val,'constant_velocity':cv_val},'selected_before_test':winner,
             'test':{'constant_velocity':cv_test,'previous_prior':prev_test,'selected_candidate':winner_test},
             'test_macro':{'constant_velocity':float(np.mean(cv_test)),'previous_prior':float(np.mean(prev_test)),'selected_candidate':float(np.mean(winner_test))},
             'promoted_new_model':bool(accepted),'top5_configs':[m['configuration'] for m in top],
             'elapsed_s':round(time.time()-start,2),
             'limitations':['Lightweight independent output-layer fits, not full-model retraining or assistant base-model modification','File-level held-out split, performers may overlap; no subject-independent or visual realism claim','More frames do not guarantee diversity; all learned outputs still need contact/physics constraints']}
    if accepted:
        chosen['evaluation_summary']=summary['test_macro'];chosen['limitations']=summary['limitations'];(a.output/'selected-motion-prior.json').write_text(json.dumps(chosen,separators=(',',':'))+'\n')
    # Preserve validation-ranked candidates even if not promoted; only production default passes gate.
    (a.output/'candidate-models.json').write_text(json.dumps(top,separators=(',',':'))+'\n')
    (a.output/'sweep-summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps(summary['test_macro'],indent=2), 'promoted',accepted,flush=True)
if __name__=='__main__':main()
