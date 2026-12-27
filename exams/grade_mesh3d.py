"""Grade UV layout, skinned loops, Godot scene names and LOD switch distances from the finished files and the brief alone. Tier B runs Blender, Godot and the glTF validator."""
import json,math,pathlib,re,shutil,sys,time
import numpy as np
from PIL import Image,ImageDraw
from glb import Glb,weld,areas,volume,open_edges
from grade_interchange import guard,prims
import toolbox

UV=['islands_do_not_overlap','gap_between_islands','even_texel_density']
def islands(uv,f,v):
 """Triangles joined where both the surface point and the UV point are shared."""
 _,i=np.unique(np.round(np.c_[uv,v]*1e5).astype(np.int64),axis=0,return_inverse=True);g=i.ravel()[f];p=np.arange(g.max()+1)
 def root(x):
  while p[x]!=x:p[x]=p[p[x]];x=p[x]
  return x
 for a,b,c in g:p[root(b)]=root(a);p[root(c)]=root(a)
 k=np.array([root(a) for a in g[:,0]]);return np.unique(k,return_inverse=True)[1].ravel()
@guard(UV)
def uv_sheet(path,b):
 from scipy.ndimage import distance_transform_edt
 g=Glb(path);P=prims(g);assert all(p['uv'] is not None for p in P),'no UVs';off=np.cumsum([0]+[len(p['v']) for p in P]);v=np.concatenate([p['v'] for p in P]);uv=np.concatenate([p['uv'] for p in P]);f=np.concatenate([p['f']+o for p,o in zip(P,off)])
 assert np.isfinite(uv).all(),'UV not finite'
 if uv.min()<-1e-6 or uv.max()>1+1e-6:return [(n,f'UV from {uv.min():.2f} to {uv.max():.2f}: tiling or a trim sheet','one sheet inside 0..1',False) for n in UV]
 T=b['texture_size'];A=areas(v,f);f=f[A>1e-10];A=A[A>1e-10];C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)))
 t=uv[f]*T;x,y=t[:,1]-t[:,0],t[:,2]-t[:,0];S=(x[:,0]*y[:,1]-x[:,1]*y[:,0])/2
 # a texel is used where its center lies inside a triangle
 n=T;X=np.zeros((n,n),np.int32);lab=islands(uv,f,v);M=[]
 for k in range(lab.max()+1):
  own=np.zeros((n,n),np.int32)
  for q in t[lab==k]:
   lo=np.clip(np.floor(q.min(0)).astype(int),0,n-1);hi=np.clip(np.ceil(q.max(0)).astype(int),0,n);yy,xx=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]+.5;e=[(q[(i+1)%3,0]-q[i,0])*(yy-q[i,1])-(q[(i+1)%3,1]-q[i,1])*(xx-q[i,0]) for i in range(3)];z=np.sign((q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[1,1]-q[0,1])*(q[2,0]-q[0,0]));own[lo[1]:hi[1],lo[0]:hi[0]]+=(np.min([i*z for i in e],0)>1e-6)
  X+=own;M.append(own>0)
 lost=int((X>1).sum());flat=float((np.abs(S)<1e-3).mean());add(UV[0],lost,'0 texels used by two places, no collapsed triangles',lost==0 and flat==0)
 gap=float('inf')
 for i,m in enumerate(M):
  others=np.zeros((n,n),bool)
  for j,o in enumerate(M):
   if j!=i:others|=o
  if m.any() and others.any():gap=min(gap,float(distance_transform_edt(~m)[others].min())-1)
 edge=float(min(t.min(),T-t.max()));add(UV[1],round(gap,1),f"{b['padding_px']} texels or more between islands, half of that at the border (got {edge:.1f})",len(M)>0 and (gap>=b['padding_px'] or len(M)==1) and edge>=b['padding_px']/2-1e-3)
 # stretch: singular values of the map from surface meters to texels
 E1,E2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]];l=np.linalg.norm(E1,axis=1);a=(E1*E2).sum(1)/l;h=2*A/l;J=np.stack([np.stack([x[:,0]/l,(y[:,0]-x[:,0]*a/l)/h],1),np.stack([x[:,1]/l,(y[:,1]-x[:,1]*a/l)/h],1)],1);sv=np.linalg.svd(J,compute_uv=False)
 den=np.array([np.average(np.sqrt(sv[lab==k].prod(1)),weights=A[lab==k]) for k in range(lab.max()+1)]);spread=float(np.abs(den/np.median(den)-1).max());st=float((sv[:,0]/np.maximum(sv[:,1],1e-9)).max())
 add(UV[2],round(spread,3),f"islands within {b['density_spread']:.0%} of the middle density, stretch at most {b['max_stretch']} (got {st:.2f})",spread<=b['density_spread'] and st<=b['max_stretch']);return C

