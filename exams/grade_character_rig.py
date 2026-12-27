"""Grade face shapes, hair cards and cloth of one finished .glb against its resolved_spec.json. grade_character_rig.py FILE.glb SPEC.json [--save FILE]; exit 1 when a check fails.
Reads the most detailed level only. All limits come from characters.* of the spec; a missing field is a failure that names it. A block the spec sets to null passes as "not required"; a block that is asked for and not in the file fails in all its checks. Axes: Y up, the face looks to +Z, so its left side is +X.
 morph_names: mesh.extras.targetNames has one name per target on every primitive, no doubles, every required name with exact spelling, nothing else except optional names and allowed prefixes (corrective names also follow their pattern). The names may be spread over several meshes (head, teeth, tongue).
 morph_moves: the farthest point of each shape moves at least shape_move_min_mm and at most a quarter of the face height (the height of all points that any face shape moves).
 morph_sides: 90% of the squared movement of a ...Left or ...Right shape is on its own side; jaw and mouth Left/Right move that way instead.
 morph_distinct: no two shapes move the same points in the same direction (cosine above .98). viseme_map: every shape in the spec's map, and in a map found in mesh.extras.visemes or FILE.visemes.json, exists. eye_joints: named nodes, the left one at larger X.
 hair_alpha: allowed mode, cutoff in range, double sided, clear and solid texels under the cards. hair_layers: cards that lie over each other, 95% point of the pixels in the worst of six views, without cards behind the solid mesh. hair_triangles. hair_anisotropy: strength, tangents, and the stretched highlight ACROSS the strands (KHR_materials_anisotropy: grooves run perpendicular to its direction). Strands run along the long side of a card, along V on a square one.
 cloth_mask: the pin channel is 0 where the cloth is held. Share of the area pinned, at least a fifth free, steps of at most .5 between neighbors, the top edge of each loose piece pinned. cloth_proxies: number, closed, convex, radius, extras that agree with the mesh, and the body near the cloth no more than 1 cm outside them.
 A mesh counts as hair or cloth when its node or mesh name has the prefix of the spec at the start of a word.
Cannot prove: that an expression, hair or highlight looks right, that a shape does what its name says beyond its side, lip-sync timing, how cloth moves, card sorting in an engine. A flag held at one side fails on purpose: the spec has no field for it. Not graded, handoff only: strand budgets, sub-steps, eye aim, corrective joints, a separate face mesh."""
import difflib,io,json,math,pathlib,re,sys
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from glb import Glb,open_edges
from grade_lookdev import plain
from grade_uv_forensics import Unfit,close,comps,fill,levels,need,show,spans,surface,triangles
CHECKS=['morph_names','morph_moves','morph_sides','morph_distinct','viseme_map','eye_joints','hair_alpha','hair_layers','hair_triangles','hair_anisotropy','cloth_mask','cloth_proxies']
r3=lambda x:round(float(x),3)
class Skip(Exception):"""Nothing to check, and the spec does not ask for it. Passes, and the text says so."""
def once(f):
 """Run f one time; an error is kept too, so every check of a block gives the same reason."""
 m=[]
 def g():
  if not m:
   try:m.append((f(),None))
   except Exception as e:m.append((None,e))
  if m[0][1]:raise m[0][1]
  return m[0][0]
 return g
def judge(F):
 """Rows of (check, value, limit, passed) from {check: function that returns (value, limit, passed)}."""
 O=[]
 for c,f in F.items():
  try:v,l,ok=f()
  except Skip as e:v,l,ok=str(e),'only where the spec asks for it',True
  except Unfit as e:v,l,ok=(str(e) if 'nothing found' in str(e) else f'not checkable: {e}')[:240],'a complete spec and file',False
  except Exception as e:v,l,ok=f'unreadable: {type(e).__name__} {e}'[:160],'a readable, complete file',False
  O.append((c,v,l,bool(ok)))
 return O
