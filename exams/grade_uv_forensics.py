"""Grade the UV layout of one finished .glb against its resolved_spec.json. grade_uv_forensics.py FILE.glb SPEC.json [--save FILE]; exit 1 when a check fails.
Reads only those two files. Only the most detailed level is read (hulls named UCX_ and lower levels are skipped). All limits come from the section geometry of the spec; a missing field is a failure that names it.
A chart is a set of triangles joined over corners that share place and UV and have the same UV orientation, so mirrored halves count as two charts. Materials that show the same picture share one sheet; materials without any picture count as one sheet.
 island_padding: exact distance between different charts, in texels of the smaller of picture and texture_px: at least max(uv_padding_px_min, uv_padding_ratio * size); half of it to the edge of the sheet. Charts moved by whole tiles are moved back first.
 no_partial_overlap: texel centers on a 2048 sheet. Exact copies (same triangles, or 98% cover and the same bounds within half a texel) pass under identical_parts when their real areas agree within 2%; forbid refuses them too. Any other overlap fails.
 stretch: longest over shortest scale of each triangle, weighted by real area, per material: 95% point, share of the surface over uv_stretch_face_max, and no real surface without UV area. The worst triangle is only reported.
 even_texel_density: each chart against the middle value of its material. Charts under 0.1% of the material are left out; materials in uv_density_override_slots are reported, not judged.
master_material_blend: overlap and padding of the first UV set are "not required" (tiles and trims overlap on purpose). A second set in uv_sets_required has to lie inside 0 to 1, padded, without any overlap, per mesh.
 Cannot prove: that seams are hidden, that nothing bleeds in an engine (its mipmaps and compression are not run), that a shared chart was wanted, that baked shadows are right on every part that shares a chart, that a declared override deserves it, overlaps that miss every texel center, narrow gaps inside one chart, or that maps other than the first one found (base color, roughness, normal) use the same UVs."""
import hashlib,io,json,pathlib,re,sys
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from glb import Glb
from grade_lookdev import plain
CHECKS=['island_padding','no_partial_overlap','stretch','even_texel_density'];SHEET=2048
HULL=re.compile('U(CX|BX|SP|CP)_');LOD=re.compile(r'[_\-. ]?(?:(?<![A-Za-z])[Ll]od|LOD)_?(\d+)(?!\d)')
r2=lambda x:round(float(x),2);r4=lambda x:round(float(x),4)
class Unfit(ValueError):"""The spec or the file cannot be judged; the text says why."""
def need(S,path,kind=None,null=False):
 """One value of the spec. kind: number, bool, or a tuple of allowed values."""
 x=S
 for k in path.split('.'):
  if not isinstance(x,dict) or k not in x:raise Unfit(f'the spec lacks {path}')
  x=x[k]
 if x is None and null:return None
 ok=type(x) in(int,float) and np.isfinite(x) if kind=='number' else type(x) is bool if kind=='bool' else x in kind if kind else x is not None
 if not ok:raise Unfit(f'{path} is {x!r}'+(f', not {kind if isinstance(kind,str) else " or ".join(kind)}' if kind else ''))
 return x
# ---- the file
def levels(g):
 """Two maps of mesh nodes to (chain, level): from names such as Body_LOD1 (own name or nearest parent), and from MSFT_lod. Hulls are left out; a mesh without a level is (its name, None)."""
 def under(i):
  o=[];q=[i]
  while q:i=q.pop();o.append(i);q+=g.nodes[i].get('children',[])
  return [i for i in o if 'mesh' in g.nodes[i] and not HULL.match(g.nodes[i].get('name',''))]
 A={};B={}
 for i,n in enumerate(g.nodes):
  if 'mesh' in n and not HULL.match(n.get('name','')):
   j=i;m=None
   while j is not None and not m:t=g.nodes[j].get('name','');m=LOD.search(t);j=None if m else g.parent.get(j)
   A[i]=(t[:m.start()]+t[m.end():],int(m[1])) if m else (n.get('name',f'node {i}'),None)
  for k,j in enumerate([i,*n['extensions']['MSFT_lod']['ids']] if 'MSFT_lod' in n.get('extensions',{}) else []):B.update({x:(n.get('name',f'node {i}'),k) for x in under(j)})
 return A,B
