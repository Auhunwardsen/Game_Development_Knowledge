"""Two readers that run inside Blender.
Usage: BPY_PYTHON extract_blender.py OUT.jsonl                                Blender's own property and operator descriptions with exact defaults
       extract_blender.py --cc0 14 --out REPORT.json     how finished props are built: fetches CC0 props into a temporary folder, reads them in ONE background Blender, and deletes them, also after an error
       extract_blender.py --dir DIR --out REPORT.json    the same for your own .blend, .glb and .gltf files, which stay untouched
The last two forms may be started with plain Python; it finds Blender through exams/toolbox.py and starts it once through exams/app_guard.py.
It records building habits only: object hierarchy, modifier order, bevels, shading setup, map packing, roughness variation, UV use. It never records colors, average roughness, wear, relief depth
or any other look of one asset: those come from that asset's own reference pictures. A --cc0 report holds no asset names."""
import json,pathlib,sys
try:import bpy
except ImportError:bpy=None
NOT_RECORDED=['colors','average roughness or metalness','wear and rust placement','normal or height strength','texture content','exact bevel width of an asset']
def describe(out):
 o=[]
 for n in sorted(dir(bpy.types)):
  c=getattr(bpy.types,n,None);r=getattr(c,'bl_rna',None)
  if r is None or '_OT_' in n or '_PT_' in n or '_MT_' in n or '_UL_' in n or '_HT_' in n:continue
  b={p.identifier for p in r.base.properties} if r.base else set()
  for p in r.properties:
   if p.identifier in b or p.identifier=='rna_type' or not p.description:continue
   d=None
   try:
    if p.type in ('BOOLEAN','INT','FLOAT','ENUM') and not getattr(p,'is_array',False) and not getattr(p,'is_enum_flag',False) and not p.is_readonly:d=p.default
   except Exception:pass
   o.append(dict(owner=n,name=p.identifier,label=p.name,text=p.description,type=p.type.lower(),default=round(d,6) if isinstance(d,float) else d))
 for m in sorted(dir(bpy.ops)):
  for f in sorted(dir(getattr(bpy.ops,m))):
   try:r=getattr(getattr(bpy.ops,m),f).get_rna_type()
   except Exception:continue
   if r.description:o.append(dict(owner='bpy.ops.'+m,name=f,label=r.name,text=r.description,type='operator',default=None))
 with open(out,'w') as f:f.write(json.dumps(dict(version=bpy.app.version_string))+'\n'+''.join(json.dumps(x)+'\n' for x in o))
 print(len(o))
def pieces(m):
 """Diagonals of the loose parts of a mesh, in its own units."""
 import numpy as np
 n=len(m.vertices);v=np.empty(n*3,np.float32);m.vertices.foreach_get('co',v);v=v.reshape(-1,3);e=np.empty(len(m.edges)*2,np.int32);m.edges.foreach_get('vertices',e);e=e.reshape(-1,2);l=np.arange(n)
 while len(e): # smallest label wins, then jump
  a=l.copy();k=np.minimum(l[e[:,0]],l[e[:,1]]);np.minimum.at(l,e[:,0],k);np.minimum.at(l,e[:,1],k);l=l[l]
  if (a==l).all():break
 _,g=np.unique(l,return_inverse=True);g=g.reshape(-1);c=g.max()+1 if n else 0;lo=np.full((c,3),np.inf);hi=-lo;np.minimum.at(lo,g,v);np.maximum.at(hi,g,v);return np.linalg.norm(hi-lo,axis=1) if n else np.zeros(0)
def upstream(sock,seen=None):
 """Image nodes that feed a socket, and whether a channel split or a normal map node lies between."""
 seen=set() if seen is None else seen;o=[];via=set()
 for l in sock.links:
  n=l.from_node
  if (n.name,sock.name) in seen:continue
  seen.add((n.name,sock.name));via.add(n.type)
  if n.type=='TEX_IMAGE':
   if n.image:o.append(n.image)
  else:
   for i in n.inputs:
    a,b=upstream(i,seen);o+=a;via|=b
 return o,via
