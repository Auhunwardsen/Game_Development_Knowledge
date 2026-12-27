"""Small .glb files of faces, hair cards and cloth with a resolved spec, plus broken twins, for grade_character_rig.py. NumPy only, no Blender. Usage: make_character_rig.py OUT SEED
face_cloth: a head with all 52 ARKit shapes, a body, a cape with a pin mask and its capsules. face_simple: the 17-shape set with a map of mouth shapes and eye joints. hair_cards: rows of cards on a head. cloak: two loose pieces over a body.
Each fault is sized from the limits of its own brief. save() also writes shapes (dense or sparse), extras, transforms and 8-bit colors."""
import io,json,pathlib,struct,sys
import numpy as np
from PIL import Image
A52='eyeBlinkLeft eyeLookDownLeft eyeLookInLeft eyeLookOutLeft eyeLookUpLeft eyeSquintLeft eyeWideLeft eyeBlinkRight eyeLookDownRight eyeLookInRight eyeLookOutRight eyeLookUpRight eyeSquintRight eyeWideRight jawForward jawLeft jawRight jawOpen mouthClose mouthFunnel mouthPucker mouthLeft mouthRight mouthSmileLeft mouthSmileRight mouthFrownLeft mouthFrownRight mouthDimpleLeft mouthDimpleRight mouthStretchLeft mouthStretchRight mouthRollLower mouthRollUpper mouthShrugLower mouthShrugUpper mouthPressLeft mouthPressRight mouthLowerDownLeft mouthLowerDownRight mouthUpperUpLeft mouthUpperUpRight browDownLeft browDownRight browInnerUp browOuterUpLeft browOuterUpRight cheekPuff cheekSquintLeft cheekSquintRight noseSneerLeft noseSneerRight tongueOut'.split()
A17='eyeBlinkLeft eyeBlinkRight jawOpen mouthClose mouthFunnel mouthPucker mouthSmileLeft mouthSmileRight mouthFrownLeft mouthFrownRight mouthStretchLeft mouthStretchRight mouthRollLower mouthRollUpper browInnerUp browDownLeft browDownRight'.split()
SAY=dict(sil=None,PP=['mouthClose','mouthRollLower','mouthRollUpper'],FF=['jawOpen','mouthRollLower'],TH=['jawOpen'],DD=['jawOpen'],kk=['jawOpen'],CH=['jawOpen','mouthFunnel'],SS=['mouthStretchLeft','mouthStretchRight'],nn=['jawOpen'],RR=['mouthFunnel','mouthPucker'],aa=['jawOpen'],E=['jawOpen','mouthStretchLeft','mouthStretchRight'],ih=['jawOpen','mouthSmileLeft','mouthSmileRight'],oh=['jawOpen','mouthFunnel'],ou=['mouthPucker'])
def png(a,depth16=False):b=io.BytesIO();Image.fromarray(a).save(b,'PNG',compress_level=1);return b.getvalue()
def save(path,nodes,mats=(),pics=()):
 """nodes: dicts with name, and P (list of dict(f, material, attributes by glTF name, targets: list of movements)), mesh_extras, extras, translation, scale, mesh (index of another node's mesh). A primitive with sparse=True stores only the points that move; u8 colors stay u8."""
 J=dict(asset=dict(version='2.0',generator='gdk exam'),scene=0,scenes=[dict(nodes=list(range(len(nodes))))],nodes=[],meshes=[],materials=list(mats),accessors=[],bufferViews=[]);B=bytearray()
 def view(d):o=len(B);B.extend(d+b'\0'*(-len(d)%4));J['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(d)));return len(J['bufferViews'])-1
 def acc(a,sparse=False):
  if a.dtype==np.uint8:e=dict(bufferView=view(a.tobytes()),componentType=5121,normalized=True,count=len(a),type=f'VEC{a.shape[1]}')
  elif a.dtype==np.uint32:e=dict(bufferView=view(a.tobytes()),componentType=5125,count=a.size,type='SCALAR')
  else:
   a=a.astype('<f4');e=dict(componentType=5126,count=len(a),type=f'VEC{a.shape[1]}',min=a.min(0).tolist(),max=a.max(0).tolist());i=np.flatnonzero(a.any(1))
   if sparse and len(i):e['sparse']=dict(count=len(i),indices=dict(bufferView=view(i.astype('<u4').tobytes()),componentType=5125),values=dict(bufferView=view(a[i].tobytes())))
   else:e['bufferView']=view(a.tobytes())
  J['accessors'].append(e);return len(J['accessors'])-1
 for n in nodes:
  d={k:n[k] for k in('name','extras','translation','rotation','scale','children') if k in n}
  if 'P' in n:
   J['meshes'].append(dict(name=n.get('mesh_name',n['name']),primitives=[dict(attributes={k:acc(np.asarray(v) if np.asarray(v).dtype==np.uint8 else np.asarray(v,float)) for k,v in p.items() if k.isupper()},indices=acc(np.asarray(p['f'],np.uint32)),**({} if p.get('material') is None else dict(material=p['material'])),**(dict(targets=[dict(POSITION=acc(t,p.get('sparse',False))) for t in p['targets']]) if 'targets' in p else {})) for p in n['P']],**(dict(extras=n['mesh_extras']) if 'mesh_extras' in n else {})));d['mesh']=len(J['meshes'])-1
  J['nodes'].append(d)
 kids={c for n in nodes for c in n.get('children',[])};J['scenes'][0]['nodes']=[i for i in range(len(nodes)) if i not in kids]
 for name,a in pics:J.setdefault('images',[]).append(dict(name=name,mimeType='image/png',bufferView=view(png(a))));J.setdefault('textures',[]).append(dict(source=len(J['images'])-1))
 X=sorted({e for m in mats for e in m.get('extensions',{})})
 if X:J['extensionsUsed']=X
 J['buffers']=[dict(byteLength=len(B))];J={k:v for k,v in J.items() if v!=[]};j=json.dumps(J).encode();j+=b' '*(-len(j)%4);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))