def broken(C,e,what):return [(c,f'unreadable: {type(e).__name__} {e}'[:160],what,False) for c in C]
class Model:
 """The most detailed level in world space: one entry per primitive."""
 def __init__(s,path):
  s.g=g=Glb(path);A,B=levels(g);s.W=g.world();s.P=[];s.pics={}
  for i,(_,l) in A.items():
   if l or B.get(i,(0,0))[1]:continue
   m=g.j['meshes'][g.nodes[i]['mesh']];M=np.eye(3) if 'skin' in g.nodes[i] else s.W[i][:3,:3]
   for p,v,f in triangles(g,i,s.W):
    if len(f):s.P.append(dict(node=i,name=g.nodes[i].get('name',f'node {i}'),mesh=m.get('name',''),extras=m.get('extras') or {},p=p,a=p['attributes'],mat=p.get('material',-1),v=v,f=f,M=M))
  if not s.P:raise Unfit('no mesh with triangles on the most detailed level')
 def named(s,prefix):
  x=re.compile(r'(?:^|[_\-. :|])'+re.escape(prefix),re.I);return [p for p in s.P if x.search(p['name']) or x.search(p['mesh'])]
 def material(s,p):return s.g.j['materials'][p['mat']] if p['mat']>=0 else {}
 def label(s,p):return s.material(p).get('name') or p['name']
 def attr(s,p,k):
  if k not in p['a']:raise Unfit(f"{p['name']} has no {k}"+(' (a COLOR_1 is there: exporters put it behind a white first one)' if k=='COLOR_0' and 'COLOR_1' in p['a'] else ''))
  x=s.g.acc(p['a'][k]).astype(float)
  if len(x)!=len(p['v']) or not np.isfinite(x).all():raise Unfit(f"{p['name']}: broken {k}")
  if k=='COLOR_0' and 'COLOR_1' in p['a'] and len(x) and x.min()>=1:raise Unfit(f"{p['name']}: COLOR_0 is all white and the mask lies behind it in COLOR_1, which engines rarely read")
  return x
 def turned(s,p,k):
  """Unit normals or tangents in world space."""
  x=s.attr(p,k)[:,:3]@(np.linalg.inv(p['M']) if k=='NORMAL' else p['M'].T);return x/np.maximum(np.linalg.norm(x,axis=1),1e-30)[:,None]
 def uv(s,p,t={}):
  """UVs for a texture entry, with its transform."""
  e=t.get('extensions',{}).get('KHR_texture_transform',{});c,q=np.cos(e.get('rotation',0)),np.sin(e.get('rotation',0));return s.attr(p,f"TEXCOORD_{e.get('texCoord',t.get('texCoord',0))}")@(np.array([[c,q],[-q,c]])*e.get('scale',[1,1])).T+e.get('offset',[0,0])
 def picture(s,t):
  """RGBA of a texture as 0 to 1."""
  i=t['index']
  if i not in s.pics:
   k=s.g.j['textures'][i];k=k.get('source',next((e['source'] for e in k.get('extensions',{}).values() if 'source' in e),None));im=s.g.j['images'][k] if k is not None else {}
   if 'bufferView' not in im:raise Unfit(f"the picture {im.get('uri','')[:60]!r} is not inside the file")
   v=s.g.j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);s.pics[i]=np.asarray(Image.open(io.BytesIO(s.g.bin[o:o+v['byteLength']])).convert('RGBA'))/255.
  return s.pics[i]
 def look(s,p,t,n=1500):
  """The picture at points spread evenly over the triangles of a primitive."""
  a=s.picture(t);u=s.uv(p,t)[p['f']];z=(u[:,1]-u[:,0])[:,0]*(u[:,2]-u[:,0])[:,1]-(u[:,1]-u[:,0])[:,1]*(u[:,2]-u[:,0])[:,0];c=np.cumsum(abs(z))
  if c[-1]<=1e-12:raise Unfit(f"{p['name']}: the UVs cover no area")
  r=np.random.default_rng(3);i=np.searchsorted(c,r.random(n)*c[-1]).clip(0,len(c)-1);w=r.dirichlet([1,1,1],n);q=(u[i]*w[...,None]).sum(1);h,k=a.shape[:2];return a[np.floor(q[:,1]*h).astype(int)%h,np.floor(q[:,0]*k).astype(int)%k]
def knit(v,f,e):
 """Join points closer than half of e. Two grids, so that rounding cannot part a pair."""
 k=close(v/e);u=np.zeros((k.max()+1,3));u[k]=v;return u,k[f]
def pieces(v,f,size):
 """Welded triangles and the number of the loose piece of each."""
 _,w=knit(v,f,max(size*2e-6,1e-7));e=np.r_[w[:,:2],w[:,1:]];return w,np.unique(comps(e[:,0],e[:,1],int(w.max())+1)[w[:,0]],return_inverse=True)[1].ravel()