def spread(img,uv):
 """How much roughness varies where the model uses the picture: distance between the 10th and 90th percentile, never the level itself."""
 import numpy as np
 w,h=img.size
 if not w or not h or not len(uv):return None
 a=np.empty(w*h*img.channels,np.float32);img.pixels.foreach_get(a);a=a.reshape(h,w,img.channels);u=uv%1;s=a[(u[:,1]*h).astype(int)%h,(u[:,0]*w).astype(int)%w];return s
def study(objs):
 import numpy as np
 M=[o for o in objs if o.type=='MESH' and len(o.data.polygons)];dg=bpy.context.evaluated_depsgraph_get()
 if not M:return None
 C=np.array([o.matrix_world@__import__('mathutils').Vector(c) for o in M for c in o.bound_box]);size=float(np.linalg.norm(np.ptp(C,axis=0))) or 1.;parts=[];tris=ev=flat=marked=edges=0;stacks=[];bev=[];D=[];UV={};layers=[];outside=[];custom=0
 for o in M:
  m=o.data;s=float(np.mean(np.abs(o.matrix_world.to_scale())));parts+=list(pieces(m)*s/size);tris+=sum(len(p.vertices)-2 for p in m.polygons);x=o.evaluated_get(dg);y=x.to_mesh();ev+=sum(len(p.vertices)-2 for p in y.polygons);x.to_mesh_clear()
  if o.modifiers:stacks.append([q.type for q in o.modifiers])
  bev+=[dict(segments=q.segments,limit=q.limit_method,harden=q.harden_normals,width=q.width*s/size) for q in o.modifiers if q.type=='BEVEL'];flat+=sum(not p.use_smooth for p in m.polygons);custom+=bool(m.has_custom_normals);marked+=sum(e.use_edge_sharp for e in m.edges);edges+=len(m.edges);layers.append(len(m.uv_layers))
  if m.uv_layers.active:
   L=m.uv_layers.active.data;u=np.empty(len(L)*2,np.float32);L.foreach_get('uv',u);u=u.reshape(-1,2);outside.append(float(((u<-1e-3)|(u>1.001)).any(1).mean()));px=1024
   for p in m.polygons:
    i=np.arange(p.loop_start,p.loop_start+p.loop_total);q=u[i];r=np.roll(q,-1,0);a=abs(float((q[:,0]*r[:,1]-r[:,0]*q[:,1]).sum()))/2;w=p.area*s*s
    if w>0:D.append((px*(a/w)**.5,w))
    mt=o.material_slots[p.material_index].material if p.material_index<len(o.material_slots) else None
    if mt:UV.setdefault(mt.name,[]).append((q.mean(0),w))
 mats={sl.material for o in M for sl in o.material_slots if sl.material};R=[]
 for mt in mats:
  t=mt.node_tree;b=next((n for n in t.nodes if n.type=='BSDF_PRINCIPLED'),None) if t else None
  if not b:R.append(dict(principled=False));continue
  r=dict(principled=True);im={}
  for k,n in (('color','Base Color'),('rough','Roughness'),('metal','Metallic'),('normal','Normal')):
   a,via=upstream(b.inputs[n]);im[k]=a;r[k]='map' if a else 'none' if k=='normal' else 'constant'
   if a and k!='color':r[k+'_tag']=all(i.colorspace_settings.name in('Non-Color','Raw','Linear Rec.709','Generic Data') or i.colorspace_settings.is_data for i in a)
   if k=='color':r['ao_in_color']=any('ao' in pathlib.Path(i.name).stem.lower().split('_') for i in a)
  r['packed']=bool({i.name for i in im['rough']}&{i.name for i in im['metal']});q=UV.get(mt.name)
  if im['rough'] and q:
   uv=np.array([x[0] for x in q]);w=np.array([x[1] for x in q]);rng=np.random.default_rng(0);k=rng.choice(len(w),4000,p=w/w.sum());s=spread(im['rough'][0],uv[k]+rng.normal(0,.002,(4000,2)))
   if s is not None:c=s[:,1 if r['packed'] and s.shape[1]>1 else 0];r['rough_spread']=round(float(np.percentile(c,90)-np.percentile(c,10)),3)
  R.append(r)
 parts=np.sort(np.array(parts))[::-1];d=np.array(D);out=dict(objects=len(M),empties=sum(o.type=='EMPTY' for o in objs),depth=max(len(list(iter_up(o))) for o in M),loose_parts=len(parts),parts_large=int((parts>=.5).sum()),parts_middle=int(((parts<.5)&(parts>=.1)).sum()),parts_small=int((parts<.1).sum()),triangles=tris,triangles_after_modifiers=ev,modifier_stacks=stacks,bevel_modifiers=len(bev),bevel_widths=len({round(b['width'],4) for b in bev}),bevel_segments=sorted({b['segments'] for b in bev}),bevels_harden_normals=sum(b['harden'] for b in bev),flat_faces=round(flat/max(sum(len(o.data.polygons) for o in M),1),3),custom_normals=custom,sharp_edges_marked=round(marked/max(edges,1),3),scale_applied=all(max(abs(abs(c)-1) for c in o.scale)<1e-3 for o in M),uv_layers=max(layers),uv_outside_tile=round(float(np.mean(outside)),3) if outside else None,materials=R)
 if len(d):
  i=np.argsort(d[:,0]);w=np.cumsum(d[i,1])/d[:,1].sum();pc=lambda q:float(d[i,0][min(np.searchsorted(w,q),len(i)-1)]);out.update(texels_per_m_at_1k=round(pc(.5)),texel_ratio_p90_p10=round(pc(.9)/max(pc(.1),1e-6),2))
 return out
