"""Cleans a mesh that comes from outside and writes it as a .glb that fits the resolved spec.
ingest_mesh.py IN.glb|.fbx|.obj SPEC.json [OUTDIR] (--source NOTE.json | --made-here) [--low N|auto] [--slots SLOTS.json] [--size-m METERS] [--name SM_Name]
What it does: applies every transform, joins the parts, merges doubled points, removes loose and empty pieces, turns faces outward, scales to the size in reference_brief.dimensions_m, sets the origin, smooths the shading with hard edges over ingestion.hard_edge_deg and weighted normals. Material slots stay apart.
OUTDIR (default lab/local_ingest) gets NAME.glb and report.json. With --low it gets NAME_high.glb, the cleaned mesh, and NAME.glb, a light one with at most N triangles (auto: geometry.triangles_max) and new UVs with the padding of the spec, ready for tools/bake_high_to_low.py.
--source: {"source","license","author","url"}, every field that ingestion.provenance_required names; IN.source.json next to the file is found by itself. --made-here says that it is your own. One of them is needed. Files made by others are only written outside the repository or into lab/local_ingest/.
--slots: {"name of a material in the file": "slot of the spec"}. Without it only equal names match; other materials keep their names and are listed.
Size: one factor for all three axes. Without a size in the spec and without --size-m nothing is scaled, and the report says so; the unit is never guessed.
Input is not trusted: at most 512 MB and 8 million points, no .blend (it can run scripts), no .gltf, no links to other files, no network. OBJ material files are not read. Rigged or animated meshes are refused: joining and scaling would break them.
A light mesh made here is a plain edge collapse, not the topology an artist would make: look at it, and grade it."""
import json,pathlib,re,shutil,sys,tempfile
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(HERE),str(HERE.parent/'exams')]
import bake_high_to_low as BH,material_library as ML
from glb import Glb
class IngestError(BH.BakeError):pass
REPO=HERE.parent;HOME=REPO/'lab/local_ingest';MAX_MB=512;MAX_POINTS=8_000_000
WHY=dict(blend='a .blend file can run scripts when it is opened; export it as .glb first',gltf='a .gltf file points to other files; pack it as .glb first')
def look(path,formats):
 """Refuse what is too large, points elsewhere, or is rigged, before Blender opens it. Returns the number of points when the file tells."""
 path=pathlib.Path(path);k=path.suffix.lower()[1:]
 if k in WHY or k not in formats:raise IngestError(WHY.get(k,f'.{k} is not one of {", ".join(formats)}'))
 if not path.is_file():raise IngestError(f'{path.name} is not a file')
 if path.stat().st_size>MAX_MB<<20:raise IngestError(f'{path.name} is larger than {MAX_MB} MB')
 if k=='glb':
  try:g=Glb(path);J=g.j;n=sum(J['accessors'][p['attributes']['POSITION']]['count'] for m in J.get('meshes',[]) for p in m['primitives'])
  except Exception as e:raise IngestError(f'{path.name} cannot be read as .glb: {type(e).__name__}')
  if any('uri' in x for x in(*J.get('buffers',[]),*J.get('images',[]))):raise IngestError(f'{path.name} points to files outside itself')
  if J.get('skins') or J.get('animations') or any(p.get('targets') for m in J.get('meshes',[]) for p in m['primitives']):raise IngestError('rigged or animated meshes are refused: joining and scaling would break the rig')
  if len(g.nodes)>50000:raise IngestError('more than 50000 nodes')
 elif k=='obj':
  with open(path,'rb') as f:n=sum(l[:2]==b'v ' for l in f)
 else:
  with open(path,'rb') as f:
   if f.read(18)!=b'Kaydara FBX Binary':raise IngestError('only binary .fbx files can be read')
  n=None
 if n is not None and not 0<n<=MAX_POINTS:raise IngestError(f'{path.name} has {n} points; 1 to {MAX_POINTS} are allowed')
 return n
def note(src,source,made_here,want):
 """Who made the file. Every wanted field has to be a real text."""
 if made_here:
  if source:raise IngestError('give --source or --made-here, not both')
  return dict(origin='made_here')
 f=pathlib.Path(source) if source else pathlib.Path(str(src)+'.source.json')
 if not f.is_file():raise IngestError(f'who made it? Give --source NOTE.json with {", ".join(want)}, or --made-here')
 x=json.loads(f.read_text(encoding='utf-8'));bad=[k for k in want if not isinstance(x,dict) or not isinstance(x.get(k),str) or x[k].strip().lower() in('','unknown','none','n/a','tbd','todo','?')]
 if bad:raise IngestError(f'the source note lacks {", ".join(bad)}')
 return dict({k:x[k].strip()[:300] for k in want},origin='third_party')
