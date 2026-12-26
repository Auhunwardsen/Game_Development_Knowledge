"""Grade an Unreal static mesh pack from its folder and the brief alone. Tier B runs Unreal automation tests and trusts only index.json."""
import json,os,pathlib,re,struct,sys,tempfile
import numpy as np
from PIL import Image
from glb import Glb,weld,volume,areas
import toolbox

CHECKS=['centimeter_scale','z_up_x_forward','name_prefixes','ucx_collision','lod_group','orm_packing','fbx_settings']
def read_fbx(p):
 """Unit, up axis and vertices from an ASCII or binary FBX. Vertices are None when they cannot be read simply."""
 b=pathlib.Path(p).read_bytes();o={}
 if b.startswith(b'Kaydara FBX Binary'):
  def value(name): # P record: name, type, label, flags as strings, then the value
   i=b.index(b'S'+struct.pack('<I',len(name))+name)+5+len(name)
   for _ in range(3):assert b[i:i+1]==b'S';i+=5+struct.unpack_from('<I',b,i+1)[0]
   return struct.unpack_from({b'I':'<i',b'D':'<d'}[b[i:i+1]],b,i+1)[0]
  return value(b'UnitScaleFactor'),value(b'UpAxis'),None
 s=b.decode();assert 'FBXVersion' in s,'not an FBX file';value=lambda n:float(re.search(r'P: "'+n+r'",[^\n]*,\s*([-\d.eE]+)\s*\n',s)[1])
 v=np.array(re.search(r'Vertices: \*\d+ \{\s*a: ([^}]*)\}',s)[1].split(','),float).reshape(-1,3);return value('UnitScaleFactor'),int(value('UpAxis')),v
def meshes(g):
 W=g.world();out={}
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n:continue
  V=[];F=[];o=0
  for p in g.j['meshes'][n['mesh']]['primitives']:
   v=g.acc(p['attributes']['POSITION']).astype(float)@W[i][:3,:3].T+W[i][:3,3];V.append(v);F.append(g.acc(p['indices']).reshape(-1,3).astype(int)+o);o+=len(v)
  out[n.get('name',str(i))]=(np.concatenate(V),np.concatenate(F))
 return out
def hull(v,f,pts):
 """(is a closed convex solid, mask of pts inside it with 1 cm slack)."""
 u,f=weld(v,f);f=f[areas(u,f)>1e-10];e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),1);_,c=np.unique(e,axis=0,return_counts=True)
 n=np.cross(u[f[:,1]]-u[f[:,0]],u[f[:,2]]-u[f[:,0]]);n/=np.linalg.norm(n,axis=1,keepdims=True);d=(n*u[f[:,0]]).sum(1)
 ok=bool((c==2).all()) and volume(u,f)>0 and float((u@n.T-d).max())<.001;return ok,(pts@n.T-d<=.01).all(1)
def ue_pack(path,b):
 try:return grade(pathlib.Path(path),b)
 except Exception as e:return [(n,f'unreadable: {type(e).__name__}','a readable pack',False) for n in CHECKS]