def layers(T,S,n=128):
 """Triangles of cards over each other: 95% point of the covered pixels in the worst of six views. S: solid triangles that hide cards."""
 worst=0;lo=T.min((0,1));size=max(np.ptp(T,axis=(0,1)).max(),1e-9)*1.0001;eps=1e-4*size
 def dots(X,k,ax):
  p=(X[:,:,k]-lo[k])/size*n;y,a,b,i=spans(p,n);m,x=fill(b-a+1);x=x+a[m];y=y[m];i=i[m];q=p[i];d=X[i][:,:,ax];e1,e2=q[:,1]-q[:,0],q[:,2]-q[:,0];D=e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0];r=np.c_[x+.5,y+.5]-q[:,0];s=(r[:,0]*e2[:,1]-r[:,1]*e2[:,0])/D;t=(e1[:,0]*r[:,1]-e1[:,1]*r[:,0])/D;return y.astype(np.int64)*n+x,d[:,0]+s*(d[:,1]-d[:,0])+t*(d[:,2]-d[:,0])
 for ax in range(3):
  k=[i for i in range(3) if i!=ax];q,d=dots(T,k,ax);far,near=np.full(n*n,-np.inf),np.full(n*n,np.inf)
  if len(S):p,z=dots(S,k,ax);np.maximum.at(far,p,z);np.minimum.at(near,p,z)
  for m in(d>=far[q]-eps,d<=near[q]+eps):
   c=np.bincount(q[m],minlength=n*n);c=np.sort(c[c>0])
   if len(c):worst=max(worst,int(c[math.ceil(.95*len(c))-1]))
 if not worst:raise Unfit('no card can be seen from outside')
 return worst
def alpha(L,P,modes,cutoff):
 """Material settings and texels of cards. cutoff: allowed range, or None."""
 V={};ok=True
 for i in sorted({p['mat'] for p in P}):
  Q=[p for p in P if p['mat']==i];m=L.material(Q[0]);a=m.get('alphaMode','OPAQUE');cut=m.get('alphaCutoff',.5);bad=[] if a in modes else [f'mode {a}, allowed {modes}']
  if a!='OPAQUE':
   if a=='MASK' and not (cutoff[0]-1e-6<=cut<=cutoff[1]+1e-6 if cutoff else 0<cut<1):bad.append(f'cutoff {r3(cut)}')
   if not m.get('doubleSided'):bad.append('not double sided')
   b=m.get('pbrMetallicRoughness',{});t=b.get('baseColorTexture')
   if not t:bad.append('no picture with alpha')
   else:
    x=np.concatenate([L.look(p,t)[:,3] for p in Q])*b.get('baseColorFactor',[1]*4)[3];c=cut if a=='MASK' else .5;share=float((x<c).mean())
    if not .03<=share<=.97:bad.append(f'{share:.0%} of the card is clear: needs clear and solid parts')
  ok&=not bad;V[L.label(Q[0])]=bad or a
 return V,ok
# ---- cloth proxies
def hull(v,f):
 """Closed convex mesh: planes (normal, offset), radius, whole length. The radius is half of the smallest width."""
 size=float(np.ptp(v,axis=0).max());w,g=knit(v,f,max(size*1e-5,1e-7));g=g[surface(w,g)>1e-12*size**2]
 if len(g)<4 or open_edges(g):raise Unfit('not a closed mesh')
 t=w[g];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);n/=np.linalg.norm(n,axis=1)[:,None];n*=np.where(((t[:,0]-w.mean(0))*n).sum(1)<0,-1,1)[:,None];d=(n*t[:,0]).sum(1);h=w@n.T
 if (h-d).max()>.002*size:raise Unfit(f'not convex (a point is {(h-d).max():.3f} m outside a face)')
 return n,d,float((h.max(0)-h.min(0)).min()/2),float(max(np.linalg.norm(w-x,axis=1).max() for x in w))