# ---- inside Blender
def shells(bm):
 """Groups of faces that hang together over edges."""
 seen=set();out=[]
 for f in bm.faces:
  if f.index in seen:continue
  q=[f];seen.add(f.index);s=[]
  while q:
   a=q.pop();s.append(a)
   for e in a.edges:
    for b in e.link_faces:
     if b.index not in seen:seen.add(b.index);q.append(b)
  out.append(s)
 return out
def outward(bm):
 """Faces of one shell agree and look out; returns (shells, open shells, shells that were inside out)."""
 import bmesh
 bm.faces.index_update();S=shells(bm);opened=turned=0
 for s in S:
  before=[f.normal.copy() for f in s[:50]];bmesh.ops.recalc_face_normals(bm,faces=s);shut=all(len(e.link_faces)==2 for f in s for e in f.edges);opened+=not shut;c=s[0].verts[0].co.copy()
  if shut and sum((f.verts[0].co-c).dot((f.verts[i].co-c).cross(f.verts[i+1].co-c)) for f in s for i in range(1,len(f.verts)-1))<0:bmesh.ops.reverse_faces(bm,faces=s)
  for f in s:f.normal_update()
  turned+=sum(a.dot(f.normal)<0 for a,f in zip(before,s))*2>len(before)
 return len(S),opened,turned
def clean(me,size):
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);n=len(bm.verts),len(bm.faces);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=size*1e-6);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=size*1e-7);seen=set();twice=[]
 for f in bm.faces:k=frozenset(v.co.to_tuple(9) for v in f.verts);twice+=[f] if k in seen else [];seen.add(k)
 bmesh.ops.delete(bm,geom=twice,context='FACES_ONLY');bmesh.ops.delete(bm,geom=[e for e in bm.edges if not e.link_faces],context='EDGES');bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS')
 if not bm.faces:raise IngestError('nothing is left after cleaning')
 s=outward(bm);bm.to_mesh(me);r=dict(points=[n[0],len(bm.verts)],faces=[n[1],len(bm.faces)],doubled_faces=len(twice),shells=s[0],open_shells=s[1],shells_turned_outward=s[2]);bm.free();me.update();return r
def shade(ob,S,only=None):
 """Smooth shading, hard edges over the angle of the spec, weighted normals. only: hard edges may lie on these edges alone."""
 import bpy,bmesh
 I=S['ingestion'];me=ob.data;me.shade_smooth() if I['smooth_shading'] else me.shade_flat()
 if 'custom_normal' in me.attributes:me.attributes.remove(me.attributes['custom_normal'])
 bm=bmesh.new();bm.from_mesh(me);lim=np.radians(I['hard_edge_deg'])
 for e in bm.edges:e.smooth=not (len(e.link_faces)!=2 or e.calc_face_angle(0)>lim and (only is None or e.index in only))
 bm.to_mesh(me);bm.free();me.update()
 if I['weighted_normals'] and I['smooth_shading']:active(ob);m=ob.modifiers.new('wn','WEIGHTED_NORMAL');m.keep_sharp=True;m.mode='FACE_AREA';m.weight=50;bpy.ops.object.modifier_apply(modifier='wn')
def active(ob):
 import bpy
 for o in bpy.context.scene.objects:o.select_set(o is ob)
 bpy.context.view_layer.objects.active=ob
def light(ob,S,n,name):
 """A copy with at most n triangles, new UVs with the padding of the spec, plain materials."""
 import bpy,bmesh
 o=ob.copy();o.data=ob.data.copy();o.name=o.data.name=name;bpy.context.scene.collection.objects.link(o);active(o);me=o.data;tri=lambda:sum(p.loop_total-2 for p in me.polygons)
 for i in range(6):
  if tri()<=n:break
  m=o.modifiers.new('d','DECIMATE');m.decimate_type='COLLAPSE';m.ratio=min(.999,n/tri()*(1-.01*i));m.use_collapse_triangulate=True;bpy.ops.object.modifier_apply(modifier='d')
 if tri()>n:raise IngestError(f'the collapse stopped at {tri()} triangles, {n} were asked for')
 clean(me,max(o.dimensions))
 while me.uv_layers:me.uv_layers.remove(me.uv_layers[0])
 me.uv_layers.new(name='UVMap')
 for i,m in enumerate(list(me.materials)):me.materials[i]=plain_material(m.name if m else 'none',m)
 bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=np.radians(60),island_margin=0,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.object.mode_set(mode='OBJECT')
 shade(o,S,pack(me,(S['ingestion']['margin_px']+.1)/S['ingestion']['bake_px']));return o
