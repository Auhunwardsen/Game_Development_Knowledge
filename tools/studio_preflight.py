#!/usr/bin/env python3
"""V20 offline asset preflight: bounded parsing, non-destructive OBJ repair and batch conversions."""
from __future__ import annotations
import argparse, hashlib, json, math, os, pathlib, re, shutil, struct, subprocess, tempfile
import numpy as np
from PIL import Image
import studio_delivery as D
P=pathlib.Path
MAX=64*1024*1024
DT={5120:np.dtype('i1'),5121:np.dtype('u1'),5122:np.dtype('<i2'),5123:np.dtype('<u2'),5125:np.dtype('<u4'),5126:np.dtype('<f4')}
WIDTH={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def bounded(path):
    p=P(path)
    if not p.is_file() or not 0<p.stat().st_size<=MAX:raise ValueError('File missing, empty or exceeds 64 MiB preflight budget')
    return p

def read_glb(p):
    raw=bounded(p).read_bytes()
    if len(raw)<20 or struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)):raise ValueError('Invalid GLB header')
    i=12;chunks=[]
    while i<len(raw):
        if len(chunks)>=2:raise ValueError('Unexpected extra GLB chunk')
        if i+8>len(raw):raise ValueError('Truncated GLB chunk')
        n,k=struct.unpack_from('<I4s',raw,i);i+=8
        if n%4 or i+n>len(raw):raise ValueError('Invalid GLB chunk size')
        chunks.append((k,memoryview(raw)[i:i+n]));i+=n
    if len(chunks)!=2 or chunks[0][0]!=b'JSON' or chunks[1][0]!=b'BIN\0' or len(chunks[0][1])>8*1024*1024:raise ValueError('Only bounded self-contained GLB JSON/BIN supported')
    j=json.loads(bytes(chunks[0][1]));
    if not isinstance(j,dict):raise ValueError('Invalid GLB JSON object')
    data=chunks[1][1];bs=j.get('buffers',[])
    if j.get('asset',{}).get('version')!='2.0' or len(bs)!=1 or 'uri' in bs[0] or not isinstance(bs[0].get('byteLength'),int) or not 0<=len(data)-bs[0]['byteLength']<=3:raise ValueError('Invalid buffer declaration')
    return j,data[:bs[0]['byteLength']]