def grade(path,b):
 man=json.loads((path/'manifest.json').read_text(encoding='utf-8-sig'));C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)))
 A=next(a for a in man['assets'] if a['type']=='static_mesh');sm=A['name'];M=meshes(Glb(path/A['file']))
 lods=sorted((int(m[1]),n) for n in M for m in [re.fullmatch(re.escape(sm)+r'_LOD(\d+)',n)] if m);assert lods,'no LOD0';v=M[lods[0][1]][0];lo,hi=v.min(0),v.max(0)
 # glTF meters (x, y up, z front) stand for Unreal cm (Y, Z, X)
 size=(hi-lo)*100;want=np.array([b['width_cm'],b['height_cm'],b['front_cm']+b['back_cm']])
 r=float(np.sort(size)[-1]/np.sort(want)[-1]);err=float(np.abs(np.sort(size)/np.sort(want)-1).max())
 add('centimeter_scale',round(r,3),'glTF meters give the brief size in cm within 1%',err<.01)
 got=[hi[1]*100,-lo[1]*100,hi[2]*100,-lo[2]*100,(hi[0]-lo[0])*100];need=[b['height_cm'],0,b['front_cm'],b['back_cm'],b['width_cm']]
 # judged on proportions, so that a pure scale error fails only the scale check
 e=float(np.abs(np.array(got)/(r or 1)-need).max());add('z_up_x_forward',round(e,2),'height up, long nose forward, pivot on the floor, within 1 cm',e<1)
 files={p.name for p in path.iterdir() if p.suffix in ('.glb','.fbx','.png')};listed={a[k] for a in man['assets'] for k in ('file','fbx')}|{t['file'] for t in man['textures']}
 bad=[x['name'] for key,pre in (('textures','T_'),('materials','M_')) for x in man[key] if not x['name'].startswith(pre)]
 bad+=[a['name'] for a in man['assets'] if not a['name'].startswith(dict(static_mesh='SM_',skeletal_mesh='SK_')[a['type']])]
 bad+=[x['file'] for x in man['assets']+man['textures'] if pathlib.Path(x['file']).stem!=x['name']]+sorted(files^listed)
 bad+=[m['name'] for m in Glb(path/A['file']).j.get('materials',[]) if not m.get('name','').startswith('M_')]
 add('name_prefixes',len(bad),'SM_ SK_ T_ M_ prefixes, file stems match names, folder matches manifest',not bad)
 ucx=[n for n in M if re.fullmatch('UCX_'+re.escape(sm)+r'_\d\d',n)];inside=np.zeros(len(v),bool);convex=True
 for n in ucx:ok,mask=hull(*M[n],v);convex&=ok;inside|=mask
 stray=[n for n in M if n.startswith('UCX_') and n not in ucx]
 add('ucx_collision',len(ucx),f"1 to {b['max_hulls']} UCX_{sm}_NN hulls, closed, convex, all LOD0 points inside within 1 cm",1<=len(ucx)<=b['max_hulls'] and not stray and convex and inside.all())
 tri=[len(M[n][1]) for _,n in lods];fit=all(np.abs(M[n][0].min(0)-lo).max()<.05 and np.abs(M[n][0].max(0)-hi).max()<.05 for _,n in lods) if r<10 else True
 add('lod_group','/'.join(map(str,tri)),f"LOD0..{b['lods']-1}, each at most 75% of the triangles before it, same bounds",[i for i,_ in lods]==list(range(b['lods'])) and all(y<=.75*x for x,y in zip(tri,tri[1:])) and fit)
 T=next(t for t in man['textures'] if t['role']=='orm');im=Image.open(path/T['file']);im.load();a=np.asarray(im.convert('RGB'),float)/255;o,g,m=a[...,0],a[...,1],a[...,2]
 metal=m>.9;binary=float(((m<.1)|metal).mean());share=float(metal.mean());rough=metal.any() and (~metal).any() and abs(g[metal].mean()-b['metal_roughness'])<.05 and abs(g[~metal].mean()-b['paint_roughness'])<.05
 occ=.02<float((o<.6).mean())<.4 and float((o>.9).mean())>.5;linear=T['srgb'] is False and 'srgb' not in im.info and not str(path/T['file']).endswith('.jpg')
 add('orm_packing',round(share,3),'R occlusion, G roughness, B metal (0 or 1) as the brief, stored as linear data',occ and rough and binary>.95 and abs(share-b['metal_share'])<.05 and linear)
 try:unit,up,q=read_fbx(path/A['fbx']);d=(q.max(0)-q.min(0))*unit if q is not None else np.full(3,np.nan);same=np.abs(d/[b['front_cm']+b['back_cm'],b['width_cm'],b['height_cm']]-1).max()<.01
 except Exception as e:unit,up,same=f'unreadable: {type(e).__name__}',None,False
 add('fbx_settings',unit,'UnitScaleFactor 1 (centimeters), Z up, front/width/height match the brief in cm',unit==1 and up==2 and same);return C
GRADE=dict(ue_pack=ue_pack)
EXT=dict(ue_pack='')
FAULTS=dict(ue_pack={'numbers_in_centimeters':'centimeter_scale','exported_z_up':'z_up_x_forward','faces_backward':'z_up_x_forward','texture_without_prefix':'name_prefixes',
 'no_collision':'ucx_collision','collision_concave':'ucx_collision','collision_too_small':'ucx_collision','collision_wrong_name':'ucx_collision','lods_same_triangles':'lod_group','lod1_missing':'lod_group','red_blue_swapped':'orm_packing','png_marked_srgb':'orm_packing','fbx_unit_is_a_meter':'fbx_settings','fbx_numbers_in_meters':'fbx_settings','fbx_y_up':'fbx_settings'})

