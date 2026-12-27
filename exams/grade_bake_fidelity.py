"""Grade the baked maps of one finished .glb against its resolved_spec.json. grade_bake_fidelity.py FILE.glb SPEC.json [--high HIGH.glb] [--save FILE]; exit 1 when a check fails.
Next to FILE.glb may lie FILE_high.glb (the dense mesh it was baked from), FILE_height.png (the height its relief was made from, bright is out) and FILE.glb.source.json (who made it). Without a dense mesh the checks that need it say "not given"; that is no proof.
normal_relief: the rule normal_has_detail of grade_lookdev.py, unchanged. normal_green_up: baked slopes against the slopes of the dense mesh or the height picture, right and up apart; +Y is up. A map can't show its own direction, so without either it is "not checkable".
unit_normals: at least 95% of the surface has normals whose length is 1 within .05; grade_lookdev allows .15. metal_present: every slot in ingestion.metallic_slots passes metal_on_or_off of grade_lookdev.py as a metal slot, on its own part of the picture; one bright pixel elsewhere does not help.
ray_miss: [black, spikes], shares of the surface. Black: occlusion under .05 at places from where at least half of the sky is open on this mesh, so ground under a bolt does not count; the outermost texel of a black place is left out. Spikes: normals more than 84 degrees off, and single texels more than 45 degrees away from the calm texels around them, where the occlusion is not black. Limits: ingestion.ray_miss_share_max and spike_share_max.
ao_not_flat: occlusion spreads by .01 or more; only where a slot asks for relief. silhouette: outline_kept and bounds_kept of grade_lod_chain.py with the dense mesh as level 0, limits ingestion.silhouette_iou_min and bounds_max_percent. uv_padding: island_padding and no_partial_overlap of grade_uv_forensics.py.
detail_maps_schema: material.extras.detail_maps fits harness/schemas/detail_maps.schema.json and says what the spec says; glTF viewers ignore it, an engine material has to read it. provenance: a file made by others names everything in ingestion.provenance_required.
 Cannot prove: that the bake shows the right details, a missed ray that left a flat normal without black occlusion, wrong but smooth normals (the difference to the dense mesh is only reported), curvature maps, that an undeclared file was made here or that a license note is true, how an engine draws it."""
import functools,hashlib,json,pathlib,re,struct,sys,tempfile
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion,convolve
from scipy.spatial import cKDTree
import grade_lod_chain as LOD,grade_lookdev as LOOK,grade_uv_forensics as UV
from glb import Glb
from grade_character_rig import Skip,broken,judge,once
from grade_uv_forensics import Unfit,levels,need,show,triangles
sys.path.insert(1,str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from resolve_spec import check_document,detail_documents,parse
CHECKS=['normal_relief','normal_green_up','unit_normals','metal_present','ray_miss','ao_not_flat','silhouette','uv_padding','detail_maps_schema','provenance'];N=20000
r3=lambda x:round(float(x),3);unit=lambda v:v/np.linalg.norm(v,axis=-1,keepdims=True).clip(1e-12);deg=lambda a,b:np.degrees(np.arccos((unit(a)*unit(b)).sum(-1).clip(-1,1)))
def most_detailed(path):
 """(primitive, world points, triangles, matrix for normals) of level 0, hulls left out."""
 g=Glb(path);A,B=levels(g);W=g.world();P=[]
 for i,(_,l) in A.items():
  if not l and not B.get(i,(0,0))[1]:M=np.eye(3) if 'skin' in g.nodes[i] else W[i][:3,:3];P+=[(p,v,f,M) for p,v,f in triangles(g,i,W) if len(f)]
 if not P:raise Unfit('no mesh with triangles')
 return g,P
def spots(g,P,n,seed=1,uv=True):
 """n points spread by real area: place, smooth normal, texture directions right and up, UV, material."""
 T=np.concatenate([v[f] for _,v,f,_ in P]);G=np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]);A=np.linalg.norm(G,axis=1)/2
 if not A.sum()>0:raise Unfit('no surface')
 r=np.random.default_rng(seed);k=r.choice(len(A),n,p=A/A.sum());a,b=r.random((2,n,1));z=(a+b>1).ravel();a[z],b[z]=1-a[z],1-b[z];w=np.stack([1-a-b,a,b],1);O=dict(p=(T[k]*w).sum(1),face=unit(G[k]));m=[]
 for p,v,f,M in P:m.append(unit(g.acc(p['attributes']['NORMAL']).astype(float)@np.linalg.inv(M))[f] if 'NORMAL' in p['attributes'] else np.repeat(unit(np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]))[:,None],3,1))
 O['n']=unit((np.concatenate(m)[k]*w).sum(1));O['mat']=np.concatenate([np.full(len(f),p.get('material',-1)) for p,_,f,_ in P])[k]
 if uv:
  if any('TEXCOORD_0' not in p['attributes'] for p,*_ in P):raise Unfit('no TEXCOORD_0')
  U=np.concatenate([g.acc(p['attributes']['TEXCOORD_0']).astype(float)[f] for p,_,f,_ in P])[k];t=T[k];e,h=t[:,1]-t[:,0],t[:,2]-t[:,0];x,y=U[:,1]-U[:,0],U[:,2]-U[:,0];d=x[:,0]*y[:,1]-x[:,1]*y[:,0];d=np.where(abs(d)<1e-14,np.nan,d);O['uv']=(U*w).sum(1);side=lambda q:unit(q-(q*O['n']).sum(1,keepdims=True)*O['n']);O['right']=side((e*y[:,1:]-h*x[:,1:])/d[:,None]);O['up']=side(-(h*x[:,:1]-e*y[:,:1])/d[:,None]) # v runs down in glTF
 return O
