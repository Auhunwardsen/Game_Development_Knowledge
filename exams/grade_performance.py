"""Grade a LOD set folder from its files and the brief only."""
import io,json,pathlib,sys
import numpy as np
from PIL import Image
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import toolbox
from glb import Glb
BLOCK={'BC1':8,'BC3':16,'BC5':16,'BC7':16}
def bytes_on_gpu(w,h,fmt,mips):
 n=0
 while True:
  n+=((w+3)//4)*((h+3)//4)*BLOCK[fmt] if fmt in BLOCK else w*h*{'RGBA8':4}[fmt]
  if not mips or (w==1 and h==1):return n
  w,h=max(1,w//2),max(1,h//2)
def meshes(d):
 out=[]
 for k in range(4):
  g=Glb(d/f'LOD{k}.glb');P=[p for m in g.j['meshes'] for p in m['primitives']];tris=0;V=[];inf=0;worst=0.;top=0
  joints=max((len(s['joints']) for s in g.j.get('skins',[])),default=0)
  for p in P:
   a=p['attributes'];v=g.acc(a['POSITION']).astype(float);V.append(v);i=g.acc(p['indices']).ravel() if 'indices' in p else np.arange(len(v));tris+=len(i)//3;assert len(i) and i.max()<len(v)
   sets=[x for x in a if x.startswith('WEIGHTS_')]
   if sets:
    W=np.concatenate([g.acc(a[x]).astype(float) for x in sorted(sets)],1);J=np.concatenate([g.acc(a['JOINTS_'+x[8:]]) for x in sorted(sets)],1)
    inf=max(inf,int((W>1e-6).sum(1).max()));worst=max(worst,float(abs(W.sum(1)-1).max()));top=max(top,int(J.max())+1)
  v=np.concatenate(V);out.append(dict(verts=len(v),tris=tris,lo=v.min(0),hi=v.max(0),joints=joints,top=top,inf=inf,sum=worst,draws=len(P),mats=len({p.get('material') for p in P})))
 return out
def lod_set(path,b):
 d=pathlib.Path(path);R=[];M=None
 try:M=meshes(d)
 except Exception as e:R=[(n,'unreadable: '+type(e).__name__,'LOD0..LOD3 meshes',False) for n in ('triangle_budget','vertex_budget','bone_cap','draw_calls')]
 if M:
  t=[m['tris'] for m in M];size=M[0]['hi']-M[0]['lo'];off=max(float(np.max(np.r_[abs(m['lo']-M[0]['lo']),abs(m['hi']-M[0]['hi'])]/np.r_[size,size].clip(1e-6))) for m in M)
  R.append(('triangle_budget',f'{t} bounds off {off:.3f}',f"ceilings {b['triangle_ceiling']}, each <= {b['lod_ratio_max']} of the one before, bounds within {b['bounds_tolerance']}",all(0<x<=c for x,c in zip(t,b['triangle_ceiling'])) and all(y<=x*b['lod_ratio_max'] for x,y in zip(t,t[1:])) and off<=b['bounds_tolerance']))
  n=[m['verts'] for m in M];R.append(('vertex_budget',str(n),f"ceilings {b['vertex_ceiling']}",all(0<x<=c for x,c in zip(n,b['vertex_ceiling']))))
  j=max(m['joints'] for m in M);inf=max(m['inf'] for m in M)
  R.append(('bone_cap',f'{j} joints, {inf} influences',f"1..{b['bone_cap']} joints, 1..{b['max_influences']} influences, weights sum to 1",all(0<m['joints']<=b['bone_cap'] and m['top']<=m['joints'] and 0<m['inf']<=b['max_influences'] and m['sum']<.01 for m in M)))
  dc=max(m['draws'] for m in M);mt=max(m['mats'] for m in M)
  R.append(('draw_calls',f'{dc} primitives, {mt} materials',f"<= {b['draw_call_cap']} primitives and <= {b['material_cap']} materials per LOD",dc<=b['draw_call_cap'] and mt<=b['material_cap']))
 try:
  man=json.loads((d/'textures.json').read_text());files=sorted(p.name for p in d.iterdir() if p.name!='textures.json' and not (p.stem in ('LOD0','LOD1','LOD2','LOD3') and p.suffix=='.glb'));total=0
  assert files and sorted(man)==files
  for f in files:
   with Image.open(d/f) as im:w,h=im.size
   total+=bytes_on_gpu(w,h,man[f]['format'],man[f]['mips'])
  for k in range(4): # pictures packed inside a mesh file count too, at full size unless textures.json says otherwise
   g=Glb(d/f'LOD{k}.glb')
   for i in g.j.get('images',[]):
    if 'uri' in i:assert i['uri'] in files;continue
    v=g.j['bufferViews'][i['bufferView']];o=v.get('byteOffset',0)
    with Image.open(io.BytesIO(g.bin[o:o+v['byteLength']])) as im:total+=bytes_on_gpu(*im.size,'RGBA8',True)
  R.append(('texture_memory',total,f"<= {b['texture_budget_bytes']} GPU bytes with mips",total<=b['texture_budget_bytes']))
 except Exception as e:R.append(('texture_memory','unreadable: '+type(e).__name__,'every other file in the folder listed in textures.json with a known format',False))
 return R
MB=200;MS=100
def godot_load(work):
 """Good set must stay under generous CPU time and memory limits; an oversized one must exceed the memory limit."""
 import make_performance as M
 script=next((p for p in (H/'lab_performance/load.gd',H.parent/'lab_performance/load.gd',H.parent/'lab/performance/load.gd') if p.is_file()),None)
 if script is None:return (False,'load.gd not found')
 work=pathlib.Path(work);proj=work/'proj';proj.mkdir(parents=True,exist_ok=True);(proj/'project.godot').write_text('config_version=5\n');(proj/'load.gd').write_bytes(script.read_bytes())
 M.main(work/'assets',0);good=work/'assets/lod_set';big=work/'oversized';M.lod_set(big,json.loads((work/'assets/performance.json').read_text())['lod_set'])
 for i in range(4):Image.new('RGBA',(4096,4096),(i*60,90,90,255)).save(big/f'huge{i}.png',compress_level=1)
 res={}
 for name,d in (('good',good),('oversized',big)):
  out=work/f'{name}.json';out.unlink(missing_ok=True);code,log=toolbox.sh(toolbox.find('godot'),'--headless','--path',proj,'-s','load.gd','--',d.resolve(),400,120,out.resolve())
  try:res[name]=json.loads(out.read_text())
  except Exception:return (False,f'{name}: no report (exit {code}) '+log[-200:])
  if res[name]['errors'] or res[name]['instances']!=400:return (False,f"{name}: load errors {res[name]['errors']}, {res[name]['instances']} instances")
 g,o=res['good'],res['oversized']
 ok=g['static_mb_added']<MB and g['frame_ms_p95']<MS and o['static_mb_added']>MB
 return (ok,f"headless, no GPU (CPU and memory only): 400 instances p95 {g['frame_ms_p95']:.1f} ms (<{MS}), +{g['static_mb_added']:.0f} MB (<{MB}); oversized +{o['static_mb_added']:.0f} MB (must exceed)")
GRADE=dict(lod_set=lod_set)
FAULTS=dict(lod_set={'lod1_barely_reduced':'triangle_budget','lod0_over_budget':'triangle_budget','last_lod_shrinks':'triangle_budget','unused_vertices':'vertex_budget','unlisted_texture':'texture_memory','texture_hidden_in_mesh':'texture_memory','too_many_bones':'bone_cap','five_influences':'bone_cap','fifth_bone_on_one_vertex':'bone_cap','one_draw_call_too_many':'draw_calls','left_uncompressed':'texture_memory','texture_too_large':'texture_memory','split_into_materials':'draw_calls'})
EXT=dict(lod_set='')
TIER_B=[dict(id='lod_set/godot_load_memory',needs='godot',run=godot_load)]