def iter_up(o):
 while o:yield o;o=o.parent
def batch(src,out,anonymous=False):
 src=pathlib.Path(src).resolve()
 h=pathlib.Path(__file__).resolve().parents[1]
 if str(h) not in sys.path:sys.path.insert(0,str(h))
 import training_guard
 training_guard.check_study_files([src,*sorted(p for p in src.rglob('*') if p.is_file())])
 F=sorted(p for p in src.rglob('*') if p.suffix.lower() in('.blend','.glb','.gltf') and not p.name.startswith('_'));O=[];bad=[]
 for f in F:
  try:
   if f.suffix.lower()=='.blend':bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
   else:bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(f))
   objs=[o for o in bpy.context.scene.objects if o.visible_get()];r=study(objs)
   if not r:raise ValueError('no mesh')
   j=f.with_name(f.stem+'.source.json');s=json.loads(j.read_text()) if j.exists() else {};O.append(dict(**({} if anonymous else dict(name=f.stem)),kind=(s.get('kinds') or [None])[0],license=s.get('license'),gltf_maps=s.get('gltf_maps'),**r))
   print('READ',f.stem,flush=True)
  except Exception as e:bad.append(dict(error=type(e).__name__) if anonymous else dict(name=f.stem,error=f'{type(e).__name__}: {str(e)[:200]}'));print('FAILED',f.stem,str(e)[:200],flush=True)
 pathlib.Path(out).write_text(json.dumps(dict(blender=bpy.app.version_string,not_recorded=NOT_RECORDED,assets=O,failed=bad,summary=summary(O)),indent=1)+'\n');print('assets',len(O),'failed',len(bad))