def open_sky(p,n,T,size,r):
 """Share of 24 directions above each point (more of them near the normal) that leave the mesh without touching it."""
 a,z=2*np.pi*r.random((len(p),24)),np.sqrt(r.random((len(p),24)));q=np.sqrt(1-z**2);x=unit(np.cross(n,np.where(abs(n[:,:1])<.9,[[1.,0,0]],[[0,1.,0]])));y=np.cross(n,x);D=(x[:,None]*(q*np.cos(a))[...,None]+y[:,None]*(q*np.sin(a))[...,None]+n[:,None]*z[...,None]).reshape(-1,3);O=np.repeat(p+n*size*1e-4,24,0);hit=np.zeros(len(O),bool);e1,e2=T[:,1]-T[:,0],T[:,2]-T[:,0];step=max(1,int(4e6//len(T)))
 for i in range(0,len(O),step):
  o,d=O[i:i+step,None],D[i:i+step,None];h=np.cross(d,e2[None]);c=(e1*h).sum(-1);c=np.where(abs(c)<1e-18,np.nan,c);s=o-T[None,:,0];u=(s*h).sum(-1)/c;k=np.cross(s,e1[None]);v=(d*k).sum(-1)/c;t=(e2*k).sum(-1)/c;hit[i:i+step]=((u>=0)&(v>=0)&(u+v<=1)&(t>0)).any(1)
 return 1-hit.reshape(-1,24).mean(1)
def pair(D):
 """A .glb with the dense mesh as level 0 and the baked one as level 1, so that the owner of outlines judges them."""
 J=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0,1])],nodes=[dict(name=f'Bake_LOD{i}',mesh=i) for i in(0,1)],meshes=[],accessors=[],bufferViews=[]);B=bytearray()
 def acc(a,t,c):J['bufferViews'].append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes));J['accessors'].append(dict(bufferView=len(J['bufferViews'])-1,componentType=c,count=len(a),type=t));B.extend(a.tobytes());return len(J['accessors'])-1
 for P in D:o=np.cumsum([0]+[len(v) for _,v,_,_ in P]);J['meshes'].append(dict(primitives=[dict(attributes=dict(POSITION=acc(np.concatenate([v for _,v,_,_ in P]).astype('<f4'),'VEC3',5126)),indices=acc(np.concatenate([f+k for (_,_,f,_),k in zip(P,o)]).astype('<u4').reshape(-1),'SCALAR',5125))]))
 J['buffers']=[dict(byteLength=len(B))];j=json.dumps(J).encode();j+=b' '*(-len(j)%4);return struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B)
@functools.lru_cache(4)
def outlines(two,iou,box):
 """Rows of the owner for the bytes of pair(); kept, because broken twins mostly share their shape."""
 with tempfile.TemporaryDirectory() as d:q=pathlib.Path(d)/'pair.glb';q.write_bytes(two);return {c[0]:c for c in LOD.measure(q,dict(geometry=dict(lod_outline_min=[iou],lod_bounds_max_percent=box,nanite=False,lod_chain_required=True,lod_levels_min=2,lod_triangles_min=1,lod_keep_ratio=[1e-9,.999])))[0]}
