#!/usr/bin/env python3
"""Bind canonical rotation animation to a compatible skinned GLB without mutating inputs."""
import argparse, base64, json, math, os, tempfile
from pathlib import Path
import numpy as np
from studio_delivery import glb_pack, glb_unpack, digest, MAX
PREFIX='data:application/octet-stream;base64,'

def load(path):
    if not 0 < path.stat().st_size <= MAX:
        raise ValueError('Input exceeds file budget')
    j=glb_unpack(path.read_bytes()) if path.suffix.lower()=='.glb' else json.loads(path.read_text())
    if j.get('asset',{}).get('version')!='2.0' or len(j.get('buffers',[]))!=1:
        raise ValueError('Single embedded glTF 2 buffer required')
    b=j['buffers'][0]; uri=b.get('uri','')
    if not uri.startswith(PREFIX): raise ValueError('External buffers unsupported')
    data=base64.b64decode(uri[len(PREFIX):],validate=True)
    if len(data)!=b['byteLength']: raise ValueError('Buffer length mismatch')
    return j,data

def node_index(j):
    out={}; parents={}
    for i,n in enumerate(j['nodes']):
        name=n.get('name')
        if name:
            if name in out: raise ValueError('Ambiguous joint name: '+name)
            out[name]=i
        for c in n.get('children',[]):
            if not isinstance(c,int) or not 0<=c<len(j['nodes']) or c in parents: raise ValueError('Invalid hierarchy')
            parents[c]=i
    for i in range(len(j['nodes'])):
        seen=set()
        while i in parents:
            if i in seen: raise ValueError('Hierarchy cycle')
            seen.add(i);i=parents[i]
    return out,parents

def identity(n):
    q=np.asarray(n.get('rotation',[0,0,0,1]),float)
    t=np.asarray(n.get('translation',[0,0,0]),float)
    s=np.asarray(n.get('scale',[1,1,1]),float)
    if 'matrix' in n or q.shape!=(4,) or t.shape!=(3,) or s.shape!=(3,) or not np.isfinite(t).all() or not np.allclose(s,1) or not np.allclose(q[:3],0,atol=1e-5) or not np.isclose(abs(q[3]),1):
        raise ValueError('Noncanonical rest transform: '+str(n.get('name')))
    return t

def qmul(a,b):
    a,b=np.asarray(a,float),np.asarray(b,float)
    return np.r_[a[3]*b[:3]+b[3]*a[:3]+np.cross(a[:3],b[:3]),a[3]*b[3]-np.dot(a[:3],b[:3])]

def qinv(q):
    return np.r_[-q[:3],q[3]]

def qrotate(q,v):
    return qmul(qmul(q,np.r_[v,0.]),qinv(q))[:3]

def rest_transform(n):
    q=np.asarray(n.get('rotation',[0,0,0,1]),float)
    t=np.asarray(n.get('translation',[0,0,0]),float)
    s=np.asarray(n.get('scale',[1,1,1]),float)
    if 'matrix' in n or q.shape!=(4,) or t.shape!=(3,) or s.shape!=(3,) or not np.isfinite(t).all() or not np.isfinite(q).all() or not np.allclose(s,1) or not np.isclose(np.linalg.norm(q),1,atol=1e-5):
        raise ValueError('Unsupported rest transform: '+str(n.get('name')))
    return t,q/np.linalg.norm(q)

def bind_rest(j,parents,indexes):
    local={i:rest_transform(j['nodes'][i]) for i in indexes}
    world={}
    def visit(i):
        if i not in world:
            t,q=local[i]
            if i in parents:
                if parents[i] not in local:raise ValueError('Unmapped rest ancestor')
                pt,pq=visit(parents[i]);t=pt+qrotate(pq,t);q=qmul(pq,q)
            world[i]=(t,q/np.linalg.norm(q))
        return world[i]
    for i in local:visit(i)
    return local,world