SK=['bind_matches_rest','loop_has_no_hitch']
@guard(SK)
def skin_loop(path,b):
 g=Glb(path);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)));N=[i for i,n in enumerate(g.nodes) if 'skin' in n and 'mesh' in n];assert N,'no skinned mesh';W=g.world();worst=0.
 for i in N:
  nm=g.nodes[i].get('name',str(i));m=g.mesh(nm);assert m['weights'] is not None and np.abs(m['weights'].sum(1)-1).max()<.01,'weights';k=g.j['skins'][g.nodes[i]['skin']];assert m['joints'].max()<len(k['joints']);used=np.unique(m['joints'][m['weights']>1e-6]);assert len(used)>1
  worst=max(worst,float(np.linalg.norm(g.skin(nm)-m['v'],axis=1).max()))
 add(SK[0],round(worst*1000,3),'mm that the rest pose moves the authored mesh; under 1',worst<.001)
 A=g.j['animations'];assert A;w=0.;pose=0.
 for a in A:
  t=max(float(g.acc(s['input']).max()) for s in a['samplers']);T,P=g.clip(a['name'],b['fps']);V=np.array([g.skin(g.nodes[N[0]].get('name',str(N[0])),p) for p in P[:2]+P[-2:]]);assert len(P)==b['cycle_frames']+1 and abs(t-b['cycle_frames']/b['fps'])<1e-3,'length'
  full=np.array([[q for x in (g.world(p)[j] for j in g.j['skins'][g.nodes[N[0]]['skin']]['joints']) for q in (x[:3,3],*(x[:3,3]+.1*x[:3,a] for a in range(3)))] for p in P]);assert np.ptp(full,axis=0).max()>.01,'nothing moves' # joints and a point 10 cm along each of their axes, so a turn of the last bone counts
  pose=max(pose,float(np.linalg.norm(V[-1]-V[0],axis=1).max()));d=np.diff(full,axis=0);acc=np.linalg.norm(np.diff(d,axis=0),axis=2).max(1);seam=float(np.linalg.norm(d[0]-d[-1],axis=1).max());w=max(w,seam/max(float(np.median(acc)),1e-9))
  inner=float(acc.max()/max(np.median(acc),1e-9));w=max(w,inner)
  own=np.array([[Glb.mat(*(p.get(j) or g.trs(j)))[:3,:3].T*.1 for j in g.j['skins'][g.nodes[N[0]]['skin']]['joints']] for p in P]);k=np.linalg.norm(np.diff(own,2,axis=0),axis=3).max(2);w=max(w,float((k.max(0)/np.maximum(np.percentile(k,85,axis=0),3e-4)).max())) # each joint against its own usual change, so a jump is not hidden by a fast chain
 add(SK[1],round(w,2),f'speed change per frame, at the seam and inside, at most 3 times the usual one; first and last pose within 1 mm (got {pose*1000:.2f})',w<=3 and pose<.001);return C

GS=['engine_name_suffixes','scale_is_applied','clips_move_their_part']
COL=re.compile(r'[-$_](convcolonly|colonly|convcol|col)(?:[._]\d+)?$',re.I);DIGITS=re.compile(r'[._]\d+$')
def loops(n):
 """The rule Godot 4.8 follows (measured): a clip loops if its name starts or ends with loop or cycle, before any .001."""
 n=DIGITS.sub('',n).lower();return n.startswith(('loop','cycle')) or n.endswith(('loop','cycle'))
@guard(GS)
def godot_scene(path,b):
 g=Glb(path);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)));bad=[];W=g.world();M=[n for n in g.nodes if 'mesh' in n];col=[n['name'] for n in M if (m:=COL.search(n['name'])) and m[1].lower()=='convcolonly'];other=[n['name'] for n in M if n['name'] not in col]
 if len(col)!=1:bad.append(f'{len(col)} hidden convex colliders')
 if b['body'] not in other:bad.append('no visible '+b['body'])
 bad+=[n+' would be drawn' for n in other if re.match(r'(UCX|UBX|USP|UCP)_',n) or re.search(r'collision|collider|hitbox|(^|[-_ ])col([-_ .]|$)',n,re.I) or COL.search(n)]
 A=[a['name'] for a in g.j.get('animations',[])];find=lambda k:[a for a in A if re.match(re.escape(k)+r'(?![a-z])',a,re.I)]
 for kind,want in (('loops',True),('once',False)):
  for k in b[kind]:
   m=find(k)
   if len(m)!=1:bad.append(f'{len(m)} clips for {k}')
   elif loops(m[0])!=want:bad.append(f'{m[0]} '+('does not loop' if want else 'loops'))
 if len(A)!=len(b['loops'])+len(b['once']):bad.append('extra clips')
 add(GS[0],bad or 'ok','one hidden -convcolonly collider, no collider that would be drawn, loops named -loop, single-play clips not',not bad)
 still=[]
 for k,part in b['moves'].items():
  a=next((a for a in g.j.get('animations',[]) if re.match(re.escape(k)+r'(?![a-z])',a['name'],re.I)),None);T=set()
  for c in a['channels'] if a else ():
   v=g.acc(a['samplers'][c['sampler']]['output']).astype(float)
   if np.abs(v-v[0]).max()>1e-3:T.add(g.nodes[c['target']['node']].get('name'))
  if T!={part}:still.append(f'{k} moves {sorted(map(str,T)) or "nothing"}')
 add(GS[2],still or 'ok','each clip moves its own part and nothing else',not still)
 off=[n.get('name') for i,n in enumerate(g.nodes) if np.abs(np.linalg.svd(W[i][:3,:3],compute_uv=False)-1).max()>1e-3 or np.linalg.det(W[i][:3,:3])<0]
 by={n['name']:i for i,n in enumerate(g.nodes) if 'mesh' in n}
 def size(n):v=g.mesh(n,True)['v'];return v.min(0),v.max(0)
 fit=all(np.abs(np.r_[size(c)]-np.r_[size(b['body'])]).max()<.02 for c in col) if b['body'] in by else False
 if not col:fit=True # judged by the name check
 add(GS[1],off or 'none','every node at scale 1 with no mirroring, collider within 2 cm of the body',not off and fit);return C