def triangles(g,i,W):
 """World points and triangles of each primitive of a node. A skin ignores the transform of its node, as the format says."""
 n=g.nodes[i];M=np.eye(4) if 'skin' in n else W[i]
 for p in g.j['meshes'][n['mesh']]['primitives']:
  a=p['attributes']
  if p.get('mode',4)!=4:raise Unfit(f"{n.get('name',i)} is not made of triangles")
  if any('sparse' in g.j['accessors'][j] for j in [*a.values(),*([p['indices']] if 'indices' in p else [])]):raise Unfit('sparse data is not supported')
  v=g.acc(a['POSITION']).astype(float)@M[:3,:3].T+M[:3,3];f=g.acc(p['indices']).reshape(-1,3).astype(np.int64) if 'indices' in p else np.arange(len(v)//3*3).reshape(-1,3)
  if not np.isfinite(v).all() or len(f) and f.max()>=len(v):raise Unfit('broken points or triangles')
  yield p,v,f
class Sheets:
 """Triangles of the most detailed level with the UV set of each material's own picture."""
 def __init__(s,path):
  s.g=g=Glb(path);A,B=levels(g);W=g.world();s.P=[]
  for i,(_,l) in A.items():
   if not l and not B.get(i,(0,0))[1]:s.P+=[dict(node=i,mat=p.get('material',-1),a=p['attributes'],v=v,f=f) for p,v,f in triangles(g,i,W) if len(f)]
  if not s.P:raise Unfit('no mesh with triangles on the most detailed level')
  s.size=max(np.ptp(np.concatenate([p['v'] for p in s.P]),axis=0));s.look={m:s.picture(m) for m in {p['mat'] for p in s.P}}
 def name(s,m):return s.g.j['materials'][m].get('name',f'material {m}') if m>=0 else 'no material'
 def picture(s,m):
  """(key of the picture, its size or None, UV set, 2x3 UV transform) of a material."""
  x=s.g.j['materials'][m] if m>=0 else {};b=x.get('pbrMetallicRoughness',{});t=next((t for t in (b.get('baseColorTexture'),b.get('metallicRoughnessTexture'),x.get('normalTexture'),x.get('occlusionTexture'),x.get('emissiveTexture')) if t),None);M=np.eye(2,3)
  if not t:return None,None,0,M
  e=t.get('extensions',{}).get('KHR_texture_transform',{});c,q=np.cos(e.get('rotation',0)),np.sin(e.get('rotation',0));M[:,:2]=np.array([[c,q],[-q,c]])*e.get('scale',[1,1]);M[:,2]=e.get('offset',[0,0]);n=e.get('texCoord',t.get('texCoord',0));k=s.g.j['textures'][t['index']];im=s.g.j['images'][k['source']] if 'source' in k else {}
  if 'bufferView' not in im:return im.get('uri',f"texture {t['index']}"),None,n,M
  v=s.g.j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);d=s.g.bin[o:o+v['byteLength']]
  try:z=Image.open(io.BytesIO(d)).size
  except Exception:z=None
  return hashlib.sha256(d).hexdigest(),z,n,M
 def join(s,P,tex=None):
  """One block of points, UVs, triangles and materials. tex: a fixed UV set instead of each picture's own. UVs are scaled so that a texel is square."""
  V=[];U=[];F=[];Q=[];o=0
  for p in P:
   _,z,n,M=s.look[p['mat']]
   if tex is not None:z,n,M=None,tex,np.eye(2,3)
   if f'TEXCOORD_{n}' not in p['a']:raise Unfit(f"{s.name(p['mat'])}: no TEXCOORD_{n}")
   u=s.g.acc(p['a'][f'TEXCOORD_{n}']).astype(float)
   if not np.isfinite(u).all() or abs(u).max()>1e6 or len(u)!=len(p['v']):raise Unfit(f"{s.name(p['mat'])}: broken UVs")
   V.append(p['v']);U.append((u@M[:,:2].T+M[:,2])*(np.array(z)/max(z) if z else 1));F.append(p['f']+o);Q.append(np.full(len(p['f']),p['mat']));o+=len(u)
  return tuple(map(np.concatenate,(V,U,F,Q)))
