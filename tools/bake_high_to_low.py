"""Bakes the shape of a detailed .glb onto the UVs of a simple one: normals (tangent space, +Y), occlusion and curvature, written back into the simple .glb.
bake_high_to_low.py HIGH.glb LOW.glb SPEC.json [OUTDIR] [--cage CAGE.glb] [--px N] [--quick]
bake_high_to_low.py --relief LOW.glb SPEC.json [OUTDIR] [--px N] [--quick]     no detailed mesh: panel seams and a fine grain are MADE UP from the spec, nothing is transferred
OUTDIR is lab/local_ingest/bake when none is named. Runs itself in Blender's Python, found by exams/toolbox.py; needs no window and no graphics card.
Results: LOW's name .glb, T_*_N, T_*_AO, T_*_ORM (R occlusion, G roughness, B metal), T_*_BC, T_*_Curvature (128 flat, brighter on outward bends, darker in grooves), report.json. --relief adds NAME_height.png.
Materials: a LOW that already has color, ORM and normal pictures keeps them; the baked normals are laid under the old ones and the occlusion is replaced. Without pictures each slot gets one flat color, roughness and metal value of its preset, to be finished later.
Slots: when HIGH uses the material names of the spec too, rays of a slot only find the same slot of HIGH, so a lever does not land on the body behind it. Everything still casts occlusion.
Sizes come from the spec: ingestion.cage_extrusion_ratio and ray_distance_ratio (shares of the bounding diagonal), bake_px, margin_px (scaled when --px differs), bake_samples, ao_distance_fraction. metallic_slots says which slots are metal.
Every picture is tagged Non-Color (color: sRGB), saved with Image.save(), read back and compared; more than 1 step of difference stops the run. So do rays that miss (over ray_miss_share_max) and normals that point sideways (over spike_share_max).
Blender writes a missed ray as a flat normal and black occlusion, so misses are counted with a separate white bake, never guessed from the pictures.
Where both meshes share a sharp corner, some rays to the rim of a chart land on the next face or miss; those texels are repaired from the ones beside them and counted as rim_texels_repaired. Bevels on the dense mesh avoid that.
Curvature is read from the baked normals: edges that the simple mesh has itself, without a bevel in the bake, do not show in it. Only the most detailed level is baked; the others share its pictures."""
import json,pathlib,re,sys,tempfile,time
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parent/'exams')]
import material_library as ML
from glb import Glb
class BakeError(ValueError):pass
HOME=HERE.parent/'lab/local_ingest/bake';HULL=('UCX_','UBX_','USP_','UCP_');MB=1<<20;MAX_MB=512;MAX_TRI=8_000_000
def number(S,path,lo,hi):
 x=S
 for k in path.split('.'):
  if not isinstance(x,dict) or k not in x:raise BakeError(f'the spec lacks {path}')
  x=x[k]
 if type(x) not in(int,float) or not lo<=x<=hi:raise BakeError(f'{path} is {x!r}, not {lo} to {hi}')
 return x