LS=['switch_error_below_a_pixel','each_level_saves_triangles']
def near(p,v,f):
 """Distance from points to a triangle mesh."""
 a,b,c=v[f[:,0]],v[f[:,1]],v[f[:,2]];ab,ac=b-a,c-a;n=np.cross(ab,ac);nn=np.maximum((n*n).sum(1),1e-18);best=np.full(len(p),np.inf)
 def seg(q,s,e):d=e-s;t=np.clip(((q-s)*d).sum(-1)/np.maximum((d*d).sum(-1),1e-18),0,1)[...,None];return np.linalg.norm(q-s-t*d,axis=-1)
 for i in range(0,len(p),64):
  q=p[i:i+64,None];w=q-a;h=(w*n).sum(-1);u=(np.cross(w,ac)*n).sum(-1)/nn;x=(np.cross(ab,w)*n).sum(-1)/nn;inside=(u>=0)&(x>=0)&(u+x<=1);d=np.where(inside,np.abs(h)/np.sqrt(nn),np.minimum(np.minimum(seg(q,a,b),seg(q,b,c)),seg(q,c,a)));best[i:i+64]=d.min(1)
 return best
def gap(A,B):
 """Largest distance between two surfaces, from the corners of each to the other."""
 return float(max(near(A[0],*B).max(),near(B[0],*A).max()))
@guard(LS)
def lod_switch(path,b):
 d=pathlib.Path(path);g=Glb(d/'lods.glb');s=json.loads((d/'switch.json').read_text())['distance_m'];n=len(b['sides_rings']);assert len(s)==n-1 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in s);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)))
 L=[]
 for i in range(n):m=g.mesh(f'LOD{i}',True);u,f=weld(m['v'],m['f']);f=f[areas(u,f)>1e-12];used=np.unique(f);L.append((u[used],np.searchsorted(used,f)))
 K=b['screen_height_px']/(2*math.tan(math.radians(b['fov_deg'])/2));px=[gap(L[0],x)*K/q for x,q in zip(L[1:],s)];size=np.ptp(L[0][0],axis=0);same=np.allclose(size,[2*b['radius_m'],b['height_m'],2*b['radius_m']],rtol=.35)
 add(LS[0],[round(x,2) for x in px],f"distance from LOD0's surface, seen at each switch, 0.1 to {b['max_error_px']} pixel at {b['screen_height_px']} px and {b['fov_deg']} degrees; distances rise",min(px)>=.1 and max(px)<=b['max_error_px'] and all(y>x for x,y in zip(s,s[1:])) and same)
 t=[len(f) for _,f in L];add(LS[1],t,f"each level at most {b['max_triangle_share']:.0%} of the one before, all closed solids with the outside facing out",t[-1]>0 and all(volume(u,f)>0 and open_edges(f)==0 for u,f in L) and all(y<=b['max_triangle_share']*x for x,y in zip(t,t[1:])));return C
SC=['silhouette_and_forms','edges_and_shading','functional_assembly']
def parts(v,f):
 """Separate pieces of a welded mesh: the piece number of every triangle."""
 from scipy.sparse import coo_matrix
 from scipy.sparse.csgraph import connected_components
 e=np.r_[f[:,[0,1]],f[:,[1,2]]];_,l=connected_components(coo_matrix((np.ones(len(e)),(e[:,0],e[:,1])),(len(v),len(v))),directed=False);return np.unique(l[f[:,0]],return_inverse=True)[1].ravel()
def steps(v,f,n,a,size):
 """Panels and recesses of one piece: flat areas that face the same way at another height than the largest one. The walls and the floor of one recess count once. Returns the diagonal of each."""
 o=np.zeros(len(f),bool);left=np.ones(len(f),bool);c=v[f].mean(1)
 while left.any():
  i=np.flatnonzero(left)[np.argmax(a[left])];same=left&(n@n[i]>.9998);left&=~same;h=c[same]@n[i];q=np.flatnonzero(same);k=np.argsort(h);cut=np.flatnonzero(np.diff(h[k])>.004*size)+1;G=[q[x] for x in np.split(k,cut)]
  if len(G)<2 or a[same].sum()<1e-4*size*size:continue
  G.sort(key=lambda x:-a[x].sum())
  for x in G[1:]:o[x]=a[x].sum()>1e-5*size*size
 if not o.any():return []
 q=f[o];k=parts(v,q);return [float(np.linalg.norm(np.ptp(v[q[k==i]].reshape(-1,3),axis=0))) for i in range(k.max()+1)]
