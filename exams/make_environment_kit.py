"""Small world pieces with a resolved spec, plus broken twins, for grade_environment_kit.py. NumPy only, no Blender. Usage: make_environment_kit.py OUT SEED
kit_2m: walls with a base molding, trim strips, with or without end caps. kit_floor: slabs from a corner. foliage_card: a trunk and leaf cards with wind colors and round normals. terrain_map: a folder with 16-bit heights (.png or raw), weights and a flat sea. fracture_prop: a box and its Voronoi chunks. decal_spots: a list of placements.
Each fault is sized from the limits of its own brief."""
import functools,io,json,pathlib,sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from make_character_rig import png,run,save,sheet
# ---- kit
def extrude(b,H,D,shape,L,r,F,floor):
 """A profile drawn along X. One chart per side and one per end; every chart fills one trim strip."""
 g=b['geometry'];px=g['texture_px'];lim=g['uv_density_ratio_max'];S=np.array(b['strips']);n=b['cuts'];rate=b['u_per_m'];X=np.linspace(0,L,n+1);V=[];T=[];U=[];Q=np.array(shape);o=0;k=len(Q);spoil=1 if not floor else 0
 def chart(v,f,u,h,i):
  nonlocal o
  a,c=S[(i+b['shift'])%len(S)];s=lim**r.uniform(-.24,.24)
  if F=='one_chart_stretched_along_the_strip' and i==spoil:s=1.4*lim**1.25
  w=a+h*(c-a)
  if F=='chart_3_texels_over_its_strip' and i==spoil:w=w+3/px
  V.append(v);T.append(f+o);U.append(np.c_[u*s*rate+b['shift'],w]);o+=len(v)
 for i in range(k):
  a,c=Q[i],Q[(i+1)%k];v=np.stack([np.r_[X,X],np.r_[X*0+a[1],X*0+c[1]],np.r_[X*0+a[0],X*0+c[0]]],1);f=sheet(n,1);chart(v,f,v[:,0],np.r_[X*0,X*0+1],i)
 if b['caps']:
  for x in(0,L):
   v=np.c_[Q[:,0]*0+x,Q[:,1],Q[:,0]];j=np.arange(1,k-1);f=np.c_[j*0,j,j+1];chart(v,f if x==0 else f[:,::-1],Q[:,0],Q[:,1]/Q[:,1].max(),k+(x>0))
 v,f,u=np.concatenate(V),np.concatenate(T),np.concatenate(U);far=abs(v[:,0]-L)<1e-6
 if F=='top_3_mm_lower_at_one_end':v[far&(v[:,1]>H-1e-6),1]-=.003
 if F=='one_end_set_back':v[far&(v[:,1]>shape[2][1]-1e-6),0]-=.005
 if F=='far_edge_lower':v[(abs(v[:,2]-D)<1e-6)&(v[:,1]>H-1e-6),1]-=.003
 if F=='hole_in_the_wall':f=np.delete(f,int(r.integers(2*n*k)),0)
 if F=='runs_the_wrong_way':v=v*[1,1,-1];f=f[:,::-1]
 if F=='pivot_in_the_center':v=v-[L/2,0,0]
 return v,f,u
def kit(path,b,r,F=None,floor=False):
 e=b['environment']['kit'];g=e['grid_m'];h=e['height_step_m'];N=[];at=0
 for i in range(b['pieces']):
  F2=F if i==b['pieces']-1 else None;L=g*b['units'];off=g*.06 if F2=='length_off_the_grid' else 0
  if floor:D=g*b['deep']+(g*.03 if F2=='depth_off_the_grid' else 0);H=b['thick'];shape=[(0,0),(D,0),(D,H),(0,H)]
  else:D=b['thick'];H=h*b['steps']+(h*.1 if F2=='height_off_the_step' else 0);m,q=b['molding'];z=-D*b['line'];shape=[(z,0),(z+D+m,0),(z+D+m,q),(z+D,q),(z+D,H),(z,H)]
  v,f,u=extrude(b,H,D,shape,L+off,r,F2,floor);N.append(dict(name=f"SM_{'Floor' if floor else 'Wall'}_{'AB'[i]}",P=[dict(material=0,f=f,POSITION=v,TEXCOORD_0=u)],**(dict(translation=[at,0,0]) if at else {})));at+=L+1.3
 save(path,N,[dict(name='M_Trim',extras=dict(trim_strips=b['strips']))])