CLOUD={}
def cloud(path):
 """The dense mesh and many points on it, kept for files with the same bytes."""
 k=hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()
 if k not in CLOUD:
  h,Q=most_detailed(path);B=spots(h,Q,max(30000,min(400000,8*sum(len(f) for _,_,f,_ in Q))),2,False);CLOUD.clear();CLOUD[k]=Q,B,cKDTree(B['p'])
 return CLOUD[k]
def lonely(im,use):
 """Texels that lean more than 45 degrees away from calm surroundings and have at most one neighbor that does so too."""
 z=unit(im/127.5-1).astype('f');z[~use]=0;ring=[(i,j) for i in(-2,0,2) for j in(-2,0,2) if i or j];far=sum(((z*np.roll(z,k,(0,1))).sum(2)<.7071)&np.roll(use,k,(0,1)) for k in ring);y,x=np.nonzero(use&(far>=4))
 out=np.zeros_like(use)
 if len(y):h,w=use.shape;q=np.stack([z[(y-i)%h,(x-j)%w] for i,j in ring]);q[~np.stack([use[(y-i)%h,(x-j)%w] for i,j in ring])]=np.nan;k=np.isfinite(q[...,0]).sum(0)>=4;y,x,q=y[k],x[k],q[:,k];c=np.nanmedian(q,0) if len(y) else q.reshape(0,3);out[y,x]=(deg(z[y,x],c)>45)&(np.linalg.norm(c,axis=1)>.8)
 return out&(convolve(out.astype(int),np.ones((3,3),int),mode='constant')<=2)
