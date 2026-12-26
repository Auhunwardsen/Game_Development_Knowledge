"""Interchange exam assets: a closed prop (.glb, own writer) and a walk cycle (.bvh, own writer), with broken twins. Usage: make_interchange.py OUT SEED"""
import json,pathlib,struct,sys
import numpy as np

def write_glb(path,nodes,materials):
 """nodes: [(name,[primitive dict(v,f,n?,uv?,material index)])]. Positions are glTF meters, Y up."""
 J=dict(asset=dict(version='2.0',generator='gdk interchange exam'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=[],meshes=[],materials=[dict(name=m) for m in materials],accessors=[],bufferViews=[]);B=bytearray()
 def acc(a,ct,type_,target,bounds=False):
  o=len(B);B.extend(a.tobytes());B.extend(b'\0'*(-len(B)%4));J['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=a.nbytes,target=target));d=dict(bufferView=len(J['bufferViews'])-1,componentType=ct,count=len(a),type=type_)
  if bounds:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  J['accessors'].append(d);return len(J['accessors'])-1
 for name,prims in nodes:
  P=[]
  for p in prims:
   A=dict(POSITION=acc(np.asarray(p['v'],'<f4'),5126,'VEC3',34962,True))
   if p.get('n') is not None:A['NORMAL']=acc(np.asarray(p['n'],'<f4'),5126,'VEC3',34962)
   if p.get('uv') is not None:A['TEXCOORD_0']=acc(np.asarray(p['uv'],'<f4'),5126,'VEC2',34962)
   q=dict(attributes=A,indices=acc(np.asarray(p['f'],'<u4').ravel(),5125,'SCALAR',34963),mode=4)
   if materials:q['material']=p.get('material',0)
   P.append(q)
  J['meshes'].append(dict(name=name,primitives=P));J['nodes'].append(dict(name=name,mesh=len(J['meshes'])-1))
 if not materials:del J['materials']
 J['buffers']=[dict(byteLength=len(B))];j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))

def normals(v,f):
 n=np.zeros_like(v);c=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for i in range(3):np.add.at(n,f[:,i],c)
 return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)

def prop_parts(r,size):
 """A turned, slightly oval post: side, bottom cap, top cap. Exact bounding box = size, base on y=0."""
 S=24;R=int(r.integers(5,9));rad=r.uniform(.7,1.,R);th=np.arange(S+1)%S*2*np.pi/S;w,h,d=size
 sv=np.array([[rad[i]*np.cos(a),i/(R-1),rad[i]*np.sin(a)] for i in range(R) for a in th]);suv=np.array([[j/S*.98+.01,i/(R-1)*.46+.02] for i in range(R) for j in range(S+1)])
 sf=np.array([t for i in range(R-1) for j in range(S) for a in [i*(S+1)+j] for t in ((a,a+S+1,a+1),(a+1,a+S+1,a+S+2))])
 ext=np.ptp(sv,axis=0);mid=(sv.max(0)+sv.min(0))/2;scale=np.array([w,h,d])/ext;shift=np.array([mid[0],0,mid[2]])
 parts=[(sv,sf,suv)]
 for i,y,cu,flip in ((0,0.,.25,False),(R-1,1.,.75,True)):
  cv=np.array([[0,y,0]]+[[rad[i]*np.cos(a),y,rad[i]*np.sin(a)] for a in th[:S]]);cuv=np.array([[cu,.75]]+[[cu+.22*np.cos(a),.75+.22*np.sin(a)] for a in th[:S]])
  cf=np.array([(0,1+j,1+(j+1)%S) if not flip else (0,1+(j+1)%S,1+j) for j in range(S)]);parts.append((cv,cf,cuv))
 return [((v-shift)*scale,f,uv) for v,f,uv in parts]

def prop(path,b,r,F=None):
 parts=prop_parts(r,b['size_m']);prims=[]
 for k,(v,f,uv) in enumerate(parts):
  n=normals(v,f)
  if F=='open_hole' and k==2:f=f[:-3]
  if F=='one_face_turned' and k==0:f=f.copy();f[7]=f[7][::-1]
  if F=='zero_area_face' and k==0:f=np.r_[f,[[0,0,1]]]
  if F=='inside_out':f=f[:,::-1];n=-n
  if F=='no_uv':uv=None
  if F=='no_normals':n=None
  if F=='uv_outside':uv=uv*1.6
  if F=='uv_collapsed':uv=np.full_like(uv,.5)
  if F=='pivot_in_center':v=v-[0,b['size_m'][1]/2,0]
  if F=='authored_in_centimeters':v=v*100
  if F=='z_up_export':v=np.c_[v[:,0],-v[:,2],v[:,1]];n=np.c_[n[:,0],-n[:,2],n[:,1]];v=v+[0,b['size_m'][2]/2,0]
  prims.append(dict(v=v,f=f,n=n,uv=uv,material=0 if k==0 else 1))
 mats=['M_Body','M_Caps']
 if F=='too_many_materials':
  p=prims.pop(0);parts_=np.array_split(p['f'],b['max_materials'])
  for i,f in enumerate(parts_):prims.append(dict(p,f=f,material=len(mats)) );mats.append(f'M_Extra{i}')
 write_glb(path,[('Prop',prims)],mats)

