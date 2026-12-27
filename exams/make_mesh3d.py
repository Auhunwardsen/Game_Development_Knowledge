"""Mesh and engine readiness exam: UV layout, skinned loop, Godot scene names, LOD switch distances. Every check has one obvious and one subtle broken twin. Usage: make_mesh3d.py OUT SEED"""
import json,math,pathlib,shutil,struct,sys
import numpy as np
from make_interchange import normals
from make_unreal import box
from make_performance import tube

def pack(path,nodes,meshes,materials=('M_Body',),skins=(),clips=()):
 """Small GLB writer. meshes: [[primitive dict(v,f,n?,uv?,joints?,weights?)]]; skins: [(joint nodes, 4x4 inverse binds)]; clips: [(name, times, {node: {path: values}})]."""
 B=bytearray();V=[];A=[]
 def acc(a,ct,t,bounds=False):
  B.extend(b'\0'*(-len(B)%4));V.append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes));B.extend(a.tobytes());d=dict(bufferView=len(V)-1,componentType=ct,count=len(a),type=t)
  if bounds:d.update(min=np.atleast_1d(a.min(0)).tolist(),max=np.atleast_1d(a.max(0)).tolist())
  A.append(d);return len(A)-1
 F4=lambda a:np.ascontiguousarray(a,'<f4');M=[]
 for P in meshes:
  Q=[]
  for p in P:
   at=dict(POSITION=acc(F4(p['v']),5126,'VEC3',True))
   for k,n,t in (('n','NORMAL','VEC3'),('uv','TEXCOORD_0','VEC2'),('weights','WEIGHTS_0','VEC4')):
    if p.get(k) is not None:at[n]=acc(F4(p[k]),5126,t)
   if p.get('joints') is not None:at['JOINTS_0']=acc(np.ascontiguousarray(p['joints'],'<u1'),5121,'VEC4')
   Q.append(dict(attributes=at,indices=acc(np.asarray(p['f'],'<u4').ravel(),5125,'SCALAR'),material=0))
  M.append(dict(primitives=Q))
 J=dict(asset=dict(version='2.0',generator='gdk mesh3d exam'),scene=0,scenes=[dict(nodes=[i for i in range(len(nodes)) if not any(i in n.get('children',[]) for n in nodes)])],nodes=nodes,meshes=M,materials=[dict(name=m) for m in materials])
 if skins:J['skins']=[dict(joints=j,inverseBindMatrices=acc(F4(np.asarray(m).transpose(0,2,1).reshape(-1,16)),5126,'MAT4')) for j,m in skins]
 if clips:
  J['animations']=[]
  for name,t,tr in clips:
   i=acc(F4(t),5126,'SCALAR',True);S=[];C=[]
   for node,ps in tr.items():
    for path_,v in ps.items():S.append(dict(input=i,output=acc(F4(v),5126,'VEC4' if path_=='rotation' else 'VEC3')));C.append(dict(sampler=len(S)-1,target=dict(node=node,path=path_)))
   J['animations'].append(dict(name=name,samplers=S,channels=C))
 J.update(accessors=A,bufferViews=V);B.extend(b'\0'*(-len(B)%4));J['buffers']=[dict(byteLength=len(B))];j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
 pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))