def sheet(n,m,wrap=False):
 """Triangles of a grid of (m+1) rows with n+1 (or n, closed) columns."""
 w=n if wrap else n+1;j,i=(x.ravel() for x in np.mgrid[:m,:n]);k=(i+1)%w;return np.r_[np.c_[j*w+i,j*w+k,j*w+w+k],np.c_[j*w+i,j*w+w+k,j*w+w+i]]
def capsule(r,l,c=(0,0,0),s=16,rings=4,mid=1):
 """Closed capsule along Y with whole length l, triangles facing out."""
 a=np.linspace(-np.pi/2,0,rings+1)[1:];y=np.r_[np.sin(a)*r-(l/2-r),np.linspace(-(l/2-r),l/2-r,mid+1)[1:-1],np.sin(-a[::-1])*r+(l/2-r)];q=np.r_[np.cos(a),np.ones(mid-1),np.cos(a[::-1])]*r;t=2*np.pi*np.arange(s)/s;v=np.stack([np.outer(q,np.sin(t)),np.repeat(y[:,None],s,1),np.outer(q,np.cos(t))],-1).reshape(-1,3);n=len(v);i=np.arange(s);k=(i+1)%s
 return np.r_[v,[[0,-l/2,0],[0,l/2,0]]]+c,np.r_[sheet(s,len(y)-1,True),np.c_[i*0+n,k,i],np.c_[i*0+n+1,i+n-s,k+n-s]]
def head(H,nx=21,ny=22):
 """Closed-looking egg of height H, denser in front; the face looks to +Z."""
 a=np.pi*np.linspace(-1,1,nx+1)[:-1];a=a+.35*np.sin(a)*-1;b=np.linspace(.04,np.pi-.04,ny);v=np.stack([.36*H*np.outer(np.sin(b),np.sin(a)),np.repeat(H/2*(1-np.cos(b))[:,None],nx,1),.42*H*np.outer(np.sin(b),np.cos(a))],-1).reshape(-1,3);return v,sheet(nx,ny-1,True)