# ---- measuring
MIX=np.random.default_rng(5).integers(1,2**62,8).astype(np.uint64)*np.uint64(2)+np.uint64(1)
def same(k):
 """Number equal rows of whole numbers (by a 64-bit hash)."""
 return np.unique((k.astype(np.int64).astype(np.uint64)*MIX[:k.shape[1]]).sum(1),return_index=True,return_inverse=True)[1:]
def comps(a,b,n):return connected_components(coo_matrix((np.ones(len(a),np.int8),(a,b)),(n,n)),False)[1]
def close(x):
 """Number the rows of x; rows less than half a unit apart get one number. Two grids, so that rounding cannot part a pair."""
 a,b=(same(np.floor(x+h))[1].ravel() for h in(0,.5));return comps(a,b+a.max()+1,a.max()+b.max()+2)[a]
def area2(t):a,b=t[:,1]-t[:,0],t[:,2]-t[:,0];return a[:,0]*b[:,1]-a[:,1]*b[:,0]
def surface(v,f):t=v[f];return np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1)/2
def charts(v,u,f,size):
 """Chart number and corner numbers of every triangle; -1 for triangles that are only a line in UV."""
 t=u[f];z=area2(t);l=np.max([np.linalg.norm(t[:,i]-t[:,i-1],axis=1) for i in range(3)],0);real=abs(z)>5e-7*np.maximum(l,1e-9);k=close(np.c_[u*65536,v/max(size,1e-12)*5e5])[f]*2+(z>0)[:,None];lab=np.full(len(f),-1)
 if real.any():q=k[real];e=np.r_[q[:,:2],q[:,1:]];lab[real]=np.unique(comps(e[:,0],e[:,1],k.max()+1)[q[:,0]],return_inverse=True)[1].ravel()
 return lab,k
def parts(cost,budget=4_000_000):
 c=np.cumsum(cost);i=0
 while i<len(c):j=max(i+1,int(np.searchsorted(c,(c[i-1] if i else 0)+budget,'right')));yield slice(i,j);i=j
def fill(n):
 """For every i in n: i repeated n[i] times, and the count 0,1,2.. inside each run."""
 i=np.repeat(np.arange(len(n)),n);return i,np.arange(len(i))-np.repeat(np.cumsum(n)-n,n)
def rows(t,n):y=t[...,1];a=np.ceil(y.min(1)-.4999).clip(0,n).astype(np.int64);return a,np.maximum(0,np.floor(y.max(1)-.5001).clip(-1,n-1).astype(np.int64)-a+1)
def spans(t,n,first=0):
 """Runs of pixel centers strictly inside triangles (in pixels), cut to an n by n square: row, first and last column, triangle."""
 a,h=rows(t,n);i,y=fill(h);y+=a[i];c=y+.5;lo=np.full(len(i),np.inf);hi=-lo
 for k in range(3):p,q=t[i,k],t[i,k-1];m=((p[:,1]-c)*(q[:,1]-c)<=0)&(p[:,1]!=q[:,1]);x=p[:,0]+(c-p[:,1])*(q[:,0]-p[:,0])/np.where(m,q[:,1]-p[:,1],1);lo=np.where(m,np.minimum(lo,x),lo);hi=np.where(m,np.maximum(hi,x),hi)
 a=np.ceil(lo.clip(-9,n+9)-.4999).clip(0,n).astype(np.int32);b=np.floor(hi.clip(-9,n+9)-.5001).clip(-1,n-1).astype(np.int32);m=b>=a;return y[m].astype(np.int32),a[m],b[m],(i[m]+first).astype(np.int32)
