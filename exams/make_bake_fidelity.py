"""Baked .glb files with a resolved spec, plus broken twins, for grade_bake_fidelity.py. NumPy and Pillow only, no Blender. Usage: make_bake_fidelity.py OUT SEED
bake_panel: a ribbed plate with metal hardware, baked from a dense mesh that lies next to it as NAME_high.glb. bake_relief: a painted box without metal and without a dense mesh; its made-up relief comes with NAME_height.png. bake_smooth: a glossy ball without relief. bake_detail: three slots with detail-map notes, a file made by others with a full note.
Slopes are worked out from the same height function as the dense mesh, so the right direction of every normal is known. Ground under a bolt is black in the occlusion picture, as in a real bake. Every fault is sized from its brief."""
import io,json,pathlib,sys
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion,distance_transform_edt,gaussian_filter
from make_lookdev import q8,slot,write
from make_uv_forensics import grid,pack
from make_character_rig import run,sheet
def faces(lo,hi,**k):
 """Six charts of a box: corner, the two sides along the picture (right, down), outward normal."""
 C=[];lo,hi=np.array(lo,float),np.array(hi,float);z=hi-lo
 for a in range(3):
  for s in(0,1):
   b,c=[(1,2),(2,0),(0,1)][a];n=np.zeros(3);n[a]=2*s-1;x,y=np.zeros(3),np.zeros(3);x[b]=z[b];y[c]=z[c];o=lo.copy();o[a]=hi[a] if s else lo[a]
   if not s:o[b]+=z[b];x=-x
   if k.get('turn'):o=o+y;y=-y # half of the briefs have charts that are not mirrored
   C.append(dict(o=o,x=x,y=y,n=n,w=z[b],h=z[c],c=1.,axis=a,side=s,**k))
 return C
def height(c,b):
 """Height into the surface over the unit square of a chart (0 at the border), with its slopes along right and down. Ribs, a seam and soft waves; no slope is steeper than b['tilt'] degrees on flat ground."""
 r=np.random.default_rng([b['seed'],c['i']]);nx,ny=(max(1,int(round(s/max(c['w'],c['h'])*b['ribs']))) for s in(c['w'],c['h']));p=r.uniform(.2,.8,2);amp=np.tan(np.radians(b['tilt']))*min(c['w']/nx,c['h']/ny)/np.pi/2.2
 def f(u,v):
  g=lambda t:np.clip(t/.12,0,1)**2*(3-2*np.clip(t/.12,0,1));edge=g(u)*g(1-u)*g(v)*g(1-v);seam=np.exp(-((u-p[0])/.05)**2)+np.exp(-((v-p[1])/.05)**2);return -amp*edge*(.5-.5*np.cos(2*np.pi*nx*u)+.35*(1-np.cos(2*np.pi*ny*v))+.5*seam)
 e=1e-4;return f,lambda u,v:((f(u+e,v)-f(u-e,v))/(2*e*c['w']),(f(u,v+e)-f(u,v-e))/(2*e*c['h'])),amp
def dense(C,b,n=20):
 """The detailed mesh: every chart as a fine grid that follows the height."""
 P=[]
 for c in C:
  q,f=grid(n,n);h,s,_=height(c,b);x,y=s(q[:,0],q[:,1]);v=c['o']+q[:,:1]*c['x']+q[:,1:]*c['y']+h(q[:,0],q[:,1])[:,None]*c['n'];m=c['n']-x[:,None]*c['x']/c['w']-y[:,None]*c['y']/c['h'];P.append((v,turned(v,f,c['n']),m/np.linalg.norm(m,axis=1,keepdims=True),c['mat']))
 return P
def turned(v,f,n):t=v[f[0]];return f if np.cross(t[1]-t[0],t[2]-t[0])@n>0 else f[:,::-1]
def joined(P,**more):
 """One primitive per material from (points, triangles, normals, material, UV)."""
 out=[]
 for m in sorted({p[3] for p in P}):
  Q=[p for p in P if p[3]==m];o=np.cumsum([0]+[len(p[0]) for p in Q]);out.append(dict(material=m,f=np.concatenate([p[1]+k for p,k in zip(Q,o)]),POSITION=np.concatenate([p[0] for p in Q]),NORMAL=np.concatenate([p[2] for p in Q]),**({'TEXCOORD_0':np.concatenate([p[4] for p in Q])} if len(Q[0])>4 else {})))
 return out