AT=dict(eye=(.16,.60,.11),brow=(.17,.72,.13),cheek=(.21,.45,.14),nose=(.10,.50,.10),mouth=(.12,.30,.13),jaw=(0,.18,.22),tongue=(0,.27,.09)) # x, y and reach as parts of the head height
def shapes(v,H,names,r,least):
 """Movement of each named shape: its own place and its own direction, mirrored for the other side."""
 O={};base=lambda k:k.removesuffix('Left').removesuffix('Right');part=lambda k:next(p for p in AT if k.startswith(p));front=v[:,2]>-.05*H
 for p in AT:
  K=list(dict.fromkeys(base(k) for k in names if part(k)==p));n=len(K)+2;i=np.arange(1,n-1);x=1-2*(i+.5)/n;t=i*2.399963+r.uniform(0,6);W=np.c_[x,np.sqrt(1-x*x)*np.cos(t),np.sqrt(1-x*x)*np.sin(t)];O.update({k:W[j] for j,k in enumerate(K)})
 X={}
 for k in names:
  p=part(k);b=base(k);s=0 if b==k else 1 if k.endswith('Left') else -1;way=k in('jawLeft','jawRight','mouthLeft','mouthRight');d=np.array([s,0,0.]) if way else O[b]*[s or 1,1,1];x,y,w=AT[p];x=0 if way else x*s;q=np.exp(-(((v[:,0]-x*H)**2+(v[:,1]-y*H)**2)/(w*H/1.7)**2))*front;q[q<.02]=0
  if s and not way:q=q*(v[:,0]*s>-.02*H)
  X[k]=q[:,None]/q.max()*d*max(3*least/1e3,H*r.uniform(.02,.06))
 return X
def face(b,r,F=None):
 """Node of the head and the joints of the eyes."""
 c=b['characters']['face'];H=b['head_m'];v,f=head(H);N=list(c['shapes_required']);least=c['shape_move_min_mm'];X=shapes(v,H,N,r,least);side=[k for k in N if k.endswith('Left') and k not in('jawLeft','mouthLeft')];k=str(r.choice(side));o=k[:-4]+'Right'
 if F=='shape_hardly_moves':X[k]=X[k]*(.5*least/1e3/np.linalg.norm(X[k],axis=1).max())
 if F=='shape_flies_off':X[k]=X[k]*(.45*H/np.linalg.norm(X[k],axis=1).max())
 if F=='left_and_right_swapped':X[k],X[o]=X[o],X[k]
 if F=='left_leaks_to_the_right':k=str(r.choice([k for k in side if k[0] in'eb' or k[:5]=='cheek']));o=k[:-4]+'Right';X[k]=X[k]+.7*X[o]*(np.linalg.norm(X[k],axis=1).max()/np.linalg.norm(X[o],axis=1).max())
 if F=='scaled_copy':j=N[(N.index(k)+int(r.integers(1,len(N))))%len(N)];X[k]=X[j]*max(.5,1.01*least/1e3/np.linalg.norm(X[j],axis=1).max())
 if F=='whole_face_mirrored':v=v*[-1,1,1];f=f[:,::-1];X={k:x*[-1,1,1] for k,x in X.items()}
 more=[f'corr_{x}_l_090' for x in ('elbow','knee')][:b['correctives']];X.update({m:X[N[0]]*.5 for m in more});T=list(X);D=[X[k] for k in T]
 if F=='target_missing':i=N.index(k);del T[i],D[i]
 if F=='target_named_with_L':T[N.index(k)]=k[:-4]+'_L'
 if F=='first_letter_large':T[N.index(k)]=k[0].upper()+k[1:]
 if F=='one_name_short':T=T[:-1]
 E=dict(targetNames=T)
 if b['map_in_file']:E['visemes']={m:{s:.8 for s in x or []} for m,x in c['visemes'].items()}
 if F=='viseme_with_unknown_shape':m=str(r.choice([m for m,x in c['visemes'].items() if x]));E['visemes'][m]={'jawDrop' if b['copies']%2 else N[0].lower():.5}
 y=b['chin_m'];up=dict(translation=[0,y,0]);J=[]
 for i,j in enumerate(b['characters']['eyes']['joints'] or []):
  s=(1,-1)[i]*(-1 if F=='eyes_swapped' else 1)
  if F!='eye_joint_missing' or i!=b['copies']%2:J.append(dict(name=j,translation=[s*.16*H,y+.6*H,.3*H]))
 z=.01 if b['centimeters'] else 1;return [dict(name=b['face_name'],mesh_extras=E,P=[dict(material=0,f=f,POSITION=v/z,targets=[d/z for d in D],sparse=b['sparse'])],**up,**(dict(scale=[z]*3) if z!=1 else {}))]+J