def inspect_glb(p):
    j,data=read_glb(p);findings=[];metrics={'triangles':0,'degenerate':0,'primitives':0,'skinned_primitives':0,'materials':len(j.get('materials',[])),'textures':len(j.get('textures',[]))};views=j.get('bufferViews',[]);access=j.get('accessors',[])
    def add(status,code,detail):findings.append({'status':status,'code':code,'detail':str(detail)[:300]})
    def view(i):
        if type(i) is not int or not 0<=i<len(views):raise ValueError('Invalid bufferView index')
        v=views[i];o=v.get('byteOffset',0);n=v.get('byteLength');
        if v.get('buffer')!=0 or type(o) is not int or type(n) is not int or o<0 or n<0 or o+n>len(data):raise ValueError('BufferView outside BIN')
        return v,o,n
    def acc(i):
        if type(i) is not int or not 0<=i<len(access):raise ValueError('Invalid accessor index')
        a=access[i];t=DT.get(a.get('componentType'));w=WIDTH.get(a.get('type'));n=a.get('count');offset=a.get('byteOffset',0)
        if t is None or w is None or type(n) is not int or not 0<n<=2_000_000 or type(offset) is not int or offset<0:raise ValueError('Invalid or oversized accessor')
        if 'sparse' in a or 'bufferView' not in a:raise NotImplementedError('Sparse or implicit accessor requires independent validator')
        v,o,length=view(a['bufferView']);stride=v.get('byteStride',w*t.itemsize)
        if type(stride) is not int or stride<w*t.itemsize or stride%t.itemsize or (o+offset)%t.itemsize or offset+(n-1)*stride+w*t.itemsize>length:raise ValueError('Accessor outside its bufferView')
        r=np.ndarray((n,w),t,buffer=data,offset=o+offset,strides=(stride,t.itemsize));return a,r
    if len(access)>4096 or len(views)>4096 or len(j.get('nodes',[]))>4096:raise ValueError('GLB structural budget exceeded')
    for i in range(len(views)):
        try:view(i)
        except ValueError as e:add('FAIL','buffer_view',f'{i}: {e}')
    for i in range(len(access)):
        try:
            a,r=acc(i)
            if r.dtype.kind=='f' and not np.isfinite(r).all():add('FAIL','nonfinite',f'accessor {i}')
        except NotImplementedError as e:add('REVIEW','accessor',f'{i}: {e}')
        except ValueError as e:add('FAIL','accessor',f'{i}: {e}')
    nodes=j.get('nodes',[]);parents={}
    for i,n in enumerate(nodes):
        for c in n.get('children',[]):
            if type(c) is not int or not 0<=c<len(nodes) or c in parents:add('FAIL','node_parent',f'{i} -> {c}')
            else:parents[c]=i
        if 'rotation' in n and (len(n['rotation'])!=4 or not all(isinstance(v,(int,float)) and math.isfinite(v) for v in n['rotation']) or abs(math.hypot(*n['rotation'])-1)>.01):add('FAIL','rotation',i)
    done=set()
    for i in range(len(nodes)):
        seen=set();k=i
        while k in parents and k not in done:
            if k in seen:add('FAIL','node_cycle',i);break
            seen.add(k);k=parents[k]
        done.update(seen)
    for mi,m in enumerate(j.get('meshes',[])):
        for pi,part in enumerate(m.get('primitives',[])):
            label=f'mesh {mi}/{pi}';metrics['primitives']+=1
            try:
                attrs=part.get('attributes',{});pa,v=acc(attrs['POSITION']);
                if pa['type']!='VEC3' or pa['componentType']!=5126 or not np.isfinite(v).all():raise ValueError('Invalid POSITION')
                if part.get('mode',4)!=4:add('REVIEW','primitive_mode',label);continue
                if 'indices' in part:
                    ia,idx=acc(part['indices']);
                    if ia['type']!='SCALAR' or ia['componentType'] not in (5121,5123,5125):raise ValueError('Invalid index accessor')
                    idx=idx.reshape(-1)
                else:idx=np.arange(len(v),dtype=np.int32)
                if len(idx)%3 or len(idx)==0 or int(idx.max())>=len(v):raise ValueError('Invalid triangle indices')
                faces=idx.reshape(-1,3);metrics['triangles']+=len(faces);bad=0
                for lo in range(0,len(faces),16384):
                    batch=v[faces[lo:lo+16384]];bad+=int(np.count_nonzero(np.linalg.norm(np.cross(batch[:,1]-batch[:,0],batch[:,2]-batch[:,0]),axis=1)<=1e-12))
                metrics['degenerate']+=bad
                if bad:add('FAIL','degenerate',f'{label}: {bad}')
                if 'NORMAL' in attrs:
                    _,n=acc(attrs['NORMAL']);
                    if len(n)!=len(v) or n.shape[1]!=3 or not np.isfinite(n).all() or np.any(np.abs(np.linalg.norm(n,axis=1)-1)>.03):add('FAIL','normals',label)
                else:add('REVIEW','normals_missing',label)
                if 'TEXCOORD_0' in attrs:
                    _,uv=acc(attrs['TEXCOORD_0']);
                    if len(uv)!=len(v) or uv.shape[1]!=2 or not np.isfinite(uv).all():add('FAIL','uv',label)
                if 'WEIGHTS_0' in attrs or 'JOINTS_0' in attrs:
                    metrics['skinned_primitives']+=1;wa,w=acc(attrs['WEIGHTS_0']);ja,joints=acc(attrs['JOINTS_0']);
                    if wa.get('normalized') and w.dtype.kind=='u':w=w.astype(np.float32)/np.iinfo(w.dtype).max
                    if w.shape!=(len(v),4) or joints.shape!=(len(v),4) or joints.dtype.kind!='u' or not np.isfinite(w).all() or np.any(w<0) or np.any(np.abs(w.sum(1)-1)>.02):add('FAIL','skin_weights',label)
                    for node in nodes:
                        if node.get('mesh')==mi and 'skin' in node:
                            skin=j.get('skins',[])[node['skin']];
                            if int(joints.max())>=len(skin.get('joints',[])):add('FAIL','joint_index',label)
                    if 'WEIGHTS_1' in attrs:add('REVIEW','extra_weights',label)
            except NotImplementedError as e:add('REVIEW','primitive',f'{label}: {e}')
            except (ValueError,KeyError,IndexError,TypeError) as e:add('FAIL','primitive',f'{label}: {e}')
    for i,m in enumerate(j.get('materials',[])):
        pbr=m.get('pbrMetallicRoughness',{});factors=[pbr.get('metallicFactor',1),pbr.get('roughnessFactor',1)]+pbr.get('baseColorFactor',[1,1,1,1])
        if any(not isinstance(x,(int,float)) or not math.isfinite(x) or not 0<=x<=1 for x in factors):add('FAIL','material_factor',i)
    for i,img in enumerate(j.get('images',[])):
        if 'uri' in img and not img['uri'].startswith('data:'):add('FAIL','external_image',i)
        if 'bufferView' in img:
            try:view(img['bufferView'])
            except ValueError as e:add('FAIL','image_buffer',e)
    if not metrics['primitives']:add('REVIEW','no_mesh','No mesh primitives; animation-only assets may be intentional')
    return metrics,findings