def paint(L,n):
 """How many runs cover each pixel."""
 d=np.zeros(n*(n+1),np.int32)
 for y,a,b,_ in L:k=y.astype(np.int64)*(n+1);np.add.at(d,k+a,1);np.subtract.at(d,k+b+1,1)
 return np.cumsum(d.reshape(n,n+1),1,dtype=np.int32)[:,:n]
def overlap(t,lab,n=SHEET):
 """Pixels of each triangle, and every pixel covered twice as (triangle, triangle with the lowest chart there)."""
 h=rows(t,n)[1]
 if h.sum()>2e7:raise Unfit(f'{h.sum()} rows of texels to check, too many: long thin or stacked triangles')
 L=[spans(t[s],n,s.start) for s in parts(h)];w=np.bincount(np.concatenate([x[3] for x in L]),np.concatenate([x[2]-x[1]+1 for x in L]),len(t)) if L else np.zeros(len(t));e=np.zeros(0,int);a=np.concatenate([x[0].astype(np.int64)*n+x[1] for x in L]+[e]);b=np.concatenate([x[0].astype(np.int64)*n+x[2] for x in L]+[e]);o=np.argsort(a)
 if not (a[o[1:]]<=np.maximum.accumulate(b[o])[:-1]).any():return w,e,e # in reading order no run starts before all earlier ones end
 c=paint(L,n);m=c>1
 if c[m].sum()>3e7:raise Unfit(f'different triangles cover the sheet {c.mean():.0f} times')
 S=np.zeros((n,n+1),np.int32);np.cumsum(m,1,out=S[:,1:]);X=[];T=[]
 for y,a,b,i in L:
  z=S[y,b+1]>S[y,a];y,a,b,i=y[z],a[z],b[z],i[z]
  for s in parts(b-a+1):j,x=fill((b-a+1)[s]);x+=a[s][j];p=y[s][j].astype(np.int64)*n+x;q=m.ravel()[p];X.append(p[q]);T.append(i[s][j][q])
 X,T=np.concatenate(X),np.concatenate(T);o=np.lexsort((lab[T],X));X,T=X[o],T[o];new=np.r_[True,X[1:]!=X[:-1]];return w,T[~new],T[np.flatnonzero(new)[np.cumsum(new)-1]][~new]