# ---- foliage
def leaves(path,b,r,F=None):
 H=b['height'];n=b['cards'];s=6;ring=lambda y,q:np.stack([q*np.sin(2*np.pi*np.arange(s)/s),np.full(s,y),q*np.cos(2*np.pi*np.arange(s)/s)],1);T=np.concatenate([ring(H*.55*t,H*.04*(1-.6*t)) for t in np.linspace(0,1,6)]);fT=sheet(s,5,True);i=np.arange(n);y=1-2*(i+.5)/n;t=i*2.399963+b['turn'];D=np.c_[np.sqrt(1-y*y)*np.sin(t),y*.98,np.sqrt(1-y*y)*np.cos(t)];c=np.array([0,H*.68,0]);R=np.array([.34,.31,.34])*H;side=np.cross(D,[0,1,0]);side/=np.linalg.norm(side,axis=1)[:,None];side=side*np.cos(b['tilt'])+np.cross(D,side)*np.sin(b['tilt']);w=b['width']*H
 if F=='too_many_cards':m=b['environment']['foliage']['card_layers_max']+2;D,side=np.repeat(D,m,0),np.repeat(side,m,0)*(1+.01*np.tile(np.arange(m),n))[:,None];n=len(D)
 V=np.stack([c+D*R*q+side*w*e for q,e in((.6,-1),(.6,1),(1,1),(1,-1))],1);P=V.reshape(-1,3);k=4*np.arange(n)[:,None];f=np.r_[k+[0,1,2],k+[0,2,3]];mid=(P.min(0)+P.max(0))/2;h=np.ptp(P,axis=0)/2;N=(P-mid)/(h*h if b['ellipsoid'] else 1);N/=np.linalg.norm(N,axis=1)[:,None]
 flat=np.repeat(np.cross(V[:,1]-V[:,0],V[:,3]-V[:,0]),4,0);flat/=np.linalg.norm(flat,axis=1)[:,None]
 if F=='flat_normals':N=flat
 if F=='a_third_of_the_cards_flat':z=np.repeat(np.arange(n)%3==0,4);N=np.where(z[:,None],flat,N)
 sway=lambda y:(y/H).clip(0,1)**b['bend'];tip=b['tip'];flut=np.tile([0,0,tip,tip],n);ph=np.repeat((np.arange(n)*b['step']+.1)%1,4)
 if F=='flutter_reversed':flut=tip-flut
 if F=='one_phase_for_all':ph=ph*0+.4
 a,z=sway(T[:,1]),sway(P[:,1])
 if F=='sway_from_the_top':a,z=1-a,1-z
 col=lambda a,b,c:np.round(np.c_[a,b,c,a*0+1]*255).astype(np.uint8);A=dict(material=0,f=fT,POSITION=T);C=dict(material=1,f=f,POSITION=P,NORMAL=N,TEXCOORD_0=np.tile([[0,1],[1,1],[1,0],[0,0]],(n,1)))
 if F!='no_wind_colors':A['COLOR_0']=col(a,a*0,a*0);C['COLOR_0']=col(z,flut,ph)
 yy,xx=np.mgrid[:48,:48]/47;px=np.zeros((48,48,4),np.uint8);px[...,:3]=(60,100,40);px[...,3]=255*(((xx-.5)/b['leaf'])**2+((yy-.5)/.48)**2<1);save(path,[dict(name='Trunk',P=[A]),dict(name='Leaves',P=[C])] if b['two_nodes'] else [dict(name='Plant',P=[A,C])],[dict(name='M_Bark'),dict(name='M_Leaf',alphaMode='MASK',alphaCutoff=.4,doubleSided=F!='cards_one_sided',pbrMetallicRoughness=dict(baseColorTexture=dict(index=0)))],[('T_Leaf_BC',px)])