def uv_sheet(path,b,r,F=None):
 """A box with six UV islands on two shelves, one scale for all, and the asked gap between them."""
 w,h,d=b['size_m'];T=b['texture_size'];pad=b['padding_px']+1;n=4;S=[(w,h),(d,h),(w,h),(d,h),(w,d),(w,d)] # one extra texel so rounding never eats the gap
 k=min((T-5*pad)/(2*(w+d)),(T-3*pad)/(h+d));at=[];x=pad
 for i in range(4):at.append((x,pad));x+=S[i][0]*k+pad
 at+=[(pad,2*pad+h*k),(2*pad+w*k,2*pad+h*k)]
 O=[((-w/2,0,d/2),(1,0,0),(0,1,0)),((w/2,0,d/2),(0,0,-1),(0,1,0)),((w/2,0,-d/2),(-1,0,0),(0,1,0)),((-w/2,0,-d/2),(0,0,1),(0,1,0)),((-w/2,h,d/2),(1,0,0),(0,0,-1)),((-w/2,0,-d/2),(1,0,0),(0,0,1))];V=[];U=[];I=[];o=0
 for i,((a,c),(ox,oy),(p,ux,uy)) in enumerate(zip(S,at,O)):
  g=np.stack(np.meshgrid(np.linspace(0,1,n+1),np.linspace(0,1,n+1)),-1).reshape(-1,2);v=np.array(p)+g[:,:1]*a*np.array(ux)+g[:,1:]*c*np.array(uy);sx=sy=k;x0,y0=ox,oy
  if F=='islands_stacked' and i==5:x0,y0=at[4]
  if F=='islands_overlap_by_a_sliver' and i==1:x0-=pad+3
  if F=='half_a_percent_overlap' and i==5:x0-=pad+.005*T*T/(d*k)
  if F=='no_gap_between_islands' and i:x0-=pad*(i%4 if i<4 else i-4)
  if F=='gap_two_texels_short' and i==1:x0-=3
  if F=='one_island_three_times_smaller' and i==4:sx=sy=k/3
  if F=='one_island_squeezed_one_way' and i==4:sx=k*.7
  uv=np.c_[x0+g[:,0]*a*sx,y0+g[:,1]*c*sy]/T;q=np.arange((n+1)**2).reshape(n+1,n+1);A,B_,C,D=q[:-1,:-1].ravel(),q[:-1,1:].ravel(),q[1:,1:].ravel(),q[1:,:-1].ravel()
  V.append(v);U.append(uv);I.append(np.r_[np.c_[A,B_,C],np.c_[A,C,D]]+o);o+=len(v)
 v,f=np.concatenate(V),np.concatenate(I);pack(path,[dict(name='SM_Crate',mesh=0)],[[dict(v=v,f=f,n=normals(v,f),uv=np.concatenate(U))]])