def outside(p,H):return np.min([(p@n.T-d).max(1) for n,d,*_ in H],0)
SIDE=re.compile('.*(Left|Right)$');WAY=('jawLeft','jawRight','mouthLeft','mouthRight')
near=lambda x,N:next((n for n in N if re.sub(r'[\W_]','',n).lower() in(y:=re.sub(r'[\W_]','',x).lower(),re.sub('l$','left',y),re.sub('r$','right',y))),None) or next(iter(difflib.get_close_matches(x,N,1,.8)),None)
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 R={}
 try:S=plain(spec);S=S if isinstance(S,dict) else {};L=Model(path)
 except Exception as e:return broken(CHECKS,e,'a readable .glb'),{}
 C=lambda k,*a:need(S,'characters.'+k,*a);names=lambda x:[x] if isinstance(x,str) else list(x or [])
 # ---- face
 @once
 def face():
  """Required names, and per mesh its names, target counts and movements."""
  ask=C('face.shapes_required',None,True)
  if ask is None:raise Skip('not required: characters.face.shapes_required is null')
  M=[]
  for i in dict.fromkeys(p['node'] for p in L.P):
   Q=[p for p in L.P if p['node']==i];n=[len(p['p'].get('targets',[])) for p in Q]
   if any(n):M.append((Q,Q[0]['extras'].get('targetNames'),n))
  if not M:raise Unfit('nothing found: no mesh with morph targets')
  return names(ask),M
 @once
 def moves():
  """Movement of every named shape over all points, in meters."""
  ask,M=face();total=sum(len(p['v']) for Q,_,_ in M for p in Q);X={};o=0;V=np.concatenate([p['v'] for Q,_,_ in M for p in Q])
  for Q,N,_ in M:
   for p in Q:
    for k,t in zip(N or [],p['p'].get('targets',[])):
     X.setdefault(k,np.zeros((total,3))) # a shape with normals only counts as one that does not move
     if 'POSITION' in t:
      d=L.g.acc(t['POSITION']).astype(float)@p['M'].T
      if len(d)!=len(p['v']) or not np.isfinite(d).all():raise Unfit(f'{k}: broken movement')
      X[k][o:o+len(d)]=d
    o+=len(p['v'])
  pre=tuple(names(C('face.extra_prefixes',None,True)));X={k:v for k,v in X.items() if not (pre and k.startswith(pre))}
  if not X:raise Unfit('nothing found: no named face shape with movement')
  l={k:np.linalg.norm(v,axis=1) for k,v in X.items()};on=np.max(list(l.values()),0)>1e-6
  if not on.any():raise Unfit('nothing found: no shape moves a point')
  return V,X,l,float(np.ptp(V[on,1])),(V[on,0].min()+V[on,0].max())/2
 def morph_names():
  ask,M=face();more=names(C('face.shapes_optional',None,True));pre=names(C('face.extra_prefixes',None,True));pat=C('face.corrective_pattern');bad=[];got=set()
  for Q,N,n in M:
   w=Q[0]['name']
   if not isinstance(N,list) or not all(isinstance(x,str) for x in N):bad.append(f'{w}: no list mesh.extras.targetNames');continue
   if set(n)!={len(N)}:bad.append(f'{w}: {len(N)} names for {sorted(set(n))} targets')
   if len(set(N))<len(N):bad.append(f'{w}: a name twice: {sorted({x for x in N if N.count(x)>1})[:3]}')
   got|=set(N)
  lost=[x for x in ask if x not in got];extra=sorted(x for x in got if x not in ask and x not in more and not (pre and x.startswith(tuple(pre))));bad+=[f'missing {x}'+(f' (found {near(x,extra)!r})' if near(x,extra) else '') for x in lost]+[f'unknown name {x!r}' for x in extra]+[f'{x!r} does not follow {pat}' for x in sorted(got) if x.startswith('corr_') and not re.fullmatch(pat,x)]
  return (bad[:8]+[f'{len(bad)} in all'][:len(bad)>8]) if bad else f'{len(ask)} of {len(ask)} names, {len(got)-len(set(ask)&got)} others',f"targetNames: one per target, all of {len(ask)} names ({S['characters']['face'].get('standard')}), others only optional or starting with {pre}",not bad
 def morph_moves():
  lim=C('face.shape_move_min_mm','number');_,X,l,H,_=moves();m={k:float(v.max()) for k,v in l.items()};bad={k:f'{v*1e3:.2f} mm' for k,v in m.items() if v*1e3<lim*(1-1e-4) or v>.25*H};a=min(m,key=m.get);b=max(m,key=m.get);return bad or {a:f'{m[a]*1e3:.2f} mm',b:f'{m[b]*1e3:.1f} mm'},f'farthest point of each shape: {lim} mm to {250*H:.0f} mm (a quarter of the face)',not bad
 def morph_sides():
  V,X,l,H,mid=moves();T={}
  for k,d in X.items():
   m=SIDE.match(k)
   if not m or not l[k].max()>0:continue
   s=1 if m[1]=='Left' else -1;w=l[k]**2
   if k in WAY:T[k]=float((s*d[:,0]*l[k]).sum()/w.sum()),.5
   else:x=(V[:,0]-mid)*s;T[k]=float(w[x>1e-3*H].sum()/max(w[abs(x)>1e-3*H].sum(),1e-300)),.9
  if not T:
   if any(SIDE.match(k) for k in face()[0]):raise Unfit('nothing found: no shape for one side')
   raise Skip('not required: no name in the list ends with Left or Right')
  bad={k:r3(a) for k,(a,b) in T.items() if a<b};n=sum(a<.5 for a,_ in T.values());a=min(T,key=lambda k:T[k][0]);return ({**dict(list(bad.items())[:8]),**({'note':'most shapes are on the wrong side: the face is mirrored or looks to -Z'} if n>len(T)/2 else {})}) if bad else {a:r3(T[a][0])},'movement on the own side at least .9 (jaw and mouth Left/Right: toward that side at least .5); left is +X',not bad
 def morph_distinct():
  _,X,l,_,_=moves();K=[k for k in X if l[k].max()>0]
  if len(K)<2:raise Unfit('nothing found: fewer than two shapes that move')
  A=np.array([X[k].ravel() for k in K]);A/=np.linalg.norm(A,axis=1)[:,None];G=np.triu(A@A.T,1);i,j=np.unravel_index(G.argmax(),G.shape);bad=[f'{K[a]} = {K[b]}: {G[a,b]:.3f}' for a,b in zip(*np.where(G>.98))];return bad[:6] or f'{K[i]}, {K[j]}: {G[i,j]:.3f}','cosine between the movements of two shapes at most .98',not bad
 def viseme_map():
  want=C('face.visemes',None,True) or {};want={k:names(v) for k,v in want.items() if v}
  if not want:raise Skip('not required: characters.face.visemes has no shapes')
  _,M=face();have={x for _,N,_ in M for x in N or []};bad=[f'spec {k}: no shape {x!r}' for k,v in want.items() for x in v if x not in have];own=next((Q[0]['extras']['visemes'] for Q,_,_ in M if 'visemes' in Q[0]['extras']),None);side=pathlib.Path(path).with_suffix('.visemes.json')
  if own is None and side.exists():own=json.loads(side.read_text(encoding='utf-8'))
  if own is not None:
   if isinstance(own,str):own=json.loads(own)
   if not isinstance(own,dict):raise Unfit('the map in the file is not a table of mouth shapes')
   known=set(S['characters']['face']['visemes'])
   for k,v in own.items():
    if k not in known:bad.append(f'file: unknown mouth shape {k!r}')
    bad+=[f'file {k}: no shape {x!r}' for x in names(v) if x not in have]
    if isinstance(v,dict):bad+=[f'file {k}: weight {w!r}' for w in v.values() if type(w) not in(int,float) or not 0<=w<=1]
   bad+=[f'file: {k} is missing' for k in want if not own.get(k)]
  return bad[:8] or f"{len(want)} mouth shapes use existing names; "+('no map in the file' if own is None else 'the map in the file too'),'every shape of the map exists; a map in the file has the same mouth shapes and weights from 0 to 1',not bad
 def eye_joints():
  J=C('eyes.joints',None,True)
  if not J:raise Skip('not required: characters.eyes.joints is null')
  J=names(J);n=L.g.name;E=[x for x in n if x not in J];lost=[j for j in J if j not in n]
  if lost:return [f'missing {j}'+(f' (found {near(j,E)!r})' if near(j,E) else '') for j in lost],f'nodes {J}',False
  x={j:r3(L.W[n[j]][0,3]) for j in J};P=[(j,j[:-1]+'r') for j in J if j.endswith('_l') and j[:-1]+'r' in x];return x,f'nodes {J}, the left one at larger X',all(L.W[n[a]][0,3]>L.W[n[b]][0,3] for a,b in P)
 # ---- hair
 @once
 def hair():
  ask=C('hair.required','bool');P=L.named(C('hair.mesh_prefix'))
  if P:return P
  if ask:raise Unfit(f"nothing found: no mesh named {C('hair.mesh_prefix')}...")
  m=next((x['name'] for x in L.g.j.get('materials',[]) if 'hair' in x.get('name','').lower()),None);raise Skip('no hair mesh: not checked (characters.hair.required is false)'+(f'; but there is a material {m!r}' if m else ''))
 def hair_alpha():
  P=hair();M,cut=names(C('hair.alpha_modes')),C('hair.alpha_cutoff');v,ok=alpha(L,P,M,cut);return v,f'mode in {M}, cutoff {cut}, double sided, clear and solid texels',ok
 def hair_layers():P=hair();lim=C('hair.layers_max','number');S_=[p['v'][p['f']] for p in L.P if not any(p is q for q in P)];n=layers(np.concatenate([p['v'][p['f']] for p in P]),np.concatenate(S_) if S_ else np.zeros((0,3,3)));return n,f'cards over each other, 95% point of the worst of six views: at most {lim}',n<=lim
 def hair_triangles():P=hair();lim=C('hair.triangles_max','number');n=sum(len(p['f']) for p in P);return n,f'at most {lim}',n<=lim
 def hair_anisotropy():
  P=hair()
  if not C('hair.anisotropy_required','bool'):raise Skip('not required: characters.hair.anisotropy_required is false')
  lo,hi=C('hair.anisotropy_strength');V={};ok=True;size=max(np.ptp(np.concatenate([p['v'] for p in P]),axis=0))
  for i in sorted({p['mat'] for p in P}):
   Q=[p for p in P if p['mat']==i];m=L.material(Q[0]);e=m.get('extensions',{}).get('KHR_materials_anisotropy')
   if e is None:V[L.label(Q[0])]='no KHR_materials_anisotropy';ok=False;continue
   good=all_=0.;k=e.get('anisotropyStrength',0);t=e.get('anisotropyTexture');frame=[];blue=[]
   for p in Q:
    f=p['f'];uv=L.uv(p,m.get('normalTexture',{}))[f];x=p['v'][f];a,b=x[:,1]-x[:,0],x[:,2]-x[:,0];c,d=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];D=c[:,0]*d[:,1]-c[:,1]*d[:,0];z=abs(D)>1e-14
    if not z.any():raise Unfit(f"{p['name']}: the UVs cover no area")
    D=np.where(z,D,1)[:,None];U=(a*d[:,1:]-b*c[:,1:])/D;W=(b*c[:,:1]-a*d[:,:1])/D;A=surface(p['v'],f)*z;_,lab=pieces(p['v'],f,size)
    n=lab.max()+1;lo_,hi_=np.full((n,2),np.inf),np.full((n,2),-np.inf)
    for j in range(3):np.minimum.at(lo_,lab,uv[:,j]);np.maximum.at(hi_,lab,uv[:,j])
    T=np.bincount(lab,A,n);T=np.maximum(T,1e-300);u_long=(hi_-lo_)[:,0]*np.bincount(lab,A*np.linalg.norm(U,axis=1),n)/T>1.3*(hi_-lo_)[:,1]*np.bincount(lab,A*np.linalg.norm(W,axis=1),n)/T
    strand=np.where(u_long[lab][:,None],U,W);unit=lambda x:x/np.maximum(np.linalg.norm(x,axis=1),1e-30)[:,None]
    N=np.cross(a,b)
    if 'TANGENT' in p['a']:
     if 'NORMAL' not in p['a']:raise Unfit(f"{p['name']} has tangents without normals")
     q=L.turned(p,'TANGENT')[f].mean(1);frame.append('TANGENT')
    elif 'normalTexture' in m and 'NORMAL' in p['a']:q=U;frame.append('normal map UVs')
    else:raise Unfit(f"{p['name']}: no TANGENT, and no normal map to take the direction from")
    q=unit(q);N=unit(N);B=np.cross(N,q);B*=np.where((B*W).sum(1)>0,1,-1)[:,None];dx,dy=np.ones(len(f)),np.zeros(len(f)) # the V of a picture runs down, its bitangent up; the sign does not change the angle to the strands
    if t:
     w=L.uv(p,t)[f].mean(1);im=L.picture(t);h,g=im.shape[:2];c=im[np.floor(w[:,1]*h).astype(int)%h,np.floor(w[:,0]*g).astype(int)%g];dx,dy=c[:,0]*2-1,1-c[:,1]*2;blue.append(c[:,2])
    r=-e.get('anisotropyRotation',0.);dx,dy=np.cos(r)*dx-np.sin(r)*dy,np.sin(r)*dx+np.cos(r)*dy;way=unit(q*dx[:,None]+B*dy[:,None]);across=abs((way*unit(strand)).sum(1))<=.5;good+=float(A[across].sum());all_+=float(A.sum())
   k*=float(np.median(np.concatenate(blue))) if blue else 1;share=good/max(all_,1e-300);ok&=lo-1e-3<=k<=hi+1e-3 and share>=.9;V[L.label(Q[0])]=dict(strength=r3(k),across=r3(share),frame=frame[0])
  return V,f'KHR_materials_anisotropy with strength {lo} to {hi}, and at least .9 of the area with its direction across the strands (within 30 degrees)',ok
 # ---- cloth
 @once
 def cloth():
  ask=C('cloth.required','bool');P=L.named(C('cloth.mesh_prefix'))
  if P:return P
  if ask:raise Unfit(f"nothing found: no mesh named {C('cloth.mesh_prefix')}...")
  raise Skip('no cloth mesh: not checked (characters.cloth.required is false)')
 def cloth_mask():
  P=cloth();C('cloth.pin_meaning',('0_pinned_1_free',));lo,hi=C('cloth.pinned_share');ch=C('cloth.pin_channel',tuple('COLOR_0.'+x for x in 'rgba'))[-1];V={};ok=True
  for i in dict.fromkeys(p['node'] for p in P):
   Q=[p for p in P if p['node']==i];W=[]
   for p in Q:
    c=L.attr(p,'COLOR_0')
    if c.shape[1]<=(j:='rgba'.index(ch)):raise Unfit(f"{p['name']}: COLOR_0 has no channel {ch}")
    W.append(c[:,j])
   o=np.cumsum([0]+[len(p['v']) for p in Q]);v,w=np.concatenate([p['v'] for p in Q]),np.concatenate(W);f=np.concatenate([p['f']+k for p,k in zip(Q,o)]);g,lab=pieces(v,f,np.ptp(v,axis=0).max());A=surface(v,f);n=g.max()+1;z=np.full(n,np.inf);top=np.full(n,-np.inf);np.minimum.at(z,g.ravel(),w[f].ravel());hi_=np.full(n,-np.inf);np.maximum.at(hi_,g.ravel(),w[f].ravel());np.maximum.at(top,g.ravel(),v[f][...,1].ravel())
   seam=float((hi_-z)[np.isfinite(z)].max());mid=w[f];pinned=float((A[:,None]*(mid<=.01)).sum()/3/A.sum());free=float((A[:,None]*(mid>=.5)).sum()/3/A.sum());jump=max(seam,float(np.ptp(mid,axis=1).max()));bad=[]
   if w.min()<-.001 or w.max()>1.001:bad.append('values outside 0 to 1')
   if not lo-1e-6<=pinned<=hi+1e-6:bad.append('pinned share')
   if free<.2:bad.append('too little is free')
   if jump>.505:bad.append('hard step')
   for q in range(lab.max()+1):
    k=np.unique(g[lab==q]);y=top[k];e=k[y>=y.max()-.04*max(np.ptp(y),1e-9)];s=float((z[e]<=.05).mean())
    if s<.9:bad.append(f'piece {q+1}: {s:.0%} of the top edge is pinned')
   ok&=not bad;V[Q[0]['name']]=[r3(pinned),r3(free),r3(jump)]+bad[:4]
  return V,f'[pinned share, free share, largest step between neighbors]: {lo} to {hi}, at least .2, at most .5; the top edge of every piece pinned (90%)',ok
 def cloth_proxies():
  P=cloth();pre=C('cloth.proxy_prefixes');lo,hi=C('cloth.proxies');r0,r1=C('cloth.proxy_radius_m');keys=names(C('cloth.proxy_extras'));N=[(i,n,next(k for k,x in pre.items() if n.get('name','').startswith(x))) for i,n in enumerate(L.g.nodes) if any(n.get('name','').startswith(x) for x in pre.values())]
  if not N and lo>0:raise Unfit(f'nothing found: no node named {" or ".join(pre.values())}...')
  bad=[] if lo<=len(N)<=hi else [f'{len(N)} proxies'];H=[];rs=[]
  for i,n,kind in N:
   w=n['name']
   if 'mesh' not in n:bad.append(f'{w}: no mesh');continue
   X=list(triangles(L.g,i,L.W));o=np.cumsum([0]+[len(v) for _,v,_ in X])
   try:h=hull(np.concatenate([v for _,v,_ in X]),np.concatenate([f+k for (_,_,f),k in zip(X,o)]))
   except Unfit as e:bad.append(f'{w}: {e}');continue
   H.append(h);r,l=h[2:];rs.append(r3(r));e={**(L.g.j['meshes'][n['mesh']].get('extras') or {}),**(n.get('extras') or {})};lost=[k for k in keys if k not in e]
   if not r0*.92<=r<=r1*1.001:bad.append(f'{w}: radius {r:.3f} m')
   if lost:bad.append(f'{w}: extras lack {lost}')
   num=lambda k:type(e.get(k)) in(int,float) and np.isfinite(e[k])
   if 'shape' in e and e['shape']!=kind:bad.append(f"{w}: shape {e['shape']!r}")
   if 'bone' in e and (not e['bone'] or not isinstance(e['bone'],str) or L.g.j.get('skins') and e['bone'] not in L.g.name):bad.append(f"{w}: no bone {e['bone']!r}")
   if 'radius_m' in e and not (num('radius_m') and r0-1e-6<=e['radius_m']<=r1+1e-6 and .85*e['radius_m']<=r<=1.05*e['radius_m']):bad.append(f"{w}: radius_m {e['radius_m']!r}, the mesh has {r:.3f}")
   if kind=='capsule' and 'length_m' in e and not (num('length_m') and min(abs(e['length_m']-l),abs(e['length_m']+2*e.get('radius_m',r)-l))<=.05*l+.002):bad.append(f"{w}: length_m {e['length_m']!r}, the mesh has {l:.3f}")
  skip=[*P,*L.named(C('hair.mesh_prefix'))];B=[p for p in L.P if not any(p is q for q in skip)];gap='no body in the file: reach not checked'
  if B and H:
   c=np.concatenate([np.r_[p['v'][p['f']].reshape(-1,3),p['v'][p['f']].mean(1)] for p in P]);b=np.concatenate([np.r_[p['v'],p['v'][p['f']].mean(1)] for p in B]);d,_=cKDTree(c).query(b,distance_upper_bound=.1);b=b[np.isfinite(d)]
   if len(b):
    s=float((outside(b,H)<=.0101).mean());gap=r3(s)
    if s<.95:bad.append(f'{1-s:.0%} of the body near the cloth is more than 1 cm outside the proxies')
   else:gap='no body within 10 cm of the cloth: reach not checked'
  return dict(count=len(N),radius=rs[:4],covered=gap,**({'problems':bad[:6]} if bad else {})),f'{lo} to {hi} closed convex shapes, radius {r0} to {r1} m, extras {keys}; 95% of the body near the cloth within .01 m',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),R
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('face_cloth','face_simple','hair_cards','cloak'),grade);EXT=dict.fromkeys(GRADE,'.glb')
FAULTS=dict(
 face_cloth=dict(target_missing='morph_names',target_named_with_L='morph_names',first_letter_large='morph_names',one_name_short='morph_names',shape_hardly_moves='morph_moves',left_and_right_swapped='morph_sides',left_leaks_to_the_right='morph_sides',scaled_copy='morph_distinct',cloth_without_mask='cloth_mask'),
 face_simple=dict(whole_face_mirrored='morph_sides',shape_flies_off='morph_moves',viseme_with_unknown_shape='viseme_map',eyes_swapped='eye_joints',eye_joint_missing='eye_joints'),
 hair_cards=dict(anisotropy_turned_90_degrees='hair_anisotropy',no_anisotropy='hair_anisotropy',too_many_layers='hair_layers',too_many_triangles='hair_triangles',cutoff_too_high='hair_alpha',one_sided='hair_alpha',picture_all_solid='hair_alpha'),
 cloak=dict(hard_mask='cloth_mask',second_piece_not_pinned='cloth_mask',one_shoulder_free='cloth_mask',mask_upside_down='cloth_mask',proxy_20_cm_short='cloth_proxies',proxy_open='cloth_proxies',proxy_without_extras='cloth_proxies'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