def seen(p,n,v,f):
 """Can any of 26 directions reach these surface points without hitting the mesh? Pieces buried inside others add nothing to a shape."""
 D=np.array([(x,y,z) for x in (-1,0,1) for y in (-1,0,1) for z in (-1,0,1) if x or y or z],float);D/=np.linalg.norm(D,axis=1)[:,None];a=v[f[:,0]];e1,e2=v[f[:,1]]-a,v[f[:,2]]-a
 for q,m in zip(p,n):
  for d in D[D@m>.05]:
   h=np.cross(d,e2);det=(e1*h).sum(1);ok=np.abs(det)>1e-15;s=q-a;u=(s*h).sum(1)/np.where(ok,det,1);k=np.cross(s,e1);w=(k@d)/np.where(ok,det,1);t=(k*e2).sum(1)/np.where(ok,det,1)
   if not (ok&(u>=0)&(w>=0)&(u+w<=1)&(t>1e-9)).any():return True
 return False
def relief(g):
 """Share of the normal map that is bent by over 6 degrees: small forms that live in the texture. 0 without one."""
 import io
 r=0.
 for m in g.j.get('materials',[]):
  t=m.get('normalTexture')
  if t is None:continue
  i=g.j['images'][g.j['textures'][t['index']]['source']]
  if 'bufferView' not in i:continue
  b=g.j['bufferViews'][i['bufferView']];o=b.get('byteOffset',0);n=np.asarray(Image.open(io.BytesIO(g.bin[o:o+b['byteLength']])).convert('RGB'),float)/127.5-1;n[...,:2]*=t.get('scale',1);r=max(r,float((n[...,2]/np.maximum(np.linalg.norm(n,axis=2),1e-9)<math.cos(math.radians(6))).mean()))
 return r