def obj_scan(path):
    p=bounded(path);verts=[];lines=[];bad=[];seen=set();tri=0;context={}
    for line in p.read_text(encoding='utf-8').splitlines(keepends=True):
        f=line.strip().split('#',1)[0].split();idx=len(lines);lines.append(line)
        if not f:continue
        if f[0] in ('usemtl','g','o','s'):context[f[0]]=tuple(f[1:])
        if f[0]=='v':
            if len(f)!=4:raise ValueError('Only xyz OBJ vertex positions supported')
            v=tuple(float(x) for x in f[1:]);
            if not all(math.isfinite(x) for x in v):raise ValueError('Nonfinite vertex')
            verts.append(v)
        if f[0]=='f':
            if len(f)!=4:raise ValueError('Only triangular OBJ faces supported; triangulate in native editor first')
            raw=tuple(f[1:]);indices=[]
            for x in raw:
                vi=int(x.split('/')[0]);vi=vi-1 if vi>0 else len(verts)+vi;
                if vi<0 or vi>=len(verts):raise ValueError('Face index out of range')
                indices.append(vi)
            tri+=1;a,b,c=(np.asarray(verts[i]) for i in indices);key=(tuple(sorted(context.items())),min(raw,raw[1:]+raw[:1],raw[2:]+raw[:2]));positive=all(not n.startswith('-') and '/-' not in n for n in raw);
            if len(set(indices))<3 or np.linalg.norm(np.cross(b-a,c-a))<=1e-12:bad.append((idx,'degenerate'))
            elif positive and key in seen:bad.append((idx,'duplicate_exact_winding'))
            elif positive:seen.add(key)
    if not verts or not tri:raise ValueError('OBJ has no triangles')
    return lines,bad,{'vertices':len(verts),'triangles':tri,'repairable_faces':len(bad)}

def repair_obj(source,target):
    source=bounded(source);target=P(target)
    if source.suffix.lower()!='.obj' or target.suffix.lower()!='.obj' or target.exists() or target.is_symlink():raise ValueError('Choose a new OBJ target')
    before=D.digest(source);lines,bad,metrics=obj_scan(source);remove={i for i,_ in bad};target.parent.mkdir(parents=True,exist_ok=True);fd,name=tempfile.mkstemp(dir=target.parent,suffix='.obj');os.close(fd);tmp=P(name)
    try:
        tmp.write_text(''.join(line for i,line in enumerate(lines) if i not in remove),encoding='utf-8');_,remaining,after=obj_scan(tmp)
        if remaining or D.digest(source)!=before:raise ValueError('Repair verification failed')
        os.link(tmp,target);return {'schema':'gdk-repair-evidence/1','status':'REVIEW','source_sha256':before,'output_sha256':D.digest(target),'before':metrics,'after':after,'removed':len(bad),'unchecked':['native import','material/UV fidelity','human approval']}
    finally:tmp.unlink(missing_ok=True)

