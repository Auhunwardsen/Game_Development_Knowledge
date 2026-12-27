"""Grade an Unreal static mesh pack from its folder and the brief alone. Tier B runs Unreal automation tests and trusts only index.json."""
import json,os,pathlib,re,shutil,struct,sys,tempfile,zlib
import numpy as np
from PIL import Image
from glb import Glb,weld,volume,areas
import toolbox

CHECKS=['centimeter_scale','z_up_x_forward','name_prefixes','ucx_collision','lod_group','orm_packing','fbx_settings']
def fbx_nodes(b):
 """Binary FBX as nested (name, properties, children)."""
 wide=struct.unpack_from('<I',b,23)[0]>=7500;H='<3Q' if wide else '<3I';n=struct.calcsize(H)
 def prop(o):
  t=b[o:o+1];o+=1
  if t in b'SR':k=struct.unpack_from('<I',b,o)[0];v=b[o+4:o+4+k];return v,o+4+k
  if t in b'fdlib':
   c,enc,k=struct.unpack_from('<3I',b,o);d=b[o+12:o+12+k];d=zlib.decompress(d) if enc else d;return np.frombuffer(d,{b'f':'<f4',b'd':'<f8',b'l':'<i8',b'i':'<i4',b'b':'?'}[t],c),o+12+k
  f={b'Y':'<h',b'C':'<?',b'I':'<i',b'F':'<f',b'D':'<d',b'L':'<q'}[t];return struct.unpack_from(f,b,o)[0],o+struct.calcsize(f)
 def nodes(o,stop):
  out=[]
  while o<stop:
   end,k,_=struct.unpack_from(H,b,o)
   if end==0:break
   m=b[o+n];name=b[o+n+1:o+n+1+m].decode();o+=n+1+m;P=[]
   for _ in range(k):v,o=prop(o);P.append(v)
   out.append((name,P,nodes(o,end)));o=end
  return out
 return nodes(27,len(b))