# ---- terrain
@functools.lru_cache(16)
def soft(n,s,seed):x=gaussian_filter(np.random.default_rng(seed).normal(size=(n,n)).astype(np.float32),s,mode='wrap',truncate=3).astype(float);return x/x.std()
def land(path,b,r,F=None):
 e=b['environment']['terrain'];n=e['size_px'];path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);noise=lambda s:soft(n,s,int(r.integers(1e9)));h=noise(n/7)+.35*noise(n/18)+.08*noise(n/45);h=np.maximum(h,np.quantile(h,b['sea']));h=(h-h.min())/np.ptp(h);H=np.round(65535*((1-b['used'])*b['low']+b['used']*h)).astype(np.int64)
 lo,hi=e['height_range_m'];deg=e['cliff_blend_deg'];gy,gx=np.gradient(H/65535*(hi-lo));g=np.hypot(gx,gy);mpp=float(np.quantile(g,.9)/np.tan(np.radians(min(80,deg+15))));a=np.degrees(np.arctan(g/mpp));cliff=np.clip((a-(deg-12))/12,0,1);N=['rock','grass','sand','snow','mud','dirt','moss','gravel'][:b['layers']];W=np.array([np.exp(1.2*noise(n/10)) for _ in N[1:]]);W=np.concatenate([(1-cliff if F=='cliff_layer_on_flat_ground' else cliff)[None],W/W.sum(0)*(cliff if F=='cliff_layer_on_flat_ground' else 1-cliff)])
 if F=='one_layer_never_used':j=1+int(r.integers(len(N)-1));W[0 if len(N)==2 else 1+(j%(len(N)-1))]+=W[j];W[j]=0
 if F=='weights_add_up_to_97_percent':W=W*.97
 Q=np.round(W*255).astype(int)
 if F!='weights_add_up_to_97_percent':np.put_along_axis(Q,W.argmax(0)[None],np.take_along_axis(Q,W.argmax(0)[None],0)+255-Q.sum(0),0)
 q=H//256
 if F=='eight_bit_times_257':H=q*257
 if F=='eight_bit_stretched':H=np.round((q-q.min())/max(1,np.ptp(q))*65535).astype(np.int64)
 if F=='eight_bit_with_noise':H=q*256+r.integers(0,b['noise'],(n,n))
 if F=='one_spike':
  y,x=r.integers(12,n-12,2);d=(abs(H-np.roll(H,1,0))+abs(H-np.roll(H,1,1)))/2;w=9*(d[y-3:y+4,x-3:x+4].max()+d.mean()+16);w=max(w,1200);w=min(w,30000);H[y,x]+=int(w if H[y,x]<32768 else -w)
 if F=='bytes_swapped':H=(H%256)*256+H//256
 if F=='size_not_as_asked':H=H[:-1,:-1]
 name='height.raw' if b['raw'] else 'height.png';t=q.astype(np.uint8) if F=='height_in_8_bit' else H.astype('<u2');(path/name).write_bytes(t.tobytes() if b['raw'] else png(t));S=[]
 for i in range(0,len(N),4):a=np.zeros((n,n,4),np.uint8);a[...,:len(Q[i:i+4])]=np.moveaxis(Q[i:i+4],0,-1);S.append(f'weights_{i//4}.png');(path/S[-1]).write_bytes(png(a))
 (path/'terrain.json').write_text(json.dumps(dict(height=dict(file=name,size_px=len(H),range_m=[lo,hi*2] if F=='other_height_range' else [lo,hi]),splat=dict(files=S,layers=N),cliff_layer='rock',meters_per_px=mpp),indent=1))
# ---- chunks
def cube(size):
 """Six outward faces as (polygon, cut or not)."""
 B=[]
 for a in range(3):
  for s in(0,1):q=np.zeros((4,3));q[:,a]=s;q[:,(a+1)%3]=[0,1,1,0];q[:,(a+2)%3]=[0,0,1,1];B.append(((q if s else q[::-1])*np.array(size),False))
 return B
