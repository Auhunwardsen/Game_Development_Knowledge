"""Grade a Unity-ready mesh pack from its folder and the brief alone. No Unity runs here.
The folder holds SM_X.glb, T_X_ORM.png, T_X_MaskMap.png and import.json. The brief (unity.json) stays outside it: size_m, detail (0 to 255) and orm_sha256.
mask_map_channels: the HDRP mask map is R metal, G occlusion, B detail, A smoothness (255 minus roughness), made from the ORM picture (R occlusion, G roughness, B metal).
 Cannot prove: that Unity imported it with these settings (import.json is our own note, not a Unity .meta file), that a material uses it, that the ORM values suit the object, or how it looks. URP has no mask map slot and is not checked.
applied_scale: every node has local scale 1 and the model has the size of the brief.
 Cannot prove: the scale factor in Unity's import settings, scale keys in animations, skinned poses, or that the axes point the right way when two sides are equally long."""
import hashlib,json,pathlib
import numpy as np
from PIL import Image
from glb import Glb

CHECKS=['mask_map_channels','applied_scale'];SCALE=1e-5
def name(p):
 m=[x.stem[3:] for x in sorted(p.iterdir()) if x.suffix=='.glb'];assert len(m)==1 and sorted(p.glob('SM_*.glb')),'needs exactly one SM_*.glb';return m[0]
def picture(p,mode):
 im=Image.open(p);im.load();assert im.mode==mode,f'{p.name} is {im.mode}, not {mode}';return np.asarray(im).astype(int)
def mask_map(p,b):
 limit='R metal, G occlusion, B detail, A 255 minus roughness, within 2 of 255 on 99.9% of the pixels, stored as linear data';n=name(p);orm=picture(p/f'T_{n}_ORM.png','RGB')
 if hashlib.sha256(orm.astype(np.uint8).tobytes()).hexdigest()!=b['orm_sha256']:return 'the ORM picture is not the one in the brief',limit,False
 S=dict(metal=orm[...,2],occlusion=orm[...,0],detail=np.full(orm.shape[:2],int(b['detail'])),roughness=orm[...,1]);want=dict(S,roughness=255-S['roughness']);far=lambda x,y:abs(x-y).mean()>=8
 # a check that could not notice a swap or a missing inversion must not pass
 same=[f'{k} and {o}' for k,x in want.items() for o,y in S.items() if o!=k and not (far(x,y) and far(x,255-y))]+['roughness and its inverse']*(not far(want['roughness'],S['roughness']))
 if same:return 'cannot tell '+', '.join(same[:2])+' apart',limit,False
 mask=picture(p/f'T_{n}_MaskMap.png','RGBA');s=json.loads((p/'import.json').read_text(encoding='utf-8-sig'))['mask'];bad=[f'{k} is {s.get(k)!r}' for k,v in dict(file=f'T_{n}_MaskMap.png',srgb=False,type='Default').items() if s.get(k)!=v or type(s.get(k)) is not type(v)]
 if mask.shape[:2]!=orm.shape[:2]:return f'sizes differ: {mask.shape[:2]} and {orm.shape[:2]}',limit,False
 d=abs(mask-np.dstack(list(want.values())))<=2;part=[round(float(d[...,i].mean()),4) for i in range(4)];return bad or part,limit,not bad and d.all(2).mean()>=.999
def local(n):
 """Local matrix, scale per axis, and whether it is a clean one: finite, not mirrored, not sheared, unit rotation."""
 if 'matrix' in n:M=np.array(n['matrix'],float).reshape(4,4).T;ok=True
 else:q=np.array(n.get('rotation',[0,0,0,1]),float);M=Glb.mat(np.array(n.get('translation',[0,0,0]),float),q,np.array(n.get('scale',[1,1,1]),float));ok=abs(q@q-1)<1e-3
 A=M[:3,:3];s=np.array(n['scale'],float) if 'scale' in n and 'matrix' not in n else np.linalg.norm(A,axis=0);g=A.T@A;return M,s,bool(ok and np.isfinite(M).all() and np.linalg.det(A)>0 and abs(g-np.diag(np.diag(g))).max()<1e-4*np.diag(g).max())
def scale(p,b):
 g=Glb(p/f'SM_{name(p)}.glb');L=[local(n) for n in g.nodes];bad=[f"{n.get('name',i)}: {np.round(s,6).tolist()}{'' if ok else ' mirrored, sheared or not a rotation'}" for i,(n,(_,s,ok)) in enumerate(zip(g.nodes,L)) if not (ok and (abs(s-1)<=SCALE).all())];V=[]
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n:continue
  M=L[i][0];k=i
  while k in g.parent:k=g.parent[k];M=L[k][0]@M
  V+=[g.acc(q['attributes']['POSITION']).astype(float)@M[:3,:3].T+M[:3,3] for q in g.j['meshes'][n['mesh']]['primitives']]
 size=np.ptp(np.concatenate(V),axis=0);return bad[:3] or size.round(4).tolist(),f"local scale 1, 1, 1 within {SCALE:g} on every node, and x, y, z of {b['size_m']} m within 1%",not bad and (abs(size/np.array(b['size_m'],float)-1)<=.01).all()
def unity_pack(path,b):
 C=[]
 for n,f in zip(CHECKS,(mask_map,scale)):
  try:v,l,k=f(pathlib.Path(path),b)
  except Exception as e:v,l,k=f'unreadable: {type(e).__name__} {e}'[:120],'a readable, complete pack',False
  C.append((n,v,l,bool(k)))
 return C
GRADE=dict(unity_pack=unity_pack)
EXT=dict(unity_pack='')
FAULTS=dict(unity_pack={'roughness_left_in_alpha':'mask_map_channels','root_scale_left_at_0_01':'applied_scale'})