@guard(SC)
def shape_craft(path,b):
 """Is this a made thing or a valid box? Reads geometry only, so it cannot say whether the shape is the right one: that is a question for a reviewer (harness/critic_rubrics.json).
 Brief: detail 'detailed' or 'simple' (a crate that is meant to be plain), min_secondary, min_tertiary, min_parts, edges 'modeled', 'baked' (rounding lives in the normal map) or 'hard' (sharp on purpose), shading 'smooth' or 'flat' (facets on purpose), and assembled false for a kit or a set whose pieces lie apart.
 The limits only separate broken work from the 14 professional CC0 props they were compared with; how much bevel or detail looks right belongs to the asset's own references."""
 g=Glb(path);P=[p for p in prims(g) if not re.search(r'(^|_)LOD[1-9]|^(UCX|UBX|USP|UCP)_|colonly',p['node'],re.I)];C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)));rich=b['detail']=='detailed';assert b['detail'] in ('detailed','simple') and b['edges'] in ('modeled','baked','hard') and b.get('shading','smooth') in ('smooth','flat') and all(p['n'] is not None for p in P),'brief or normals'
 off=np.cumsum([0]+[len(p['v']) for p in P]);V=np.concatenate([p['v'] for p in P]);N=np.concatenate([p['n'] for p in P]);N=N/np.maximum(np.linalg.norm(N,axis=1),1e-12)[:,None];F=np.concatenate([p['f']+o for p,o in zip(P,off)])
 u,f=weld(V,F);A=areas(u,f);k=A>1e-12;F,f,A=F[k],f[k],A[k];fn=np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]);fn/=np.linalg.norm(fn,axis=1)[:,None];lab=parts(u,f);size=float(np.linalg.norm(np.ptp(u[f].reshape(-1,3),axis=0)))
 # ---- pieces that can be seen, and the panels cut into or raised from them
 Q=[]
 for i in range(lab.max()+1):
  m=lab==i;x=u[f[m]].reshape(-1,3);big=np.argsort(-A[m])[:24];c=u[f[m][big]].mean(1)+fn[m][big]*1e-5*size
  Q.append(dict(lo=x.min(0),hi=x.max(0),d=float(np.linalg.norm(np.ptp(x,axis=0)))/size,seen=seen(c,fn[m][big],u,f),steps=[s/size for s in steps(u,f[m],fn[m],A[m],size)],shape=tuple(np.round(np.sort(np.ptp(x,axis=0))/size/.02).astype(int))))
 S=[q for q in Q if q['seen']];forms=[q['d'] for q in S]+[s for q in S for s in q['steps']];one,two,three=(sum(lo<=d<hi for d in forms) for lo,hi in ((.5,9),(.1,.5),(0,.1)));r=relief(g);small=three+(b['min_tertiary'] if r>=.02 else 0)
 add(SC[0],dict(primary=one,secondary=two,tertiary=three,normal_map_relief=round(r,3)),f"{b['min_secondary']+b['min_tertiary']} or more forms in two or more sizes; relief in the normal map counts as small forms" if rich else 'at least one form; the brief asks for a simple shape',forms and (not rich or one+two+small>=b['min_secondary']+b['min_tertiary'] and sum(map(bool,(one,two,small)))>=2))
 # ---- edges: angle between the two triangles at each edge, split by whether it bends outward
 e=np.sort(np.r_[f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]],1);t=np.tile(np.arange(len(f)),3);o=np.lexsort((e[:,1],e[:,0]));e,t=e[o],t[o];_,first,count=np.unique(e,axis=0,return_index=True,return_counts=True);two_=first[count==2];ea,x,y=e[two_],t[two_],t[two_+1];L=np.linalg.norm(u[ea[:,0]]-u[ea[:,1]],axis=1);ang=np.degrees(np.arccos(np.clip((fn[x]*fn[y]).sum(1),-1,1)));out=((u[f[y]].mean(1)-u[f[x]].mean(1))*fn[x]).sum(1)<0
 sharp=out&(ang>=70);soft=out&(ang>=20)&(ang<70);razor=float(L[sharp].sum()/max(L[sharp].sum()+L[soft].sum()/2,1e-12)) # a chamfer has two soft edges where a razor edge has one
 long=np.linalg.norm(u[f]-u[np.roll(f,1,1)],axis=2).max(1);wide=2*A/long;slim=wide<.06*size;bent=np.zeros(len(f),int);turn=soft&(ang>=35);np.add.at(bent,np.r_[x[turn],y[turn]],1)
 q=np.flatnonzero(slim&(bent>0)&(long>3*wide));q=q[np.argsort(wide[q])];same=1. # chamfers: long narrow faces beside a soft edge; same is the length share of the commonest width
 if len(q):k=np.cumsum(np.r_[0,np.diff(np.log(wide[q]))>math.log(1.1)]);same=float(np.bincount(k,long[q]).max()/long[q].sum())
 corner=N[F];dev=np.degrees(np.arccos(np.clip((corner*fn[:,None]).sum(2),-1,1))).max(1);pinch=float(A[(dev>40)&~(slim&(dev<60))].sum()/A.sum()) # a normal pulled far off a large face shades dark; a chamfer may lean to its neighbors
 curve=(ang>4)&(ang<35);own={};split=0.
 for j in np.flatnonzero(curve):
  a_=[corner[z][f[z]==ea[j,0]][0] for z in (x[j],y[j])];split+=L[j]*(a_[0]@a_[1]<math.cos(math.radians(3)))
 facet=float(split/max(L[curve].sum(),1e-12)) if curve.any() else 0.
 baked=r>=.02 or b['edges']=='baked' and r>0;edge=baked or b['edges']=='hard' or razor<=.5
 add(SC[1],dict(razor_edges=round(razor,2),one_bevel_width=round(same,2),pinched=round(pinch,3),faceted_curves=round(facet,2)),('edge rounding baked in the normal map' if baked else 'at most half of the outer edge length razor sharp')+'; one_bevel_width is only reported; at most 10% of the surface with normals over 40 degrees off; at most 30% of curved edges split',edge and pinch<=.1 and (facet<=.3 or b.get('shading')=='flat'))
 # ---- assembly: different pieces that touch each other
 Q.sort(key=lambda q:(not q['seen'],-q['d']));reach=[0] if S else [];todo=set(range(1,len(Q))) # a hidden piece can hold others, so it takes part here
 while reach: # boxes that touch, starting from the largest piece
  i=reach.pop();hit={j for j in todo if (Q[j]['lo']<=Q[i]['hi']+.01*size).all() and (Q[i]['lo']<=Q[j]['hi']+.01*size).all()};todo-=hit;reach+=hit
 whole=b.get('assembled',True);todo={j for j in todo if Q[j]['seen']} if whole else set();n=len(S)-len(todo)+sum(len(q['steps']) for q in S);sorts=len({q['shape'] for q in S}|{('step',round(s/.05)) for q in S for s in q['steps']})
 add(SC[2],dict(parts=n,different=sorts,floating=len(todo),hidden=len(Q)-len(S)),f"{b['min_parts']} or more visible parts, panels or recesses of 3 or more different shapes"+(', none floating' if whole else '') if rich else 'nothing floating',not todo and (not rich or n>=b['min_parts'] and sorts>=3));return C
GRADE=dict(uv_sheet=uv_sheet,skin_loop=skin_loop,godot_scene=godot_scene,lod_switch=lod_switch,shape_craft=shape_craft)
EXT=dict(shape_craft='.glb',uv_sheet='.glb',skin_loop='.glb',godot_scene='.glb',lod_switch='')
FAULTS=dict(uv_sheet=dict(islands_stacked=UV[0],islands_overlap_by_a_sliver=UV[0],half_a_percent_overlap=UV[0],no_gap_between_islands=UV[1],gap_two_texels_short=UV[1],one_island_three_times_smaller=UV[2],one_island_squeezed_one_way=UV[2]),
 skin_loop=dict(nothing_moves=SK[1],last_bone_jumps_for_a_frame=SK[1],bound_in_another_pose=SK[0],one_joint_moved_after_binding=SK[0],loop_pops=SK[1],last_frame_held=SK[1]),
 godot_scene=dict(collider_without_suffix=GS[0],collider_named_for_unreal=GS[0],loop_misspelled=GS[0],one_shot_ends_in_loop=GS[0],scale_left_on_the_collider=GS[1],part_mirrored_by_scale=GS[1],clip_without_movement=GS[2],clip_drives_another_part=GS[2]),
 lod_switch=dict(distances_in_centimeters=LS[0],lower_levels_inside_out=LS[1],switches_far_too_early=LS[0],distance_for_a_wider_view=LS[0],last_level_same_mesh=LS[1],last_level_saves_a_tenth=LS[1]),
 shape_craft=dict(primitive_box=SC[0],stretched_blob=SC[0],razor_edges=SC[1],smoothed_over_hard_edges=SC[1],faceted_curves=SC[1],single_shell=SC[2],parts_hidden_inside=SC[2],same_bolt_repeated=SC[2],floating_parts=SC[2]))