def summary(O):
 """Ranges over many props: low, middle, high (10th, 50th, 90th percentile). Shares are of props, or of materials where it says so."""
 import collections,statistics
 if len(O)<2:return {}
 def rng(k):
  v=sorted(o[k] for o in O if o.get(k) is not None);q=lambda p:v[min(round(p*(len(v)-1)),len(v)-1)];return [q(.1),statistics.median(v),q(.9)] if v else None
 share=lambda f,L=O:round(sum(bool(f(x)) for x in L)/len(L),2) if L else None;M=[m for o in O for m in o['materials'] if m['principled']];S=[tuple(s) for o in O for s in o['modifier_stacks']];P=[m['rough_spread'] for m in M if 'rough_spread' in m]
 return dict(assets=len(O),ranges={k:rng(k) for k in('objects','loose_parts','parts_large','parts_middle','parts_small','triangles','flat_faces','uv_layers','uv_outside_tile','texels_per_m_at_1k','texel_ratio_p90_p10')},three_part_sizes=share(lambda o:o['parts_large'] and o['parts_middle'] and o['parts_small']),with_modifiers=share(lambda o:o['modifier_stacks']),stacks=[[list(s),n] for s,n in collections.Counter(S).most_common(8)],bevel_modifier=share(lambda o:o['bevel_modifiers']),several_bevel_widths=share(lambda o:o['bevel_widths']>1),custom_normals=share(lambda o:o['custom_normals']),scale_applied=share(lambda o:o['scale_applied']),materials=len(M),roughness_map=share(lambda m:m['rough']=='map',M),metal_map=share(lambda m:m['metal']=='map',M),normal_map=share(lambda m:m['normal']=='map',M),data_maps_tagged=share(lambda m:all(m.get(k,True) for k in('rough_tag','metal_tag','normal_tag')),M),ao_in_color=share(lambda m:m['ao_in_color'],M),packed_in_blend=share(lambda m:m['packed'],M),packed_in_gltf=share(lambda o:any('_arm_' in n for n in o['gltf_maps']),[o for o in O if o.get('gltf_maps')]),roughness_spread=[min(P),round(statistics.median(P),3),max(P)] if P else None)
def main(a):
 if not {'--dir','--cc0'}&set(a):
  if not bpy:raise SystemExit('run this with Blender\'s Python')
  return describe(a[0])
 at=lambda k:a[a.index(k)+1] if k in a[:-1] else None
 if bool(at('--dir'))==bool(at('--cc0')) or not at('--out') or at('--cc0') and not at('--cc0').isdigit():raise SystemExit('--cc0 COUNT or --dir DIR, and --out REPORT.json')
 if bpy:return batch(at('--dir'),at('--out'),'--anonymous' in a)
 sys.path[:0]=[str(pathlib.Path(__file__).resolve().parent),str(pathlib.Path(__file__).resolve().parents[2]/'exams')];import app_guard,toolbox
 exe=toolbox.find('blender')
 if not exe:raise SystemExit(toolbox.missing('blender'))
 try:app_guard.check('blender') # before anything is fetched
 except app_guard.AppBlocked as e:raise SystemExit(f'BLOCKED {e}')
 if at('--cc0'):
  import fetch_cc0
  try:
   with fetch_cc0.study(int(at('--cc0'))) as d:return start(exe,['--dir',str(d),'--out',at('--out'),'--anonymous'])
  except fetch_cc0.FetchError as e:raise SystemExit(f'STOPPED {e}')
 return start(exe,a)
def start(exe,a):
 import app_guard
 full=[str(pathlib.Path(x).resolve()) if i and a[i-1] in('--dir','--out') else x for i,x in enumerate(a)]
 try:code,text=app_guard.run([exe,*([] if 'python' in app_guard.stem(exe).lower() else ['--background','--factory-startup','--disable-autoexec','--python-exit-code','1','--python']),str(pathlib.Path(__file__).resolve()),*([] if 'python' in app_guard.stem(exe).lower() else ['--']),*full],'blender',timeout=900)
 except app_guard.AppBlocked as e:raise SystemExit(f'BLOCKED {e}')
 L=text.splitlines();print('\n'.join([l for l in L if l.startswith(('READ','FAILED','assets'))] if not code else L[-20:]));return code
if __name__=='__main__':raise SystemExit(main(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]))
