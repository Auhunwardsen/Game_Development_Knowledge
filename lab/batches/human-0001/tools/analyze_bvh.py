#!/usr/bin/env python3
"""Analyze BVH reference motion using NumPy; output aggregate kinematic descriptors."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import numpy as np

def read_bvh(path):
    raw=path.read_bytes()
    text=raw.decode('utf-8-sig')
    parts=re.split(r'^\s*MOTION\s*$', text, maxsplit=1, flags=re.M)
    if len(parts)!=2: raise ValueError('Missing MOTION section')
    tokens=iter(re.findall(r'[^\s{}]+|[{}]',parts[0]))
    joints=[]
    channels=[]
    def require(s):
        t=next(tokens)
        if t!=s: raise ValueError(f'Expected {s}, got {t}')
    def joint(name,parent,end=False):
        require('{')
        require('OFFSET')
        offset=np.array([float(next(tokens)) for _ in range(3)])
        i=len(joints)
        joints.append((name,parent,offset))
        if end:
            require('}')
            return
        token=next(tokens)
        if token=='CHANNELS':
            count=int(next(tokens))
            for _ in range(count): channels.append((i,next(tokens)))
            token=next(tokens)
        while token!='}':
            if token=='JOINT': joint(next(tokens),i)
            elif token=='End':
                require('Site')
                joint(name+'__End',i,True)
            else: raise ValueError(f'Unexpected hierarchy token: {token}')
            token=next(tokens)
    require('HIERARCHY'); require('ROOT'); joint(next(tokens),-1)
    data=parts[1].strip().splitlines()
    count=int(data[0].split(':',1)[1])
    dt=float(data[1].split(':',1)[1])
    if count<3 or dt<=0: raise ValueError('Need three or more frames and a positive frame time')
    values=np.fromstring(' '.join(data[2:]),dtype=float,sep=' ')
    if values.size!=count*len(channels) or not np.isfinite(values).all(): raise ValueError('Invalid channel data')
    return joints,channels,values.reshape(count,len(channels)),dt,hashlib.sha256(raw).hexdigest()

def axis_rotation(a, axis):
    c=np.cos(a); s=np.sin(a); m=np.zeros((len(a),3,3))
    j=(axis+1)%3; k=(axis+2)%3
    m[:,axis,axis]=1; m[:,j,j]=c; m[:,k,k]=c; m[:,j,k]=-s; m[:,k,j]=s
    return m

def fk(joints,channels,values,scale):
    n=len(values); m=len(joints)
    pos=np.zeros((n,m,3))
    world=np.zeros((n,m,3,3))
    local=np.broadcast_to(np.eye(3),(n,m,3,3)).copy()
    trans=np.broadcast_to(np.array([j[2] for j in joints])*scale,(n,m,3)).copy()
    for k,(i,ch) in enumerate(channels):
        axis='XYZ'.index(ch[0].upper())
        if ch.lower().endswith('position'): trans[:,i,axis]+=values[:,k]*scale
        elif ch.lower().endswith('rotation'): local[:,i]=local[:,i]@axis_rotation(np.deg2rad(values[:,k]),axis)
        else: raise ValueError(f'Unknown channel: {ch}')
    for i,(_,parent,_) in enumerate(joints):
        if parent<0: pos[:,i]=trans[:,i]; world[:,i]=local[:,i]
        else:
            pos[:,i]=pos[:,parent]+np.einsum('fij,fj->fi',world[:,parent],trans[:,i])
            world[:,i]=world[:,parent]@local[:,i]
    return pos,local

def stats(a):
    a=np.asarray(a)
    return {k:round(float(v),4) for k,v in zip(('p05','median','p95','max'),[*np.percentile(a,[5,50,95]),np.max(a)])}

def analyze(path,scale,up,source):
    joints,channels,values,dt,sha=read_bvh(path)
    p,r=fk(joints,channels,values,scale)
    up='XYZ'.index(up); horizontal=[i for i in range(3) if i!=up]
    velocity=np.diff(p,axis=0)/dt
    speeds=np.linalg.norm(velocity,axis=-1)
    accelerations=np.linalg.norm(np.diff(velocity,axis=0)/dt,axis=-1)
    root_id=next((i for i,j in enumerate(joints) if j[0].lower() in ("hips","pelvis","hip")),0)
    rv=np.linalg.norm(velocity[:,root_id,horizontal],axis=1)
    root=p[:,root_id]; root_h=root[:,horizontal]
    angular=np.rad2deg(np.arccos(np.clip((np.einsum('fmij,fmij->fm',r[:-1],r[1:])-1)/2,-1,1)))/dt
    body={}
    for i,(name,_,_) in enumerate(joints):
        low=name.lower()
        if '__end' in low: continue
        if any(k in low for k in ('hip','pelvis','spine','chest','neck','head','hand','foot','ankle','leg','arm','wrist','knee','elbow','toe')):
            body[name]={'speed_m_s':stats(speeds[:,i]),'acceleration_m_s2':stats(accelerations[:,i]),'local_rotation_deg_s':stats(angular[:,i]),
                        'vertical_span_m':round(float(np.ptp(p[:,i,up])),4)}
    # Clip-local quiet support candidates only, not force-confirmed contact. Prefer foot/toe/ankle.
    feet={}
    for i,(name,_,_) in enumerate(joints):
        if '__End' in name or not any(k in name.lower() for k in ('foot','ankle','toe')): continue
        y=p[:,i,up]
        baseline=np.percentile(y,5)
        candidate=(speeds[:,i]<.18)&(y[1:]<baseline+.06)
        feet[name]={'low_slow_fraction':round(float(np.mean(candidate)),4),
                    'low_height_baseline_m':round(float(baseline),4),
                    'warning':'heuristic; raised support, turns and foot rolls require geometry review'}
    # Compare movement across seconds to locate candidate action phases, not classify them.
    win=max(1,round(1/dt)); windows=[]
    for j in range(0,len(rv),win):
        a=rv[j:j+win]
        windows.append({'start_s':round(j*dt,3),'end_s':round((j+len(a))*dt,3),
                        'root_horizontal_m_s':round(float(np.mean(a)),4),
                        'mean_joint_speed_m_s':round(float(np.mean(speeds[j:j+win])),4)})
    return {'source':source,'filename':path.name,'sha256':sha,'frames':len(values),'fps':round(1/dt,4),
           'duration_s':round((len(values)-1)*dt,4),'animated_joint_count':sum('__End' not in j[0] for j in joints),
           'scale_to_m':scale,'up_axis':'XYZ'[up],'root_measure_joint':joints[root_id][0],
           'horizontal_root_path_m':round(float(np.sum(np.linalg.norm(np.diff(root_h,axis=0),axis=1))),4),
           'root_horizontal_speed_m_s':stats(rv),'root_horizontal_acceleration_m_s2':stats(np.linalg.norm(np.diff(velocity[:,root_id,horizontal],axis=0)/dt,axis=1)),'pelvis_vertical_span_m':round(float(np.ptp(root[:,up])),4),
           'joint_descriptors':body,'support_candidates':feet,'one_second_windows':windows,
           'limitations':['Assumes specified units and up axis; verify using source metadata','Kinematic features are not anatomical angles, forces, intent or quality ratings; finite-difference acceleration is noise-sensitive','Percentiles are clip-specific; use diverse held-out subjects, do not treat as universal targets']}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path); parser.add_argument('output',type=Path)
    parser.add_argument('--scale-to-m',type=float,required=True); parser.add_argument('--up',choices=['X','Y','Z'],required=True)
    parser.add_argument('--source',default='user supplied')
    args=parser.parse_args()
    if not np.isfinite(args.scale_to_m) or args.scale_to_m<=0: parser.error('Scale must be positive')
    info=analyze(args.input,args.scale_to_m,args.up,args.source)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(info,indent=2)+'\n')
    print(json.dumps({k:v for k,v in info.items() if k not in ('joint_descriptors','support_candidates','one_second_windows')},indent=2))
if __name__=='__main__': main()