# ---- Tier B: real programs. Each one also shows the common mistake failing.
def made(w):
 import make_mesh3d as M
 M.main(w,7);return json.loads((w/'mesh3d.json').read_text())
def bpy(w,code,*a):
 exe=toolbox.find('blender');(w/'b.py').write_text(code);c=[w/'b.py',*a] if 'python' in pathlib.Path(exe).name else ['-b','--factory-startup','--python',w/'b.py','--',*a];return toolbox.sh(exe,*c)
def validator(work):
 """All good files have zero errors; a cut-off file and one with a wrong index are refused. Files that are valid but wrong as models also show zero errors, so this check never replaces the others."""
 made(work);exe=toolbox.find('gltf-validator');js="const v=require(process.argv[1]),fs=require('fs');v.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2]))).then(r=>console.log('ERRORS='+r.issues.numErrors)).catch(e=>console.log('REJECTED'))"
 if exe.endswith('.js') and not toolbox.find('node'):return 'SKIPPED','node'
 def run(p):
  if exe.endswith('.js'):o=toolbox.sh(toolbox.find('node'),'-e',js,pathlib.Path(exe).parent,p)[1]
  else:m=re.search(r'"numErrors":\s*(\d+)',toolbox.sh(exe,'-o',p)[1]);o=f'ERRORS={m[1]}' if m else 'REJECTED'
  return o.strip()
 good={p.name:run(p) for p in [work/'uv_sheet.glb',work/'skin_loop.glb',work/'godot_scene.glb',work/'lod_switch/lods.glb']};raw=(work/'uv_sheet.glb').read_bytes();(work/'cut.glb').write_bytes(raw[:300]);(work/'axis.glb').write_bytes(raw.replace(b'"mesh":0',b'"mesh":9',1))
 import make_interchange as I;I.main(work,7);blind={n:run(work/f'prop--{n}.glb') for n in ('authored_in_centimeters','inside_out','uv_collapsed','open_hole')} # valid files, wrong models
 bad=[run(work/'cut.glb'),run(work/'axis.glb')];ok=all(v.endswith('ERRORS=0') for v in good.values());rej=all('REJECTED' in b or re.search(r'ERRORS=[1-9]',b) for b in bad);return ok and rej and all(v.endswith('ERRORS=0') for v in blind.values()),f'good files {sorted(set(good.values()))}; broken files {bad}; it reports 0 errors for wrong models too: {list(blind)}'
UNWRAP=r'''
import bpy,sys
out,margin=sys.argv[-2],float(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object;o.scale=(1.2,.8,.6);bpy.ops.object.transform_apply(scale=True)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.subdivide(number_cuts=3)
if margin<0:bpy.ops.uv.reset()
else:bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=0,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(margin_method='FRACTION',margin=margin,rotate=True)
bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.export_scene.gltf(filepath=out)
'''
def unwrap(work):
 """Blender unwraps a box: packed with a margin it passes our grader, without one or with stacked faces it does not."""
 b=dict(texture_size=1024,padding_px=8,density_spread=.2,max_stretch=1.2);r={}
 for n,m in (('margin',12/1024),('none',0.),('stacked',-1.)):
  _,o=bpy(work,UNWRAP,work/f'{n}.glb',m)
  if not (work/f'{n}.glb').exists():return False,o[-200:]
  r[n]={c[0]:c[3] for c in uv_sheet(work/f'{n}.glb',b)};r[n+'_v']=[c[1] for c in uv_sheet(work/f'{n}.glb',b)]
 return all(r['margin'].values()) and not r['none'][UV[1]] and not r['stacked'][UV[0]],f"with margin {r['margin_v']}; without {r['none_v']}; every face stacked {r['stacked_v']}"
