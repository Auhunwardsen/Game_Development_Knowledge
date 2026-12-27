"""Grade how a skinned .glb is built where it bends, against its resolved_spec.json. grade_deformation_topology.py FILE.glb SPEC.json [--save FILE]; exit 1 when a check fails.
A source cage is optional: FILE.obj beside FILE.glb, Y up, in the same place and size. Only with it can n-gons be seen, because .glb stores triangles only.
Zone of a joint: s = weight on that bone and everything below it; the bend is .05 < s < .95 (bend_weight_min), the crease is the points on edges that cross s = .5. No distance rule. Pivots come from the inverse bind matrices.
Rigid: no point follows a second bone by .05 or more, and no triangle and no welded edge joins two bones. Rigid files read "not required: rigid" when geometry.deformation_required is false, and fail when it is true. Any blended mesh is judged, whatever its kind.
Quads are rebuilt from the triangles (points welded, best square pairs first), so the diagonals do not count as edges. With a cage that fits, its own faces count. If too few triangles pair up and there is no cage, quads and poles are "not checkable", and that is a fail when deformation is required.
Checks: mesh_and_weights, bend_loops, quads_on_the_bend, crease_poles, no_dead_triangles, crease_girth, bend_stretch (a pose test, 90 degrees four ways, linear skinning), pivot_on_the_crease, seam_weights, cage_matches, cage_sides.
Reported, never judged: volume kept and share of the bend that folds over in the pose test (every linear-skinned limb thins). Collision hulls (UCX_ and similar) and lower levels (_LOD1 and up, MSFT_lod) are left out and counted.
 Cannot prove: that it looks good in motion, corrective shapes, that the artist really modelled quads (an even triangle lattice also pairs into quads), poles in locally decimated places without a cage, the real direction of a hinge, that a stiff part was meant to be stiff, a joint whose weights are missing altogether. Limits were set on synthetic limbs and Blender-made bodies, never on artist-made characters."""
import collections,json,pathlib,re,sys
import numpy as np
from scipy.spatial import cKDTree
from glb import Glb,areas
CHECKS=['mesh_and_weights','bend_loops','quads_on_the_bend','crease_poles','no_dead_triangles','crease_girth','bend_stretch','pivot_on_the_crease','seam_weights','cage_matches','cage_sides']
NUM=('bend_weight_min','bend_loops_min','crease_pole_edges_max','cage_sides_max','bend_quad_share_min','bend_regular_share_min','bend_triangle_area_min','bend_girth_min','bend_pivot_offset_max','bend_seam_weight_gap_max','bend_test_deg','bend_stretch_max');BOOL='deformation_required','quad_cage_required'
def plain(x):
 """Drop the source tags of a resolved spec; a plain spec stays as it is."""
 if isinstance(x,dict):return plain(x['value']) if set(x)=={'value','source','from'} else {k:plain(v) for k,v in x.items()}
 return [plain(v) for v in x] if isinstance(x,list) else x
ln=lambda x:np.linalg.norm(x,axis=-1)
unit=lambda x:x/np.maximum(ln(x),1e-30)[...,None]
def corner(a,b,c):return np.degrees(np.arccos(np.clip((unit(b-a)*unit(c-a)).sum(-1),-1,1)))
def weld(v,f):
 """Join points at the same place; the grid follows the size of the mesh, so units do not matter."""
 _,k,i=np.unique(np.round(v/(max(np.ptp(v,0).max(),1e-12)*2e-6)).astype(np.int64),axis=0,return_index=True,return_inverse=True);i=i.ravel();return v[k],i[f],i
def sides(F):
 """Undirected edges of the triangles: edge list, edge of every triangle side, uses per edge."""
 e,i,c=np.unique(np.sort(np.stack([F,np.roll(F,-1,1)],-1).reshape(-1,2),1),axis=0,return_inverse=True,return_counts=True);return e,i.reshape(-1,3),c