def read_fbx(p):
 """Unit, up axis, and the points of every visible mesh (not UCX_) after its model transform, from an ASCII or binary FBX."""
 b=pathlib.Path(p).read_bytes()
 if b.startswith(b'Kaydara FBX Binary'):
  N=fbx_nodes(b);kid=lambda L,n:next(c for c in L if c[0]==n);props=lambda c:{q[1][0]:q[1][4:] for q in kid(c,'Properties70')[2] if q[0]=='P'};G=props(kid(N,'GlobalSettings')[2]);O=kid(N,'Objects')[2]
  geo={x[1][0]:kid(x[2],'Vertices')[1][0].reshape(-1,3) for x in O if x[0]=='Geometry' and any(c[0]=='Vertices' for c in x[2])};mod={x[1][0]:x for x in O if x[0]=='Model'};V=[]
  for c in kid(N,'Connections')[2]:
   if c[1][1] in geo and c[1][2] in mod:
    m=mod[c[1][2]]
    if m[1][1].startswith(b'UCX_'):continue
    q=props(m[2]);s,t=np.array(q.get(b'Lcl Scaling',[1,1,1]),float),np.array(q.get(b'Lcl Translation',[0,0,0]),float);M=np.eye(3)
    for ax,a in enumerate(np.radians(q.get(b'Lcl Rotation',[0,0,0]))):i,j=[(1,2),(2,0),(0,1)][ax];R=np.eye(3);R[i,i]=R[j,j]=np.cos(a);R[j,i]=np.sin(a);R[i,j]=-np.sin(a);M=R@M
    V.append(geo[c[1][1]]*s@M.T+t)
  return G[b'UnitScaleFactor'][0],G[b'UpAxis'][0],np.concatenate(V)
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
 man=json.loads((path/'manifest.json').read_text(encoding='utf-8-sig'));C=[];add=lambda n,v,l,k,*x:C.append((n,v,l,bool(k),*x))
 A=next(a for a in man['assets'] if a['type']=='static_mesh');sm=A['name'];M=meshes(Glb(path/A['file']))
 lods=sorted((int(m[1]),n) for n in M for m in [re.fullmatch(re.escape(sm)+r'_LOD(\d+)',n)] if m);assert lods,'no LOD0';v=M[lods[0][1]][0];lo,hi=v.min(0),v.max(0)
 # glTF meters (x, y up, z front) stand for Unreal cm (Y, Z, X)
 size=(hi-lo)*100;want=np.array([b['width_cm'],b['height_cm'],b['front_cm']+b['back_cm']])
 r=float(np.sort(size)[-1]/np.sort(want)[-1]);err=float(np.abs(np.sort(size)/np.sort(want)-1).max())
 add('centimeter_scale',round(r,3),'glTF meters give the brief size in cm within 1%',err<.01)
 got=[hi[1]*100,-lo[1]*100,hi[2]*100,-lo[2]*100,(hi[0]-lo[0])*100];need=[b['height_cm'],0,b['front_cm'],b['back_cm'],b['width_cm']]
 # judged on proportions, so that a pure scale error fails only the scale check
 e=float(np.abs(np.array(got)/(r or 1)-need).max());add('z_up_x_forward',round(e,2),'height up, long nose forward, pivot on the floor, within 1 cm',e<1)
 extra=sorted({a['name'] for a in man['assets']}^{'SM_'+b['asset']}) # every mesh in the pack must be the one that is graded
 files={p.name for p in path.iterdir() if p.name!='manifest.json'};listed={a[k] for a in man['assets'] for k in ('file','fbx')}|{t['file'] for t in man['textures']}
 bad=extra+['pictures inside '+a['file'] for a in man['assets'] if a['name'] not in extra and Glb(path/a['file']).j.get('images')]+[x['name'] for key,pre in (('textures','T_'),('materials','M_')) for x in man[key] if not x['name'].startswith(pre)]
 bad+=[a['name'] for a in man['assets'] if not a['name'].startswith(dict(static_mesh='SM_',skeletal_mesh='SK_')[a['type']])]
 bad+=[f for x in man['assets']+man['textures'] for f in (x['file'],x.get('fbx',x['file'])) if pathlib.Path(f).stem!=x['name']]+sorted(files^listed)
 bad+=[m['name'] for m in Glb(path/A['file']).j.get('materials',[]) if not m.get('name','').startswith('M_')]
 add('name_prefixes',len(bad),'SM_ SK_ T_ M_ prefixes, file stems match names, folder matches manifest',not bad)
 ucx=[n for n in M if re.fullmatch('UCX_'+re.escape(sm)+r'_\d\d',n)];inside=np.zeros(len(v),bool);convex=True
 for n in ucx:ok,mask=hull(*M[n],v);convex&=ok and (M[n][0]>=lo-.02*max(r,1)).all() and (M[n][0]<=hi+.02*max(r,1)).all();inside|=mask
 stray=[n for n in M if n.startswith('UCX_') and n not in ucx]
 add('ucx_collision',len(ucx),f"1 to {b['max_hulls']} UCX_{sm}_NN hulls, closed, convex, all LOD0 points inside within 1 cm, none reaching over 2 cm past the mesh",1<=len(ucx)<=b['max_hulls'] and not stray and convex and inside.all())
 tri=[len(M[n][1]) for _,n in lods];fit=all(np.abs(M[n][0].min(0)-lo).max()<.05 and np.abs(M[n][0].max(0)-hi).max()<.05 for _,n in lods) if r<10 else True
 add('lod_group','/'.join(map(str,tri)),f"LOD0..{b['lods']-1}, each at most 75% of the triangles before it, same bounds",[i for i,_ in lods]==list(range(b['lods'])) and all(y<=.75*x for x,y in zip(tri,tri[1:])) and fit)
 T=next(t for t in man['textures'] if t['role']=='orm');im=Image.open(path/T['file']);im.load();a=np.asarray(im.convert('RGB'),float)/255;o,g,m=a[...,0],a[...,1],a[...,2]
 metal=m>.9;binary=float(((m<.1)|metal).mean());share=float(metal.mean());rough=metal.any() and (~metal).any() and abs(g[metal].mean()-b['metal_roughness'])<.05 and abs(g[~metal].mean()-b['paint_roughness'])<.05
 occ=.02<float((o<.6).mean())<.4 and float((o>.9).mean())>.5;linear=im.size==(b['texture_size'],)*2 and T['srgb'] is False and 'srgb' not in im.info and not str(path/T['file']).endswith('.jpg')
 add('orm_packing',round(share,3),'R occlusion, G roughness, B metal (0 or 1) as the brief, stored as linear data',occ and rough and binary>.95 and abs(share-b['metal_share'])<.05 and linear,not linear) # last: is it the color space that failed
 try:unit,up,q=read_fbx(path/A['fbx']);d=(q.max(0)-q.min(0))*unit;same=np.abs(d/[b['front_cm']+b['back_cm'],b['width_cm'],b['height_cm']]-1).max()<.01
 except Exception as e:unit,up,same=f'unreadable: {type(e).__name__}',None,False
 add('fbx_settings',unit,'UnitScaleFactor 1 (centimeters), Z up, front/width/height match the brief in cm',abs(unit-1)<1e-6 and up==2 and same);return C