def mesh(path):
 """The most detailed level in world space: points, normals, UVs (or None), triangles, material name of each triangle, and what was applied. Node transforms go into the points."""
 path=pathlib.Path(path)
 if path.suffix.lower()!='.glb':raise BakeError(f'{path.name}: only .glb; tools/ingest_mesh.py turns .fbx and .obj into one')
 if path.stat().st_size>MAX_MB*MB:raise BakeError(f'{path.name} is larger than {MAX_MB} MB')
 try:g=Glb(path)
 except Exception as e:raise BakeError(f'{path.name} cannot be read: {type(e).__name__}')
 if g.j.get('extensionsRequired'):raise BakeError(f"{path.name} needs {g.j['extensionsRequired']}, which is not supported")
 W=g.world();V=[];M=[];U=[];F=[];K=[];o=0;turned=[]
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n or n.get('name','').startswith(HULL) or re.search(r'_LOD[1-9]',n.get('name','')):continue
  T=np.eye(4) if 'skin' in n else W[i];R=T[:3,:3]
  if abs(np.linalg.det(R))<1e-12:raise BakeError(f"{path.name}: {n.get('name',i)} has a scale of zero")
  if abs(R.T@R-np.eye(3)).max()>1e-5:turned.append(n.get('name',f'node {i}'))
  for p in g.j['meshes'][n['mesh']]['primitives']:
   a=p['attributes'];f=ML.faces(g,p)
   if p.get('mode',4)!=4 or 'NORMAL' not in a:raise BakeError(f"{path.name}: {n.get('name',i)} needs triangles with normals")
   v=g.acc(a['POSITION']).astype(float)@R.T+T[:3,3];m=g.acc(a['NORMAL']).astype(float)@np.linalg.inv(R);f=f if np.linalg.det(R)>0 else f[:,::-1]
   if not (np.isfinite(v).all() and np.isfinite(m).all()) or len(f) and f.max()>=len(v):raise BakeError(f'{path.name}: broken points or triangles')
   V.append(v);M.append(m/np.linalg.norm(m,axis=1,keepdims=True).clip(1e-12));U.append(g.acc(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None);F.append(f+o);o+=len(v);K+=[g.j['materials'][p['material']].get('name','') if 'material' in p else '']*len(f)
 if not F or not sum(map(len,F)):raise BakeError(f'{path.name}: no drawn triangles')
 V,M,F=map(np.concatenate,(V,M,F));K=np.array(K);k=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1)>1e-14
 if len(F)>MAX_TRI:raise BakeError(f'{path.name}: more than {MAX_TRI} triangles')
 return dict(g=g,V=V,N=M,U=None if any(u is None for u in U) else np.concatenate(U),F=F[k],K=K[k],applied=turned)
def cage(V,F,out):
 """The mesh blown up by out along normals that are averaged over every corner at the same place, so that rays leave no gap at hard edges."""
 i=np.unique(np.round(V/max(np.ptp(V,axis=0).max()*1e-6,1e-12)).astype(np.int64),axis=0,return_inverse=True)[1].ravel();t=V[F];c=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);c/=np.linalg.norm(c,axis=1,keepdims=True).clip(1e-30);s=np.zeros((i.max()+1,3))
 for a in range(3):
  p,q=t[:,(a+1)%3]-t[:,a],t[:,(a+2)%3]-t[:,a];w=np.arccos(((p*q).sum(1)/(np.linalg.norm(p,axis=1)*np.linalg.norm(q,axis=1)).clip(1e-30)).clip(-1,1));np.add.at(s,i[F[:,a]],c*w[:,None])
 s/=np.linalg.norm(s,axis=1,keepdims=True).clip(1e-12);least=np.ones(len(s))
 for a in range(3):np.minimum.at(least,i[F[:,a]],(c*s[i[F[:,a]]]).sum(1))
 return V+(s*(out/least.clip(.5,1))[:,None])[i]
def one_copy(U,F):
 """UVs per corner; parts that share a chart are baked once, further copies are moved off the sheet."""
 uv=U[F].copy();z=np.rint(uv*16384).astype(np.int64);_,first,back=np.unique(np.sort(z[:,:,0]+(z[:,:,1]<<24),axis=1),axis=0,return_index=True,return_inverse=True);twin=first[back.ravel()]!=np.arange(len(F));uv[twin,:,0]+=1.;return uv,int(twin.sum())
def lay(base,fine):
 """Fine normals laid on the baked ones (reoriented blending); both n x n x 3, length 1."""
 t=base+[0,0,1];u=fine*[-1,-1,1];r=t*(t*u).sum(2,keepdims=True)/t[...,2:].clip(1e-3)-u;return r/np.linalg.norm(r,axis=2,keepdims=True).clip(1e-9)
def slips(n,cover,hole):
 """Texels on the rim of a chart that lean more than 60 degrees away from the texels just inside: where both meshes share a sharp corner, a ray to the rim lands on the face next door or passes by."""
 turn=[(s,a) for s in(1,-1) for a in(0,1)];ring=cover&~np.all([np.roll(cover,*t) for t in turn],0);inner=cover&~ring&~hole;m=sum(np.roll(np.where(inner[...,None],n,0),(k*s),a) for s,a in turn for k in(1,2));l=np.linalg.norm(m,axis=2);return ring&(l>0)&(hole|((m*n).sum(2)<.5*l*np.linalg.norm(n,axis=2)))
