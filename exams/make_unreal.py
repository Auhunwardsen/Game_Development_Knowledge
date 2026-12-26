"""Unreal static mesh pack (folder: manifest.json, SM_*.glb, T_*.png) with broken twins. Usage: make_unreal.py OUT SEED
The mesh is stored as glTF (meters, Y up, front +Z). On import that stands for Unreal centimeters, Z up, front +X."""
import json,pathlib,sys
import numpy as np
from PIL import Image,PngImagePlugin
from make_interchange import write_glb,normals

def box(lo,hi,n=1,inward=False):
 """Closed box with n by n quads per side."""
 V=[];F=[]
 for ax in range(3):
  u,v=(ax+1)%3,(ax+2)%3
  for side in (0,1):
   o=len(V)
   for i in range(n+1):
    for j in range(n+1):
     p=[0.,0.,0.];p[ax]=hi[ax] if side else lo[ax];p[u]=lo[u]+(hi[u]-lo[u])*i/n;p[v]=lo[v]+(hi[v]-lo[v])*j/n;V.append(p)
   for i in range(n):
    for j in range(n):
     a=o+i*(n+1)+j;b,c,d=a+n+1,a+n+2,a+1;q=[(a,b,c),(a,c,d)];F+=q if side else [t[::-1] for t in q]
 return np.array(V,float),np.array(F)

def parts(b):
 """Body and nose boxes in glTF meters: x right, y up, z front."""
 w,h,fr,bk=(b[k]/100 for k in ('width_cm','height_cm','front_cm','back_cm'));mid=fr*.5
 return [((-w/2,0,-bk),(w/2,h,mid)),((-w/4,h*.25,mid),(w/4,h*.6,fr))]

def turn(v,F):
 if F=='numbers_in_centimeters':return v*100
 if F=='exported_z_up':return np.c_[v[:,0],-v[:,2],v[:,1]]
 if F=='faces_backward':return v*[-1,1,-1]
 return v

def write_fbx(path,v,f,name,F=None):
 """A small ASCII FBX 7.4 file: centimeters, Z up, X forward. glTF (x left, y up, z front) becomes (front, left, up)."""
 k=1 if F=='fbx_numbers_in_meters' else 100;v=v[:,[2,0,1]]*k;I=[i if j<2 else -i-1 for t in f.tolist() for j,i in enumerate(t)];S=lambda n,t,x:f'\t\tP: "{n}", "{t}", "{"Integer" if t=="int" else "Number"}", "",{x}\n'
 up=1 if F=='fbx_y_up' else 2
 pathlib.Path(path).write_text('; FBX 7.4.0 project file\nFBXHeaderExtension:  {\n\tFBXVersion: 7400\n}\nGlobalSettings:  {\n\tVersion: 1000\n\tProperties70:  {\n'+S('UpAxis','int',up)+S('UpAxisSign','int',1)+S('FrontAxis','int',0)+S('FrontAxisSign','int',1)+S('CoordAxis','int',1)+S('CoordAxisSign','int',1)
  +S('UnitScaleFactor','double',100 if F=='fbx_unit_is_a_meter' else 1)+'\t}\n}\nObjects:  {\n\tGeometry: 1, "Geometry::'+name+'", "Mesh" {\n\t\tVertices: *'+str(v.size)+' {\n\t\t\ta: '+','.join(f'{x:.6g}' for x in v.ravel())+'\n\t\t}\n\t\tPolygonVertexIndex: *'+str(len(I))+' {\n\t\t\ta: '+','.join(map(str,I))+'\n\t\t}\n\t}\n\tModel: 2, "Model::'+name+'", "Mesh" {\n\t}\n}\nConnections:  {\n\tC: "OO",1,2\n\tC: "OO",2,0\n}\n')