def edit(path,f):
 """Change the JSON part of a .glb in place."""
 import struct
 b=pathlib.Path(path).read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);f(j);s=json.dumps(j).encode();s+=b' '*(-len(s)%4);r=b[20+n:];pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,20+len(s)+len(r))+struct.pack('<II',len(s),0x4E4F534A)+s+r)
def shape(b):
 """Charts of the boxes of a brief, packed with the padding that the spec asks for."""
 C=[]
 for lo,hi,mat in b['boxes']:C+=faces(lo,hi,mat=mat,turn=b['turn'])
 for i,c in enumerate(C):c['i']=i
 g=b['geometry'];pack(C,(max(g['uv_padding_px_min'],g['uv_padding_ratio']*g['texture_px'])+.02)/g['texture_px']);return C
def hidden(c,b,p):
 """Points of a chart that lie inside or under another box."""
 z=np.zeros(p.shape[:-1],bool)
 for lo,hi,mat in b['boxes']:
  lo,hi=np.array(lo),np.array(hi);e=1e-6*np.ptp(hi-lo)+1e-9;q=p+c['n']*1e-5
  z|=((q>lo+e)&(q<hi-e)).all(-1)
 return z
def baked(path,b,r,F=None):
 px=b['geometry']['texture_px'];S=b['slots'];K=list(S);C=shape(b);N=np.dstack([np.zeros((px,px))]*2+[np.ones((px,px))]);ao=np.ones((px,px));H=np.zeros((px,px));own=np.full((px,px),-1);open_=np.zeros((px,px),bool);low=[];yy,xx=np.mgrid[:px,:px]
 for c in C:
  u,v=((xx+.5)/px-c['at'][0])/(c['w']*c['k']),((yy+.5)/px-c['at'][1])/(c['h']*c['k']);m=(u>=0)&(u<=1)&(v>=0)&(v<=1);u,v=u[m],v[m];h,s,amp=height(c,b);x,y=s(u,v);n=np.stack([-x,y,np.ones_like(x)],-1);N[m]=n/np.linalg.norm(n,axis=1,keepdims=True);z=h(u,v);H[m]=z;p=c['o']+u[:,None]*c['x']+v[:,None]*c['y'];q=hidden(c,b,p);ao[m]=np.where(q,0,1-.5*np.clip(-z/max(amp*2.2,1e-12),0,1));own[m]=c['mat'];open_[m]=~q
  q_,f=grid(1,1);v0=c['o']+q_[:,:1]*c['x']+q_[:,1:]*c['y'];low.append((v0,turned(v0,f,c['n']),np.tile(c['n'],(4,1)),c['mat'],c['at']+q_*[c['w']*c['k'],c['h']*c['k']]))
 use=own>=0;near=distance_transform_edt(~use,return_distances=False,return_indices=True);area=use.sum();metal=np.isin(own,[i for i,k in enumerate(K) if k in b['ingestion']['metallic_slots']]).astype(float);bc=np.zeros((px,px,3));ro=np.zeros((px,px))
 for i,k in enumerate(K):bc[own==i]=b['colors'][k];lo,hi=S[k]['roughness_range'];ro[own==i]=(lo+hi)/2
 if F=='flat_normal_map':N[:]=(0,0,1)
 if F=='green_flipped':N[...,1]*=-1
 if F=='normals_too_short':N*=b['short']
 if F=='metal_baked_black':metal[:]=0
 if F=='one_bright_metal_pixel':
  metal[:]=0;i=np.argwhere(own==0);metal[tuple(i[r.integers(len(i))])]=1
 if F=='blotches_where_rays_missed': # what Blender leaves where a ray hits nothing: black occlusion, flat normal
  p=np.argwhere(open_);want=max(.01,4*b['ingestion']['ray_miss_share_max'])*area;hit=np.zeros_like(use)
  while (hit&open_).sum()<want or (binary_erosion(hit)&open_).sum()<.6*want:cy,cx=p[r.integers(len(p))];hit|=(yy-cy)**2+(xx-cx)**2<=r.uniform(2,px*.02+2)**2
  ao[hit]=0;N[hit]=(0,0,1)
 if F=='normals_of_the_wrong_surface':
  p=np.argwhere(use);p=p[r.permutation(len(p))[:int(max(.012,5*b['ingestion']['spike_share_max'])*area)]];a=r.uniform(0,2*np.pi,len(p));t=np.radians(r.uniform(88,140,len(p)));N[p[:,0],p[:,1]]=np.stack([np.sin(t)*np.cos(a),np.sin(t)*np.sin(a),np.cos(t)],1)
 if F=='occlusion_all_white':ao[:]=1
 N,ao,metal,bc,ro,H=(x[near[0],near[1]] for x in(N,ao,metal,bc,ro,H))
 if F=='low_mesh_eight_percent_small':mid=np.mean([np.min([p[0].min(0) for p in low],0),np.max([p[0].max(0) for p in low],0)],0);low=[(mid+(p[0]-mid)*.92,*p[1:]) for p in low]
 if F=='charts_touch': # one chart moves until it touches the one on its left
  i=next(i for i,c in enumerate(C) if c['row']==min(d['row'] for d in C if sum(e['row']==d['row'] for e in C)>1) and c['at'][0]>1.5*b['geometry']['uv_padding_ratio']);g=b['geometry'];low[i]=(*low[i][:4],low[i][4]-[max(g['uv_padding_px_min'],g['uv_padding_ratio']*px)/px,0])
 save(path,b,joined(low),q8(bc),q8(np.dstack([ao,ro,metal])*255),q8((N+1)*127.5),F)
 if b['high']:high(path,b,joined([(v,f,n,m) for v,f,n,m in dense(C,b)]))
 if b['height_map']:lo=H.min();Image.fromarray(q8(255*(H-lo)/max(np.ptp(H),1e-12))).save(pathlib.Path(path).with_name(pathlib.Path(path).stem+'_height.png'))
