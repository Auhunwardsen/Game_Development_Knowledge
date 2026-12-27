"""Grade the chain of detail levels in one finished .glb against its resolved_spec.json. grade_lod_chain.py FILE.glb SPEC.json [--save FILE]; exit 1 when a check fails.
Levels are found by name (Body_LOD0, Body_LOD1; one chain per name without the level) or by MSFT_lod; hulls named UCX_ are left out. All limits come from the section geometry of the spec; a missing field is a failure that names it.
 levels_complete: numbered from 0 without a hole, names and MSFT_lod agree, and at least lod_levels_min levels. A chain may stop early when the largest allowed next level would be under lod_triangles_min.
 triangles_fall: every level keeps lod_keep_ratio of the one before and always has fewer; no level after the first is under lod_triangles_min. Triangles without area are not counted.
 bounds_kept: largest move of any side of the bounding box, in percent of the longest side of the first level.
 outline_kept: outlines from 7 directions (3 axes, 4 diagonals) at 256 pixels, edges drawn too so that thin poles count. Score: 1 minus the differing pixels that lie more than 1 pixel from the other outline, over the first outline. A score within 0.02 of its limit, on either side, is measured again in its weak directions at 4 times the size with the same real tolerance, because coarse pixels make thin parts too wide. lod_outline_min has one limit per level after the first; the last one counts for deeper levels.
 same_slots: the same material names on every level.
geometry.nanite true: "not required: virtual geometry"; levels that exist are reported, not judged, and the file still needs a mesh with triangles. lod_chain_required false: a chain is "not required", but levels that exist are judged.
 Cannot prove: that a switch is invisible in motion, how a level bends on a skeleton (bind pose only), normals, UVs or textures of lower levels, that small or hidden parts are still there (a missing rifle trigger scores 0.999), at which distance an engine switches, or that virtual geometry is really switched on there."""
import sys
import numpy as np
from glb import Glb
from grade_lookdev import plain
from grade_uv_forensics import Unfit,fill,levels,need,paint,parts,rows,show,spans,surface,triangles
CHECKS=['levels_complete','triangles_fall','bounds_kept','outline_kept','same_slots'];VIEWS=[(1,0,0),(0,1,0),(0,0,1),(1,1,1),(-1,1,1),(1,1,-1),(-1,1,-1)];N=256
def mesh(g,W,ids):
 """Points, triangles with area and material names of the nodes of one level."""
 V=[];F=[];M=set();o=0
 for i in ids:
  for p,v,f in triangles(g,i,W):
   f=f[surface(v,f)>1e-14*max(np.ptp(v,axis=0).max(),1e-9)**2] if len(f) else f
   if len(f):V.append(v);F.append(f+o);o+=len(v);M.add(g.j['materials'][p['material']].get('name',f"material {p['material']}") if 'material' in p else 'no material')
 if not F:return np.zeros((0,3)),np.zeros((0,3),int),M
 v,f=np.concatenate(V),np.concatenate(F);k,i=np.unique(f,return_inverse=True);return v[k],i.reshape(-1,3),M # only points that are drawn