def curvature(n,cover):
 """Bend of the baked surface for each texel (outward positive), from differences 1, 2 and 4 texels wide that stay inside the covered area."""
 s=n[...,:2]/n[...,2:].clip(.05);out=np.zeros(cover.shape)
 for k in(1,2,4):
  for ax,c,sign in((1,0,1),(0,1,-1)): # rows run down, +Y runs up
   a,b=(np.roll(x,-k,ax) for x in(s[...,c],cover));p,q=(np.roll(x,k,ax) for x in(s[...,c],cover));out+=np.where(b&q&cover,sign*(a-p)/(2*k),0)
 return out/3
decode=lambda a:(lambda n:n/np.linalg.norm(n,axis=2,keepdims=True).clip(1e-9))(a[...,:3].astype(float)/127.5-1)
q8=lambda x:np.round(np.clip(x,0,1)*255).astype('u1')
# ---- inside Blender
def tagged(im):
 """Numbers survive saving only under the right tag: a linear color tag moved values by up to 73 of 255."""
 if im.colorspace_settings.name!='Non-Color':raise BakeError(f'picture {im.name} is tagged {im.colorspace_settings.name}, not Non-Color; it would be changed while saving')
def pixels(im):
 w,h=im.size;a=np.empty(w*h*im.channels,'f');im.pixels.foreach_get(a);return a.reshape(h,w,im.channels)[::-1]
def store(im,want,path,color=False):
 """Save one picture and prove it: read the file back and compare with the wanted numbers."""
 import bpy
 color or tagged(im);im.filepath_raw=str(path);im.file_format='PNG';im.save();b=bpy.data.images.load(str(path),check_existing=False);b.colorspace_settings.name='sRGB' if color else 'Non-Color';got=np.round(pixels(b)[...,:3]*255);bpy.data.images.remove(b)
 d=int(abs(got-want).max()) if got.shape==want.shape else 255
 if d>1:raise BakeError(f'{pathlib.Path(path).name}: the saved file differs from the bake by {d} steps of 255')
 return d
def write(a,path,color=False):
 import bpy
 h,w=a.shape[:2];a=a if a.ndim==3 else np.dstack([a]*3);im=bpy.data.images.new(pathlib.Path(path).stem,w,h,alpha=False,is_data=not color);im.colorspace_settings.name='sRGB' if color else 'Non-Color';im.pixels.foreach_set(np.dstack([a,np.full((h,w),255,'u1')])[::-1].astype('f').ravel()/255);im.update();d=store(im,a.astype(float),path,color);bpy.data.images.remove(im);return d
def scene():
 import bpy
 bpy.ops.wm.read_factory_settings(use_empty=True);sc=bpy.context.scene;sc.render.engine='CYCLES';c=sc.cycles;c.device='CPU';c.seed=0;c.use_animated_seed=False;c.use_adaptive_sampling=False;c.use_denoising=False;sc.world=bpy.data.worlds.new('w');return sc
UP=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]] # glTF to Blender axes
def solid(sc,name,V,F,N=None,uv=None,mat=None):
 import bpy
 me=bpy.data.meshes.new(name);me.from_pydata(UP(V).tolist(),[],F.tolist())
 if uv is not None:k=uv.reshape(-1,2);me.uv_layers.new(name='UVMap').data.foreach_set('uv',np.c_[k[:,0],1-k[:,1]].astype('f').ravel())
 me.shade_smooth()
 if N is not None:me.normals_split_custom_set_from_vertices(UP(N).tolist())
 if len(me.polygons)!=len(F):raise BakeError(f'{name}: Blender dropped triangles')
 if mat:me.materials.append(mat)
 o=bpy.data.objects.new(name,me);sc.collection.objects.link(o);return o
def white(name):
 """Diffuse plus an emission of 1, so one material serves the normal, occlusion and hit bakes."""
 import bpy
 m=bpy.data.materials.new(name);m.use_nodes=True;N,L=m.node_tree.nodes,m.node_tree.links;N.clear();e,d,a,o=(N.new('ShaderNode'+k) for k in('Emission','BsdfDiffuse','AddShader','OutputMaterial'));e.inputs['Strength'].default_value=1.;L.new(e.outputs[0],a.inputs[0]);L.new(d.outputs[0],a.inputs[1]);L.new(a.outputs[0],o.inputs['Surface']);return m