def nearest(S,L,R):
 """Smallest distance between border lines of different charts, looked for up to R; None when all are farther."""
 k=close(S.reshape(-1,2)*1e7).reshape(-1,2);o=np.lexsort((np.tile(L,2),k.T.ravel()));a,b=k.T.ravel()[o],np.tile(L,2)[o]
 if ((a[1:]==a[:-1])&(b[1:]!=b[:-1])).any():return 0.
 far=lambda p,a,b:np.linalg.norm(p-a-(b-a)*np.clip(((p-a)*(b-a)).sum(1)/np.maximum(((b-a)**2).sum(1),1e-30),0,1)[:,None],axis=1);side=lambda a,b,c:(b[:,0]-a[:,0])*(c[:,1]-a[:,1])-(b[:,1]-a[:,1])*(c[:,0]-a[:,0])
 for r in(R,R/4,R/16): # smaller circles only when a crowded sheet would fill the memory
  h=r/2;n=np.maximum(1,np.ceil(np.linalg.norm(S[:,1]-S[:,0],axis=1)/h).astype(np.int64))
  if n.sum()>2e7:raise Unfit('the chart borders are too long to measure')
  i,x=fill(n);x=((x+.5)/n[i])[:,None];T=cKDTree(S[i,0]*(1-x)+S[i,1]*x)
  if T.query_ball_point(T.data[::max(1,len(i)//2000)],r+h,return_length=True).mean()*len(i)>6e7:continue
  q=T.query_pairs(r+h,output_type='ndarray');q=q[L[i[q[:,0]]]!=L[i[q[:,1]]]]
  if not len(q):break
  z=np.unique(i[q].min(1)*len(S)+i[q].max(1));(a,b),(c,d)=(S[z//len(S)].swapaxes(0,1),S[z%len(S)].swapaxes(0,1));m=np.min([far(a,c,d),far(b,c,d),far(c,a,b),far(d,a,b)],0);m[(side(a,b,c)*side(a,b,d)<0)&(side(c,d,a)*side(c,d,b)<0)]=0
  if m.min()<=r:return float(m.min())
  break
 else:raise Unfit('too many chart borders in one place to measure')
 if r<R:raise Unfit(f'too many chart borders in one place; none nearer than {r:.5f} of the sheet')
def layout(v,u,f,size,wrap=True,box=(1,1)):
 """Copies, overlaps, gaps and border distance of one sheet, in units of the sheet. box: its width and height."""
 A=surface(v,f);lab,k=charts(v,u,f,size);o=np.argsort(lab,kind='stable');o=o[lab[o]>=0];box=np.array(box,float)
 if not len(o):raise Unfit('the UVs cover no area')
 f,A,lab,k=f[o],A[o],lab[o],k[o];n=lab.max()+1;t=u[f];lo=np.full((n,2),np.inf);hi=-lo
 for i in range(3):np.minimum.at(lo,lab,t[:,i]);np.maximum.at(hi,lab,t[:,i])
 if wrap:c=np.floor((lo+hi)/2/box)*box;t=t-c[lab][:,None];lo-=c;hi-=c
 edge=float(min(lo.min(),(box-hi).min()));_,first,tw=(0,*same(np.sort(close(t.reshape(-1,2)*65536).reshape(-1,3),1)));tw=tw.ravel();rep=first[tw];W,x,y=overlap(t[first]*SHEET,lab[first]);px=W[tw]
 copy=np.flatnonzero(rep!=np.arange(len(t)));p=np.r_[lab[copy]*n+lab[rep[copy]],lab[first][x]*n+lab[first][y]];U,j=np.unique(p,return_inverse=True);j=j.ravel();a,b=U//n,U%n
 cover=np.bincount(lab,px,n);both=np.bincount(j,np.r_[px[copy],np.ones(len(x))],len(U));exact=np.bincount(j[:len(copy)],minlength=len(U))>0;T=np.bincount(lab,A,n)
 full=(a!=b)&(both>=.98*np.maximum(cover[a],cover[b]))&(np.maximum(abs(lo[a]-lo[b]),abs(hi[a]-hi[b])).max(1)*SHEET<=.5) if len(U) else np.zeros(0,bool)
 # real size of copies: whole charts where the whole chart is a copy, else only the copied triangles
 c1,c2=(np.bincount(j[:len(copy)],A[z],len(U)) for z in(copy,rep[copy]));c1,c2=np.where(full,T[a],c1),np.where(full,T[b],c2);m=full|exact;size3=float(np.max(np.maximum(c1,c2)[m]/np.maximum(np.minimum(c1,c2)[m],1e-300),initial=1))
 partial=int((~full[j[len(copy):]]).sum()) if len(x) else 0;grp=comps(a[m],b[m],n);q=k[first];e=np.concatenate([q[:,[i,(i+1)%3]] for i in range(3)]);s=np.concatenate([t[first][:,[i,(i+1)%3]] for i in range(3)]);_,i,c=np.unique(same(np.sort(e,1))[1].ravel(),return_index=True,return_counts=True);i=i[c==1]
 return dict(charts=int(n),shared=int(n)-len(set(grp.tolist())),shared_px=int(px[copy].sum()+len(x)-partial),partial=partial,size=size3,edge=edge,S=s[i],L=np.tile(grp[lab[first]],3)[i])
def scales(v,u,f):
 """Largest and smallest stretch of the map from surface to UV for every triangle, and its real area."""
 a,b=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]];l=np.maximum(np.linalg.norm(a,axis=1),1e-30);A=np.linalg.norm(np.cross(a,b),axis=1);h=np.maximum(A/l,1e-30);x,y=u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]];x=x/l[:,None];y=(y-x*((a*b).sum(1)/l)[:,None])/h[:,None]
 E,F,G=(x*x).sum(1),(x*y).sum(1),(y*y).sum(1);m=(E+G)/2;big=np.sqrt(m+np.hypot((E-G)/2,F));return big,abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])/np.maximum(big,1e-300),A/2