def audio(p):
    if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):raise ValueError('FFmpeg unavailable')
    m=D.audio_probe(p)
    if not 0<m['duration_s']<=180:raise ValueError('Audio must be <=180 seconds')
    r=subprocess.run(['ffmpeg','-nostdin','-hide_banner','-i',str(p),'-vn','-map','0:a:0','-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True,timeout=90,check=True)
    summary=r.stderr.rsplit('Summary:',1)[-1];l=re.search(r'\bI:\s*([-+\d.]+)\s*LUFS',summary);peak=re.search(r'\bPeak:\s*([-+\d.]+|-inf)\s*dBFS',summary,re.I)
    m['integrated_lufs']=float(l.group(1)) if l else None;m['true_peak_dbtp']=float(peak.group(1)) if peak and peak.group(1)!='-inf' else None;find=[]
    if m['true_peak_dbtp'] is None:find.append({'status':'REVIEW','code':'peak_missing','detail':'No finite true peak, possibly silence'})
    elif m['true_peak_dbtp']>-1:find.append({'status':'FAIL','code':'peak','detail':'Above -1 dBTP delivery headroom'})
    return m,find

def inspect(path):
    p=bounded(path);ext=p.suffix.lower();find=[]
    if ext=='.glb':m,find=inspect_glb(p)
    elif ext=='.gltf':
        packed=D.glb_pack(json.loads(p.read_text(encoding='utf-8')))
        if len(packed)>MAX:raise ValueError('Packed glTF exceeds preflight budget')
        with tempfile.TemporaryDirectory() as d:
            q=P(d)/'input.glb';q.write_bytes(packed);m,find=inspect_glb(q)
    elif ext=='.obj':_,bad,m=obj_scan(p);find=[{'status':'FAIL','code':code,'detail':f'line {i+1}'} for i,code in bad[:100]]
    elif ext in D.AUDIO:m,find=audio(p)
    elif ext in D.IMAGES:
        with Image.open(p) as im:
            if im.width*im.height>16_777_216:raise ValueError('Image pixel budget exceeded')
            im.verify()
        with Image.open(p) as im:m={'width':im.width,'height':im.height,'mode':im.mode,'frames':getattr(im,'n_frames',1)}
    else:raise ValueError('Unsupported preflight format')
    return {'schema':'gdk-asset-preflight/1','file':p.name,'sha256':D.digest(p),'status':'FAIL' if any(x['status']=='FAIL' for x in find) else 'REVIEW','metrics':m,'findings':find,'unchecked':['rights and attribution','native engine compatibility','independent visual/audio approval'],'training_approved':False}

def batch(manifest):
    p=bounded(manifest);j=json.loads(p.read_text());jobs=j.get('jobs')
    if j.get('schema')!='gdk-batch/1' or not isinstance(jobs,list) or not 1<=len(jobs)<=16:raise ValueError('Invalid batch, max 16 jobs')
    root=p.parent.resolve();results=[]
    def resolve(name):
        if not isinstance(name,str) or P(name).is_absolute():raise ValueError('Use relative project paths')
        q=(root/name).resolve();q.relative_to(root);return q
    for i,x in enumerate(jobs):
        try:
            src=resolve(x['source']);dst=resolve(x['output']);results.append({'job':i,'conversion':D.convert(src,dst),'preflight':inspect(dst)})
        except Exception as e:results.append({'job':i,'status':'FAIL','error':str(e)[:300]})
    return {'schema':'gdk-batch-report/1','status':'FAIL' if any(x.get('status')=='FAIL' or x.get('preflight',{}).get('status')=='FAIL' for x in results) else 'REVIEW','jobs':results}

def main():
    p=argparse.ArgumentParser(description=__doc__);g=p.add_subparsers(dest='cmd',required=True);a=g.add_parser('inspect');a.add_argument('file');a=g.add_parser('repair-obj');a.add_argument('source');a.add_argument('output');a=g.add_parser('batch');a.add_argument('manifest');a=g.add_parser('doctor');ns=p.parse_args()
    try:
        if ns.cmd=='inspect':r=inspect(ns.file)
        elif ns.cmd=='repair-obj':r=repair_obj(ns.source,ns.output)
        elif ns.cmd=='batch':r=batch(ns.manifest)
        else:r={'schema':'gdk-tool-readiness/1','tools':{t:bool(shutil.which(t)) for t in ('ffmpeg','ffprobe','blender','godot','Unity','UnrealEditor-Cmd','node','chromium')},'note':'Executable discovery only; run native smoke separately'}
        print(json.dumps(r,indent=2,allow_nan=False));return 1 if r.get('status')=='FAIL' else 0
    except (ValueError,OSError,KeyError,TypeError,IndexError,AttributeError,RecursionError,subprocess.SubprocessError) as e:print(json.dumps({'status':'FAIL','error':str(e)[:500]}));return 2
if __name__=='__main__':raise SystemExit(main())