GRADE=dict(ue_pack=ue_pack)
EXT=dict(ue_pack='')
FAULTS=dict(ue_pack={'numbers_in_centimeters':'centimeter_scale','exported_z_up':'z_up_x_forward','faces_backward':'z_up_x_forward','texture_without_prefix':'name_prefixes',
 'no_collision':'ucx_collision','collision_concave':'ucx_collision','collision_too_small':'ucx_collision','collision_too_big':'ucx_collision','extra_mesh_not_graded':'name_prefixes','texture_wrong_size':'orm_packing','collision_wrong_name':'ucx_collision','lods_same_triangles':'lod_group','lod1_missing':'lod_group','red_blue_swapped':'orm_packing','png_marked_srgb':'orm_packing','fbx_unit_is_a_meter':'fbx_settings','fbx_numbers_in_meters':'fbx_settings','fbx_y_up':'fbx_settings'})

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
def split(folder,suites):
 """{suite: (passed, detail)} from the one report of a run that asked for several suites. The counts of the report must agree with its list of tests, and a test outside the suites is an error."""
 _,d=read_report(folder)
 try:
  r=json.loads((pathlib.Path(folder)/'index.json').read_text(encoding='utf-8-sig'));L=[(t['fullTestPath'],t['state']) for t in r['tests']];total=sum(r[k] for k in ('succeeded','succeededWithWarnings','failed','notRun','inProcess'));own=lambda n:[s for s in suites if n==s or n.startswith(s+'.')]
  assert len(L)==total and all(len(own(n))==1 for n,_ in L) and sum(s=='Success' for _,s in L)==r['succeeded']+r['succeededWithWarnings'] and sum(s=='Fail' for _,s in L)==r['failed']
 except Exception as e:return {s:(False,f'no usable list of tests ({type(e).__name__}; {d})') for s in suites}
 o={}
 for s in suites:S=[x for n,x in L if own(n)==[s]];o[s]=(bool(S) and all(x=='Success' for x in S),f"total {len(S)} succeeded {S.count('Success')} failed {S.count('Fail')} other {len(S)-S.count('Success')-S.count('Fail')}")
 return o
def run_suites(exe,project,suites,work):
 """All suites in one start of the engine: Automation RunTests takes several names joined by +."""
 out=pathlib.Path(tempfile.mkdtemp(prefix='report_',dir=work))
 toolbox.sh(exe,project,'-NullRHI','-nosplash','-unattended','-nop4',f'-ReportExportPath={out}',f"-ExecCmds=Automation RunTests {'+'.join(suites)}; Quit")
 return split(out,suites)
def automation(work):
 wrong=self_test()
 if wrong:return False,f'report reader self-test failed: {wrong}'
 project=lab_project()
 if not project:return 'SKIPPED','an Unreal lab project (UE_PROJECT)'
 exe=toolbox.find('UnrealEditor-Cmd');R=run_suites(exe,project,('GdkLab.Pass','GdkLab.MustFail'),work);(good,d),(bad,d2)=R['GdkLab.Pass'],R['GdkLab.MustFail']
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
  p=w/f'pack{up}';shutil.copytree(w/'ue_pack',p);(w/f'{up}.fbx').replace(next(p.glob('SM_*.fbx')));r[up]={c[0]:c for c in ue_pack(p,json.loads((w/'unreal.json').read_text())['ue_pack'])}['fbx_settings']
 return r['Z'][3] and not r['Y'][3],f"real Z-up export passes {r['Z'][3]} (unit {r['Z'][1]}); real Y-up export rejected {not r['Y'][3]}"
TIER_B=[dict(id='ue_pack/blender_fbx',needs='blender',run=blender_fbx),dict(id='ue_pack/automation',needs='UnrealEditor-Cmd',run=automation)]
if __name__=='__main__':w=self_test();print('read_report self-test:','FAIL '+str(w) if w else 'PASS');sys.exit(bool(w))