FBX=r'''
import bpy,sys
out,how=sys.argv[-2:];k=100 if how=='centimeters' else 1
bpy.ops.wm.read_factory_settings(use_empty=True)
if k==100:bpy.context.scene.unit_settings.scale_length=.01
a=bpy.data.armatures.new('Armature');o=bpy.data.objects.new('Armature',a);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');p=None
for i in range(3):
 b=a.edit_bones.new(f'bone_{i}');b.head=(0,0,i*.5*k);b.tail=(0,0,(i+1)*.5*k);b.parent=p;p=b
bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.export_scene.fbx(filepath=out,add_leaf_bones=how=='leaf')
'''
def fbx_root(work):
 """The scale a Blender armature carries in the FBX file: 100 by default, 1 when the scene itself is in centimeters. Leaf bones add one per chain."""
 from grade_unreal import fbx_nodes
 def read(how):
  p=work/f'{how}.fbx';bpy(work,FBX,p,how);N=fbx_nodes(p.read_bytes());O=next(x for x in N if x[0]=='Objects')[2];M=[x for x in O if x[0]=='Model'];q=next(x for x in M if x[1][2]==b'Null');P={y[1][0]:y[1][4:] for z in q[2] if z[0]=='Properties70' for y in z[2] if y[0]=='P'};return [round(float(v),4) for v in P.get(b'Lcl Scaling',[1.,1.,1.])],sum(x[1][2]==b'LimbNode' for x in M)
 a,b,c=read('centimeters'),read('default'),read('leaf');return a==([1.]*3,3) and b[0]==[100.]*3 and c[1]==4,f'centimeter scene: scale {a[0]}, {a[1]} bones; default scene: scale {b[0]}; with leaf bones {c[1]} bones'
LOAD='''extends SceneTree
func _init():
	var out := {}
	for n in OS.get_cmdline_user_args():
		var ps = load("res://" + n + ".glb")
		if ps == null:
			out[n] = null; continue
		var s: Node = ps.instantiate(); var r := {"bodies": 0, "convex": 0, "drawn": [], "loops": {}, "scales": [], "size": 0.0}
		var L := [s]
		while L.size() > 0:
			var k: Node = L.pop_front(); L.append_array(k.get_children())
			if k is StaticBody3D: r.bodies += 1
			if k is CollisionShape3D and k.shape is ConvexPolygonShape3D: r.convex += 1
			if k is MeshInstance3D: r.drawn.append(String(k.name)); r.size = maxf(r.size, k.mesh.get_aabb().size.y)
			if k is Node3D: r.scales.append([k.scale.x, k.scale.y, k.scale.z])
			if k is AnimationPlayer:
				for a in k.get_animation_list(): r.loops[a] = k.get_animation(a).loop_mode
		out[n] = r
	print("R=" + JSON.stringify(out)); quit()
'''
def project(p,files):
 p.mkdir();(p/'project.godot').write_text('config_version=5\n');(p/'load.gd').write_text(LOAD)
 for n,b in files.items():(p/f'{n}.glb').write_bytes(b)
def load(p,*names):
 _,o=toolbox.sh(toolbox.find('godot'),'--headless','--path',p,'-s','load.gd','--',*names);m=re.search(r'^R=(.*)$',o,re.M);return json.loads(m[1]) if m else {n:None for n in names}
def importing(p):return toolbox.sh(toolbox.find('godot'),'--headless','--path',p,'--import')
def godot_names(work):
 """Godot's own importer reads the suffixes as our rule says, for the good file and for every wrong one."""
 b=made(work)['godot_scene'];N=['good',*[f for f,c in FAULTS['godot_scene'].items() if c==GS[0]]];p=work/'g';project(p,{n:(work/('godot_scene.glb' if n=='good' else f'godot_scene--{n}.glb')).read_bytes() for n in N});importing(p);R=load(p,*N)
 def right(r):
  L=r['loops'];return r['bodies']==1 and r['convex']>=1 and sorted(x.split('_')[0] for x in r['drawn'])==sorted([b['body'],'Wheel','Lid']) and [v for k,v in L.items() if k.startswith('spin')]==[1] and [v for k,v in L.items() if k.startswith('open')]==[0]
 v={n:bool(R[n] and right(R[n])) for n in N};return v['good'] and not any(v[n] for n in N[1:]),f'as Godot loads them: {v}'
def godot_refuses(work):
 """A broken file does not change the exit code of --import, so a build script has to load every file and look."""
 made(work);p=work/'g';raw=(work/'godot_scene.glb').read_bytes();project(p,dict(good=raw,broken=raw[:300]));code,log=importing(p);R=load(p,'good','broken')
 return R['good'] is not None and R['broken'] is None and 'Error importing' in log,f"broken file: exit code {code}, error text in the log {'Error importing' in log}, loads {R['broken'] is not None}; good file loads {R['good'] is not None}"
def godot_settings(work):
 """Import settings live in the .import file: they survive a deleted cache and are lost with that file. The pause is needed: a change within the same second was missed."""
 made(work);p=work/'g';project(p,dict(a=(work/'uv_sheet.glb').read_bytes()));f=p/'a.glb.import';size=lambda:round(load(p,'a')['a']['size'],3)
 importing(p);one=size();time.sleep(1.5);f.write_text(re.sub(r'nodes/root_scale=[\d.]+','nodes/root_scale=2.0',f.read_text()));importing(p);two=size();shutil.rmtree(p/'.godot');importing(p);kept=size();shutil.rmtree(p/'.godot');f.unlink();importing(p);lost=size()
 return abs(two-2*one)<.01 and kept==two and lost==one,f'size {one}, setting changed {two}, cache deleted {kept}, .import file deleted {lost}'