def middle(x,w,q=.5):o=np.argsort(x);c=np.cumsum(w[o]);return float(x[o][min(len(x)-1,np.searchsorted(c,q*c[-1]))])
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 O=[];R={};mem={}
 try:S=plain(spec);S=S if isinstance(S,dict) else {};L=Sheets(path)
 except Exception as e:return [(c,f'unreadable: {type(e).__name__} {e}'[:120],'a readable .glb',False) for c in CHECKS],{}
 G=lambda k,*a:need(S,'geometry.'+k,*a);mode=lambda:need(S,'material_mode',('single_asset_orm','master_material_blend'))
 def sheets():
  """(name, layout, texels, needed padding) of every sheet that has to be unique."""
  if 'sheets' not in mem:
   px=G('texture_px','number');ask=G('uv_padding_ratio','number'),G('uv_padding_px_min','number');T={};out=[]
   if mode()=='single_asset_orm':
    for p in L.P:T.setdefault(L.look[p['mat']][0],[]).append(p)
    J=[('+'.join(sorted({L.name(p['mat']) for p in P})),P,None,L.look[P[0]['mat']][1]) for P in T.values()]
   else:
    for p in L.P:T.setdefault(p['node'],[]).append(p)
    J=[(L.g.nodes[i].get('name',f'node {i}')+' TEXCOORD_1',P,1,None) for i,P in T.items()]
   for n,P,tex,z in J:v,u,f,_=L.join(P,tex);w=min(px,max(z or [px]));out.append((n,layout(v,u,f,L.size,tex is None,np.array(z)/max(z) if z else (1,1)),w,max(ask[1],ask[0]*w)))
   mem['sheets']=out
  return mem['sheets']
 def free():
  """The first UV set of a master material may tile; without a required second set nothing is left to check."""
  if mode()=='master_material_blend' and 'TEXCOORD_1' not in G('uv_sets_required',None):return 'not required: master_material_blend, and the spec asks for no TEXCOORD_1'
 note=lambda V:dict(V,TEXCOORD_0='not required: master_material_blend') if mode()=='master_material_blend' else V
 def padding():
  lim='[between charts, to the edge] in texels: max(uv_padding_px_min, uv_padding_ratio * size), and half of it at the edge'
  if free():return free(),lim,True
  V={};ok=True
  for n,l,w,ask in sheets():
   if 'gap' not in l:l['gap']=nearest(l['S'],l['L'],1.25*ask/w) if l['L'].any() else None
   d=l['gap'];ok&=(d is None or d*w>=ask-.05) and l['edge']*w>=ask/2-.05;V[n]=['one chart' if not l['L'].any() else f'over {r2(1.25*ask)}' if d is None else r2(d*w),r2(l['edge']*w),f'needs {r2(ask)} at {w}']
  return note(V),lim,ok
 def overlaps():
  rule='forbid' if mode()=='master_material_blend' else G('uv_shared_charts',('identical_parts','forbid'));lim='texels of a 2048 sheet with partial overlap: 0; '+('exact copies of parts of equal size (within 2%) may share a chart' if rule!='forbid' else 'no shared charts')
  if free():return free(),lim,True
  V={};ok=True
  for n,l,_,_ in sheets():ok&=l['partial']==0 and l['edge']>-1e-6 and (l['size']<=1.02 if rule!='forbid' else l['shared_px']==0 and l['shared']==0);V[n]=dict(partial=l['partial'],charts=l['charts'],shared=l['shared'],shared_texels=l['shared_px'],size_of_copies=r4(l['size']),**({'outside':'leaves the 0 to 1 square'} if l['edge']<=-1e-6 else {}))
  return note(V),lim,ok
 def slots():
  """Triangles of each material: largest and smallest scale, real area, chart."""
  if 'slots' not in mem:
   v,u,f,m=L.join(L.P);a,b,A=scales(v,u,f);lab,_=charts(v,u,f,L.size);k=A>1e-13*L.size**2;mem['slots']={i:(a[z],b[z],A[z],lab[z]) for i in np.unique(m[k]).tolist() for z in [k&(m==i)]}
   if not mem['slots']:raise Unfit('no surface')
  return mem['slots']
 def stretch():
  p95,face,share=(G('uv_stretch_'+k,'number') for k in('p95_max','face_max','area_share_max'));V={};ok=True
  for i,(a,b,A,_) in slots().items():
   s=a/np.maximum(b,1e-300);d=np.sqrt(a*b);flat=(d<=.01*middle(d,A))&(A>1e-7*A.sum());q=middle(s,A,.95);w=float(A[s>face].sum()/A.sum());ok&=q<=p95 and w<=share and not flat.any() and d.max()>0;V[L.name(i)]=[r2(min(q,1e6)),float(f'{w:.2g}'),int(flat.sum()),r2(min(s.max(),1e6))]
  return V,f'[95% point, share of the surface over {face}, triangles without UV area, worst (only reported)]: at most {p95}, {share}, 0',ok
 def density():
  lim=G('uv_density_ratio_max','number');D=G('uv_density_override_slots',None,True) or [];T=S.get('slots') or {};D=[D] if isinstance(D,str) else list(D);own={T[k]['material_name'] if isinstance(T.get(k),dict) and 'material_name' in T[k] else k:k for k in D};V={};ok=True
  for i,(a,b,A,l) in slots().items():
   z=l>=0;n=L.name(i)
   if not z.any():V[n]='no UV area';ok=False;continue
   W=np.bincount(l[z],A[z]);d=np.sqrt(np.bincount(l[z],(a*b*A)[z])/np.maximum(W,1e-300));k=W>.001*A.sum();k=k if k.any() else W>0;mid=middle(d[k],W[k]);x=[r4(d[k].min()/mid),r4(d[k].max()/mid)];R.setdefault('sheet_widths_per_meter',{})[n]=r4(mid);good=max(1/max(x[0],1e-9),x[1])<=lim;V[n]=x+['not judged: declared override'] if n in own else x;ok&=good or n in own
  lost=[k for n,k in own.items() if n not in V]
  if lost:V['override without a material']=lost;ok=False
  return V,f'[lowest, highest] chart over the middle value of its material: within {lim} either way',ok
 for c,f in zip(CHECKS,(padding,overlaps,stretch,density)):
  try:v,l,ok=f()
  except Unfit as e:v,l,ok=f'cannot be judged: {e}'[:160],'a complete spec and file',False
  except Exception as e:v,l,ok=f'unreadable: {type(e).__name__} {e}'[:120],'a readable, complete file',False
  O.append((c,v,l,bool(ok)))
 return O,R