def run(sc,low,px,kind,samples,margin,high=(),cage_ob=None,reach=0.):
 """One bake into a fresh Non-Color picture; rows from the top, 0 to 1."""
 import bpy
 im=bpy.data.images.new('bake',px,px,alpha=True,is_data=True);im.colorspace_settings.name='Non-Color';tagged(im);T=[]
 for m in low.data.materials:
  N=m.node_tree.nodes;t=N.new('ShaderNodeTexImage');t.image=im
  for x in N:x.select=False
  t.select=True;N.active=t;T.append((N,t))
 for o in sc.objects:o.select_set(False)
 for o in(*high,low):o.select_set(True)
 bpy.context.view_layer.objects.active=low;sc.cycles.samples=samples;kw=dict(use_selected_to_active=True,use_cage=True,cage_object=cage_ob.name,max_ray_distance=reach) if high else {}
 r=bpy.ops.object.bake(type=kind,margin=margin,margin_type='EXTEND',use_clear=True,normal_space='TANGENT',normal_r='POS_X',normal_g='POS_Y',normal_b='POS_Z',**kw)
 if 'FINISHED' not in r or 'CANCELLED' in r:raise BakeError(f'the {kind} bake was cancelled')
 a=pixels(im)[...,:3].astype(float);[N.remove(t) for N,t in T];bpy.data.images.remove(im);return a
def seams(low_mat,size,dens,least,rng):
 """Made-up relief on the material of the simple mesh: straight panel seams across each axis plus soft unevenness, in meters. Returns the numbers for the report and the height socket."""
 N,L=low_mat.node_tree.nodes,low_mat.node_tree.links;w=max(.006*size,least/dens);deep=.35*w;step=max(.27*size,8*w);wave=max(.02*size,2*least/dens);rise=.006*wave
 def ma(op,a,b=0.,clamp=False):
  x=N.new('ShaderNodeMath');x.operation=op;x.use_clamp=clamp
  for v,s in zip((a,b),x.inputs):
   if hasattr(v,'default_value'):L.new(v,s)
   else:s.default_value=v
  return x.outputs[0]
 g=N.new('ShaderNodeNewGeometry');P,Q=N.new('ShaderNodeSeparateXYZ'),N.new('ShaderNodeSeparateXYZ');L.new(g.outputs['Position'],P.inputs[0]);L.new(g.outputs['True Normal'],Q.inputs[0]);h=0.
 for i in range(3):
  d=ma('MULTIPLY',ma('PINGPONG',ma('ADD',P.outputs[i],float(rng.uniform(.3,.7))*step),step/2),1.);r=N.new('ShaderNodeMapRange');r.interpolation_type='SMOOTHSTEP';L.new(d,r.inputs[0]);r.inputs[1].default_value=0.;r.inputs[2].default_value=w;r.inputs[3].default_value=1.;r.inputs[4].default_value=0.;off=ma('LESS_THAN',ma('ABSOLUTE',Q.outputs[i]),.7);h=ma('MAXIMUM',h,ma('MULTIPLY',r.outputs[0],off))
 t=N.new('ShaderNodeTexNoise');L.new(g.outputs['Position'],t.inputs['Vector']);t.inputs['Scale'].default_value=1/wave;t.inputs['Detail'].default_value=0.;y=ma('SUBTRACT',ma('MULTIPLY',ma('SUBTRACT',t.outputs[0],.5),11*rise),ma('MULTIPLY',h,deep));return dict(seam_width_m=w,seam_depth_m=deep,seam_step_m=step,waves_m=wave,waves_height_m=rise),y