def quat(ax,a):q=np.zeros((len(a),4));q[:,ax]=np.sin(a/2);q[:,3]=np.cos(a/2);return q
def skin_loop(path,b,r,F=None):
 """A skinned column of joints that sways once and starts again without a visible seam."""
 J=b['joints'];H=b['height_m'];st=H/J;N=b['cycle_frames'];t=np.arange(N+1)/b['fps'];ph=np.arange(N+1)/N*2*np.pi;p=tube(12,J*4,.08*H,H,J)[0]
 nodes=[dict(name='SK_Reed',mesh=0,skin=0)]+[dict(name=f'joint_{i}',translation=[0,st if i else 0,0],**(dict(children=[i+2]) if i+1<J else {})) for i in range(J)]
 ib=np.tile(np.eye(4),(J,1,1));ib[:,1,3]=-st*np.arange(J)
 if F=='bound_in_another_pose':
  a=np.radians(20);R=np.eye(4);R[1,1]=R[2,2]=np.cos(a);R[1,2]=np.sin(a);R[2,1]=-np.sin(a);ib[2]=R@ib[2]
 if F=='one_joint_moved_after_binding':ib[J//2,0,3]+=.004
 tr={}
 for i in range(J):
  a=np.radians(b['sway_deg'])*np.sin(ph+.25*i)
  if F=='loop_pops' and i==1:a[-1]+=np.radians(12)
  if F=='last_bone_jumps_for_a_frame' and i==J-1:a[N//2]+=np.radians(70)
  if F=='nothing_moves':a=np.full_like(a,a[0])
  if F=='last_frame_held':a=np.r_[a[:-2],a[0],a[0]] if i==0 else np.r_[a[:-2],a[-1],a[-1]]
  tr[i+1]=dict(rotation=quat(0,a))
 pack(path,nodes,[[dict(v=p['v'],f=p['f'],n=p['n'],uv=p['uv'],joints=p['skin'][0][0],weights=p['skin'][0][1])]],skins=[(list(range(1,J+1)),ib)],clips=[('sway-loop',t,tr)])

def godot_scene(path,b,r,F=None):
 """A machine: a visible body, its hidden convex collider, a wheel that spins forever and a lid that opens once."""
 w,h,d=b['body_m'];parts=[box((-w/2,0,-d/2),(w/2,h,d/2),4),box((-w/2,0,-d/2),(w/2,h,d/2)),box((-.2,-.2,-.05),(.2,.2,.05),2),box((-w/2,0,0),(w/2,.05,d))]
 col='Body-convcolonly';s={}
 if F=='collider_without_suffix':col='Body_collision'
 if F=='collider_named_for_unreal':col='UCX_Body_00'
 if F=='scale_left_on_the_collider':s={1:[2.,1.,1.]};parts[1]=(parts[1][0]*[.5,1,1],parts[1][1])
 if F=='part_mirrored_by_scale':s={3:[-1.,1.,1.]}
 spin,lid='spin-loop','open'
 if F=='loop_misspelled':spin='spin-looping'
 if F=='one_shot_ends_in_loop':lid='open_backloop'
 nodes=[dict(name=n,mesh=i,**({'scale':s[i]} if i in s else {}),**({'translation':x} if x else {})) for i,(n,x) in enumerate(((b['body'],None),(col,None),('Wheel',[0,h/2,d/2+.06]),('Lid',[0,h,-d/2])))];t=np.linspace(0,1,9)
 clips=[(spin,t,{2:dict(rotation=quat(2,2*np.pi*t*(F!='clip_without_movement')))}),(lid,t,{2 if F=='clip_drives_another_part' else 3:dict(rotation=quat(0,-np.radians(100)*t))})]
 pack(path,nodes,[[dict(v=v,f=f,n=normals(v,f))] for v,f in parts],clips=clips)

def lathe(sides,rings,b):
 """A closed vase; every detail level lies on the same smooth surface."""
 y=np.linspace(0,1,rings+1);rad=b['radius_m']*(.75+.25*np.sin(np.pi*(y*1.3+.1)));a=np.arange(sides)*2*np.pi/sides
 v=np.array([[R*np.cos(x),Y*b['height_m'],R*np.sin(x)] for R,Y in zip(rad,y) for x in a]+[[0,0,0],[0,b['height_m'],0]]);f=[];c=len(v)
 for i in range(rings):
  for j in range(sides):p,q=i*sides+j,i*sides+(j+1)%sides;f+=[(p,p+sides,q),(q,p+sides,q+sides)]
 for j in range(sides):f+=[(c-2,j,(j+1)%sides),(c-1,rings*sides+(j+1)%sides,rings*sides+j)]
 return v,np.array(f)
def lod_switch(d,b,r,F=None):
 import grade_mesh3d as G
 shutil.rmtree(d,ignore_errors=True);d.mkdir(parents=True);L=[lathe(s,n,b) for s,n in b['sides_rings']]
 if F=='last_level_same_mesh':L[2]=L[1]
 if F=='last_level_saves_a_tenth':s,n=b['sides_rings'][1];L[2]=lathe(s,max(2,round(n*.88)),b)
 K=b['screen_height_px']/(2*math.tan(math.radians(b['fov_deg'])/2));dist=[G.gap(L[0],x)*K/.8 for x in L[1:]] # aim for 0.8 pixel
 dist[1]=max(dist[1],dist[0]*1.2)
 if F=='switches_far_too_early':dist=[x/4 for x in dist]
 if F=='distances_in_centimeters':dist=[x*100 for x in dist]
 if F=='lower_levels_inside_out':L[1:]=[(v,f[:,::-1]) for v,f in L[1:]]
 if F=='distance_for_a_wider_view':w=math.radians(b['fov_deg']+20)/2;dist=[x*math.tan(math.radians(b['fov_deg'])/2)/math.tan(w) for x in dist]
 pack(d/'lods.glb',[dict(name=f'LOD{i}',mesh=i) for i in range(3)],[[dict(v=v,f=f,n=normals(v,f))] for v,f in L]);(d/'switch.json').write_text(json.dumps(dict(distance_m=[round(x,3) for x in dist]))+'\n')
def chamfer(size,w,at=(0,0,0)):
 """A box with chamfered edges and weighted normals: each of the 24 points keeps the normal of its large face, so large faces shade flat."""
 h=np.asarray(size,float)/2;v=[];n=[];ix={}
 for s in np.array([(x,y,z) for x in (-1,1) for y in (-1,1) for z in (-1,1)]):
  for a in range(3):p=s*(h-w);p[a]=s[a]*h[a];ix[(*s,a)]=len(v);v.append(p);n.append(np.eye(3)[a]*s[a])
 v=np.array(v)+at;n=np.array(n);F=[];c=np.asarray(at,float)
 def quad(*q):F.extend([(q[0],q[1],q[2]),(q[0],q[2],q[3])])
 for a in range(3):
  o,m=[i for i in range(3) if i!=a]
  for s in (-1,1):
   g=lambda p,q,a=a,s=s,o=o,m=m,ax=None:ix[tuple({a:s,o:p,m:q}[i] for i in range(3))+(a if ax is None else ax,)];quad(g(-1,-1),g(1,-1),g(1,1),g(-1,1))
  for p in (-1,1):
   for q in (-1,1):k=lambda e,ax:ix[tuple({a:e,o:p,m:q}[i] for i in range(3))+(ax,)];quad(k(-1,o),k(1,o),k(1,m),k(-1,m))
 for s in {k[:3] for k in ix}:F.append(tuple(ix[(*s,a)] for a in range(3)))
 F=np.array(F);x=np.cross(v[F[:,1]]-v[F[:,0]],v[F[:,2]]-v[F[:,0]]);bad=(x*(v[F].mean(1)-c)).sum(1)<0;F[bad]=F[bad][:,::-1];return dict(v=v,n=n,f=F)
def peg(r,h,w,sides,at=(0,0,0),axis=1):
 """A round peg with a chamfered rim: smooth sides, flat caps."""
 t=np.arange(sides)/sides*2*np.pi;c=np.c_[np.cos(t),np.zeros(sides),np.sin(t)];up=np.array([0,1.,0]);R=[(r-w,0,-up),(r,w,c),(r,h-w,c),(r-w,h,up)];v=np.concatenate([c*a+up*y for a,y,_ in R]+[[[0,0,0],[0,h,0]]]);n=np.concatenate([np.broadcast_to(m,(sides,3)) for *_,m in R]+[[-up,up]]);F=[]
 for i in range(3):
  for j in range(sides):a,b_=i*sides+j,i*sides+(j+1)%sides;F+=[(a,a+sides,b_),(b_,a+sides,b_+sides)]
 for j in range(sides):k=(j+1)%sides;F+=[(4*sides,j,k),(4*sides+1,3*sides+k,3*sides+j)]
 if axis!=1:p=[2,0,1] if axis==0 else [0,2,1];v,n=v[:,p],n[:,p];F=[q[::-1] for q in F] if axis==2 else F;F=[(q[0],q[1],q[2]) for q in F]
 o=dict(v=v,n=np.array(n),f=np.array(F));x=np.cross(o['v'][o['f'][:,1]]-o['v'][o['f'][:,0]],o['v'][o['f'][:,2]]-o['v'][o['f'][:,0]]);m=o['v'].mean(0)
 if ((x*(o['v'][o['f']].mean(1)-m)).sum(1)).sum()<0:o['f']=o['f'][:,::-1]
 o['v']=o['v']+at;return o
def shape_craft(path,b,r,F=None):
 """A field case: body, lid, two latches, a handle on two posts, four feet and bolts. The twins are the usual shortcuts."""
 x,y,z=b['size_m'];w=.012*max(x,y,z);k=.7*y;U=[]
 A=lambda s,c,at:U.append(chamfer(s,c,at))
 A((x,k,z),w,(0,k/2,0));A((x*1.03,y-k,z*1.03),w*1.6,(0,k+(y-k)/2,0))
 for s in (-1,1):A((.09*x,.3*y,.05*z),w*.35,(s*.3*x,k,z*.53));A((.05*x,.12*y,.08*z),w*.35,(s*.14*x,y*1.05,0));[A((.12*x,.06*y,.14*z),w*.5,(s*.4*x,-.02*y,q*.38*z)) for q in (-1,1)]
 A((.34*x,.045*y,.08*z),w*.35,(0,y*1.12,0));bolt=[peg(.018*x,.02*z,.004*x,12,(s*.44*x,q*k,.495*z),2) for s in (-1,1) for q in (.2,.5,.8)];U+=bolt
 if F=='primitive_box':U=[chamfer((x,y,z),w,(0,y/2,0))]
 if F=='stretched_blob':
  v,f=lathe(24,12,dict(radius_m=x/2,height_m=y));U=[dict(v=v,f=f,n=normals(v,f))]
 if F=='razor_edges':
  U=[]
  for q in [((x,k,z),(0,k/2,0)),((x*1.03,y-k,z*1.03),(0,k+(y-k)/2,0)),*[((.09*x,.3*y,.05*z),(s*.3*x,k,z*.53)) for s in (-1,1)],((.34*x,.09*y,.08*z),(0,y*1.03,0)),*[((.03*x,.03*x,.03*z),(s*.44*x,h*k,.5*z)) for s in (-1,1) for h in (.2,.8)]]:
   c=chamfer(*[q[0],1e-9,q[1]]);t=c['f'][areas_(c)>1e-7];U.append(dict(v=c['v'],n=c['n'],f=t))
 if F=='smoothed_over_hard_edges':
  for q in U[:2]:c=(q['v'].max(0)+q['v'].min(0))/2;n=np.sign(q['v']-c);q['n']=n/np.linalg.norm(n,axis=1)[:,None]
 if F=='faceted_curves':U=[flat(q) if any(q is p for p in bolt) else q for q in U]
 if F=='single_shell':U=U[:1]
 if F=='parts_hidden_inside':U=U[:2]+[dict(q,v=(q['v']-[0,y/2,0])*.4+[0,k/2,0]) for q in U[2:]]
 if F=='floating_parts':U[2]=dict(U[2],v=U[2]['v']+[0,0,.4*z])
 if F=='same_bolt_repeated':U=[chamfer((x,y,z),w,(0,y/2,0))]+[dict(q,v=q['v']+[0,0,.0]) for q in bolt]
 off=np.cumsum([0]+[len(q['v']) for q in U]);pack(path,[dict(name='SM_Case',mesh=0)],[[dict(v=np.concatenate([q['v'] for q in U]),n=np.concatenate([q['n'] for q in U]),f=np.concatenate([q['f']+o for q,o in zip(U,off)]))]])
def areas_(q):v,f=q['v'],q['f'];return np.linalg.norm(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]),axis=1)/2
def flat(q):v=q['v'][q['f']];n=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]);n/=np.linalg.norm(n,axis=1)[:,None];return dict(v=v.reshape(-1,3),n=np.repeat(n,3,0),f=np.arange(3*len(v)).reshape(-1,3))