@functools.lru_cache(4)
def cells(size,n,seed):
 """Voronoi cells of a box: lists of (polygon, cut or not). Seeds are spread evenly, so no sliver appears."""
 r=np.random.default_rng([seed,107]);size=np.array(size);C=r.random((400,3));P=C[:1]
 while len(P)<n:P=np.r_[P,C[[np.min([(((C-p)*size)**2).sum(1) for p in P],0).argmax()]]]
 for _ in range(3):o=np.argmin([(((C-p)*size)**2).sum(1) for p in P],0);P=np.array([C[o==i].mean(0) for i in range(n)])
 P=P*size;O=[]
 for i,p in enumerate(P):
  B=cube(size)
  for j in np.argsort(((P-p)**2).sum(1))[1:]:
   m=P[j]-p;l=np.linalg.norm(m);m=m/l;d=m@(P[j]+p)/2
   if max((x@m).max() for x,_ in B)<=d:continue
   K=[];cut=[]
   for x,t in B:
    e=x@m-d;y=[]
    for k in range(len(x)):
     a,c=e[k-1],e[k]
     if (a>0)!=(c>0):
      u,v=(x[k-1],x[k]) if a<c else (x[k],x[k-1]);a,c=min(a,c),max(a,c);z=u+(v-u)*(a/(a-c));y.append(z);cut.append(z)
     if e[k]<=0:y.append(x[k])
    if len(y)>2:K.append((np.array(y),t))
   if len(cut)>2:cut=np.array(cut);mid=cut.mean(0);a=np.eye(3)[abs(m).argmin()];a=np.cross(m,a);a/=np.linalg.norm(a);w=np.arctan2((cut-mid)@np.cross(m,a),(cut-mid)@a);cut=cut[np.argsort(w)];K.append((cut[np.linalg.norm(cut-np.roll(cut,1,0),axis=1)>1e-9],True))
   B=K
  O.append(B)
 return O
def broken(path,b,r,F=None):
 size=b['size'];d=b['environment']['destruction'];n=b['chunks'];K=cells(tuple(size),d['chunks'][0]-1 if F=='too_few_chunks' else n,b['pick']);name=d['interior_material'];big=int(np.argmax([sum(len(x) for x,_ in B) for B in K]));N=[];shift=-np.array([size[0]/2,0,size[2]/2])
 def mesh(B,cut,F=None):
  V=[];T=[];U=[];o=0
  for x,t in B:
   if t==cut:m=np.cross(x[1]-x[0],x[2]-x[0]);a=abs(m).argmax();j=np.arange(1,len(x)-1);V.append(x+shift);T.append(np.c_[j*0,j,j+1]+o);U.append(np.delete(x,a,1)*(.5 if F!='inner_faces_without_uvs' or not cut else 0));o+=len(x)
  return dict(material=int(cut and F!='inner_faces_in_the_outer_slot'),f=np.concatenate(T),POSITION=np.concatenate(V),TEXCOORD_0=np.concatenate(U)) if V else None
 whole=cube(size)
 N.append(dict(name='SM_Crate',P=[mesh(whole,False)]))
 for i,B in enumerate(K):
  if F=='one_chunk_missing' and i==big:continue
  P=[m for c in(False,True) for m in [mesh(B,c,F if i==big else None)] if m]
  if F=='one_chunk_open' and i==big:P[-1]['f']=P[-1]['f'][1:]
  N.append(dict(name=f'SM_Crate_{b["word"]}_{i:02d}',P=P))
  if F=='one_chunk_twice' and i==big:N.append(dict(name=f'SM_Crate_{b["word"]}_99',P=P))
 save(path,N,[dict(name='M_Crate'),dict(name=b['inner']+name)])
# ---- decals
def decals(path,b,r,F=None):
 e=b['environment']['decals'];lo,hi=e['lift_m'];O=[];lift=lambda:round(lo+float(r.random())*(hi-lo),5)
 def add(x,y,a,s,wall):
  c,q=np.cos(a),np.sin(a);O.append(dict(name=f'crack_{len(O)}',center=[x,y,0] if wall else [x,0,y],normal=[0,0,1] if wall else [0,1,0],up=[-q,c,0] if wall else [q,0,c],size_m=s,lift_m=lift()))
 for i in range(b['count']):add(i*1.,0,0,[1,1],True) # side by side: they touch, but do not lie over each other
 for w in(True,False):
  for i in range(e['layers_max']+(F=='one_layer_too_many' and w)):a=float(r.uniform(0,6.28));add(float(r.uniform(-.2,.2)),5+float(r.uniform(-.2,.2)),a,[round(float(r.uniform(.8,2)),2),round(float(r.uniform(.8,2)),2)],w)
 if b['projected']:O[0].update(projected=True);del O[0]['lift_m']
 if F=='lies_in_the_surface':O[-1]['lift_m']=.4*lo
 pathlib.Path(path).write_text(json.dumps(dict(decals=O),indent=1))