def grade(path,spec):return measure(path,spec)[0]
def show(measure,doc,a):
 """Command line of a grader that measures (file, spec)."""
 if len(a)<2:raise SystemExit(doc)
 O,R=measure(a[0],json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')))
 for c,v,l,k in O:print('PASS' if k else 'FAIL',c,v,'| needs',l)
 for k,v in R.items():print('report',k,v)
 if '--save' in a:pathlib.Path(a[a.index('--save')+1]).write_text(json.dumps(dict(checks={c:dict(value=v,limit=l,passed=k) for c,v,l,k in O},reported=R),indent=1)+'\n')
 return not all(k for *_,k in O)
GRADE=dict.fromkeys(('uv_unique','uv_mirrored','uv_tiling','uv_hero'),grade);EXT=dict.fromkeys(GRADE,'.glb')
FAULTS=dict(
 uv_unique=dict(zero_padding='island_padding',gap_two_texels_short='island_padding',border_too_near='island_padding',stretched_face='stretch',face_without_uv_area='stretch',charts_overlap_by_three_texels='no_partial_overlap',one_chart_too_coarse='even_texel_density'),
 uv_mirrored=dict(copy_shifted_two_texels='no_partial_overlap',copy_of_another_size='no_partial_overlap'),
 uv_tiling=dict(second_set_overlaps='no_partial_overlap',second_set_without_padding='island_padding',tiles_stretched='stretch'),
 uv_hero=dict(undeclared_hero_chart='even_texel_density'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