def measure(path,spec,high=None):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);R={};I=lambda k,*a:need(S,'ingestion.'+k,*a)
 try:S=LOOK.plain(spec);S=S if isinstance(S,dict) else {};g,P=most_detailed(path);mats=g.j.get('materials',[])
 except Exception as e:return broken(CHECKS,e,'a readable .glb with triangles'),{}
 beside=path.with_name(path.stem+'_high.glb');high=pathlib.Path(high) if high else beside if beside.is_file() else None;tall=path.with_name(path.stem+'_height.png');size=float(max(np.ptp(np.concatenate([v for _,v,_,_ in P]),axis=0)))
 @once
 def slots():
  T=need(S,'slots')
  if not isinstance(T,dict) or not T or any(not isinstance(t,dict) or 'material_name' not in t for t in T.values()):raise Unfit('slots of the spec are empty or without material_name')
  return T
 @once
 def eye():return LOOK.Look(path)
 @once
 def at():return spots(g,P,N)
 @once
 def look():return {c[0]:c[1:] for c in LOOK.measure(path,S)[0]}
 def read(slot_name):
  """A picture and its value at every spot, material by material, with the wrap rules of the owner."""
  A=at();out=np.full((N,3),np.nan);pic={}
  for m in np.unique(A['mat']):
   x=mats[m] if m>=0 else {};t=x.get(slot_name)
   if t is None:continue
   k=A['mat']==m;im,y,z=eye().texel(t,{0:A['uv'][k]});out[k]=im[y,z];pic.setdefault(id(im),(im,[]))[1].append((k,y,z))
  return out,list(pic.values())
 @once
 def normals():
  a,pics=read('normalTexture')
  if not pics:raise Unfit('nothing found: no normal map')
  return a/127.5-1,pics
 @once
 def bends():
  """What the normal map should show, right and up, from the dense mesh or the height picture. None: nothing to compare with."""
  A=at()
  if high:
   _,B,tree=cloud(high);d,i=tree.query(A['p'],k=4);m=B['n'][i];ok=(m*A['n'][:,None]).sum(-1)>.2;w=ok/(d+1e-9*size);n=unit((m*w[...,None]).sum(1));good=ok.any(1)&np.isfinite(A['right']).all(1)&np.isfinite(A['up']).all(1)&(d[:,0]<.05*size);return np.stack([(n*A['right']).sum(1),(n*A['up']).sum(1),(n*A['n']).sum(1)],1),good,'the dense mesh'
  if tall.is_file():
   with Image.open(tall) as im:H=np.asarray(im.convert('L')).astype(float)
   gy,gx=np.gradient(H);u=A['uv'];y,x=(np.floor(u[:,k]%1*n).astype(int).clip(0,n-1) for k,n in((1,H.shape[0]),(0,H.shape[1])));return np.stack([-gx[y,x],gy[y,x],np.ones(N)],1),np.ones(N,bool),'the height picture'
 def normal_relief():return look()['normal_has_detail']
 def normal_green_up():
  lim='baked slopes follow the true ones, right and up each: correlation .3 or more; +Y is up'
  if not any(t.get('normal_required') for t in slots().values()):raise Skip('not asked for by the spec')
  t,_=normals();E=bends()
  if E is None:return 'not checkable: no dense mesh and no height picture',lim,True
  e,good,who=E;good=good&np.isfinite(t).all(1);V={};ok=True
  for name,c in(('right',0),('up',1)):
   x,y=e[good,c],t[good,c]
   if len(x)<200 or x.std()<(.009 if high else .2) or (abs(x-x.mean())>x.std()/2).sum()<200:V[name]='not checkable: the true surface has no slope that way';continue
   z=float(np.corrcoef(x,y)[0,1]) if y.std()>1e-6 else 0.;V[name]=r3(z);ok&=z>=.3
  if high:R['degrees between the baked and the true normal [median, 95%]']=[r3(q) for q in np.percentile(deg(t[good],e[good]),(50,95))]
  return dict(V,compared_with=who),lim,ok
 def unit_normals():
  t,_=normals();l=np.linalg.norm(t,axis=1);l=l[np.isfinite(l)];s=float((abs(l-1)<=.05).mean());return dict(median_length=r3(np.median(l)),share=r3(s)),'at least .95 of the surface has a length of .95 to 1.05',s>=.95
 def metal_present():
  K=I('metallic_slots');T=slots()
  if not isinstance(K,list) or any(k not in T for k in K):raise Unfit(f'ingestion.metallic_slots is {K!r}, not a list of slots')
  if not K:raise Skip('not required: the spec has no metal slot')
  v,l,ok=look()['metal_on_or_off'] if all(T[k].get('metallic')==1 for k in K) else next(c[1:] for c in LOOK.measure(path,dict(S,slots={k:dict(t,metallic=1) if k in K else t for k,t in T.items()}))[0] if c[0]=='metal_on_or_off')
  if not isinstance(v,dict):return v,l,False
  bad=[k for k in K if k not in v or k in v.get('failed',[])];return dict({k:v.get(k) for k in K},**(dict(failed=bad) if bad else {})),'[half metal, metal] on the slot itself: at most .02 and at least .9',not bad
 @once
 def black():
  """Share of the surface that is black although the sky is open there."""
  a,pics=read('occlusionTexture')
  if not pics:return None
  k=np.zeros(N,bool)
  for im,L in pics: # a texel on the rim of a covered place is left out
   d=binary_erosion(im[...,0]<.05*255,np.ones((3,3),bool),border_value=1)
   for m,y,x in L:k[m]=d[y,x]
  b=np.flatnonzero(k);share=len(b)/N
  if not len(b):return 0.,0.
  r=np.random.default_rng(4);k=r.permutation(b)[:1500];T=np.concatenate([v[f] for _,v,f,_ in P]);T=T[np.linalg.norm(np.cross(T[:,1]-T[:,0],T[:,2]-T[:,0]),axis=1)>0];o=open_sky(at()['p'][k],at()['face'][k],T,size,r);return share*float((o>=.5).mean()),share
 def ray_miss():
  lim=I('ray_miss_share_max','number'),I('spike_share_max','number');t,pics=normals();wrong=np.isfinite(t).all(1)&(unit(t)[:,2]<.1)
  for im,L in pics:
   use=np.zeros(im.shape[:2],bool)
   for _,y,x in L:use[y,x]=1
   alone=lonely(im,use)
   for k,y,x in L:wrong[np.flatnonzero(k)[alone[y,x]]]=1
  b=black();o,seen=read('occlusionTexture');wrong&=~(o[:,0]<.05*255) # black places are judged by the first number
  s=float(wrong.mean());V=dict(black='no occlusion map' if b is None else round(b[0],5),spikes=round(s,5))
  if b and b[1]-b[0]>.0005:V['black where the mesh covers itself']=round(b[1]-b[0],4)
  return V,f'black at most {lim[0]}, spikes at most {lim[1]} of the surface',(b is None or b[0]<=lim[0]) and s<=lim[1]
 def ao_not_flat():
  if not any(t.get('normal_required') for t in slots().values()):raise Skip('not asked for by the spec')
  a,pics=read('occlusionTexture')
  if not pics:raise Unfit('nothing found: no occlusion map')
  a=a[np.isfinite(a[:,0]),0]/255;return dict(spread=r3(a.std()),p5=r3(np.percentile(a,5)),median=r3(np.median(a))),'standard deviation of .01 or more on the surface',a.std()>=.01
 def silhouette():
  iou,box=I('silhouette_iou_min','number'),I('bounds_max_percent','number');text=f'outline score at least {iou}, box sides move at most {box}%'
  if not high:return 'not given: no dense mesh to compare with',text,True
  O=outlines(pair((cloud(high)[0],P)),iou,box)
  a,b=O['outline_kept'],O['bounds_kept'];pick=lambda v:v.get('Bake',v) if isinstance(v,dict) else v;return dict(outline=pick(a[1]),box_percent=pick(b[1])),text,a[3] and b[3]
 def uv_padding():
  O={c[0]:c for c in UV.measure(path,S)[0]};a,b=O['island_padding'],O['no_partial_overlap'];return dict(padding=a[1],overlap=b[1]),a[2],a[3] and b[3]
 def detail_maps_schema():
  T=slots();D=detail_documents(S);have={};bad=[]
  for k,t in T.items():
   m=[i for i,x in enumerate(mats) if x.get('name')==t['material_name']]
   if len(m)!=1:bad.append(f"{k}: {len(m)} materials named {t['material_name']}");continue
   x=mats[m[0]].get('extras');x=x.get('detail_maps') if isinstance(x,dict) else None
   if x is None:
    if k in D:bad.append(f'{k}: the note is missing')
    continue
   have[k]=x.get('micro_surface_class') if isinstance(x,dict) else str(x)[:40];E=check_document(x,'detail_maps');bad+=[f"{k}: {e['path']} {e['message']}" for e in E[:3]]
   if not E:bad+=[f'{k}: a note that the spec does not ask for'] if k not in D else [f'{k}: {n} is {x.get(n)!r}, the spec says {D[k].get(n)!r}' for n in sorted({*x,*D[k]}) if x.get(n)!=D[k].get(n)]
  for k,d in D.items():bad+=[f"spec, {k}: {e['path']} {e['message']}" for e in check_document(d,'detail_maps')[:3]]
  if not bad and not D:raise Skip('not asked for by the spec')
  return dict(have,**(dict(problems=bad[:8]) if bad else {})),'material.extras.detail_maps fits the schema and equals the spec; read by an engine material, ignored by glTF viewers',not bad
 def provenance():
  want=I('provenance_required');f=path.with_name(path.name+'.source.json');x=(g.j.get('asset',{}).get('extras') or {}).get('provenance');lim=f'a file made by others names {want}'
  if f.is_file():x=dict(parse(f.read_text(encoding='utf-8')),origin='third_party')
  if x is None:return 'not declared: nothing says that others made it',lim,True
  if not isinstance(x,dict):return 'the note is not a table',lim,False
  if x.get('origin')=='made_here':return 'declared as made here',lim,True
  bad=[k for k in want if not isinstance(x.get(k),str) or not x[k].strip() or x[k].strip().lower() in('unknown','none','n/a','na','tbd','todo','?','-')];u=x.get('url')
  if 'url' in want and 'url' not in bad and not re.match(r'https?://[^\s/]+\.[^\s/]+',u):bad.append('url')
  return dict({k:str(x.get(k))[:60] for k in want},**(dict(missing=bad) if bad else {})),lim,not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),R
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('bake_panel','bake_relief','bake_smooth','bake_detail'),grade);EXT=dict.fromkeys(GRADE,'.glb')
FAULTS=dict(
 bake_panel=dict(flat_normal_map='normal_relief',green_flipped='normal_green_up',normals_too_short='unit_normals',metal_baked_black='metal_present',one_bright_metal_pixel='metal_present',blotches_where_rays_missed='ray_miss',normals_of_the_wrong_surface='ray_miss',occlusion_all_white='ao_not_flat',low_mesh_eight_percent_small='silhouette',charts_touch='uv_padding'),
 bake_relief=dict(green_flipped='normal_green_up'),
 bake_smooth=dict(low_mesh_eight_percent_small='silhouette'),
 bake_detail=dict(extras_disagree_with_the_spec='detail_maps_schema',tile_size_in_centimeters='detail_maps_schema',license_left_blank='provenance'))
def main(a):
 h=a[a.index('--high')+1] if '--high' in a else None;a=[x for i,x in enumerate(a) if x!='--high' and (not i or a[i-1]!='--high')];return show(lambda p,s:measure(p,s,h),__doc__,a)
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