MAKE=dict(kit_2m=kit,kit_floor=functools.partial(kit,floor=True),foliage_card=leaves,terrain_map=land,fracture_prop=broken,decal_spots=decals)
# texture, density ratio; card layers, normal angle; terrain layers; chunks; decal layers
STYLE=dict(tactical=([1024,2048],1.25,4,35,4,[8,40],2),stylized=([1024,2048],1.5,4,25,4,[6,20],2),virtual=([2048,4096],1.5,6,35,8,[20,100],2),retro=([128,256],2,2,35,2,[3,8],1))
def briefs(seed):
 r=np.random.default_rng([seed,111]);B={};u=lambda a,b:round(float(r.uniform(a,b)),3)
 for k in MAKE:
  s=str(r.choice(list(STYLE)));tex,den,cards,deg,lay,chunks,dec=STYLE[s];piece=dict(kit_2m='kit_wall',kit_floor='kit_slab',foliage_card='foliage',terrain_map='terrain',fracture_prop='destructible',decal_spots='decal_sheet')[k];wall=k=='kit_2m';slab=k=='kit_floor';m=int(r.integers(2,7));px=int(r.choice(tex));e=np.sort(r.choice(np.arange(1,20),2*m-1,False))/20;e=np.r_[0,e];strips=[[float(a),float(b)] for a,b in e.reshape(-1,2)]
  E=dict(piece=piece,kit=dict(grid_m=(.5 if r.random()<.2 else 2) if wall else 4 if slab else None,height_step_m=.5 if wall else None,snap_tolerance_m=.001),pivot='bottom_corner' if wall or slab else 'base_center' if k!='decal_spots' else None,pivot_depth='any' if wall else 'corner' if slab else None,trim=dict(strips_from='material.extras.trim_strips',strips=[2,16],tile_axis='U'),
   foliage=dict(card_layers_max=cards,alpha_modes=['MASK'],wind_channels=dict(trunk_sway='COLOR_0.r',leaf_flutter='COLOR_0.g',phase='COLOR_0.b'),root_sway_max=.02,normal_angle_max_deg=deg,normal_share_min=.9),terrain=dict(bits=16,size_px=129 if s=='retro' or r.random()<.6 else 257,height_range_m=[-256,256],layers_max=lay,weight_sum_error_max=.01,cliff_blend_deg=45),decals=dict(in_view_max=64,layers_max=dec,lift_m=[.001,.01]),destruction=dict(required=k=='fracture_prop',chunks=chunks,interior_material='Interior',interior_uv_required=True))
  B[k]=dict(style=s,environment=E,geometry=dict(texture_px=px,uv_density_ratio_max=den),strips=strips,shift=int(r.integers(0,9)),cuts=int(r.integers(1,5)),u_per_m=u(.2,1),caps=bool(r.random()<.6) or slab and bool(r.random()<.5),pieces=int(r.integers(1,3)),units=int(r.integers(1,3)),deep=int(r.integers(1,3)),steps=int(r.integers(2,8)),thick=u(.1,.4),line=u(.2,1),molding=[u(.01,.05),u(.08,.3)],
   height=u(.6,6),cards=int(r.integers(14,20)),turn=u(0,6),tilt=u(-1.2,1.2),width=u(.05,.075),ellipsoid=bool(r.random()<.5),bend=u(.8,2),tip=u(.4,1),step=u(.13,.31),leaf=u(.2,.42),two_nodes=bool(r.random()<.5),
   sea=u(0,.4),used=u(.45,.95),low=u(0,1),layers=int(r.integers(2,min(lay,6)+1)),noise=int(r.integers(4,60)),raw=bool(r.random()<.4),size=[u(.4,1.5),u(.4,1.5),u(.4,1.5)],chunks=int(r.integers(chunks[0],min(chunks[1],chunks[0]+6)+1)),pick=int(r.integers(1e6)),word=str(r.choice(['chunk','Frag','Shard'])),inner=str(r.choice(['M_Crate_','M_',''])),count=int(r.integers(2,9)),projected=bool(r.random()<.3))
 return B
def main(O,seed,only=None):
 import grade_environment_kit as G
 run(O,seed,only,'environment_kit',G,MAKE,briefs,113)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