def ue_pack(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);name=b['asset'];sm='SM_'+name;P=parts(b);nodes=[]
 def prim(v,f,uv=True):
  v=turn(v,F);return dict(v=v,f=f,n=normals(v,f),uv=np.c_[v[:,0]-v[:,0].min(),v[:,1]-v[:,1].min()]/max(np.ptp(v,axis=0).max(),1e-6) if uv else None,material=0)
 divs=[8,4,2][:b['lods']]
 if F=='lods_same_triangles':divs=[8,8,8]
 for i,n in enumerate(divs):
  if F=='lod1_missing' and i==1:continue
  prims=[prim(*box(lo,hi,n)) for lo,hi in P];nodes.append((f'{sm}_LOD{i}',prims))
 for i,(lo,hi) in enumerate(P):
  if F=='no_collision':break
  v,f=box(lo,hi)
  if F=='collision_too_small' and i==0:c=(np.array(lo)+hi)/2;v=c+(v-c)*.7
  if F=='collision_too_big':c=(np.array(lo)+hi)/2;v=c+(v-c)*20
  if F=='collision_concave' and i==0:
   v,f=box(lo,hi,2);c=(np.array(lo)+hi)/2;top=np.argmin(np.linalg.norm(v-[c[0],hi[1],c[2]],axis=1));dent=np.all(np.abs(v-v[top])<1e-9,axis=1);v[dent,1]-=(hi[1]-lo[1])*.3
  nm=f'UCX_{name if F=="collision_wrong_name" else sm}_{i:02d}';nodes.append((nm,[prim(v,f,False)]))
 V,I=[],[];o=0
 for lo,hi in P:v,f=box(lo,hi);V.append(v);I.append(f+o);o+=len(v)
 write_fbx(path/(sm+'.fbx'),np.concatenate(V),np.concatenate(I),sm,F)
 mesh=sm+'.glb';write_glb(path/mesh,nodes,['M_'+name])
 # ORM: left part painted (metal 0), right part bare metal (metal 1); grooves every quarter darken occlusion
 n=b['texture_size'];m=int(round(n*b['metal_share']));metal=np.zeros((n,n));metal[:,n-m:]=1
 rough=np.where(metal>0,b['metal_roughness'],b['paint_roughness']);ao=np.ones((n,n));ao[(np.arange(n)%(n//4))<n//32,:]=.35
 orm=np.round(np.dstack([ao,rough,metal])*255).astype(np.uint8)
 if F=='red_blue_swapped':orm=orm[...,::-1].copy()
 tex=('' if F=='texture_without_prefix' else 'T_')+name+'_ORM';meta=PngImagePlugin.PngInfo()
 if F=='png_marked_srgb':meta.add(b'sRGB',b'\0')
 if F=='texture_wrong_size':orm=orm[:73,:100].copy()
 Image.fromarray(orm,'RGB').save(path/(tex+'.png'),pnginfo=meta)
 man=dict(engine='unreal',assets=[dict(name=sm,type='static_mesh',file=mesh,fbx=sm+'.fbx')],materials=[dict(name='M_'+name)],textures=[dict(name=tex,file=tex+'.png',role='orm',srgb=False)])
 if F=='extra_mesh_not_graded':
  man['assets'].append(dict(name='SM_Extra',type='static_mesh',file='SM_Extra.glb',fbx='SM_Extra.fbx'))
  for x in ('glb','fbx'):(path/f'SM_Extra.{x}').write_bytes(b'junk')
 (path/'manifest.json').write_text(json.dumps(man,indent=1))

MAKE=dict(ue_pack=ue_pack)
def briefs(seed):
 r=np.random.default_rng([seed,13]);i=lambda a,b:int(r.integers(a,b+1))
 back=i(30,50)
 return dict(ue_pack=dict(asset=str(r.choice(['Crate','Console','Pump','Locker','Terminal'])),width_cm=i(60,120),height_cm=i(80,160),front_cm=back+i(20,40),back_cm=back,lods=3,max_hulls=int(r.integers(2,5)),
  texture_size=128,metal_share=round(float(r.uniform(.2,.45)),3),paint_roughness=round(float(r.uniform(.55,.8)),2),metal_roughness=round(float(r.uniform(.2,.4)),2)))
def main(O,seed,only=None):
 import grade_unreal as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'unreal.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,14]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