def high(path,b,P):write(pathlib.Path(path).with_name(pathlib.Path(path).stem+'_high.glb'),[('SM_Demo_high',P)],[dict(name=t['material_name']) for t in b['slots'].values()])
def save(path,b,P,bc,orm,nor,F=None):
 import resolve_spec as R
 pic=lambda i:dict(index=i);S=b['slots'];D=R.detail_documents(b);M=[dict(name=t['material_name'],pbrMetallicRoughness=dict(baseColorTexture=pic(0),metallicRoughnessTexture=pic(1)),normalTexture=pic(2),occlusionTexture=pic(1),**(dict(extras=dict(detail_maps=D[k])) if k in D else {})) for k,t in S.items()];e=next((m['extras']['detail_maps'] for m in M if 'extras' in m),None)
 if F=='extras_disagree_with_the_spec':e['detail_normal_strength']=round(e['detail_normal_strength']*.5,3)
 if F=='tile_size_in_centimeters':e['tile_size_meters']=round(e['tile_size_meters']*100,4)
 write(path,[('SM_Demo_LOD0',P)],M,[('BC',bc),('ORM',orm),('N',nor)]);src=b.get('provenance')
 if src:
  src=dict(src)
  if F=='license_left_blank':src['license']=' '
  edit(path,lambda j:j['asset'].update(extras=dict(provenance=src)))
def ball(path,b,r,F=None):
 px=b['geometry']['texture_px'];k=next(iter(b['slots']));R=b['radius'];pad=(max(b['geometry']['uv_padding_px_min'],b['geometry']['uv_padding_ratio']*px)+1)/px
 def globe(n,m,R):u,t=np.meshgrid(np.arange(n+1)/n,np.linspace(.02,.98,m+1));v=np.stack([np.sin(np.pi*t)*np.sin(2*np.pi*u),-np.cos(np.pi*t),np.sin(np.pi*t)*np.cos(2*np.pi*u)],-1).reshape(-1,3);return v*R,sheet(n,m),v,0,np.stack([pad+u*(1-2*pad),1-pad-t*(1-2*pad)],-1).reshape(-1,2)
 flat=np.ones((px,px));save(path,b,joined([globe(48,24,R*(.92 if F=='low_mesh_eight_percent_small' else 1))]),q8(np.dstack([flat]*3)*b['colors'][k]),q8(np.dstack([flat,flat*np.mean(b['slots'][k]['roughness_range']),flat*0])*255),q8(np.dstack([flat*128,flat*128,flat*255])),F);high(path,b,joined([globe(120,60,R)[:4]]))