# ---- Tier B: Unreal automation. The exit code is never trusted; only a fresh index.json decides.
def read_report(folder):
 """(passed, detail) from <folder>/index.json. Anything missing or unreadable is a fail."""
 try:
  r=json.loads((pathlib.Path(folder)/'index.json').read_text(encoding='utf-8-sig'))
  n={k:r[k] for k in ('succeeded','succeededWithWarnings','failed','notRun','inProcess')};assert all(type(x) is int and x>=0 for x in n.values())
 except Exception as e:return False,f'no usable index.json ({type(e).__name__})'
 total=sum(n.values());ok=n['failed']==0 and n['notRun']==0 and n['inProcess']==0 and total>=1
 return ok,f'total {total} '+' '.join(f'{k} {x}' for k,x in n.items())
def self_test():
 base=dict(succeeded=2,succeededWithWarnings=0,failed=0,notRun=0,inProcess=0)
 cases=[('good',base,True),('warnings_only',dict(base,succeeded=0,succeededWithWarnings=1),True),('failed',dict(base,failed=1),False),('not_run',dict(base,notRun=1),False),('in_process',dict(base,inProcess=1),False),
  ('zero_tests',dict(base,succeeded=0),False),('missing',None,False),('damaged','{"succeeded": 2,',False),('no_counts',{'tests':[]},False),('not_an_object','[]',False)]
 wrong=[]
 with tempfile.TemporaryDirectory() as d:
  for name,body,want in cases:
   p=pathlib.Path(d)/name;p.mkdir()
   if body is not None:(p/'index.json').write_bytes(b'\xef\xbb\xbf'+(body if isinstance(body,str) else json.dumps(body)).encode())
   if read_report(p)[0]!=want:wrong.append(name)
 return wrong
def lab_project():
 h=pathlib.Path(__file__).resolve().parent
 for p in (os.environ.get('UE_PROJECT'),h/'lab_unreal/GdkLab.uproject',h.parent/'lab/unreal/GdkLab.uproject'):
  if p and pathlib.Path(p).is_file():return pathlib.Path(p)
def run_suite(exe,project,suite,work):
 out=pathlib.Path(tempfile.mkdtemp(prefix='report_',dir=work)) # always new and empty, so an old report can never pass
 toolbox.sh(exe,project,'-NullRHI','-nosplash','-unattended','-nop4',f'-ReportExportPath={out}',f'-ExecCmds=Automation RunTests {suite}; Quit')
 return read_report(out)
def automation(work):
 wrong=self_test()
 if wrong:return False,f'report reader self-test failed: {wrong}'
 project=lab_project()
 if not project:return 'SKIPPED','an Unreal lab project (UE_PROJECT)'
 exe=toolbox.find('UnrealEditor-Cmd');good,d=run_suite(exe,project,'GdkLab.Pass',work);bad,d2=run_suite(exe,project,'GdkLab.MustFail',work)
 # the must-fail suite has to produce a report that counts a failure, not merely no report
 rejected=not bad and re.search(r' failed [1-9]',d2) is not None
 return good and rejected,f'pass suite: {d}; must-fail suite rejected: {rejected}'
FBX=r"""
import bpy,sys
glb,out,up=sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=glb)
bpy.ops.export_scene.fbx(filepath=out,axis_up=up,axis_forward='X' if up=='Z' else '-Z',apply_unit_scale=True)
"""
def blender_fbx(work):
 """Blender writes a real binary FBX; our reader must see centimeters and Z up, and must notice a Y-up export."""
 import make_unreal as M
 w=pathlib.Path(work);M.main(w,1,only=None);(w/'fbx.py').write_text(FBX);exe=toolbox.find('blender');glb=next((w/'ue_pack').glob('SM_*.glb'));r={}
 for up in 'ZY':
  a=[w/'fbx.py',glb,w/f'{up}.fbx',up];a=a if 'python' in pathlib.Path(exe).name else ['-b','--factory-startup','--python',a[0],'--',*a[1:]];_,o=toolbox.sh(exe,*a)
  if not (w/f'{up}.fbx').exists():return False,o[-200:]
  r[up]=read_fbx(w/f'{up}.fbx')[:2]
 return r['Z']==(1.0,2) and r['Y'][1]==1,f"Z-up export reads as unit {r['Z'][0]}, axis {r['Z'][1]}; Y-up export reads as axis {r['Y'][1]}"
TIER_B=[dict(id='ue_pack/blender_fbx',needs='blender',run=blender_fbx),dict(id='ue_pack/automation',needs='UnrealEditor-Cmd',run=automation)]
if __name__=='__main__':w=self_test();print('read_report self-test:','FAIL '+str(w) if w else 'PASS');sys.exit(bool(w))