class Mesh:
 """Every drawn skinned mesh of the most detailed level as one: points in bind space, triangles, weight per bone."""
 def __init__(s,path):
  g=Glb(path);low={i for n in g.nodes for i in n.get('extensions',{}).get('MSFT_lod',{}).get('ids',[])};V=[];F=[];J=[];K=[];s.piv=[];s.par=[];s.names=[];key={};seen=set();s.low=s.fixed=s.skins=s.triangles=0;s.off=0.;o=0
  for i,n in enumerate(g.nodes):
   if 'mesh' not in n or re.match('U(CX|BX|SP|CP)_',n.get('name','')):continue
   if i in low or re.search(r'_LOD[1-9]',n.get('name','')):s.low+=1;continue
   if (n['mesh'],n.get('skin')) in seen:continue
   seen.add((n['mesh'],n.get('skin')));col=None
   if 'skin' in n:
    k=g.j['skins'][n['skin']];j=k['joints'];B=np.linalg.inv(g.acc(k['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float))[:,:3,3] if 'inverseBindMatrices' in k else np.zeros((len(j),3));assert len(B)==len(j) and np.isfinite(B).all(),'broken bind matrices';I=[(a,*np.round(b,4).tolist()) for a,b in zip(j,B)];s.skins+=1
    for a,b,x in zip(j,B,I):
     if x not in key:key[x]=len(s.piv);s.piv.append(b);s.par.append(-1);s.names.append(g.nodes[a].get('name',f'joint {a}'))
    for a,x in zip(j,I):
     p=g.parent.get(a)
     while p is not None and p not in j:p=g.parent.get(p)
     if p is not None:s.par[key[x]]=key[I[j.index(p)]]
    col=np.array([key[x] for x in I])
   else:s.fixed+=1
   for p in g.j['meshes'][n['mesh']]['primitives']:
    a=p['attributes'];assert p.get('mode',4)==4,'not made of triangles';v=g.acc(a['POSITION']).astype(float);f=g.acc(p['indices']).reshape(-1,3).astype(int) if 'indices' in p else np.arange(len(v)).reshape(-1,3);assert len(f) and np.isfinite(v).all() and f.max()<len(v),'broken points or triangles';s.triangles+=len(f)
    if col is None:continue
    m=[x for x in range(4) if f'JOINTS_{x}' in a];assert m,'a skinned mesh has no weights';j=np.concatenate([g.acc(a[f'JOINTS_{x}']) for x in m],1).astype(int);w=np.concatenate([g.acc(a[f'WEIGHTS_{x}']) for x in m],1).astype(float);assert len(j)==len(w)==len(v) and np.isfinite(w).all() and w.min()>=0,'broken weights';assert (j[w>0]<len(col)).all(),'weights on a bone that is not there'
    s.off=max(s.off,abs(w.sum(1)-1).max());V.append(v);F.append(f+o);o+=len(v);J.append(col[np.where(w>0,j,0)]);K.append(w)
  s.piv=np.array(s.piv).reshape(-1,3);s.v=np.concatenate(V) if V else np.zeros((0,3));s.f=np.concatenate(F) if F else np.zeros((0,3),int);s.W=np.zeros((len(s.v),max(1,len(s.piv))));o=0
  for j,w in zip(J,K):
   for c in range(j.shape[1]):np.add.at(s.W,(np.arange(o,o+len(j)),j[:,c]),w[:,c])
   o+=len(j)
def rebuild(u,F):
 """Pair triangles over their shared diagonal: corners near 90 degrees and flat pairs first, then alternating paths for those left over. Returns quads and the triangles left alone."""
 e,S,c=sides(F);one=np.argsort(S.ravel(),kind='stable');at=np.cumsum(c)-c;k=c==2;a,b=one[at[k]],one[at[k]+1];t0,t1=a//3,b//3;x,y,o0,o1=F[t0,a%3],F[t0,(a+1)%3],F[t0,(a+2)%3],F[t1,(b+2)%3];k=o0!=o1;t0,t1=t0[k],t1[k];Q=np.c_[x,o1,y,o0][k];P=u[Q];X,A,Y,B=P[:,0],P[:,1],P[:,2],P[:,3]
 ang=np.c_[corner(X,Y,A)+corner(X,Y,B),corner(A,X,Y),corner(Y,X,A)+corner(Y,X,B),corner(B,X,Y)];N=unit(np.cross(u[F[:,1]]-u[F[:,0]],u[F[:,2]]-u[F[:,0]]));bend=np.degrees(np.arccos(np.clip((N[t0]*N[t1]).sum(-1),-1,1)))
 cost=abs(ang-90).mean(1)/90+bend/90;ok=(ang.max(1)<175)&(bend<60)&(cost<=1);mate=[-1]*len(F);via=[-1]*len(F);near=collections.defaultdict(list)
 for i in np.argsort(cost,kind='stable').tolist():
  if not ok[i]:continue
  a,b=int(t0[i]),int(t1[i]);near[a].append((b,i));near[b].append((a,i))
  if mate[a]<0 and mate[b]<0:mate[a],mate[b]=b,a;via[a]=via[b]=i
 for s in range(len(F)):
  if mate[s]>=0:continue
  back={s:None};q=collections.deque([s]);end=None
  while q and end is None and len(back)<400:
   a=q.popleft()
   for b,i in near[a]:
    if b in back:continue
    back[b]=(a,i)
    if mate[b]<0:end=b;break
    if mate[b] in back:del back[b];continue
    back[mate[b]]=(b,None);q.append(mate[b])
  while end is not None:a,i=back[end];after=back[a][0] if back[a] else None;mate[a],mate[end]=end,a;via[a]=via[end]=i;end=after
 m=np.array(mate);return Q[[via[t] for t in np.flatnonzero(m>np.arange(len(F)))]],np.flatnonzero(m<0)
def outline(u,F,s,l):
 """Length and middle of the line where s = l."""
 a=s[F]-l;a=np.where(a==0,1e-9,a);n=np.zeros(len(F),int);G=np.zeros((len(F),2,3))
 for i,j in ((0,1),(1,2),(2,0)):k=np.flatnonzero(a[:,i]*a[:,j]<0);t=(a[k,i]/(a[k,i]-a[k,j]))[:,None];G[k,np.minimum(n[k],1)]=u[F[k,i]]+t*(u[F[k,j]]-u[F[k,i]]);n[k]+=1
 G=G[n==2];L=ln(G[:,0]-G[:,1]);return L.sum(),(G.mean(1)*L[:,None]).sum(0)/max(L.sum(),1e-30)
def pose(u,F,E,s,p,d,deg):
 """Bend around p four ways, across the axis d. Longest edge stretch, least volume kept, largest folded share."""
 t=unit(np.cross(d,[1,0,0] if abs(d[0])<.7 else [0,0,1]));h=np.cross(d,t);an=np.radians(deg);R=[];T=F;L=np.maximum(ln(u[E[:,0]]-u[E[:,1]]),1e-30);cr=lambda x:np.cross(x[T[:,1]]-x[T[:,0]],x[T[:,2]]-x[T[:,0]]);vol=lambda x:np.einsum('ij,ij->i',x[T[:,0]]-p,np.cross(x[T[:,1]]-p,x[T[:,2]]-p)).sum();n0=cr(u);A=ln(n0);st=s[T].mean(1)*an;co,si=np.cos(st)[:,None],np.sin(st)[:,None]
 for k in (t,-t,h,-h):K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);M=np.eye(3)+np.sin(an)*K+(1-np.cos(an))*K@K;x=u+s[:,None]*((u-p)@M.T+p-u);turned=n0*co+np.cross(k,n0)*si+k*(n0@k)[:,None]*(1-co);R.append(((ln(x[E[:,0]]-x[E[:,1]])/L).max(),vol(x)/(vol(u) or 1e-30),A[(turned*cr(x)).sum(1)<0].sum()/A.sum()))
 R=np.array(R);return R[:,0].max(),R[:,1].min(),R[:,2].max()
def read_obj(p):
 V=[];P=[]
 for l in pathlib.Path(p).read_text(encoding='utf-8',errors='replace').splitlines():
  w=l.split()
  if w[:1]==['v']:V.append([float(x) for x in w[1:4]])
  if w[:1]==['f']:k=[int(x.split('/')[0]) for x in w[1:]];P.append([x-1 if x>0 else len(V)+x for x in k]);assert len(k)>2 and 0<=min(P[-1]) and max(P[-1])<len(V),'broken face'
 assert P,'no faces';return np.array(V),P
def cage(u,F,p):
 """The cage's faces as points of the mesh, and why they do not belong together ("" when they do)."""
 v,P=read_obj(p);v,i,_=weld(v,np.concatenate([np.array(x) for x in P]));P=[x.tolist() for x in np.split(i,np.cumsum([len(x) for x in P])[:-1])];have=np.unique(F);d,m=cKDTree(u[have]).query(v);m=have[m]
 gap=max(d.max(),cKDTree(v).query(u[have])[0].max())/np.ptp(u,0).max()
 if gap>1e-4:return None,f'points lie up to {gap:.2g} of the size apart (same pose, same size, Y up?)'
 if len(set(m.tolist()))<len(v) or len(v)!=len(have):return None,f'{len(v)} points against {len(have)} in the mesh'
 P=[[int(m[x]) for x in f] for f in P];by=collections.defaultdict(set);full=[0]*len(P)
 for k,f in enumerate(P):
  for x in f:by[x].add(k)
 for t in F.tolist():
  s=by[t[0]]&by[t[1]]&by[t[2]]
  if not s:return P,'a triangle lies in no face of the cage'
  full[min(s,key=lambda k:full[k]-len(P[k])+2)]+=1
 bad=sum(n!=len(f)-2 for n,f in zip(full,P));return P,f'{bad} faces are not filled by the triangles' if bad else ''
def judge(path,G,O):
 """O(check, value, limit, passed) for every check; returns numbers that are only reported."""
 path=pathlib.Path(path);need=G['deformation_required'];M=Mesh(path);assert M.triangles,'no mesh at the most detailed level';W=M.W;e0=G['bend_weight_min'];obj=path.with_suffix('.obj');has=obj.is_file()
 note=f"{M.triangles} triangles, {M.skins} skinned and {M.fixed} unskinned meshes, {M.low} lower levels left out";u,F,i=weld(M.v,M.f) if len(M.v) else (M.v,M.f,None);dom=W.argmax(1);rigid=not len(M.v) or W.shape[1]<2
 if not rigid:
  rigid=not (np.sort(W,1)[:,-2]>=e0).any() and not (dom[M.f]!=dom[M.f][:,:1]).any()
  if rigid: # one surface cut open exactly between two bones is not rigid
   _,S,c=sides(F);o=np.argsort(S.ravel(),kind='stable');k=(np.cumsum(c)-c)[c==2];b=dom[M.f[:,0]];rigid=not (b[o[k]//3]!=b[o[k+1]//3]).any()
 if rigid:
  kind='rigid' if len(M.v) else 'rigid, no skin';O('mesh_and_weights',f'{kind}; weights add up to 1 within {M.off:.3g}; {note}','a mesh that bends' if need else 'a readable mesh',not need and M.off<=.01)
  for c in CHECKS[1:]:
   if c=='cage_matches' and G['quad_cage_required']:ok,why=(False,'no .obj cage beside the file') if not has or not len(F) else (lambda w:(not w,w or 'same mesh'))(cage(u,F[(F!=np.roll(F,1,1)).all(1)],obj)[1]);O(c,why,'a cage that fits (quad_cage_required)',ok)
   else:O(c,'not checkable: rigid, but deformation is required' if need else 'not required: rigid','geometry.deformation_required '+str(need).lower(),not need)
  return {}
 hi=np.full((len(u),W.shape[1]),-1.);lo=np.full_like(hi,2.);np.maximum.at(hi,i,W);np.minimum.at(lo,i,W);gap=float((hi-lo).max());WW=np.zeros_like(hi);WW[i]=W;WW/=np.maximum(WW.sum(1,keepdims=True),1e-9)
 good=(F!=np.roll(F,1,1)).all(1);dead=F[~good];F=F[good];n=len(M.par);below=np.eye(n)
 for b in range(n):
  p,hops=M.par[b],0
  while p>=0 and hops<=n:below[b,p]=1;p=M.par[p];hops+=1
 S=WW@below;ed=sides(F)[0];roots=[b for b in range(n) if M.par[b]<0];joints=[b for b in range(n) if S[:,b].min()<.5<S[:,b].max() and ((S[ed[:,0],b]-.5)*(S[ed[:,1],b]-.5)<=0).any()]
 O('mesh_and_weights',f"{len(joints)} joints bend; weights add up to 1 within {M.off:.3g}; {note}",'a readable mesh, at least one joint that bends, weight sums within 0.01',bool(joints) and M.off<=.01)
 near=lambda s:np.isin(np.arange(len(u)),ed[(s[ed[:,0]]-.5)*(s[ed[:,1]]-.5)<=0]);touch=np.zeros(len(u),bool)
 for b in joints:s=S[:,b];touch|=((s>e0)&(s<1-e0))|near(s)
 for _ in range(3):touch[F[touch[F].any(1)]]=1 # rebuild quads only around the bends, with a margin
 part=np.flatnonzero(touch[F].any(1));Q,left=rebuild(u,F[part]);left=part[left];alone=np.zeros(len(F),bool);alone[left]=1;P=[*map(list,Q.tolist()),*map(list,F[left].tolist())];why=None
 if has:C,why=cage(u,F,obj);P=C if why=='' else P
 E=np.unique(np.sort(np.concatenate([np.c_[f,f[1:]+f[:1]] for f in P]).astype(int),1),axis=0);val=np.bincount(E.ravel(),minlength=len(u));a,_,c=sides(F);rim=np.zeros(len(u),bool);rim[a[c==1]]=1;A=areas(u,F);R=[]
 quad=(lambda z,t:float(np.mean([len(f)==4 for f in P if z[f].any()]))) if why=='' else lambda z,t:1-alone[t].sum()/t.sum() # share of the cage's faces, or of the triangles that found a partner
 for b in joints:
  s=S[:,b];cr=(s[E[:,0]]-.5)*(s[E[:,1]]-.5)<=0;crease=np.zeros(len(u),bool);crease[E[cr]]=1;z=((s>e0)&(s<1-e0))|crease;t=z[F].any(1);seen=s<=e0;hops=0
  while hops<200: # rings from the still side to the side that moves fully
   if (seen&(s>=1-e0)).any():break
   new=seen.copy();k=seen[E].any(1);new[E[k]]=1;hops+=1
   if (new==seen).all():hops=-1;break
   seen=new
  L,c=outline(u,F,s,.5);other=[x for x in (outline(u,F,s,l)[0] for l in (.1,.25,.75,.9)) if x>0];rad=max(L/2/np.pi,1e-12);kin=roots if M.par[b]<0 else [b];p=min(M.piv[kin],key=lambda x:ln(x-c));d=p-M.piv[M.par[b]] if M.par[b]>=0 else np.zeros(3);d=unit(d if ln(d)>1e-9 else unit(np.cross(u[F[t][:,1]]-u[F[t][:,0]],u[F[t][:,2]]-u[F[t][:,0]])).sum(0)+[0,1e-6,0]);k=z[E].any(1);st,vol,fold=pose(u,F[t],E[k],s,p,d,G['bend_test_deg']);inner=z&~rim
  R.append(dict(joint=M.names[b],rings=hops+1,pole=int(val[crease].max()),quads=quad(z,t),regular=float((val[inner]==4).mean()) if inner.any() else 1.,area=float(A[t].min()/max(np.median(A[t]),1e-30)),dead=int(z[dead].any(1).sum()),girth=float(L/np.median(other)) if other else 0.,stretch=float(st),volume=float(vol),folded=float(fold),offset=float(ln(c-p)/rad),zone=z))
 if not R:
  for c in CHECKS[1:]:O(c,'not checkable: weights are blended, but no joint has a crease','at least one joint that bends',False)
  return {}
 low=lambda k:min(R,key=lambda r:r[k]);top=lambda k:max(R,key=lambda r:r[k]);r=low('rings');O('bend_loops',f"{r['rings']} rings at {r['joint']}" if r['rings']>0 else f"no path of edges at {r['joint']} from a point that stays to one that moves fully",f">= {G['bend_loops_min']}, both ends included",r['rings']>=G['bend_loops_min'])
 fits=why=='';q,g=low('quads'),low('regular');ok=q['quads']>=G['bend_quad_share_min'] and g['regular']>=G['bend_regular_share_min']
 lim=f">= {G['bend_quad_share_min']} in quads, >= {G['bend_regular_share_min']} of the points with 4 edges";bare='' if ok or fits else 'not checkable: supply a cage; '
 O('quads_on_the_bend',f"{'faces come from the cage; ' if fits else bare}{q['quads']:.3f} at {q['joint']}, {g['regular']:.3f} at {g['joint']}",lim,ok or not fits and not need)
 r=top('pole');O('crease_poles',f"{bare}{r['pole']} edges at {r['joint']}",f"<= {G['crease_pole_edges_max']}",r['pole']<=G['crease_pole_edges_max'] if ok or fits else not need)
 r,m=top('dead'),low('area');O('no_dead_triangles',f"{r['dead']} collapsed at {r['joint']}, smallest {m['area']:.3g} of the median at {m['joint']}",f"0, >= {G['bend_triangle_area_min']}",not r['dead'] and m['area']>=G['bend_triangle_area_min'])
 r=low('girth');O('crease_girth',f"{r['girth']:.3f} of its neighbors at {r['joint']}",f">= {G['bend_girth_min']}",r['girth']>=G['bend_girth_min'])
 r,x,y=top('stretch'),low('volume'),top('folded');O('bend_stretch',f"longest edge {r['stretch']:.2f}x at {r['joint']}; not judged: volume {x['volume']:.2f} at {x['joint']}, folded {y['folded']:.2f} at {y['joint']}",f"<= {G['bend_stretch_max']} at {G['bend_test_deg']} degrees",r['stretch']<=G['bend_stretch_max'])
 r=top('offset');O('pivot_on_the_crease',f"{r['offset']:.2f} radii off at {r['joint']}",f"<= {G['bend_pivot_offset_max']}",r['offset']<=G['bend_pivot_offset_max']);O('seam_weights',f'{gap:.3f} largest difference at one place',f"<= {G['bend_seam_weight_gap_max']}",gap<=G['bend_seam_weight_gap_max'])
 if fits:n=max([len(f) for f in P if any(any(r['zone'][x] for x in f) for r in R)],default=0);O('cage_matches','same mesh','same points, every face filled',True);O('cage_sides',f'{n} sides on the bend',f"<= {G['cage_sides_max']}",n<=G['cage_sides_max'])
 elif has:O('cage_matches',why,'same points, every face filled',False);O('cage_sides','not checkable: the cage does not fit',f"<= {G['cage_sides_max']}",False)
 else:w=not G['quad_cage_required'];O('cage_matches','not checkable: no .obj cage beside the file','a cage that fits' if not w else 'a cage only if quad_cage_required',w);O('cage_sides','n-gons: not checkable, a .glb holds triangles only',f"<= {G['cage_sides_max']}",w)
 return {r['joint']:{k:round(x,3) if isinstance(x,float) else x for k,x in r.items() if k not in('joint','zone')} for r in R}
def report(path,spec):
 out={};told={}
 def O(c,v,l,ok):out[c]=dict(value=v,limit=l,passed=bool(ok))
 try:
  G=plain(spec).get('geometry');G=G if isinstance(G,dict) else {};num=lambda x:type(x) in(int,float) and np.isfinite(x);bad=[k for k in NUM if not num(G.get(k))]+[k for k in BOOL if type(G.get(k)) is not bool]
  assert not bad,'the spec lacks '+', '.join('geometry.'+k for k in bad);told=judge(path,G,O)
 except Exception as e:out={};[O(c,f'{type(e).__name__}: {e}'[:300],'a readable file and a full spec',False) for c in CHECKS]
 return dict(checks={c:out[c] for c in CHECKS},reported=told)
def grade(path,spec):return [(c,v['value'],v['limit'],v['passed']) for c,v in report(path,spec)['checks'].items()]
KINDS='bend_limb','bend_pole_far','bend_cage','bend_retro','bend_rigid'
GRADE={k:grade for k in KINDS};EXT={k:'.glb' for k in KINDS} # a cage lies beside its .glb under the same name
FAULTS=dict(bend_limb=dict(six_pole_on_crease='crease_poles',crease_ring_collapsed='no_dead_triangles',crease_ring_almost_collapsed='no_dead_triangles',sliver_on_crease='no_dead_triangles',hard_weights_look_rigid='bend_loops',cut_open_between_two_bones='bend_loops',one_point_left_behind='bend_stretch',crease_pinched_to_40_percent='crease_girth',pivot_off_the_crease='pivot_on_the_crease',weights_split_at_uv_seam='seam_weights',weights_add_to_80_percent='mesh_and_weights',every_triangle_split_in_three='quads_on_the_bend'),
 bend_pole_far={},bend_retro={},bend_rigid={},bend_cage=dict(ngon_on_crease='cage_sides',cage_from_another_mesh='cage_matches'))
def main(a):
 r=report(a[0],json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')))
 for c,v in r['checks'].items():print('PASS' if v['passed'] else 'FAIL',c,v['value'],'| needs',v['limit'])
 for k,v in r['reported'].items():print('report',k,v)
 if '--save' in a:pathlib.Path(a[a.index('--save')+1]).write_text(json.dumps(r,indent=1)+'\n')
 return not all(v['passed'] for v in r['checks'].values())
if __name__=='__main__':
 if len(sys.argv)<3:raise SystemExit(__doc__)
 raise SystemExit(main(sys.argv[1:]))