def cape(b,r,F=None,at=0.):
 """Body, capsule and cloth. The cloth hangs around the back; its mask is 0 at the top and rises over some rows."""
 c=b['characters']['cloth'];R,h=b['body_m'];y=b['chin_m']-h/2;V,f=capsule(R,h,(0,y,0),20,6,12);lo,hi=c['pinned_share'];pin=b['pinned']*(hi-lo)*.5+lo;N=[dict(name='Body',P=[dict(material=0,f=f,POSITION=V)])];P=[]
 def piece(a0,a1,top,low,gap,q):
  n,m=16,24;t=np.linspace(0,1,m+1);a=np.linspace(a0,a1,n+1);rr=R+gap+.12*R*t**2;v=np.stack([-np.outer(rr,np.sin(a)),np.repeat((top+(low-top)*t)[:,None],n+1,1),-np.outer(rr,np.cos(a))],-1).reshape(-1,3);p=max(1,int(np.ceil(m*pin)));w=np.clip((np.arange(m+1)-p)/(4 if not F=='hard_mask' else 1e-3),0,1)[:,None]*np.ones(n+1);u=np.tile(np.linspace(0,1,n+1),(m+1,1))
  if F=='second_piece_not_pinned' and q:w[:]=1
  if F=='one_shoulder_free':w=np.maximum(w,np.clip((u-.55)/.3,0,1))
  if F=='mask_upside_down':w=w[::-1]
  P.append((v,sheet(n,m)[:,::-1],w.ravel(),np.c_[u.ravel(),np.repeat(t,n+1)]))
 top=y+h/2-R*.9;piece(-1.2,1.2,top,y-h/2+.2*R,.012,0)
 if b['pieces']>1:piece(2.2,3.0,top,y,.012,1)
 o=np.cumsum([0]+[len(p[0]) for p in P]);w=np.concatenate([p[2] for p in P]);col=np.c_[w,w*0+.5,w*0,w*0+1];col=np.round(col*255).astype(np.uint8) if b['color_u8'] else col;d=dict(material=0,f=np.concatenate([p[1]+k for p,k in zip(P,o)]),POSITION=np.concatenate([p[0] for p in P]),TEXCOORD_0=np.concatenate([p[3] for p in P]))
 if F!='cloth_without_mask':d['COLOR_0']=col
 N.append(dict(name='Cloth_Cape',P=[d]));k=b['proxies'];pre=c['proxy_prefixes']
 for i in range(k): # capsules that share the body; each reaches far into the next
  l=h if k==1 else h*.7;s=16;cy=y+(0 if k==1 else (h-l)/2*(1-2*i/(k-1)));cut=.2 if F=='proxy_20_cm_short' and i==k-1 else 0;l-=cut;g=l;V,f=capsule(R*1.012,l+.024*R,(0,0,0),s,6)
  if F=='proxy_open' and i==0:f=np.delete(f,5,0)
  e=dict(shape='capsule',bone='spine',radius_m=round(R*1.012,4),length_m=round(l+.024*R-(2*R*1.012 if b['copies']%2 else 0),4))
  if F=='proxy_without_extras' and i==0:del e[c['proxy_extras'][b['copies']%4]]
  N.append(dict(name=pre['capsule']+f'Spine_{i}',extras=e,translation=[0,cy+cut/2,0],P=[dict(f=f,POSITION=V)]))
 if b['ball']:V,f=capsule(R*1.012,2*R*1.012+1e-6,(0,0,0),16,6);N.append(dict(name=pre['sphere']+'Chest',extras=dict(shape='sphere',bone='chest',radius_m=round(R*1.012,4),length_m=0),translation=[0,y+h/2-R,0],P=[dict(f=f,POSITION=V)]))
 return N+[dict(name='spine'),dict(name='chest')]