# name, parent, rest offset in meters for a 1.8 m body (Y up, faces +Z, left is +X)
BONES=[('Hips',None,(0,0,0)),('Spine','Hips',(0,.12,0)),('Chest','Spine',(0,.2,0)),('Neck','Chest',(0,.2,0)),('Head','Neck',(0,.12,0))]
for s,x in (('Left',1),('Right',-1)):BONES+=[(s+'Arm','Chest',(.19*x,.14,0)),(s+'ForeArm',s+'Arm',(0,-.29,0)),(s+'Hand',s+'ForeArm',(0,-.27,0)),(s+'UpLeg','Hips',(.09*x,0,0)),(s+'Leg',s+'UpLeg',(0,-.43,0)),(s+'Foot',s+'Leg',(0,-.43,0))]

def walk(b,F=None):
 """Planted feet by two-bone IK. Returns root positions (m) and per-joint (z,x,y) Euler degrees."""
 k=b['height_m']/1.8;fps=b['fps'];N=b['cycle_frames'];v=b['walk_speed_mps'];L=.43*k;T=N/fps;D=.55;stride=v*T;hip=np.sqrt((2*L*.985)**2-(stride*D/2)**2)-.02;ankle=.08*k
 frames=b['cycles']*N+1;root=[];rot=[]
 for i in range(frames):
  c=(i//N);ph=(i%N)/N;z=v*i/fps;rz=np.array([0,ankle+hip+.012*np.cos(4*np.pi*(ph-D/2)),z]);E={n:[0.,0.,0.] for n,_,_ in BONES}
  for side,off in (('Left',0.),('Right',.5)):
   p=(c+ph)+off;q=p%1;n=np.floor(p+1e-9);q=0. if q>1-1e-9 else q
   if q<D:s=0.;lift=0.;st=q/D
   else:u=(q-D)/(1-D);s=u*u*(3-2*u);lift=.09*k*np.sin(np.pi*u);st=0.
   fz=stride*(n+D/2+s-off)
   if F=='feet_slide' and q<D:fz+=.05*st
   dz=fz-rz[2];dy=ankle+lift-rz[1];d=min(np.hypot(dz,dy),2*L*.9999)
   th=np.arctan2(dz,-dy)+np.arccos(np.clip(d/(2*L),-1,1));bend=np.pi-np.arccos(np.clip(1-d*d/(2*L*L),-1,1))
   E[side+'UpLeg'][1]=-np.degrees(th);E[side+'Leg'][1]=np.degrees(bend);E[side+'Foot'][1]=np.degrees(th-bend)
   sw=np.cos(2*np.pi*(ph+off));E[side+'Arm'][1]=18*sw;E[side+'ForeArm'][1]=-12-6*(1-sw)/2
  E['Spine'][2]=3*np.sin(2*np.pi*ph);E['Chest'][2]=-6*np.sin(2*np.pi*ph);root.append(rz);rot.append(E)
 return np.array(root),rot

def mocap(path,b,r,F=None):
 root,rot=walk(b,F);U=b['units_per_meter'];k=b['height_m']/1.8;bones=[x for x in BONES if not (F=='missing_hand' and x[0]=='RightHand')]
 if F=='loop_pops':rot[-1]['LeftArm'][1]+=25;rot[-1]['LeftForeArm'][1]-=20
 if F=='fractional_cycle':root=root[:-7];rot=rot[:-7]
 if F=='root_teleports':root[len(root)//2:,0]+=.12
 if F=='left_and_right_swapped':bones=[(n,p,(-o[0],o[1],o[2])) for n,p,o in bones]
 kids={n:[m for m,p,_ in bones if p==n] for n,_,_ in bones};off={n:o for n,_,o in bones};order=[];L=['HIERARCHY']
 def emit(n,d):
  t=' '*d;order.append(n);L.extend([f"{t}{'ROOT' if d==0 else 'JOINT'} {n}",t+'{',t+' OFFSET '+' '.join(f'{c*k*U:.6f}' for c in off[n]),t+(' CHANNELS 6 Xposition Yposition Zposition Zrotation Xrotation Yrotation' if d==0 else ' CHANNELS 3 Zrotation Xrotation Yrotation')])
  for m in kids[n]:emit(m,d+1)
  if not kids[n]:L.extend([t+' End Site',t+' {',t+f'  OFFSET 0 {.08*k*U:.6f} 0',t+' }'])
  L.append(t+'}')
 emit('Hips',0);L+=['MOTION',f'Frames: {len(root)}',f"Frame Time: {1/b['fps']:.8f}"]
 for p,E in zip(root,rot):L.append(' '.join(f'{x:.6f}' for x in [*(p*U),*[a for n in order for a in E[n]]]))
 pathlib.Path(path).write_text('\n'.join(L)+'\n')

MAKE=dict(prop=prop,mocap=mocap)
def briefs(seed):
 r=np.random.default_rng([seed,11]);u=lambda a,b:round(float(r.uniform(a,b)),3)
 return dict(prop=dict(size_m=[u(.3,.6),u(.9,1.6),u(.3,.6)],max_materials=int(r.integers(2,4))),
  mocap=dict(height_m=u(1.6,1.9),walk_speed_mps=u(.8,1.2),fps=60,cycle_frames=int(r.integers(28,33))*2,cycles=int(r.integers(2,4)),units_per_meter=100,up_axis='Y',forward_axis='+Z'))
def main(O,seed,only=None):
 import grade_interchange as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'interchange.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,12]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
