"""Small GLB reader, kept separate from Blender so the grader does not trust the tool that made the file. glTF axes: Y up, models face +Z, meters."""
import json,struct
import numpy as np
CT={5120:np.int8,5121:np.uint8,5122:np.int16,5123:np.uint16,5125:np.uint32,5126:np.float32};NC={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}
def qmat(q):
 x,y,z,w=np.moveaxis(np.asarray(q,float),-1,0);return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(np.shape(q)[:-1]+(3,3))
class Glb:
 def __init__(s,path):
  with open(path,'rb') as fp:b=fp.read()
  assert b[:4]==b'glTF','not a .glb file';o=12;s.bin=b''
  while o<len(b):
   n,t=struct.unpack('<II',b[o:o+8]);d=b[o+8:o+8+n];o+=8+n
   if t==0x4E4F534A:s.j=json.loads(d)
   elif t==0x004E4942:s.bin=d
  s.nodes=s.j.get('nodes',[]);s.name={n.get('name',str(i)):i for i,n in enumerate(s.nodes)};s.parent={c:i for i,n in enumerate(s.nodes) for c in n.get('children',[])}
 def acc(s,i):
  """Values of an accessor. Sparse ones too: exporters store face shapes that way, as a base (or zeros) plus a list of changed rows."""
  a=s.j['accessors'][i];n=NC[a['type']];T=np.dtype(CT[a['componentType']])
  if 'bufferView' in a:
   v=s.j['bufferViews'][a['bufferView']];o=v.get('byteOffset',0)+a.get('byteOffset',0);st=v.get('byteStride') or n*T.itemsize
   r=np.ndarray((a['count'],n),T,s.bin,o,(st,T.itemsize)).copy()
  else:r=np.zeros((a['count'],n),T)
  if 'sparse' in a:
   p=a['sparse'];rd=lambda d,t,m:np.frombuffer(s.bin,t,p['count']*m,s.j['bufferViews'][d['bufferView']].get('byteOffset',0)+d.get('byteOffset',0)).reshape(-1,m);r[rd(p['indices'],np.dtype(CT[p['indices']['componentType']]),1)[:,0].astype(int)]=rd(p['values'],T,n)
  if a.get('normalized'):r=r/np.iinfo(T).max
  return r
 def trs(s,i):
  n=s.nodes[i];return np.array(n.get('translation',[0,0,0]),float),np.array(n.get('rotation',[0,0,0,1]),float),np.array(n.get('scale',[1,1,1]),float)
 @staticmethod
 def mat(t,q,c):M=np.eye(4);M[:3,:3]=qmat(q)*c;M[:3,3]=t;return M
 def world(s,pose=None):
  """World matrix of every node; pose maps node index to (t,q,s) overrides."""
  W={}
  def f(i):
   if i not in W:M=s.mat(*((pose or {}).get(i) or s.trs(i)));W[i]=f(s.parent[i])@M if i in s.parent else M
   return W[i]
  for i in range(len(s.nodes)):f(i)
  return W
 def mesh(s,name,world=False):
  """Vertices, triangles, normals, uvs and skin data of a named node."""
  n=s.nodes[s.name[name]];P=[];F=[];N=[];U=[];J=[];K=[];o=0
  for p in s.j['meshes'][n['mesh']]['primitives']:
   a=p['attributes'];v=s.acc(a['POSITION']).astype(float);P.append(v);F.append(s.acc(p['indices']).reshape(-1,3).astype(int)+o);o+=len(v)
   if 'NORMAL' in a:N.append(s.acc(a['NORMAL']))
   if 'TEXCOORD_0' in a:U.append(s.acc(a['TEXCOORD_0']))
   if 'JOINTS_0' in a:J.append(s.acc(a['JOINTS_0']).astype(int));K.append(s.acc(a['WEIGHTS_0']).astype(float))
  c=lambda x:np.concatenate(x) if x else None;P=c(P)
  if world:M=s.world()[s.name[name]];P=P@M[:3,:3].T+M[:3,3]
  return dict(v=P,f=c(F),n=c(N),uv=c(U),joints=c(J),weights=c(K))
 def clip(s,name,fps=60):
  """Sample a clip: times and a list of poses."""
  a=next(a for a in s.j['animations'] if a['name']==name);C=[];end=0.
  for c in a['channels']:
   m=a['samplers'][c['sampler']];t=s.acc(m['input'])[:,0].astype(float);v=s.acc(m['output']).astype(float);C.append((c['target']['node'],c['target']['path'],t,v[1::3] if m.get('interpolation')=='CUBICSPLINE' else v));end=max(end,t[-1])
  T=np.arange(int(round(end*fps))+1)/fps;out=[{} for _ in T];base={i:s.trs(i) for i in range(len(s.nodes))}
  for i in {c[0] for c in C}:
   for p in out:p[i]=list(base[i])
  for i,path,t,v in C:
   if path=='rotation':
    for k in range(1,len(v)):
     if v[k]@v[k-1]<0:v[k]=-v[k]
   x=np.stack([np.interp(T,t,v[:,k]) for k in range(v.shape[1])],1)
   if path=='rotation':x/=np.linalg.norm(x,axis=1,keepdims=True)
   for p,q in zip(out,x):p[i][{'translation':0,'rotation':1,'scale':2}[path]]=q
  return T,out
 def track(s,clip,names,fps=60):
  """World positions and rotation matrices of nodes over a clip."""
  T,P=s.clip(clip,fps);W=[s.world(p) for p in P];return T,{n:np.array([w[s.name[n]][:3,3] for w in W]) for n in names},{n:np.array([w[s.name[n]][:3,:3] for w in W]) for n in names}
 def skin(s,name,pose=None):
  """Deformed vertices of a skinned mesh, computed here rather than by an engine."""
  m=s.mesh(name);n=s.nodes[s.name[name]];k=s.j['skins'][n['skin']];B=s.acc(k['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float);W=s.world(pose);M=np.array([W[j]@b for j,b in zip(k['joints'],B)])
  h=np.c_[m['v'],np.ones(len(m['v']))];return np.einsum('vk,vkij,vj->vi',m['weights'],M[m['joints']],h)[:,:3]
def weld(v,f,e=1e-5):
 """Join vertices that exporters split at seams, so the real surface can be tested."""
 _,i=np.unique(np.round(v/e).astype(np.int64),axis=0,return_inverse=True);i=i.ravel();u=np.zeros((i.max()+1,3));u[i]=v;return u,i[f]
def open_edges(f):
 e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);_,c=np.unique(e,axis=0,return_counts=True);return int((c!=2).sum())
def volume(v,f):a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];return float(np.einsum('ij,ij->i',a,np.cross(b,c)).sum()/6)
def areas(v,f):return np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
def silhouette(v,f,ax,lo,hi,n=200):
 """Filled outline seen along one axis."""
 from PIL import Image,ImageDraw
 k=[i for i in range(3) if i!=ax];s=(n-1)/np.max(np.array(hi)-lo);p=(v[:,k]-np.array(lo)[k])*s;im=Image.new('1',(n,n));d=ImageDraw.Draw(im)
 for t in f:d.polygon([tuple(p[i]) for i in t],fill=1)
 return np.array(im)
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