def pack(me,gap):
 """Lays the UV islands out in rows, turned to lie flat, with exactly this gap between them and half of it at the edge. Returns the edges between islands. Blender's own packing took minutes when asked for an exact margin."""
 import bmesh
 bm=bmesh.new();bm.from_mesh(me);bm.faces.ensure_lookup_table();bm.faces.index_update();bm.edges.index_update();L=bm.loops.layers.uv.active;a=np.arange(len(bm.faces));cut=set();pairs=[]
 for e in bm.edges:
  if len(e.link_loops)==2:
   p,q=e.link_loops;same=(p[L].uv-q.link_loop_next[L].uv).length<1e-6 and (p.link_loop_next[L].uv-q[L].uv).length<1e-6 if p.vert!=q.vert else (p[L].uv-q[L].uv).length<1e-6
   if same:pairs.append((p.face.index,q.face.index));continue
  cut.add(e.index)
 if pairs:a=ML.joined(np.array(pairs),len(a))
 I=[]
 for k in np.unique(a):
  F=[bm.faces[i] for i in np.flatnonzero(a==k)];u=np.array([l[L].uv for f in F for l in f.loops],float);u-=u.min(0)
  if u[:,1].max()>u[:,0].max():u=np.c_[u[:,1].max()-u[:,1],u[:,0]] # a quarter turn, not a mirror
  I.append((F,u,*u.max(0)))
 I.sort(key=lambda i:(-i[3],-i[2]))
 def fit(k):
  x=y=gap/2;top=0;P=[]
  for _,_,w,h in I:
   if x+w*k>1-gap/2 and x>gap/2:x=gap/2;y+=top+gap;top=0
   if x+w*k>1-gap/2 or y+h*k>1-gap/2:return None
   P.append((x,y));x+=w*k+gap;top=max(top,h*k)
  return P
 lo,hi=0.,1/max(max(i[2] for i in I),1e-9)
 for _ in range(40):m=(lo+hi)/2;lo,hi=(m,hi) if fit(m) else (lo,m)
 if not fit(lo):raise IngestError(f'{len(I)} UV islands do not fit with this padding: ask for fewer triangles or a larger picture')
 for (F,u,_,_),p in zip(I,fit(lo)):
  for l,x in zip((l for f in F for l in f.loops),u*lo+p):l[L].uv=x
 bm.to_mesh(me);bm.free();me.update();return cut
def plain_material(name,old=None):
 import bpy
 if old:old.name=name+'.old'
 m=bpy.data.materials.new(name);m.use_nodes=True;m.use_backface_culling=True;return m
