"""Unity-ready mesh pack (folder: SM_X.glb, T_X_ORM.png, T_X_MaskMap.png, import.json) with two broken twins. Usage: make_unity.py OUT SEED
The mesh is glTF: meters, Y up, right-handed. Unity is Y up and left-handed, so its importer has to convert the model; that step is not tested here."""
import hashlib,json,pathlib,struct,sys
import numpy as np
from PIL import Image
from make_interchange import write_glb,normals
from make_unreal import box

def edit_nodes(path,f):
 """Change the node list of a finished .glb in place."""
 b=pathlib.Path(path).read_bytes();k=struct.unpack_from('<I',b,12)[0];j=json.loads(b[20:20+k]);f(j['nodes']);d=json.dumps(j,separators=(',',':')).encode();d+=b' '*(-len(d)%4);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,len(b)-k+len(d))+struct.pack('<II',len(d),0x4E4F534A)+d+b[20+k:])
def mask_map(orm,detail):
 """ORM (R occlusion, G roughness, B metal) to the HDRP mask map (R metal, G occlusion, B detail, A smoothness)."""
 return np.dstack([orm[...,2],orm[...,0],np.full(orm.shape[:2],detail,np.uint8),255-orm[...,1]]).astype(np.uint8)
def digest(orm):return hashlib.sha256(np.asarray(orm,np.uint8).tobytes()).hexdigest()
def orm_picture(b):
 """Bare metal on the right, paint on the left, dark grooves, and roughness that varies a little."""
 n=b['texture_px'];r=np.random.default_rng([b['texture_seed'],62]);m=np.zeros((n,n));m[:,n-round(n*b['metal_share']):]=1;ao=np.ones((n,n));ao[np.arange(n)%(n//4)<n//16]=.3
 rough=np.where(m>0,b['metal_roughness'],b['paint_roughness'])+r.normal(0,.02,(n,n));return np.round(np.clip(np.dstack([ao,rough,m]),0,1)*255).astype(np.uint8)
def unity_pack(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);n=b['asset'];w,h,d=b['size_m'];k=100 if F=='root_scale_left_at_0_01' else 1;P=[]
 for lo,hi in (((-w/2,0,-d/2),(w/2,h*.6,d/2)),((-w/4,h*.6,-d/4),(w/4,h,d/4))):v,f=box(lo,hi);P.append(dict(v=v*k,f=f,n=normals(v,f),uv=np.c_[v[:,0]-v[:,0].min(),v[:,1]-v[:,1].min()]/max(w,h),material=0))
 glb=path/f'SM_{n}.glb';write_glb(glb,[('SM_'+n,P)],['M_'+n])
 if k!=1:edit_nodes(glb,lambda N:N[0].update(scale=[.01]*3)) # the world size stays right, so only the scale itself gives it away
 orm=orm_picture(b);m=mask_map(orm,b['detail'])
 if F=='roughness_left_in_alpha':m[...,3]=orm[...,1]
 Image.fromarray(orm).save(path/f'T_{n}_ORM.png');Image.fromarray(m).save(path/f'T_{n}_MaskMap.png');(path/'import.json').write_text(json.dumps(dict(mask=dict(file=f'T_{n}_MaskMap.png',srgb=False,type='Default'))))

MAKE=dict(unity_pack=unity_pack)
def briefs(seed):
 r=np.random.default_rng([seed,61]);u=lambda a,b:round(float(r.uniform(a,b)),3)
 b=dict(asset=str(r.choice(['Crate','Console','Pump','Locker','Terminal'])),size_m=[u(.6,1.2),u(.8,1.6),u(.4,.9)],detail=int(r.integers(60,200)),texture_px=128,texture_seed=int(r.integers(10**6)),metal_share=u(.2,.45),paint_roughness=u(.6,.8),metal_roughness=u(.2,.35))
 return dict(unity_pack=dict(b,orm_sha256=digest(orm_picture(b))))
def main(O,seed,only=None):
 import grade_unity as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'unity.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,63]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