def pictures(g,spec,K,tmp):
 """Color, ORM and normal pictures of a simple mesh whose drawn materials all share them, or None."""
 import bpy
 J=g.j;use=[J['materials'][p['material']] for _,p in ML.drawn(g) if 'material' in p];S=[]
 for m in use:
  b=m.get('pbrMetallicRoughness',{});t=[b.get('baseColorTexture'),b.get('metallicRoughnessTexture'),m.get('normalTexture')]
  if not all(t):return None
  if any(x.get('texCoord') or 'KHR_texture_transform' in x.get('extensions',{}) for x in t):raise BakeError('moved or second-set textures are not supported')
  S.append(tuple(J['textures'][x['index']].get('source') for x in t))
 if len(set(S))!=1 or None in S[0]:return None
 out=[]
 for i,(k,c) in enumerate(zip(S[0],('sRGB','Non-Color','Non-Color'))):
  im=J['images'][k]
  if 'bufferView' not in im:raise BakeError('pictures have to be inside the .glb')
  v=J['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);p=pathlib.Path(tmp)/f'old{i}.{"jpg" if "jpeg" in im.get("mimeType","") else "png"}';p.write_bytes(g.bin[o:o+v['byteLength']]);x=bpy.data.images.load(str(p));x.colorspace_settings.name=c;out.append(np.round(pixels(x)[...,:3]*255).astype('u1'));bpy.data.images.remove(x)
 return out
def inside(low,high,spec,out,px,cage_file,relief,quick,docs):
 import bpy
 t0=time.time();out=pathlib.Path(out);S=spec;T=S['slots'];K=list(T);name=pathlib.Path(low).stem;short=name.split('_',1)[-1] if name.startswith(('SK_','SM_')) else name;A=mesh(low)
 if A['U'] is None:raise BakeError('the simple mesh needs UVs; tools/ingest_mesh.py --low makes them')
 names={**{k:k for k in K},**{T[k]['material_name']:k for k in K}};lost=set(A['K'])-set(names)
 if lost:raise BakeError(f'materials of the simple mesh are not in the spec: {sorted(lost)[:4]}; the spec has {[T[k]["material_name"] for k in K]}')
 slot=np.array([names[k] for k in A['K']]);V,F=A['V'],A['F'];uv,shared=one_copy(A['U'],F);diag=float(np.linalg.norm(np.ptp(V,axis=0)));size=float(np.ptp(V,axis=0).max())
 if shared<len(F) and (uv[uv[:,:,0].max(1)<=1.0001].min()<-1e-4 or A['U'][:,1].max()>1.0001):raise BakeError('the UVs leave the 0 to 1 square')
 sc=scene();told={};sec={}
 with tempfile.TemporaryDirectory() as tmp:old=pictures(A['g'],S,K,tmp)
 px=int(px or (old[2].shape[0] if old else number(S,'ingestion.bake_px',16,8192)));margin=max(1,int(np.ceil(number(S,'ingestion.margin_px',1,512)*px/number(S,'ingestion.bake_px',16,8192)-1e-9)));n=int(number(S,'ingestion.bake_samples',1,4096));n=min(n,8) if quick else n;few=2 if quick else 16
 if old and any(x.shape[:2]!=(px,px) for x in old):raise BakeError(f'the pictures of the simple mesh are {old[2].shape[1]} x {old[2].shape[0]}; bake at that size')
 sc.world.light_settings.distance=size*number(S,'ao_distance_fraction',1e-4,10);W=white('all')
 def timed(k,f,*a,**kw):t=time.time();r=f(*a,**kw);sec[k]=round(sec.get(k,0)+time.time()-t,1);return r
 low_of=lambda k:solid(sc,f'low {k}',V,F[np.isin(slot,k)],A['N'],uv[np.isin(slot,k)],white('low'))
 cover={};wide={}
 for k in K:
  if not (slot==k).any():continue
  o=low_of([k]);cover[k]=timed('cover',run,sc,o,px,'EMIT',1,0)[...,0]>.5;wide[k]=timed('cover',run,sc,o,px,'EMIT',1,margin)[...,0]>.01;bpy.data.objects.remove(o)
 all_=np.any(list(cover.values()),0);nor=np.full((px,px,3),.5);nor[...,2]=1;ao=np.ones((px,px));done=np.zeros((px,px),bool);d=uv[:,1]-uv[:,0],uv[:,2]-uv[:,0];R3=np.linalg.norm(np.cross(V[F[:,1]]-V[F[:,0]],V[F[:,2]]-V[F[:,0]]),axis=1);on=uv[:,:,0].max(1)<=1.0001;dens=float(np.sqrt(abs(d[0][:,0]*d[1][:,1]-d[0][:,1]*d[1][:,0])[on].sum()/R3[on].sum())*px)
 if not all_.any():raise BakeError('the UVs cover no texel')
 def put(ks,normal,occ):
  """Own texels first, then the margin where nobody else has texels."""
  mine=np.any([cover[k] for k in ks],0);edge=np.any([wide[k] for k in ks],0)&~all_&~done;m=mine|edge;nor[m]=normal[m];ao[m]=occ[m];done[m]=1
 if relief:
  o=low_of(K);m=o.data.materials[0];made,y=seams(m,size,dens,4,np.random.default_rng(int(T[K[0]].get('seed') or 0)));N,L=m.node_tree.nodes,m.node_tree.links;b=N.new('ShaderNodeBump');b.inputs['Strength'].default_value=1.;b.inputs['Distance'].default_value=1.;L.new(y,b.inputs['Height']);L.new(b.outputs[0],next(x for x in N if x.type=='BSDF_DIFFUSE').inputs['Normal'])
  normal=timed('normal',run,sc,o,px,'NORMAL',few,margin,);occ=timed('occlusion',run,sc,o,px,'AO',n,margin)[...,0];lo=-made['seam_depth_m']-4*made['waves_height_m'];span=-lo+4*made['waves_height_m'];e=next(x for x in N if x.type=='EMISSION');x=N.new('ShaderNodeMapRange');L.new(y,x.inputs[0]);x.inputs[1].default_value=lo;x.inputs[2].default_value=lo+span;L.new(x.outputs[0],e.inputs['Strength']);H=timed('height',run,sc,o,px,'EMIT',few,margin)[...,0];put(list(cover),normal,occ);told['height_file_mm']=[round(lo*1000,4),round((lo+span)*1000,4)];told['made_up']={k:round(v,6) for k,v in made.items()};hole=np.zeros_like(all_)
 else:
  B=mesh(high);ext=number(S,'ingestion.cage_extrusion_ratio',1e-5,.5)*diag;reach=number(S,'ingestion.ray_distance_ratio',1e-5,2)*diag
  if reach<=ext:raise BakeError('ingestion.ray_distance_ratio is not larger than cage_extrusion_ratio: no ray would reach the surface')
  gap=float(np.maximum(abs(B['V'].min(0)-V.min(0)),abs(B['V'].max(0)-V.max(0))).max())
  if gap>2*ext+.05*size:raise BakeError(f'the two meshes do not lie on each other: their boxes differ by {gap:.4g} m on a size of {size:.4g} m')
  there={names.get(k) for k in B['K']};by=set(cover)<=there and None not in there;groups=[[k] for k in cover] if by else [list(cover)];hs=np.array([names.get(k,'') for k in B['K']]);H_=[solid(sc,f'high {i}',B['V'],B['F'][np.isin(hs,ks)] if by else B['F'],B['N'],None,W) for i,ks in enumerate(groups)];C=None
  if by and (extra:=there-set(cover)):solid(sc,'high rest',B['V'],B['F'][np.isin(hs,list(extra))],B['N'],None,W)
  if cage_file:
   C=mesh(cage_file)
   if C['V'].shape!=V.shape or not (C['F']==F).all():raise BakeError('the cage needs the same points and triangles as the simple mesh')
  shell=C['V'] if C else cage(V,F,ext);hole=np.zeros_like(all_);share={};reach=max(reach,2.5*float(np.linalg.norm(shell-V,axis=1).max())) if C else reach
  for ks,h in zip(groups,H_):
   o=low_of(ks);c=solid(sc,'cage',shell,F[np.isin(slot,ks)]);c.hide_render=True;a=dict(high=[h],cage_ob=c,reach=reach);hit=timed('hits',run,sc,o,px,'EMIT',1,0,**a)[...,0]>.5;mine=np.any([cover[k] for k in ks],0);hole|=mine&~hit;share['+'.join(ks)]=round(float((mine&~hit).sum()/max(1,mine.sum())),5);normal=timed('normal',run,sc,o,px,'NORMAL',few,margin,**a);occ=timed('occlusion',run,sc,o,px,'AO',n,margin,**a)[...,0];put(ks,normal,occ);bpy.data.objects.remove(o);bpy.data.objects.remove(c)
  told.update(ray_miss_by_slot_before_the_rim_repair=share,cage='given file' if C else f'blown up by {ext*1000:.3g} mm',ray_length_mm=round(reach*1000,3),rays='slot to slot' if by else 'whole mesh: the detailed mesh does not use the material names of the spec',high_triangles=len(B['F']),applied_transforms_high=B['applied'])
 slip=slips(nor*2-1,all_,hole);hole&=~slip;miss=float(hole.sum()/all_.sum());z=nor[...,2]*2-1;spike=float(((z<.1)&all_&~hole&~slip&(ao>=.05)).sum()/all_.sum());top=number(S,'ingestion.ray_miss_share_max',0,1),number(S,'ingestion.spike_share_max',0,1) # parts of the mesh that lie inside others are black and never seen
 if miss>top[0]:raise BakeError(f"{miss:.2%} of the surface was missed by the rays, {top[0]:.2%} is allowed; by slot: {told['ray_miss_by_slot_before_the_rim_repair']}. Change the cage or the ray length, or the meshes do not fit")
 if spike>top[1]:raise BakeError(f'{spike:.2%} of the normals point sideways or inward, {top[1]:.2%} is allowed: rays land on the wrong surface')
 rim=done&~all_;bad=hole|slip;goal=all_
 while bad.any(): # the few missed texels take the mean of their neighbors, and so does the margin next to them
  g=goal&~bad;c=sum(np.roll(g,s,a) for s in(1,-1) for a in(0,1));m=bad&(c>0)
  for x in(nor,ao):y=sum(np.roll(np.where(g[...,None] if x.ndim==3 else g,x,0),s,a) for s in(1,-1) for a in(0,1));x[m]=y[m]/(c[m][:,None] if x.ndim==3 else c[m])
  bad=bad&~m
  if goal is all_ and not bad.any():goal=all_|rim;bad=rim
  elif not m.any():break
 v=nor*2-1;v/=np.linalg.norm(v,axis=2,keepdims=True).clip(1e-9);tilt=np.degrees(np.arccos(v[...,2].clip(-1,1)))[all_];cur=curvature(v,all_);lim=max(float(np.percentile(abs(cur[all_]),99)),1e-6);cur=q8(.5+.5*(cur/lim).clip(-1,1)*127/127.5)
 if old:bc,orm,fin=old[0],old[1].copy(),lay(v,decode(old[2]));orm[...,0]=q8(ao)
 else:
  bc=np.full((px,px,3),128,'u1');orm=np.dstack([q8(ao),np.full((px,px),128,'u1'),np.zeros((px,px),'u1')]);fin=v
  for k in cover:t=T[k];p=ML.PRESETS.get(t.get('preset'),{});m=cover[k]|wide[k]&~all_;bc[m]=t.get('tint_srgb') or p.get('color',(128,128,128));lo,hi=t['roughness_range'];orm[m,1]=round(255*(lo+p.get('level',.5)*(hi-lo)));orm[m,2]=255*(k in S['ingestion'].get('metallic_slots',[]))
 files={k:out/f'T_{short}_{k}.png' for k in('BC','ORM','N','AO','Curvature')};diff={}
 for k,a in dict(BC=bc,ORM=orm,N=q8(fin/2+.5),AO=q8(ao),Curvature=cur).items():diff[k]=write(a,files[k],k=='BC')
 if relief:files['height']=out/f'{name}_height.png';diff['height']=write(q8(H),files['height'])
 tmp=out/'carrier.glb';c=ML.carrier(S,[files[k] for k in('BC','ORM','N')],tmp);dst=out/(name+'.glb');ML.graft(A['g'],c,S,None,dst);tmp.unlink();kind='made_up_relief' if relief else 'high_poly';P=[x for x in((mesh_['g'].j['asset'].get('extras') or {}).get('provenance') for mesh_ in((A,) if relief else (A,B))) if x]
 def note(J):
  a=J['asset'].setdefault('extras',{});a['bake']=dict(normal_source=kind,transferred_detail=not relief,normal_y='up')
  if P:a['provenance']=P[0] if len(P)==1 or P[0]==P[1] else next((x for x in P if x.get('origin')=='third_party'),P[0])
  for m in J['materials']:
   if names[m['name']] in docs:m.setdefault('extras',{})['detail_maps']=docs[names[m['name']]]
 edit(dst,note);return dict(file=str(dst),pictures={k:str(p) for k,p in files.items()},normal_source='made-up relief: seams and unevenness invented from the spec; NO detail was transferred' if relief else 'transferred from the detailed mesh',materials='kept, normals laid over the bake' if old else 'one flat value per slot from its preset: not finished',px=px,margin_px=margin,samples=n,texels_per_cm=round(dens/100,2),ray_miss_share=round(miss,5),spike_share=round(spike,5),rim_texels_repaired=round(float(slip.sum()/all_.sum()),5),tilt_deg=dict(mean=round(float(tilt.mean()),2),p95=round(float(np.percentile(tilt,95)),2),share_over_1=round(float((tilt>1).mean()),3)),occlusion=dict(p5=round(float(np.percentile(ao[all_],5)),3),median=round(float(np.median(ao[all_])),3)),curvature_white_per_m=round(lim*dens,2),largest_saving_difference=diff,triangles_sharing_a_chart=shared,applied_transforms=A['applied'],detail_maps=sorted(docs),seconds=dict(sec,all=round(time.time()-t0,1)),**told)
def edit(path,f):
 """Change the JSON part of a .glb; the binary part keeps its bytes."""
 import struct
 b=pathlib.Path(path).read_bytes();n=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+n]);f(j);s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);r=b[20+n:];pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,20+len(s)+len(r))+struct.pack('<II',len(s),0x4E4F534A)+s+r)