SKIN=[dict(name='M_Demo_body',pbrMetallicRoughness=dict(roughnessFactor=.6))]
def with_face(path,b,r,F=None):save(path,face(b,r,F)+(cape(b,r,F) if b['cloth'] else []),SKIN)
def cloak(path,b,r,F=None):save(path,cape(b,r,F),SKIN)
def hair(path,b,r,F=None):
 """Rows of cards from the crown down. Every card is a bent strip with its strands along V."""
 c=b['characters']['hair'];H=b['head_m'];v,f=head(H);k=b['cards'];rows=b['rows'];shells=1;m=4;C=[];o=0
 if F=='too_many_layers':shells=2*c['layers_max']+2
 if F=='too_many_triangles':m=int(c['triangles_max']/(2*k*rows))+1
 q=sheet(1,m);P=[];U=[];T=[];N=[];G=[]
 for s in range(shells):
  for j in range(rows):
   for i in range(k):
    a=2*np.pi*(i+.5*(j%2)+.3*b['turn'])/k+np.pi;t=np.linspace(0,1,m+1);y0=np.pi*(.12+.3*j/rows);y=y0+np.pi*.3*t;w=2.2*np.pi/k/2;rr=H*(1.05+.03*j+.015*s+.02*t);X=[]
    for e in(-1,1):a2=a+e*w;X.append(np.stack([.36*rr*np.sin(y)*np.sin(a2),H/2+rr/2*np.cos(y),.42*rr*np.sin(y)*np.cos(a2)],-1))
    p=np.stack(X,1).reshape(-1,3);x=(i%8+np.array([.05,.95]))/8;P.append(p);U.append(np.c_[np.tile(x,m+1),np.repeat(t,2)]);tan=np.repeat(X[1]-X[0],2,0);tan/=np.linalg.norm(tan,axis=1)[:,None];nn=(p-[0,H/2,0]);nn-=(nn*tan).sum(1)[:,None]*tan;nn/=np.linalg.norm(nn,axis=1)[:,None];N.append(nn);T.append(np.c_[tan,np.ones(len(p))]);G.append(q+o);o+=len(p)
 n=64;px=np.zeros((n*2,n,4),np.uint8);px[...,:3]=(70,45,30);clear=np.random.default_rng(b['copies']).random(n)<.45;px[...,3]=np.where(clear,0,255)[None]
 if F=='picture_all_solid':px[...,3]=255
 lo,hi=c['alpha_cutoff'];lo2,hi2=c['anisotropy_strength'];turn=np.pi/2 if b['long_u'] else 0;U=np.concatenate(U)
 if b['long_u']:U=U[:,::-1];px=px.transpose(1,0,2) # the same cards with their strands along U: then the direction has to turn
 M=dict(name='M_Hair',alphaMode=b['mode'],doubleSided=F!='one_sided',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),roughnessFactor=.5),extensions=dict(KHR_materials_anisotropy=dict(anisotropyStrength=round(lo2+b['strength']*(hi2-lo2),3),anisotropyRotation=turn+(np.pi/2 if F=='anisotropy_turned_90_degrees' else 0))))
 if b['mode']=='MASK':M['alphaCutoff']=round(lo+b['cut']*(hi-lo),3)
 if F=='cutoff_too_high':M.update(alphaMode='MASK',alphaCutoff=round(min(.99,hi+.2),3))
 if F=='no_anisotropy':del M['extensions']
 T=np.concatenate(T)
 if b['long_u']:n_=np.concatenate(N);T=np.c_[np.cross(n_,T[:,:3]),T[:,3]]
 d=dict(material=1,f=np.concatenate(G),POSITION=np.concatenate(P),NORMAL=np.concatenate(N),TANGENT=T,TEXCOORD_0=U);save(path,[dict(name='Head',P=[dict(material=0,f=f,POSITION=v)]),dict(name='Hair_Cards',P=[d])],SKIN+[M],[('T_Hair_BC',px)])