POSE='''extends SceneTree
func _initialize():
	var out := {}
	for n in ["good", "pop"]:
		var doc := GLTFDocument.new(); var st := GLTFState.new(); doc.append_from_file("res://" + n + ".glb", st)
		var s := doc.generate_scene(st, 60.0); root.add_child(s); await process_frame
		var k: Skeleton3D = s.find_children("*", "Skeleton3D", true, false)[0]; var p: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
		var c: String = p.get_animation_list()[0]; var T := p.get_animation(c).length; var rows := []; p.get_animation(c).loop_mode = Animation.LOOP_NONE; p.play(c) # a looping clip would wrap the last frame to the first
		for t in [0.0, T * 0.25, T]:
			p.seek(t, true); var o: Vector3 = k.get_bone_global_pose(k.get_bone_count() - 1).origin; rows.append([o.x, o.y, o.z])
		out[n] = [T, rows]
	print("R=" + JSON.stringify(out)); quit()
'''
def godot_loop(work):
 """Played in Godot, the tip of the chain is where our own reading puts it, and returns to its start only in the good clip."""
 b=made(work)['skin_loop'];p=work/'g';p.mkdir();(p/'project.godot').write_text('config_version=5\n');(p/'pose.gd').write_text(POSE)
 for n,f in (('good','skin_loop.glb'),('pop','skin_loop--loop_pops.glb')):shutil.copy(work/f,p/f'{n}.glb')
 _,o=toolbox.sh(toolbox.find('godot'),'--headless','--path',p,'-s','pose.gd');m=re.search(r'^R=(.*)$',o,re.M)
 if not m:return False,o[-200:]
 r=json.loads(m[1]);g=Glb(work/'skin_loop.glb');tip=g.j['skins'][0]['joints'][-1];_,P=g.clip('sway-loop',240);x=np.array(r['good'][1]);W=[g.world(P[round(t*240)])[tip][:3,3] for t in (0,r['good'][0]*.25,r['good'][0])];e=float(np.linalg.norm(x-W,axis=1).max());back=float(np.linalg.norm(x[-1]-x[0]));q=np.array(r['pop'][1]);pop=float(np.linalg.norm(q[-1]-q[0]))
 return e<.002 and back<.001 and pop>.02 and abs(r['good'][0]-b['cycle_frames']/b['fps'])<.01,f'worst difference {e*1000:.2f} mm, start to end {back*1000:.2f} mm, popping clip {pop*1000:.0f} mm'
DECIMATE=r'''
import bpy,sys
src,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=src);A=[o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('LOD0')]
for o in list(bpy.context.scene.objects):
 if o not in A:bpy.data.objects.remove(o)
a=A[0]
for i,r in ((1,.25),(2,.06)):
 c=a.copy();c.data=a.data.copy();c.name=f'LOD{i}';bpy.context.collection.objects.link(c);bpy.context.view_layer.objects.active=c;w=c.modifiers.new('W','WELD');w.merge_threshold=1e-5;m=c.modifiers.new('D','DECIMATE');m.ratio=r
 for n in ('W','D'):bpy.ops.object.modifier_apply(modifier=n)
bpy.ops.export_scene.gltf(filepath=out)
'''
def decimate(work):
 """LODs made by Blender's Decimate: the switch distance worked out from the measured gap passes, half of it does not."""
 b=made(work)['lod_switch'];d=work/'dec';d.mkdir();_,o=bpy(work,DECIMATE,work/'lod_switch/lods.glb',d/'lods.glb')
 if not (d/'lods.glb').exists():return False,o[-200:]
 g=Glb(d/'lods.glb');L=[g.mesh(f'LOD{i}',True) for i in range(3)];K=b['screen_height_px']/(2*math.tan(math.radians(b['fov_deg'])/2));e=[gap((L[0]['v'],L[0]['f']),(x['v'],x['f'])) for x in L[1:]];s=[x*K/.9 for x in e];s[1]=max(s[1],s[0]*1.1);r=[]
 for q in (1,.5):(d/'switch.json').write_text(json.dumps(dict(distance_m=[x*q for x in s])));r.append({c[0]:c for c in lod_switch(d,b)})
 return all(c[3] for c in r[0].values()) and not r[1][LS[0]][3],f"triangles {r[0][LS[1]][1]}, gaps {[round(x*1000,2) for x in e]} mm, switch at {[round(x,1) for x in s]} m; at half the distance {r[1][LS[0]][1]} px is refused {not r[1][LS[0]][3]}"
TIER_B=[dict(id='mesh3d/gltf_validator',needs='gltf-validator',run=validator),dict(id='uv_sheet/blender_unwrap',needs='blender',run=unwrap),dict(id='skin_loop/blender_fbx_root_scale',needs='blender',run=fbx_root),dict(id='skin_loop/godot_playback',needs='godot',run=godot_loop),
 dict(id='godot_scene/import_names',needs='godot',run=godot_names),dict(id='godot_scene/broken_file_check',needs='godot',run=godot_refuses),dict(id='godot_scene/import_settings',needs='godot',run=godot_settings),dict(id='lod_switch/blender_decimate',needs='blender',run=decimate)]