def convert_rotation(q,source_local,source_world,target_local,target_world):
    """Transfer the source bind-relative world delta into the target joint basis."""
    delta=qmul(qinv(source_local),q)
    basis=qmul(qinv(target_world),source_world)
    result=qmul(target_local,qmul(qmul(basis,delta),qinv(basis)))
    return result/np.linalg.norm(result)

def accessor(j,b,i,width):
    a=j['accessors'][i];v=j['bufferViews'][a['bufferView']]
    if a['componentType']!=5126 or a['type']!={1:'SCALAR',3:'VEC3',4:'VEC4'}[width] or 'sparse' in a or v.get('buffer',0)!=0 or v.get('byteStride',width*4)!=width*4 or not 1<=a['count']<=10000:
        raise ValueError('Unsupported animation accessor')
    off=v.get('byteOffset',0)+a.get('byteOffset',0);size=a['count']*width*4
    if off<0 or off%4 or off+size>len(b) or a.get('byteOffset',0)+size>v['byteLength']:raise ValueError('Animation accessor out of bounds')
    x=np.frombuffer(b,dtype='<f4',count=a['count']*width,offset=off).reshape(-1,width).copy()
    if not np.isfinite(x).all():raise ValueError('Nonfinite animation value')
    return x

def bind(source,target,mapping,output,root_scale=1.0,allow_rest_axes=False):
    source,target,output=map(Path,(source,target,output))
    if output.suffix.lower()!='.glb' or output.exists() or output.is_symlink(): raise ValueError('Choose a new .glb output path')
    if not math.isfinite(root_scale) or not 0<root_scale<=100: raise ValueError('Invalid root travel scale')
    sj,sb=load(source);tj,tb=load(target)
    sn,sp=node_index(sj);tn,tp=node_index(tj)
    if not isinstance(mapping,dict) or not mapping or len(mapping)>128 or len(set(mapping.values()))!=len(mapping):raise ValueError('Invalid unique bone mapping')
    idx={sn[s]:tn[t] for s,t in mapping.items()}
    # Require a single actually attached target skin containing every destination joint.
    skins=tj.get('skins',[])
    valid=[s for i,s in enumerate(skins) if any(n.get('skin')==i and 'mesh' in n for n in tj['nodes']) and set(idx.values())<=set(s['joints'])]
    if len(valid)!=1: raise ValueError('Mapped joints must belong to one attached skin')
    if allow_rest_axes:
        sl,sw=bind_rest(sj,sp,idx.keys());tl,tw=bind_rest(tj,tp,idx.values())
    for si,ti in idx.items():
        if allow_rest_axes:
            a,b=sl[si][0],tl[ti][0]
        else:
            a=identity(sj['nodes'][si]);b=identity(tj['nodes'][ti])
        if si in sp:
            if sp[si] not in idx or tp.get(ti)!=idx[sp[si]]:raise ValueError('Mapped hierarchy differs')
            if allow_rest_axes:
                a=sw[si][0]-sw[sp[si]][0];b=tw[ti][0]-tw[tp[ti]][0]
            if np.linalg.norm(a)<1e-7 or np.linalg.norm(b)<1e-7 or np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b))<.999:
                raise ValueError('Rest bone direction differs: '+str(sj['nodes'][si].get('name')))
        elif ti in tp:raise ValueError('Target root has parent; unsupported coordinate frame')
    if len(sj.get('animations',[]))!=1:raise ValueError('Exactly one source animation required')
    anim=sj['animations'][0];data=bytearray(tb);views=tj.setdefault('bufferViews',[]);acc=tj.setdefault('accessors',[])
    def append(a,width):
        data.extend(b'\0'*(-len(data)%4));off=len(data);raw=a.astype('<f4').tobytes();data.extend(raw)
        views.append({'buffer':0,'byteOffset':off,'byteLength':len(raw)})
        x={'bufferView':len(views)-1,'componentType':5126,'count':len(a),'type':{1:'SCALAR',3:'VEC3',4:'VEC4'}[width]}
        if width==1:x.update(min=[float(a[0,0])],max=[float(a[-1,0])])
        acc.append(x);return len(acc)-1
    channels=[];samplers=[];seen=set();times={}
    if not 1<=len(anim['channels'])<=256:raise ValueError('Invalid animation channel count')
    for c in anim['channels']:
        n=c['target']['node'];path=c['target']['path'];k=(n,path)
        if n not in idx or k in seen or path not in ('rotation','translation') or (path=='translation' and n in sp):raise ValueError('Unmapped, duplicate or unsupported track')
        seen.add(k);s=anim['samplers'][c['sampler']]
        if s.get('interpolation','LINEAR')!='LINEAR':raise ValueError('Only LINEAR tracks supported')
        t=accessor(sj,sb,s['input'],1);w=4 if path=='rotation' else 3;x=accessor(sj,sb,s['output'],w)
        if len(t)!=len(x) or t[0,0]<0 or np.any(np.diff(t[:,0])<=0):raise ValueError('Invalid animation timeline')
        if path=='rotation':
            if not np.allclose(np.linalg.norm(x,axis=1),1,atol=1e-4):raise ValueError('Non-unit quaternion')
            if allow_rest_axes:
                dest=idx[n];x=np.array([convert_rotation(q,sl[n][1],sw[n][1],tl[dest][1],tw[dest][1]) for q in x])
            for i in range(1,len(x)):
                if np.dot(x[i-1],x[i])<0:x[i]*=-1
        else:x=(x-(sl[n][0] if allow_rest_axes else identity(sj['nodes'][n])))*root_scale+(tl[idx[n]][0] if allow_rest_axes else identity(tj['nodes'][idx[n]]))
        if not np.isfinite(x.astype('<f4')).all():raise ValueError('Retarget overflow')
        if s['input'] not in times:times[s['input']]=append(t,1)
        samplers.append({'input':times[s['input']],'output':append(x,w),'interpolation':'LINEAR'})
        channels.append({'sampler':len(samplers)-1,'target':{'node':idx[n],'path':path}})
    tj.setdefault('animations',[]).append({'name':'GDK_'+str(anim.get('name','retargeted')),'channels':channels,'samplers':samplers})
    tj['buffers'][0].update(byteLength=len(data),uri=PREFIX+base64.b64encode(data).decode())
    result=glb_pack(tj)
    if len(result)>MAX:raise ValueError('Output exceeds budget')
    reread=glb_unpack(result)
    if base64.b64decode(reread['buffers'][0]['uri'][len(PREFIX):])[:len(tb)]!=tb:raise ValueError('Original target data changed')
    output.parent.mkdir(parents=True,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=output.parent,suffix='.glb')
    try:
        with os.fdopen(fd,'wb') as f:f.write(result)
        os.link(tmp,output)
    finally:os.unlink(tmp)
    return {'status':'REVIEW','channels':len(channels),'mapped_joints':len(idx),'output_sha256':digest(output),'rest_axis_conversion':bool(allow_rest_axes),'checks':['compatible rest directions','mapped hierarchy','unit quaternions','original buffer unchanged'],'unchecked':['incompatible rest poses and nonuniform transforms','twist IK','native engine import','human approval'],'training_approved':False}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('source',type=Path);p.add_argument('target',type=Path);p.add_argument('mapping',type=Path);p.add_argument('output',type=Path);p.add_argument('--root-scale',type=float,default=1);p.add_argument('--allow-rest-axes',action='store_true')
    a=p.parse_args()
    try: print(json.dumps(bind(a.source,a.target,json.loads(a.mapping.read_text()),a.output,a.root_scale,a.allow_rest_axes),indent=2))
    except (ValueError,TypeError,KeyError,IndexError,OSError) as e:p.exit(2,'REJECT: '+str(e)+'\n')
if __name__=='__main__':main()