def outlines(v,f,c,L,n=N,views=VIEWS):
 """Filled outlines from the given directions, stacked in rows; each square is centered at c and L wide. What leaves the square is drawn on its edge."""
 e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);e=np.unique(e[:,0]*len(v)+e[:,1]);e=np.c_[e//len(v),e%len(v)];m=np.zeros((len(views),n,n),bool)
 def view(i):d=np.array(views[i],float);d/=np.linalg.norm(d);a=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);a/=np.linalg.norm(a);return ((((v-c)@np.c_[a,np.cross(d,a)])/L+.5)*n).clip(0,n-1e-3)
 for G in [range(len(views))] if len(f)<50000 and n==N else [[i] for i in range(len(views))]: # small meshes: all directions on one 3 by 3 sheet
  w=3 if len(G)>1 else 1;P=[view(i)+[n*(k%3),n*(k//3)] for k,i in enumerate(G)];t=np.concatenate([p[f] for p in P]);M=np.zeros((w*n,w*n),bool)
  for s in parts(rows(t,w*n)[1]):M|=paint([spans(t[s],w*n)],w*n)>0
  a,b=(np.concatenate([p[e[:,k]] for p in P]) for k in(0,1));q=np.ceil(np.linalg.norm(b-a,axis=1)*1.5).astype(np.int64)+2
  for s in parts(q):i,x=fill(q[s]);x=(x/(q[s]-1)[i])[:,None];y=np.floor(a[s][i]*(1-x)+b[s][i]*x).astype(int);M[y[:,1],y[:,0]]=1
  for k,i in enumerate(G):m[i]=M[n*(k//3):n*(k//3)+n,n*(k%3):n*(k%3)+n]
 return m
def wide(m,k=1):
 """The outline grown by k pixels all around."""
 m=m.copy()
 for _ in range(k):m[1:]|=m[:-1].copy();m[:-1]|=m[1:].copy();m[:,1:]|=m[:,:-1].copy();m[:,:-1]|=m[:,1:].copy()
 return m
def score(X,Y,k=1):
 """Agreement of two sets of outlines, for each direction."""
 return [float(1-((x&~wide(y,k)).sum()+(y&~wide(x,k)).sum())/max(1,x.sum())) for x,y in zip(X,Y)]
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 O=[];C={};wrong=[];nodes={}
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};g=Glb(path);W=g.world();A,B=levels(g)
  for i,(c,l) in (A if any(l for _,l in A.values()) or not B else {**{i:(c,0) for i,(c,_) in A.items()},**B}).items():nodes.setdefault(c,{}).setdefault(l or 0,[]).append(i)
  if B and any(l for _,l in A.values()):
   sets=lambda M:{tuple(sorted((l or 0,i) for i,(d,l) in M.items() if d==c)) for c in {c for c,l in M.values() if l}}
   if sets(A)!=sets(B):wrong.append('names and MSFT_lod disagree')
  C={c:{l:mesh(g,W,D[l]) for l in sorted(D)} for c,D in nodes.items()}
  if not any(len(m[1]) for D in C.values() for m in D.values()):raise Unfit('no mesh with triangles')
 except Exception as e:return [(c,f'unreadable: {type(e).__name__} {e}'[:120],'a readable .glb with triangles',False) for c in CHECKS],{}
 G=lambda k,*a:need(S,'geometry.'+k,*a);count=lambda D:[len(m[1]) for m in D.values()];many={c:D for c,D in C.items() if len(D)>1}
 def keep():
  k=G('lod_keep_ratio')
  if not (isinstance(k,list) and len(k)==2 and all(type(x) in(int,float) for x in k) and 0<k[0]<=k[1]<1):raise Unfit(f'geometry.lod_keep_ratio is {k!r}')
  return k
 def complete():
  need_n=G('lod_levels_min','number');floor=G('lod_triangles_min','number');top=keep()[1];must=G('lod_chain_required','bool');V={};bad=[*wrong]
  for c,D in C.items():
   L,T=list(D),count(D);V[c]=L
   if L!=list(range(len(L))):bad.append(f'{c}: levels {L}')
   elif not all(T):bad.append(f'{c}: a level without triangles')
   elif len(L)<need_n and top*T[-1]>=floor and must:bad.append(f'{c}: {len(L)} levels, and {T[-1]} triangles leave room for the next')
   elif len(L)==1:V[c]=f'one level of {T[0]} triangles: '+('may stop, the next would be under the floor' if must and need_n>1 else 'chain not required')
  return dict(V,failed=bad) if bad else V,f'levels 0, 1, 2.. without a hole, at least {need_n}, unless {top} of the last one is under {floor} triangles',not bad
 def fall():
  lo,hi=keep();floor=G('lod_triangles_min','number');V={};ok=True
  for c,D in many.items():T=count(D);K=[b/max(a,1) for a,b in zip(T,T[1:])];ok&=all(lo-1e-9<=k<=hi+1e-9 for k in K) and all(b<a for a,b in zip(T,T[1:])) and min(T[1:])>=floor;V[c]=dict(triangles=T,kept=[round(k,3) for k in K])
  return V,f'each level keeps {lo} to {hi} of the one before, none under {floor} triangles',ok
 def first(D):
  if 0 not in D or not all(count(D)):raise Unfit('level 0 or the triangles of a level are missing')
  v=D[0][0];return v.min(0),v.max(0)
 def bounds():
  lim=G('lod_bounds_max_percent','number');V={}
  for c,D in many.items():lo,hi=first(D);V[c]=[round(100*float(np.maximum(abs(m[0].min(0)-lo),abs(m[0].max(0)-hi)).max()/(hi-lo).max()),2) for l,m in D.items() if l]
  return V,f'largest move of a side, in % of the longest side: at most {lim}',all(x<=lim for v in V.values() for x in v)
 def outline():
  lim=G('lod_outline_min');lim=[lim] if type(lim) in(int,float) else lim;V={};ok=True
  if not (isinstance(lim,list) and lim and all(type(x) in(int,float) and 0<x<=1 for x in lim)):raise Unfit(f'geometry.lod_outline_min is {lim!r}')
  for c,D in many.items():
   lo,hi=first(D);draw=lambda m,*a:outlines(m[0],m[1],(lo+hi)/2,1.05*np.linalg.norm(hi-lo),*a);X=draw(D[0]);V[c]=[]
   for l,m in D.items():
    if l:
     x=score(X,draw(m));want=lim[min(l,len(lim))-1]
     if abs(min(x)-want)<=.02:near=[i for i,y in enumerate(x) if y<=want+.02];fine=[4*N,[VIEWS[i] for i in near]];x=[y for i,y in enumerate(x) if i not in near]+score(draw(D[0],*fine),draw(m,*fine),4)
     x=min(x);V[c].append(round(x,4));ok&=x>=want
  return V,f'lowest of 7 directions, level 1 and on: at least {lim}',ok
 def slots():V={c:{f'LOD{l}':sorted(m[2]) for l,m in D.items()} for c,D in many.items()};bad=[f'{c} {l}' for c,D in V.items() for l,m in D.items() if m!=D.get('LOD0')];return dict(V,failed=bad) if bad else {c:next(iter(D.values())) for c,D in V.items()},'the same material names on every level',not bad
 for c,f in zip(CHECKS,(complete,fall,bounds,outline,slots)):
  try:
   if G('nanite','bool'):v,l,ok='not required: virtual geometry'+(f"; levels in the file: { {c:count(D) for c,D in many.items()} }" if many else ''),'a mesh with triangles',True
   else:
    must=G('lod_chain_required','bool');v,l,ok=f()
    if ok and not many:v=v if c=='levels_complete' and must else 'not required: '+('the only level may stop at the floor' if must else 'the spec asks for no chain')
  except Unfit as e:v,l,ok=f'cannot be judged: {e}'[:160],'a complete spec and file',False
  except Exception as e:v,l,ok=f'unreadable: {type(e).__name__} {e}'[:120],'a readable, complete file',False
  O.append((c,v,l,bool(ok)))
 return O,dict(triangles={c:count(D) for c,D in C.items()})
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('lod_chain','lod_small_prop','lod_nanite'),grade);EXT=dict.fromkeys(GRADE,'.glb')
FAULTS=dict(
 lod_chain=dict(level_1_not_reduced='triangles_fall',level_1_has_more='triangles_fall',level_2_repeats_level_1='triangles_fall',last_step_keeps_70_percent='triangles_fall',level_1_shrunk='bounds_kept',last_level_moved='bounds_kept',part_missing_inside_the_bounds='outline_kept',material_lost_at_level_2='same_slots',level_1_number_missing='levels_complete',chain_stops_early='levels_complete',names_and_links_disagree='levels_complete'),
 lod_small_prop=dict(level_under_the_floor='triangles_fall'),
 lod_nanite=dict(only_a_hull='levels_complete'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