MAKE=dict(uv_sheet=uv_sheet,skin_loop=skin_loop,godot_scene=godot_scene,lod_switch=lod_switch,shape_craft=shape_craft)
def briefs(seed):
 r=np.random.default_rng([seed,31]);u=lambda a,b:round(float(r.uniform(a,b)),3);T=int(r.choice([512,1024]))
 return dict(uv_sheet=dict(size_m=[u(.5,1.5),u(.5,1.5),u(.5,1.5)],texture_size=T,padding_px=T//128,density_spread=.2,max_stretch=1.2),
  skin_loop=dict(joints=int(r.integers(5,9)),height_m=u(1,2),cycle_frames=int(r.integers(24,49)),fps=30,sway_deg=u(8,16)),
  godot_scene=dict(body=str(r.choice(['Pump','Lathe','Oven','Safe'])),body_m=[u(.6,1.4),u(.8,1.6),u(.6,1.2)],collider='convex, hidden',loops=['spin'],once=['open'],moves=dict(spin='Wheel',open='Lid')),
  lod_switch=dict(radius_m=u(.2,.5),height_m=u(.6,1.8),screen_height_px=int(r.choice([1080,1440])),fov_deg=int(r.integers(45,76)),max_error_px=1,max_triangle_share=.6,sides_rings=[[64,32],[32,16],[16,8]]),
  shape_craft=dict(size_m=[u(.5,1.1),u(.3,.5),u(.3,.5)],detail='detailed',min_secondary=2,min_tertiary=3,min_parts=5,edges='modeled'))
def main(O,seed,only=None):
 import grade_mesh3d as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'mesh3d.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,32]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