def box(me):v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);v=v.reshape(-1,3).astype(float);return v.min(0),v.max(0)
def inside(src,spec,out,name,low,slots,size_m,made):
 import bpy
 from mathutils import Matrix
 S=spec;I=S['ingestion'];T=S['slots'];src=pathlib.Path(src);out=pathlib.Path(out);told={};bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.preferences.filepaths.use_scripts_auto_execute=False;k=src.suffix.lower()
 with tempfile.TemporaryDirectory() as d: # alone in an empty folder, so that nothing next to the file is found
  p=pathlib.Path(d)/('mesh'+k)
  if k=='.obj':
   with open(src,'rb') as a,open(p,'wb') as b:b.writelines(l for l in a if l.split(None,1)[:1]!=[b'mtllib'])
   bpy.ops.wm.obj_import(filepath=str(p))
  else:
   shutil.copy(src,p)
   if k=='.fbx':
    # Blender versions before the native importer use the bundled FBX add-on.
    importer=bpy.ops.wm.fbx_import if 'fbx_import' in dir(bpy.ops.wm) else bpy.ops.import_scene.fbx
    importer(filepath=str(p),use_anim=False)
   else:bpy.ops.import_scene.gltf(filepath=str(p))
  for i in bpy.data.images:i.source=='FILE' and not i.packed_file and pathlib.Path(bpy.path.abspath(i.filepath)).is_file() and i.pack()
 if any(o.type=='ARMATURE' for o in bpy.data.objects):raise IngestError('rigged meshes are refused: joining and scaling would break the rig')
 bpy.context.view_layer.update();drop=lambda o:o.name.startswith(BH.HULL) or re.search('_LOD[1-9]',o.name);M=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.polygons) and not drop(o)];told['left_out']=sorted(o.name for o in bpy.context.scene.objects if o not in M and o.type!='EMPTY')[:20]
 if not M:raise IngestError('no mesh with faces')
 if sum(len(o.data.vertices) for o in M)>MAX_POINTS:raise IngestError(f'more than {MAX_POINTS} points')
 if any(o.data.shape_keys for o in M):raise IngestError('meshes with shape keys are refused')
 moved=0;new=[]
 for o in M:
  me=o.data.copy();W=o.matrix_world.copy();moved+=max(abs(W[i][j]-(i==j)) for i in range(4) for j in range(4))>1e-6;me.transform(W);W.determinant()<0 and me.flip_normals()
  while len(me.uv_layers)>1:me.uv_layers.remove(me.uv_layers[-1])
  if me.uv_layers:me.uv_layers[0].name='UVMap'
  q=bpy.data.objects.new(o.name,me);bpy.context.scene.collection.objects.link(q);new.append(q)
 for o in list(bpy.data.objects):o in new or bpy.data.objects.remove(o)
 active(new[0]);[o.select_set(True) for o in new];len(new)>1 and bpy.ops.object.join();ob=new[0];me=ob.data;told.update(parts_joined=len(new),transforms_applied=int(moved));lo,hi=box(me)
 if not np.isfinite([lo,hi]).all() or not (hi-lo).max()>0:raise IngestError('broken points')
 told['cleaned']=clean(me,float((hi-lo).max()));lo,hi=box(me);was=hi-lo;now=dict(zip(('x','height','z'),(was[0],was[2],was[1])));B=(S.get('reference_brief') or {}).get('dimensions_m') or {};f=1.
 if size_m:f=size_m/was.max();told['size']=f'longest side set to {size_m} m by --size-m'
 elif not I['scale_to_spec']:told['size']='not scaled: the spec switches it off'
 elif B.get('height'):f=B['height']/was[2];told['size']=f"height set to {B['height']} m"
 elif any(B.values()):f=max(x for x in B.values() if x)/max(was[:2]);told['size']='longest ground side set to the longest given size'
 else:told['size']='not scaled: the spec gives no size and none was guessed'
 if not np.isfinite(f) or not 1e-9<f<1e9:raise IngestError('a side of the mesh that has to be scaled is 0')
 flat=sorted(was[:2]*f);give=sorted(x for x in(B.get('length'),B.get('width')) if x);off=[] if size_m else [f'{g} m wanted, {h:.4g} m found' for g,h in zip(give,flat if len(give)==2 else flat[1:]) if abs(h/g-1)>.1]
 if off:told['shape_differs_from_the_spec']=off+['only one factor is used; the mesh may lie on its side']
 lo,hi=lo*f,hi*f;o_=I['origin'];mid=(lo+hi)/2;at=dict(ground_center=(mid[0],mid[1],lo[2]),center=mid,bottom_corner=(lo[0],hi[1],lo[2]),keep=(0,0,0))[o_];me.transform(Matrix.Translation([-float(x) for x in at])@Matrix.Scale(float(f),4));told.update(factor=float(f'{f:.6g}'),origin=o_,size_m={k:round(float(v*f),5) for k,v in now.items()})
 by={**{x:t['material_name'] for x,t in T.items()},**{t['material_name']:t['material_name'] for t in T.values()},**{a:T[b]['material_name'] for a,b in slots.items()}};unknown=[]
 if not me.materials:me.materials.append(bpy.data.materials.new('none'))
 used={p.material_index for p in me.polygons};first={};to={}
 for i,m in enumerate(me.materials):
  if i not in used:continue
  n=re.sub(r'\.\d{3}$','',m.name) if m and m.name not in by else m.name if m else 'none';n=by.get(n,n);n in {t['material_name'] for t in T.values()} or unknown.append(n);to[i]=first.setdefault(n,len(first))
 keep=[next(me.materials[i] for i in to if to[i]==j) for j in range(len(first))];idx=[to[p.material_index] for p in me.polygons];me.materials.clear()
 for n,m in zip(first,keep):
  if not m:m=bpy.data.materials.new(n)
  if n in bpy.data.materials and bpy.data.materials[n]!=m:bpy.data.materials[n].name=n+'.other'
  m.name=n;me.materials.append(m)
 me.polygons.foreach_set('material_index',idx);me.update();area={n:0. for n in first};L=list(first)
 for p in me.polygons:area[L[p.material_index]]+=p.area
 told['slots']={n:round(a/sum(area.values()),4) for n,a in area.items()};told['materials_not_in_the_spec']=unknown;ob.name=me.name=name+('_high' if low else '');shade(ob,S);files=[]
 def export(o):
  p=out/(o.name+'.glb');active(o);bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_yup=True,export_animations=False,export_extras=False,export_cameras=False,export_lights=False);BH.edit(p,lambda J:J['asset'].update(extras=dict(provenance=made)));g=Glb(p)
  if any(k in n for n in g.nodes for k in('matrix','scale','rotation','translation')):raise IngestError('a transform is left in the written file')
  files.append(str(p));q=g.j['accessors'];return dict(triangles=sum(q[p['indices']]['count']//3 for m in g.j['meshes'] for p in m['primitives']),points=sum(q[p['attributes']['POSITION']]['count'] for m in g.j['meshes'] for p in m['primitives']))
 told['mesh']=export(ob)
 if low:told['light_mesh']=export(light(ob,S,low,name))
 return dict(files=files,provenance=made,**told)
# ---- outside Blender
def ingest(src,spec,out=None,source=None,made_here=False,low=None,slots=None,size_m=None,name=None):
 """Clean one file and return the report. spec: the resolved spec, tagged or plain. low: triangles of a light copy, or 'auto'."""
 S=ML.plain(spec);src=pathlib.Path(src)
 if not isinstance(S.get('ingestion'),dict):raise IngestError('the spec has no section ingestion')
 out=pathlib.Path(out or HOME).resolve();look(src,S['ingestion']['formats']);made=note(src,source,made_here,S['ingestion']['provenance_required']);bad=[v for v in(slots or {}).values() if v not in S['slots']]
 if bad:raise IngestError(f'--slots names {bad}, the spec has {list(S["slots"])}')
 if made['origin']=='third_party' and not S['ingestion']['third_party_in_repo'] and out.is_relative_to(REPO.resolve()) and not out.is_relative_to(HOME.resolve()):raise IngestError('files made by others stay out of the repository: use lab/local_ingest/ or a folder outside')
 low=S['geometry']['triangles_max'] if low=='auto' else low
 if low is not None and (type(low) is not int or low<4):raise IngestError('--low needs a whole number of at least 4, or auto')
 if size_m is not None and not 0<size_m<1e5:raise IngestError('--size-m needs a length in meters')
 name=re.sub(r'[^A-Za-z0-9_-]+','_',name or (src.stem if src.stem.startswith('SM_') else 'SM_'+src.stem))[:80]
 if src.resolve() in {out/(name+x+'.glb') for x in('','_high')}:raise IngestError('the input file would be overwritten')
 return BH.script(__file__,dict(src=str(src.resolve()),spec=S,out=str(out),name=name,low=low,slots=slots or {},size_m=size_m,made=made),out,IngestError)
if __name__=='__main__':
 a=sys.argv[1:]
 if '--job' in a:BH.job(inside)
 o={}
 for k in('--source','--low','--slots','--size-m','--name'):
  if k in a:i=a.index(k);o[k]=a[i+1];del a[i:i+2]
 mine='--made-here' in a;a=[x for x in a if x!='--made-here']
 if not 2<=len(a)<=3:raise SystemExit(__doc__)
 n=o.get('--low')
 try:print(json.dumps(ingest(a[0],json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')),a[2] if len(a)>2 else None,o.get('--source'),mine,int(n) if n and n.isdigit() else n,json.loads(pathlib.Path(o['--slots']).read_text()) if '--slots' in o else None,float(o['--size-m']) if '--size-m' in o else None,o.get('--name')),indent=1))
 except (BH.BakeError,ML.LookError,FileNotFoundError,RuntimeError) as e:raise SystemExit(f'{type(e).__name__}: {e}')
