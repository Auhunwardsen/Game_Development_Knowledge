"""Grade one finished world piece against its resolved_spec.json. grade_environment_kit.py FILE.glb|TERRAIN_FOLDER|DECALS.json SPEC.json [--save FILE]; exit 1 when a check fails.
environment.piece says what is judged: kit_wall, kit_slab, kit_detail, foliage and destructible are a .glb, terrain is a folder with terrain.json, decal_sheet is a .json with placements. The wrong kind of file fails. With piece null only the file type decides: a folder is judged as terrain, a .json as decals. All other checks say "not required". Limits come from environment.*, uv_density_ratio_max and texture_px from geometry.*. Axes: Y up; a wall runs along X.
KIT. Root nodes at different places are different pieces, each measured from its own origin; otherwise the origin of the file counts.
 length_on_grid: length on kit.grid_m (a slab also in depth), height on height_step_m, at most 32 steps (more is usually centimeters). pivot_bottom_corner: smallest X and Y at 0, and Z 0 inside the thickness (pivot_depth any) or at its smallest (corner). base_center belongs to exams/grade_interchange.py.
 ends_match: the outlines on both joining planes agree within the snap tolerance, with or without end caps. no_light_leak: open edges only on the joining planes. trim_strips: materials with extras.trim_strips [[v0,v1],...] (glTF V, 0 at the top): every UV chart inside one strip within half a texel, even scale along the strip.
FOLIAGE. Cards are the triangles whose material is not OPAQUE. foliage_alpha, card_layers (95% point of the worst of six views). wind_trunk: trunk_sway is near 0 at the root and rises with height (rank correlation at least .8). wind_leaf: leaf_flutter rises away from the wood on 70% of the cards. wind_phase: one value per card, not the same for all cards. crown_normals: angle to the direction from the crown center, as a sphere or an ellipsoid.
TERRAIN. terrain.json: {"height": {"file", "size_px", "range_m": [low, high]}, "splat": {"files": [...], "layers": [names]}, "cliff_layer": name or left out}. Height is a gray .png or a square 16-bit little-endian raw file.
 height_format: bit depth from the header or the byte count, and the size. height_range: metres of the spec, at least 2% of them used. height_steps: evenly spaced steps as left by 8-bit heights. height_spikes: single points far out of their neighbors; neighbors that have nothing in common (swapped bytes). splat_sum: weights of all layers add up to 1, no layer unused. cliff_follows_slope: only with a cliff_layer.
DESTRUCTIBLE. Chunks are nodes with chunk, frag, shard, cell or piece in the name; every other mesh is the intact object, which has to be in the file. chunk_count, chunks_closed, volumes_add_up (1%), chunks_do_not_overlap (each of 2,000 points inside lies in exactly one chunk; .5% may miss), inner_faces: cut faces use the interior material, outer ones do not, and cut faces have UV area.
DECALS. {"decals": [{"name", "center", "normal", "up", "size_m": [w, h], "lift_m", "projected": true or left out}]}. decal_layers: decals over one spot. decal_lift: distance from the surface; projected decals need none. The number in view is reported, not graded.
Cannot prove: that heights smoothed after an 8-bit step are clean, that two closed parts leave no slit between them, that a kit fits other kits, how wind or breaking looks, that a decal lies on the surface it names. Stairs that climb along the wall line cannot match at their ends. Not graded, handoff only: impostors, cliff blending in the shader, scattering, erosion, debris time and count, decals in view."""
import json,math,pathlib,re,struct,sys
import numpy as np
from PIL import Image
from scipy.ndimage import uniform_filter
from scipy.spatial import cKDTree
from scipy.stats import rankdata
from grade_character_rig import Model,Skip,alpha,broken,judge,knit,layers,once,pieces
from grade_lookdev import plain
from grade_uv_forensics import Sheets,Unfit,charts,middle,need,show,surface
KIT=['length_on_grid','pivot_bottom_corner','ends_match','no_light_leak','trim_strips'];LEAF=['foliage_alpha','card_layers','wind_trunk','wind_leaf','wind_phase','crown_normals'];LAND=['height_format','height_range','height_steps','height_spikes','splat_sum','cliff_follows_slope'];BREAK=['chunk_count','chunks_closed','volumes_add_up','chunks_do_not_overlap','inner_faces'];DECAL=['decal_layers','decal_lift']
CHECKS=KIT+LEAF+LAND+BREAK+DECAL;CHUNK=re.compile('chunk|frag|shard|cell|piece',re.I);r4=lambda x:round(float(x),4);r3=lambda x:round(float(x),3)
# ---- kit
def section(v,f,ax,x,tol):
 """Outline on a plane: edges of the triangles that end there, with or without caps."""
 on=abs(v[:,ax]-x)<tol;t=f[~on[f].all(1)];e=np.sort(np.concatenate([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1);e=e[on[e].all(1)]
 if not len(e):return np.zeros((0,2,2))
 e,c=np.unique(e,axis=0,return_counts=True);return v[e[c%2==1]][:,:,[i for i in range(3) if i!=ax]]
def apart(A,B,step=.02):
 """Largest distance from one outline to the other, both ways."""
 if not len(A) or not len(B):return math.inf
 def one(P,Q):
  L=np.linalg.norm(P[:,1]-P[:,0],axis=1);p=np.concatenate([a+(b-a)*np.linspace(0,1,min(200,int(l/step)+2))[:,None] for (a,b),l in zip(P,L)]);d=Q[:,1]-Q[:,0];worst=0
  for q in np.array_split(p,len(p)*len(Q)//500000+1):w=q[:,None]-Q[:,0];t=np.clip((w*d).sum(2)/np.maximum((d*d).sum(1),1e-30),0,1);worst=max(worst,np.linalg.norm(w-d*t[...,None],axis=2).min(1).max())
  return worst
 return float(max(one(A,B),one(B,A)))
def crown(P,N,deg):
 """Share of points whose normal is within the angle of a sphere's or an ellipsoid's."""
 c=(P.min(0)+P.max(0))/2;h=np.maximum(np.ptp(P,axis=0)/2,1e-6);o=[]
 for e in(np.ones(3),h*h):d=(P-c)/e;l=np.linalg.norm(d,axis=1);m=l>1e-9;o.append(float((((d[m]/l[m][:,None])*N[m]).sum(1)>=np.cos(np.radians(deg))-1e-6).mean()))
 return max(o)
def corr(a,b):a=a-a.mean();b=b-b.mean();return float((a*b).sum()/max(np.sqrt((a*a).sum()*(b*b).sum()),1e-30))
# ---- terrain
def comb(h):
 """How strong evenly spaced height steps are; a flat sea cancels out."""
 H=np.bincount(h.ravel().astype(np.int64),minlength=65536)/h.size;f=abs(np.fft.rfft(H));q=f[max(16,int(24*65536/max(int(np.ptp(h)),1))):];return float(q.max()-np.median(q)) if len(q) else 1.
def spike(h):
 """How far each point is out of its eight neighbors, against the slope around it. The border is left out."""
 h=h.astype(float);p=np.stack([np.roll(h,(a,b),(0,1)) for a in(-1,0,1) for b in(-1,0,1) if a or b]);s=np.maximum(h-p.max(0),p.min(0)-h).clip(0);d=(abs(h-np.roll(h,1,0))+abs(h-np.roll(h,1,1)))/2;m=(uniform_filter(d,7)*49-uniform_filter(d,3)*9)/40;return (s/(m+d.mean()+16))[4:-4,4:-4]
def alike(h):
 """Correlation of neighbors, without pairs of equal height (a flat sea)."""
 o=[]
 for a,b in((h[1:],h[:-1]),(h[:,1:],h[:,:-1])):
  m=a!=b
  if m.sum()>100:o.append(corr(a[m].astype(float),b[m].astype(float)))
 return min(o,default=1.)
class Land:
 def __init__(s,d):
  s.d=pathlib.Path(d);s.j=json.loads((s.d/'terrain.json').read_text(encoding='utf-8'));h=s.j['height'];b=s.file(h['file']);s.size=h.get('size_px');s.range=h.get('range_m')
  if b[:8]==b'\x89PNG\r\n\x1a\n':
   w,t,s.bits,kind=struct.unpack('>IIBB',b[16:26]);s.dims=(w,t);s.kind='gray' if kind==0 else f'color type {kind}'
   s.h=np.asarray(Image.open(s.d/h['file'])) if kind==0 else None
   if s.h is not None:s.h=s.h.astype(np.int64)*(1 if s.bits==16 else 257)
  else:
   n=math.isqrt(len(b)//2);s.kind='raw';s.bits=16 if n*n*2==len(b) and n==s.size else 8 if s.size and s.size**2==len(b) else None;s.dims=(n,n) if s.bits==16 else (s.size,s.size)
   s.h=np.frombuffer(b,'<u2').reshape(n,n).astype(np.int64) if s.bits==16 else np.frombuffer(b,np.uint8).reshape(s.size,s.size).astype(np.int64)*257 if s.bits==8 else None
 def file(s,n):
  p=(s.d/str(n)).resolve()
  if not p.is_relative_to(s.d.resolve()):raise Unfit(f'{n} is outside the folder')
  if not p.is_file():raise Unfit(f'nothing found: no file {n}')
  return p.read_bytes()
 def height(s):
  if s.h is None or s.h.ndim!=2 or min(s.h.shape)<16:raise Unfit(f'the height file cannot be read as gray heights ({s.kind}, {s.bits} bit, {s.dims})')
  return s.h
 def weights(s):
  """Layers x height x width, 0 to 1, and the names."""
  t=s.j.get('splat') or {};F=t.get('files') or []
  if not F:raise Unfit('nothing found: no splat files')
  W=[]
  for n in F:s.file(n);a=np.asarray(Image.open(s.d/n));a=a[...,None] if a.ndim==2 else a;W+=list(np.moveaxis(a/(np.iinfo(a.dtype).max if a.dtype.kind=='u' else 255 if a.max()<256 else 65535),-1,0))
  if len({w.shape for w in W})>1:raise Unfit('splat pictures of different sizes')
  return np.array(W),list(t.get('layers') or [])
# ---- chunks
def cover(p,C):
 """How many closed meshes hold each point (odd number of hits along one odd direction)."""
 n=np.zeros(len(p),int);d=np.array([.5773,.2113,.7887]);d/=np.linalg.norm(d)
 for v,f in C:
  j=np.flatnonzero(((p>=v.min(0)-1e-9)&(p<=v.max(0)+1e-9)).all(1));a=v[f[:,0]];e1,e2=v[f[:,1]]-a,v[f[:,2]]-a;h=np.cross(d,e2);D=(e1*h).sum(1);ok=abs(D)>1e-18;a,e1,e2,h,D=a[ok],e1[ok],e2[ok],h[ok],D[ok]
  for k in np.array_split(j,len(j)*len(a)//400000+1):
   if len(k):s=p[k][:,None]-a;u=(s*h).sum(2)/D;q=np.cross(s,e1);w=(q@d)/D;t=(q*e2).sum(2)/D;n[k]+=((u>=0)&(w>=0)&(u+w<=1)&(t>0)).sum(1)%2
 return n
def volume(v,f):v=v-v.mean(0);return float(np.einsum('ij,ij->i',v[f[:,0]],np.cross(v[f[:,1]],v[f[:,2]])).sum()/6)
def open_edges(f):
 """Edges with an odd number of triangles; two closed parts that touch along an edge stay closed."""
 e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);e,c=np.unique(e,axis=0,return_counts=True);return e[c%2==1]
def solid(v,f):s=float(np.ptp(v,axis=0).max());w,g=knit(v,f,max(s*4e-6,1e-7));return w,g[(g[:,0]!=g[:,1])&(g[:,1]!=g[:,2])&(g[:,2]!=g[:,0])]
def join(P):o=np.cumsum([0]+[len(p['v']) for p in P]);return np.concatenate([p['v'] for p in P]),np.concatenate([p['f']+k for p,k in zip(P,o)])
# ---- decals
def frames(D):
 """Checked rectangles: center, right, up, normal, half size."""
 O=[]
 for i,d in enumerate(D):
  w=d.get('name',f'decal {i}') if isinstance(d,dict) else f'decal {i}'
  try:c,n,u,s=(np.array(d[k],float) for k in('center','normal','up','size_m'))
  except Exception as e:raise Unfit(f'{w}: {type(e).__name__} {e}') from None
  if [x.shape for x in(c,n,u,s)]!=[(3,),(3,),(3,),(2,)] or not all(np.isfinite(x).all() for x in(c,n,u,s)) or not (s>0).all():raise Unfit(f'{w}: broken numbers')
  n=n/max(np.linalg.norm(n),1e-30);r=np.cross(u,n)
  if np.linalg.norm(r)<1e-6:raise Unfit(f'{w}: up runs along the normal')
  r/=np.linalg.norm(r);O.append((c,r,np.cross(n,r),n,s/2-1e-4))
 return O
def stacked(O):
 """Largest number of decals over one spot. The spot is always a corner or a crossing of two borders."""
 if not O:return 0
 C,R_,U,N,H=(np.array(x) for x in zip(*O));best=1;reach=np.linalg.norm(H,axis=1)
 for i in range(len(C)):
  d=C-C[i];k=np.flatnonzero((N@N[i]>.9)&(abs(d@N[i])<.05)&(np.linalg.norm(d,axis=1)<reach+reach[i]))
  if len(k)<=best:continue
  q=np.stack([d[k]@R_[i],d[k]@U[i]],1);a=np.stack([R_[k]@R_[i],R_[k]@U[i]],1)*H[k][:,:1];b=np.stack([U[k]@R_[i],U[k]@U[i]],1)*H[k][:,1:];P=np.stack([q-a-b,q+a-b,q+a+b,q-a+b],1);A=P.reshape(-1,2);E=(np.roll(P,-1,1)-P).reshape(-1,2);D=E[:,None,0]*E[None,:,1]-E[:,None,1]*E[None,:,0];w=A[None]-A[:,None];s=(w[...,0]*E[None,:,1]-w[...,1]*E[None,:,0])/np.where(abs(D)>1e-12,D,np.inf);t=(w[...,0]*E[:,None,1]-w[...,1]*E[:,None,0])/np.where(abs(D)>1e-12,D,np.inf);x,y=np.where((abs(D)>1e-12)&(s>=0)&(s<=1)&(t>=0)&(t<=1));p=np.r_[A,A[x]+E[x]*s[x,y][:,None]];z=p[:,None]-q;best=max(best,int(((abs((z*a).sum(2))<=(a*a).sum(1)*(1+1e-6)+1e-9)&(abs((z*b).sum(2))<=(b*b).sum(1)*(1+1e-6)+1e-9)).sum(1).max()))
 return best
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 R={};path=pathlib.Path(path);kind='folder' if path.is_dir() else 'json' if path.suffix.lower()=='.json' else 'glb'
 try:S=plain(spec);S=S if isinstance(S,dict) else {};L=Land(path) if kind=='folder' else json.loads(path.read_text(encoding='utf-8')) if kind=='json' else Model(path);assert kind!='json' or isinstance(L,dict),'no table'
 except Exception as e:return broken(CHECKS,e,'a readable .glb, terrain folder or decal list'),{}
 C=lambda k,*a:need(S,'environment.'+k,*a);G=lambda k,*a:need(S,'geometry.'+k,*a);names=lambda x:[x] if isinstance(x,str) else list(x or [])
 @once
 def piece():return C('piece',('kit_wall','kit_slab','kit_detail','foliage','terrain','decal_sheet','destructible'),True)
 def wants(what,file):
  """Stops with "not required" unless this block is asked for, and fails for the wrong kind of file."""
  p=piece();on=dict(kit=(p or '').startswith('kit_'),foliage=p=='foliage',terrain=p=='terrain' or p is None and kind=='folder',decals=p=='decal_sheet' or p is None and kind=='json',chunks=p=='destructible' or C('destruction.required','bool'))[what]
  if not on:raise Skip(f'not required: environment.piece is {p}')
  if kind!=file:raise Unfit(f"nothing found: {what} needs a {dict(glb='.glb',folder='folder with terrain.json',json='.json with placements')[file]}, this is a {kind}")
 # ---- kit
 @once
 def kit():
  """(name, points from its own origin, triangles) of each piece."""
  wants('kit','glb');W={}
  for p in L.P:
   i=p['node']
   while i in L.g.parent:i=L.g.parent[i]
   W.setdefault(i,[]).append(p)
  at={i:L.W[i][:3,3] for i in W};same=np.ptp(np.array(list(at.values())),axis=0).max()<=.001
  if same:return [('piece',*join(L.P))]
  O={}
  for i,P in W.items():O.setdefault(tuple(np.round(at[i],3)),[]).append((i,P))
  return [(L.g.nodes[Q[0][0]].get('name','piece'),(v:=join([p for _,P in Q for p in P]))[0]-at[Q[0][0]],v[1]) for Q in O.values()]
 def each(f):
  """f gives (value, passed) for a piece; one entry per piece."""
  V={};ok=True
  for n,v,t in kit():x,k=f(v,t);V[n]=x;ok&=bool(k)
  return (V['piece'] if list(V)==['piece'] else V),ok
 grid=lambda:C('kit.grid_m','number',True);tol=lambda:C('kit.snap_tolerance_m','number')+1e-5
 def length_on_grid():
  kit();g=grid()
  if g is None:raise Skip('not required: environment.kit.grid_m is null')
  h=C('kit.height_step_m','number',True);t=tol();slab=piece()=='kit_slab'
  def f(v,_):s=np.ptp(v,axis=0);on=lambda x,q:abs(x-max(1,round(x/q))*q)<=t and x<=32*q+t;return [r4(x) for x in s],on(s[0],g) and (not slab or on(s[2],g)) and (h is None or on(s[1],h))
  v,ok=each(f);return v,f"size in m: X{' and Z' if slab else ''} a multiple of {g}"+(f', Y of {h}' if h else '')+f', within {C("kit.snap_tolerance_m")}, at most 32 steps',ok
 def pivot_bottom_corner():
  p=C('pivot',('bottom_corner','base_center'),True)
  if p!='bottom_corner':raise Skip('not required: environment.pivot is '+(f'{p}, checked by exams/grade_interchange.py pivot_at_base' if p else 'null'))
  kit();deep=C('pivot_depth',('corner','any'),True) or 'any';t=tol()
  def f(v,_):a,b=v.min(0),v.max(0);z=abs(a[2])<=t if deep=='corner' else a[2]<=t and b[2]>=-t;return dict(low=[r4(x) for x in a],high=[r4(x) for x in b],**({'note':'the slab runs to -Z; it has to run to +Z from the origin'} if deep=='corner' and not z and abs(b[2])<=t else {})),max(abs(a[:2]))<=t and z
  v,ok=each(f);return v,'smallest X and Y at 0; Z: '+('smallest at 0' if deep=='corner' else '0 inside the thickness'),ok
 axes=lambda:(0,2) if piece()=='kit_slab' else (0,)
 def ends_match():
  kit();t=tol()
  def f(v,q):
   w,g=solid(v,q);d=[apart(section(w,g,a,w[:,a].min(),t),section(w,g,a,w[:,a].max(),t)) for a in axes()];return ['no outline on a joining plane' if x==math.inf else r4(x) for x in d],max(d)<=t
  v,ok=each(f);return v,f'largest distance between the outlines of both ends: {C("kit.snap_tolerance_m")} m',ok
 def no_light_leak():
  kit();t=tol()
  def f(v,q):
   w,g=solid(v,q);e=open_edges(g);on=np.zeros(len(e),bool)
   for a in axes():
    for x in(w[:,a].min(),w[:,a].max()):on|=(abs(w[e][:,:,a]-x)<=t).all(1)
   return int((~on).sum()),on.all()
  v,ok=each(f);return v,'open edges away from the joining planes: 0',ok
 def trim_strips():
  kit();key=C('trim.strips_from').split('.')[-1];lo,hi=C('trim.strips');ax=C('trim.tile_axis',('U','V'))=='V';M={i:m['extras'][key] for i,m in enumerate(L.g.j.get('materials',[])) if key in (m.get('extras') or {})}
  if not M:raise Skip(f'not required: no material has extras.{key}')
  X=Sheets(path);V={};ok=True;lim=G('uv_density_ratio_max','number');px=G('texture_px','number')
  for i,T in M.items():
   n=X.name(i);P=[p for p in X.P if p['mat']==i];T=np.array(T,float) if isinstance(T,list) and all(isinstance(x,list) and len(x)==2 for x in T) and T else None
   if T is None or not (T[:,0]<T[:,1]).all() or T.min()<0 or T.max()>1 or (np.diff(T[np.argsort(T[:,0])].ravel())<-1e-9).any() or not lo<=len(T)<=hi:V[n]=f'strips are not {lo} to {hi} separate ranges within 0 to 1';ok=False;continue
   if not P:V[n]='strips, but no triangle uses the material';ok=False;continue
   v,u,f,_=X.join(P);k=X.look[i][1];s=np.array(k)/max(k) if k else np.ones(2);u=u/s;u=u[:,::-1] if ax else u;lab,_=charts(v,u,f,X.size)
   if (lab<0).all():V[n]='no UV area';ok=False;continue
   z=lab>=0;m=lab.max()+1;a,b=np.full(m,np.inf),np.full(m,-np.inf);w=u[f][z][...,1];np.minimum.at(a,lab[z],w.min(1));np.maximum.at(b,lab[z],w.max(1));o=np.floor((a+b)/2);a-=o;b-=o;half=.5/min(px,max(k) if k else px)+1e-6;over=np.maximum(T[:,0]-a[:,None],b[:,None]-T[:,1]).min(1)
   p,q=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]];x,y=(u[f[:,j],0]-u[f[:,0],0] for j in(1,2));N=np.cross(p,q);g=np.linalg.norm(np.cross(N,p)*y[:,None]+np.cross(q,N)*x[:,None],axis=1)/np.maximum((N*N).sum(1),1e-300);A=surface(v,f);W=np.bincount(lab[z],A[z],m);d=np.bincount(lab[z],(A*g)[z],m)/np.maximum(W,1e-300);big=W>.001*A.sum();d=d[big] if big.any() else d;mid=middle(d,W[big] if big.any() else W);e=[r3(d.min()/max(mid,1e-30)),r3(d.max()/max(mid,1e-30))];good=over.max()<=half and mid>0 and max(e[1],1/max(e[0],1e-9))<=lim;V[n]=dict(strips=len(T),charts=int(m),texels_over=r3(max(0,over.max())*.5/(half-1e-6)),scale=e);ok&=bool(good)
  return V,f'{lo} to {hi} strips; every chart inside one strip (half a texel), scale along the strip within {lim} of the middle value',ok
 # ---- foliage
 @once
 def leaves():
  wants('foliage','glb');P=[p for p in L.P if L.material(p).get('alphaMode','OPAQUE')!='OPAQUE']
  if not P:raise Unfit('nothing found: no cards (no material with alphaMode MASK or BLEND)')
  return P,[p for p in L.P if not any(p is q for q in P)]
 def wind(name,P):
  ch=C('foliage.wind_channels')
  if name not in ch:raise Unfit(f'the spec lacks environment.foliage.wind_channels.{name}')
  j='rgba'.index(ch[name][-1]);O=[]
  for p in P:
   c=L.attr(p,'COLOR_0')
   if c.shape[1]<=j:raise Unfit(f"{p['name']}: COLOR_0 has no channel {ch[name][-1]}")
   O.append(c[:,j])
  return np.concatenate(O)
 @once
 def cards():
  """All card points, triangles, and the card of each triangle and point."""
  P,_=leaves();v,f=join(P);_,lab=pieces(v,f,np.ptp(v,axis=0).max());own=np.full(len(v),-1);own[f.ravel()]=np.repeat(lab,3);return v,f,lab,own
 def foliage_alpha():P,_=leaves();M=names(C('foliage.alpha_modes'));v,ok=alpha(L,P,M,None);return v,f'mode in {M}, double sided, clear and solid texels',ok
 def card_layers():P,W=leaves();lim=C('foliage.card_layers_max','number');T=lambda Q:np.concatenate([p['v'][p['f']] for p in Q]) if Q else np.zeros((0,3,3));n=layers(T(P),T(W));return n,f'cards over each other, 95% point of the worst of six views: at most {lim}',n<=lim
 def wind_trunk():
  P,W=leaves();lim=C('foliage.root_sway_max','number');w=wind('trunk_sway',P+W);y=np.concatenate([p['v'][:,1] for p in P+W]);h=np.ptp(y);root=float(w[y<=y.min()+.02*h].max());c=corr(rankdata(np.round(w,4)),rankdata(np.round(y/h,4)));return dict(root=r3(root),rises=r3(c),highest=r3(w.max())),f'at the root at most {lim}, rank correlation with height at least .8, highest value at least .1',root<=lim+1e-6 and c>=.8 and w.max()>=.1
 def wind_leaf():
  P,W=leaves();w=wind('leaf_flutter',P);v,f,_,own=cards();base=np.concatenate([p['v'] for p in P+W]);y=base[:,1].min();c=base[base[:,1]<=y+.02*np.ptp(base[:,1])].mean(0)
  if W:t=np.concatenate([p['v'][p['f']] for p in W]);q=np.concatenate([(t*np.array(k)[:,None]).sum(1) for k in((1,0,0),(0,1,0),(0,0,1),(1/3,1/3,1/3),(.5,.5,0),(0,.5,.5),(.5,0,.5))]);d=cKDTree(q).query(v)[0]
  else:d=np.linalg.norm(v-c,axis=1)
  up=n=0;top=float(w.max());o=np.argsort(own,kind='stable');o=o[own[o]>=0]
  for k in np.split(o,np.flatnonzero(np.diff(own[o]))+1):
   if np.ptp(d[k])<.15*max(np.ptp(v[k],axis=0).max(),1e-9):continue # both ends are equally far away: no outer end
   n+=1;up+=np.ptp(w[k])>=.1*max(top,1e-9) and corr(w[k],d[k])>=.5
  if not n:raise Unfit('no card has an outer end')
  return dict(cards=n,rises=r3(up/n),highest=r3(top)),'flutter rises away from the wood on at least .7 of the cards, highest value at least .1',up/n>=.7 and top>=.1
 def wind_phase():
  P,_=leaves();w=wind('phase',P);own=cards()[3];n=own.max()+1;a,b=np.full(n,np.inf),np.full(n,-np.inf);k=own>=0;np.minimum.at(a,own[k],w[k]);np.maximum.at(b,own[k],w[k]);even=float((b-a<=.05).mean());m=len(np.unique(np.round((a+b)[b-a<=.05]*50)));return dict(cards=int(n),one_value=r3(even),values=m),'at least .9 of the cards have one phase value, and there is more than one value',even>=.9 and (m>1 or n==1)
 def crown_normals():
  P,_=leaves();deg=C('foliage.normal_angle_max_deg','number',True)
  if deg is None:raise Skip('not required: environment.foliage.normal_angle_max_deg is null')
  lim=C('foliage.normal_share_min','number');s=crown(np.concatenate([p['v'] for p in P]),np.concatenate([L.turned(p,'NORMAL') for p in P]),deg);return r3(s),f'share of the card points with a normal within {deg} degrees of the direction from the crown center: at least {lim}',s>=lim
 # ---- terrain
 def height_format():wants('terrain','folder');b,n=C('terrain.bits','number'),C('terrain.size_px','number');return dict(bits=L.bits,kind=L.kind,size=list(L.dims),declared=L.size),f'{b} bit gray, {n} x {n}, and the same number in terrain.json',L.bits==b and L.kind in('gray','raw') and tuple(L.dims)==(n,n) and L.size==n
 def height_range():
  wants('terrain','folder');lo,hi=C('terrain.height_range_m');r=L.range;h=L.height();used=float(np.ptp(h)/65535);good=isinstance(r,list) and len(r)==2 and all(type(x) in(int,float) for x in r) and abs(r[0]-lo)<1e-3 and abs(r[1]-hi)<1e-3;return dict(range_m=r,used=r3(used),lowest=int(h.min()),highest=int(h.max())),f'range_m {[lo,hi]}, at least .02 of it used',good and used>=.02
 def height_steps():wants('terrain','folder');c=comb(L.height());return dict(comb=r3(c),levels=len(np.unique(L.h))),'strength of evenly spaced height steps at most .2',c<=.2
 def height_spikes():wants('terrain','folder');s=spike(L.height());c=alike(L.h);i=np.unravel_index(s.argmax(),s.shape);return dict(worst=round(float(s.max()),2),at=[int(i[1])+4,int(i[0])+4],neighbors_alike=r3(c)),'a point out of its eight neighbors by at most 6 times the slope around it; correlation of neighbors at least .5',s.max()<=6 and c>=.5
 def splat_sum():
  wants('terrain','folder');W,N=L.weights();lim=C('terrain.weight_sum_error_max','number');most=C('terrain.layers_max','number');bad=[]
  if not N or len(set(N))<len(N) or len(N)>len(W):raise Unfit(f'{len(N)} layer names for {len(W)} channels')
  # rounding to 8 bits alone can move a sum by half a step per layer
  e=float(abs(W.sum(0)-1).max());a=max(lim,.5/255*len(N));lost=[n for n,w in zip(N,W) if w.max()<.02]
  if lost:bad.append(f'unused: {lost}')
  if len(N)<len(W) and W[len(N):].max()>0:bad.append('weight in a channel without a layer')
  if len(N)>most:bad.append('too many layers')
  return dict(layers=len(N),error=r4(e),**({'problems':bad} if bad else {})),f'sum of the weights 1 within {r4(a)} everywhere, at most {most} layers, none unused',e<=a+1e-6 and not bad
 def cliff_follows_slope():
  wants('terrain','folder');c=L.j.get('cliff_layer');deg=C('terrain.cliff_blend_deg','number')
  if c is None:raise Skip('not required: terrain.json names no cliff_layer')
  W,N=L.weights()
  if c not in N:raise Unfit(f'nothing found: no layer {c!r}')
  m=L.j.get('meters_per_px')
  if type(m) not in(int,float) or not m>0:raise Unfit('terrain.json lacks meters_per_px')
  h=L.height()/65535*(L.range[1]-L.range[0]);w=W[N.index(c)];w=np.asarray(Image.fromarray(w.astype(np.float32)).resize(h.shape[::-1],Image.BILINEAR)) if w.shape!=h.shape else w;gy,gx=np.gradient(h,m);a=np.degrees(np.arctan(np.hypot(gx,gy)));s,f=a>deg+5,a<deg-15
  if s.sum()<20 or f.sum()<20:return f'{int(s.sum())} steep and {int(f.sum())} flat points: too few to compare','a cliff layer needs cliffs and flat ground',False
  x=[r3(w[s].mean()),r3(w[f].mean())];return x,f'[weight on slopes over {deg+5}, under {deg-15} degrees]: at least .5, at most .3',x[0]>=.5 and x[1]<=.3
 # ---- chunks
 @once
 def broke():
  wants('chunks','glb');P={}
  for p in L.P:P.setdefault(p['node'],[]).append(p)
  own=lambda i:L.g.nodes[i].get('name','');K=[i for i in P if CHUNK.search(own(i))]
  if not K:raise Unfit('nothing found: no node with chunk, frag, shard, cell or piece in its name')
  return {own(i):P[i] for i in K},[p for i in P if i not in K for p in P[i]]
 @once
 def solids():K,W=broke();return {n:solid(*join(P)) for n,P in K.items()},solid(*join(W)) if W else None
 def whole():
  w=solids()[1]
  if w is None:raise Unfit('nothing found: no intact mesh beside the chunks')
  return w
 def chunk_count():K,_=broke();lo,hi=C('destruction.chunks');return len(K),f'{lo} to {hi}',lo<=len(K)<=hi
 def chunks_closed():
  K,_=solids();bad={n:f'{len(e)} open edges' if len(e:=open_edges(f)) else 'inside out' for n,(v,f) in K.items() if len(open_edges(f)) or volume(v,f)<=0};return dict(list(bad.items())[:6]) or f'{len(K)} closed','every chunk closed and facing out',not bad
 def volumes_add_up():K,_=solids();w=volume(*whole());s=sum(volume(*k) for k in K.values());return r4(s/w) if w>0 else 'the intact mesh has no volume','volume of all chunks over the intact mesh: 1 within .01',w>0 and abs(s/w-1)<=.01
 @once
 def inside():
  """Points inside the intact mesh, and how many chunks hold each."""
  K,_=solids();v,f=whole();r=np.random.default_rng(7);p=np.zeros((0,3))
  for _ in range(12):
   if len(p)<2000:q=v.min(0)+r.random((3000,3))*np.ptp(v,axis=0);p=np.r_[p,q[cover(q,[(v,f)])==1]]
  if len(p)<200:raise Unfit('the intact mesh is not a closed solid')
  p=p[:2000];return cover(p,list(K.values()))
 def chunks_do_not_overlap():n=inside();x=[r4((n>1).mean()),r4((n<1).mean())];return x,'share of 2,000 points inside the object [in two chunks, in none]: together at most .005',sum(x)<=.005
 def inner_faces():
  K,_=broke();v,f=whole();name=C('destruction.interior_material').lower();need_uv=C('destruction.interior_uv_required','bool');size=float(np.ptp(v,axis=0).max());p=[];n=[];slot=[];A=[];Z=[];X=[]
  for Q in K.values():
   for q in Q:
    t=q['v'][q['f']];c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);l=np.linalg.norm(c,axis=1);p.append(t.mean(1));n.append(c/np.maximum(l,1e-30)[:,None]);A.append(l/2);s=name in re.split(r'[\W_]+',L.material(q).get('name','').lower()) or L.material(q).get('name','').lower().endswith(name);slot.append(np.full(len(t),s));u=L.uv(q)[q['f']] if 'TEXCOORD_0' in q['a'] else np.zeros((len(t),3,2));a,b=u[:,1]-u[:,0],u[:,2]-u[:,0];Z.append(abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])/2)
  p,n,A,slot,Z=map(np.concatenate,(p,n,A,slot,Z));r=np.random.default_rng(8);i=np.arange(len(p)) if len(p)<=1500 else r.choice(len(p),1500,False,A/A.sum());cut=cover(p[i]+n[i]*1e-3*size,[(v,f)])==1;w=A[i] if len(p)<=1500 else np.ones(len(i));s=slot[i]
  if not slot.any():raise Unfit(f'nothing found: no chunk face with a material named {name}')
  wrong=[float(w[cut&~s].sum()/max(w[cut].sum(),1e-30)),float(w[~cut&s].sum()/max(w[~cut].sum(),1e-30))];k=slot&(A>1e-9*size**2);d=np.sqrt(Z[k]/A[k]);mid=middle(d,A[k]);flat=float(A[k][d<=.05*mid].sum()/A[k].sum()) if mid>0 else 1.;return dict(cut_in_outer_slot=r3(wrong[0]),outer_in_interior_slot=r3(wrong[1]),interior_without_uv=r3(flat) if need_uv else 'not required'),'share of the area on the wrong side at most .01 each'+(', interior area without usable UVs at most .01' if need_uv else ''),max(wrong)<=.01 and (not need_uv or flat<=.01)
 # ---- decals
 @once
 def decals():
  wants('decals','json');D=L.get('decals')
  if not isinstance(D,list) or not D:raise Unfit('nothing found: no list "decals"')
  R['decals']=f"{len(D)}; {C('decals.in_view_max','number')} in view is a handoff number: needs a camera";return D,frames(D)
 def decal_layers():D,O=decals();lim=C('decals.layers_max','number');n=stacked(O);return n,f'decals over one spot: at most {lim} ({len(D)} decals; the number in view is not graded)',n<=lim
 def decal_lift():
  D,_=decals();lo,hi=C('decals.lift_m');M=[d for d in D if d.get('projected') is not True]
  if not M:raise Skip('not required: all decals are projected')
  bad={d.get('name','?'):d.get('lift_m') for d in M if type(d.get('lift_m')) not in(int,float) or not lo-1e-9<=d['lift_m']<=hi+1e-9};x=[d['lift_m'] for d in M if type(d.get('lift_m')) in(int,float)];return dict(list(bad.items())[:6]) or [min(x),max(x)],f'lift_m {lo} to {hi}',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),R
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('kit_2m','kit_floor','foliage_card','terrain_map','fracture_prop','decal_spots'),grade);EXT=dict(kit_2m='.glb',kit_floor='.glb',foliage_card='.glb',terrain_map='',fracture_prop='.glb',decal_spots='.json')
FAULTS=dict(
 kit_2m=dict(length_off_the_grid='length_on_grid',height_off_the_step='length_on_grid',pivot_in_the_center='pivot_bottom_corner',top_3_mm_lower_at_one_end='ends_match',one_end_set_back='ends_match',hole_in_the_wall='no_light_leak',chart_3_texels_over_its_strip='trim_strips',one_chart_stretched_along_the_strip='trim_strips'),
 kit_floor=dict(depth_off_the_grid='length_on_grid',runs_the_wrong_way='pivot_bottom_corner',far_edge_lower='ends_match'),
 foliage_card=dict(no_wind_colors='wind_trunk',sway_from_the_top='wind_trunk',flutter_reversed='wind_leaf',one_phase_for_all='wind_phase',flat_normals='crown_normals',a_third_of_the_cards_flat='crown_normals',too_many_cards='card_layers',cards_one_sided='foliage_alpha'),
 terrain_map=dict(height_in_8_bit='height_format',size_not_as_asked='height_format',eight_bit_times_257='height_steps',eight_bit_stretched='height_steps',eight_bit_with_noise='height_steps',one_spike='height_spikes',bytes_swapped='height_spikes',other_height_range='height_range',weights_add_up_to_97_percent='splat_sum',one_layer_never_used='splat_sum',cliff_layer_on_flat_ground='cliff_follows_slope'),
 fracture_prop=dict(one_chunk_open='chunks_closed',one_chunk_missing='volumes_add_up',one_chunk_twice='chunks_do_not_overlap',inner_faces_in_the_outer_slot='inner_faces',inner_faces_without_uvs='inner_faces',too_few_chunks='chunk_count'),
 decal_spots=dict(one_layer_too_many='decal_layers',lies_in_the_surface='decal_lift'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