MAKE=dict(face_cloth=with_face,face_simple=with_face,hair_cards=hair,cloak=cloak)
# hair: triangles, layers, modes, anisotropy asked for
STYLE=dict(tactical=(10000,6,['MASK','BLEND']),stylized=(6000,4,['MASK','BLEND']),virtual=(60000,6,['MASK']),retro=(300,2,['OPAQUE','MASK']))
def briefs(seed):
 r=np.random.default_rng([seed,101]);B={};u=lambda a,b:round(float(r.uniform(a,b)),3)
 for k in MAKE:
  s=str(r.choice([x for x in STYLE if k!='hair_cards' or x!='virtual']));tris,lay,modes=STYLE[s];full=k=='face_cloth';F=k.startswith('face');say=dict(SAY,FF=['mouthRollLower','mouthUpperUpLeft','mouthUpperUpRight'],TH=['jawOpen','tongueOut'],DD=['jawOpen','mouthLowerDownLeft','mouthLowerDownRight'],PP=['mouthClose','mouthPressLeft','mouthPressRight']) if full else SAY;H=u(.2,.3)
  C=dict(face=dict(standard=('arkit_52' if full else 'simple_17') if F else None,shapes_required=(A52 if full else A17) if F else None,shapes_optional=None,extra_prefixes=['corr_'],shape_move_min_mm=float(r.choice([.1,.2,.5])),corrective_pattern='corr_[a-z0-9]+(_[lr])?_[0-9]{2,3}',visemes=say if F else dict.fromkeys(SAY)),eyes=dict(joints=['eye_l','eye_r'] if F else None),
   hair=dict(required=k=='hair_cards',mesh_prefix='Hair',alpha_modes=modes,alpha_cutoff=[.2,.6],layers_max=lay,triangles_max=tris,anisotropy_required=k=='hair_cards',anisotropy_strength=[.2,1]),
   cloth=dict(required=full or k=='cloak',mesh_prefix='Cloth',pin_channel='COLOR_0.r',pin_meaning='0_pinned_1_free',pinned_share=[.02,.6],proxy_prefixes=dict(capsule='UCP_',sphere='USP_'),proxy_extras=['shape','bone','radius_m','length_m'],proxies=[1,16],proxy_radius_m=[.02,.4]))
  B[k]=dict(style=s,characters=C,head_m=H,chin_m=u(1.2,1.6),face_name=str(r.choice(['Head','SK_Demo_LOD0','Face'])),sparse=bool(r.random()<.5),centimeters=bool(r.random()<.3),correctives=int(r.integers(0,3)),map_in_file=k=='face_simple' or bool(r.random()<.5),copies=int(r.integers(1,99)),cloth=full,body_m=[u(.12,.18),u(.8,1.1)],pinned=u(.1,.6),pieces=2 if k=='cloak' else 1,proxies=int(r.integers(1,4)),ball=bool(r.random()<.4),color_u8=bool(r.random()<.5),
   cards=int(r.integers(12,17)),rows=1 if lay<3 else int(r.integers(1,3)),turn=u(0,1),strength=u(.05,.95),cut=u(.05,.95),mode='MASK' if 'BLEND' not in modes else str(r.choice(['MASK','BLEND'])),long_u=bool(r.random()<.3))
 return B
def run(O,seed,only,area,G,MAKE,briefs,salt):
 """Write the brief, every good file and its twins."""
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/f'{area}.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,salt]),F)
def main(O,seed,only=None):
 import grade_character_rig as G
 run(O,seed,only,'character_rig',G,MAKE,briefs,103)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