# ---- outside Blender
def documents(spec):
 """What goes into material.extras.detail_maps, from the one place that owns it."""
 import resolve_spec as R
 return R.detail_documents(spec) if 'detail_maps' in spec else {}
def script(me,job,out,error):
 """Run a tool of this folder in Blender's Python with a job file; its own refusals come back as errors with their text."""
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=True)
 with tempfile.NamedTemporaryFile('w',suffix='.json',delete=False) as f:json.dump(job,f)
 try:r=ML.in_blender(pathlib.Path(me).resolve(),'--job',f.name,timeout=7200)
 finally:pathlib.Path(f.name).unlink()
 if 'refused' in r:raise error(r['refused'])
 (out/'report.json').write_text(json.dumps(r,indent=1)+'\n');return r
def bake(low,high,spec,out=None,px=None,cage_file=None,quick=False):
 """Bake and return the report. high None: made-up relief. spec: the resolved spec, tagged or plain."""
 out=pathlib.Path(out or HOME).resolve();S=ML.plain(spec);ab=lambda p:p and str(pathlib.Path(p).resolve())
 if out==pathlib.Path(low).resolve().parent:raise BakeError('the output folder holds the simple mesh; it would be overwritten')
 return script(__file__,dict(low=ab(low),high=ab(high),spec=S,out=str(out),px=px,cage_file=ab(cage_file),relief=high is None,quick=quick,docs=documents(spec)),out,BakeError)
def job(f):
 """The Blender side of script()."""
 a=json.loads(pathlib.Path(sys.argv[-1]).read_text())
 try:r=f(**a)
 except (BakeError,ML.LookError) as e:r=dict(refused=str(e))
 print('\nRESULT='+json.dumps(r),flush=True);raise SystemExit
if __name__=='__main__':
 a=sys.argv[1:]
 if '--job' in a:job(inside)
 o={k:a.pop(a.index(k)+1) for k in('--cage','--px') if k in a};flag={k:k in a for k in('--relief','--quick')};a=[x for x in a if x not in('--cage','--px','--relief','--quick')];n=2 if flag['--relief'] else 3
 if not n<=len(a)<=n+1:raise SystemExit(__doc__)
 try:print(json.dumps(bake(a[n-2],None if flag['--relief'] else a[0],json.loads(pathlib.Path(a[n-1]).read_text(encoding='utf-8')),a[n] if len(a)>n else None,int(o['--px']) if '--px' in o else None,o.get('--cage'),flag['--quick']),indent=1))
 except (BakeError,ML.LookError,FileNotFoundError,RuntimeError) as e:raise SystemExit(f'{type(e).__name__}: {e}')