MAKE=dict(bake_panel=baked,bake_relief=baked,bake_smooth=ball,bake_detail=baked)
CLASSES=('cast_iron_pitting','automotive_paint_grain','machined_brushed_metal','polymer_stipple','woven_fabric','wood_grain')
def note(r,c=None):return dict(micro_surface_class=c or str(r.choice(CLASSES)),tile_size_meters=round(float(r.uniform(.015,.12)),3),detail_normal_strength=round(float(r.uniform(.2,.9)),2),detail_roughness_delta=round(float(r.uniform(.02,.1)),2),layer='grain',reason=None)
NONE=dict(micro_surface_class=None,tile_size_meters=None,detail_normal_strength=None,detail_roughness_delta=None,layer=None,reason='no class fits')
def briefs(seed):
 r=np.random.default_rng([seed,151]);u=lambda a,b:float(r.uniform(a,b));B={};n=lambda a,b:int(r.integers(a,b))
 for k in MAKE:
  px=int(r.choice([192,256]));names=dict(bake_panel=dict(body='painted',hardware='metal'),bake_relief=dict(body='painted'),bake_smooth=dict(shell='toy'),bake_detail=dict(body='painted',grip='polymer',frame='metal'))[k];S={x:slot(c,f'M_Demo_{x}') for x,c in names.items()};L=u(.2,1.5);w,h,t=L,L*u(.55,.95),L*u(.12,.3);boxes=[((0,0,0),(w,h,t),0)]
  if k=='bake_panel': # bolts and handles that stand on the front
   m=n(2,5);boxes+=[((w*(.1+.8*i/m),h*(.12+.5*(i%2)),t),(w*(.1+.8*(i+.62)/m),h*(.35+.5*(i%2)),t+L*u(.04,.09)),1) for i in range(m)]
  if k=='bake_detail':boxes=[((0,0,0),(w,h*.3,t),0),((0,h*.3,0),(w,h*.62,t),1),((0,h*.62,0),(w,h,t),2)]
  if k!='bake_panel':boxes=[(a,b,m) for a,b,m in boxes]
  D={x:NONE for x in S}
  if k in('bake_panel','bake_detail'):D={x:note(r) for x in S}
  if k=='bake_detail':D[list(S)[n(1,3)]]=NONE
  B[k]=dict(kind='prop',material_mode='single_asset_orm',slots=S,colors={x:[n(60,170)]*3 if S[x]['metallic']==0 else [n(160,215)]*3 for x in S},
   geometry=dict(texture_px=px,uv_sets_required=['TEXCOORD_0'],uv_sets_max=2,mask_channels_required=False,mask_source=None,blend_modes_allowed=['OPAQUE','MASK'],uv_padding_ratio=.0078125,uv_padding_px_min=2,uv_shared_charts='identical_parts',uv_stretch_p95_max=1.5,uv_stretch_face_max=2.5,uv_stretch_area_share_max=.001,uv_density_ratio_max=1.25,uv_density_override_slots=None),
   ingestion=dict(bake_px=px,margin_px=max(2,int(np.ceil(px/128))),metallic_slots=[x for x in S if S[x]['metallic']==1],ray_miss_share_max=.002,spike_share_max=.002,silhouette_iou_min=.97,bounds_max_percent=5,provenance_required=['source','license','author','url']),detail_maps=dict(slots=D),
   provenance=dict(origin='third_party',source='Demo scan library',license='CC0-1.0',author='Demo Author',url='https://example.org/mesh/1') if k=='bake_detail' else dict(origin='made_here',source='exam maker') if k=='bake_relief' else None,
   high=k in('bake_panel','bake_smooth'),height_map=k=='bake_relief',boxes=boxes,turn=bool(r.random()<.5),seed=n(0,10**6),ribs=n(3,7),tilt=round(u(9,24),1),short=round(u(.86,.93),3),radius=round(u(.04,.4),3))
 return B
def main(O,seed,only=None):
 import grade_bake_fidelity as G
 run(O,seed,only,'bake_fidelity',G,MAKE,briefs,153)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
