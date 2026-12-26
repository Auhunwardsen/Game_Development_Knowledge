"""Draw the LOD set exam and its broken twins. Usage: make_performance.py OUT SEED"""
import io,json,math,pathlib,shutil,struct,sys
import numpy as np
from PIL import Image
def glb(path,prims,joints,height,picture=None):
 """Minimal skinned GLB: a joint chain along Y and one mesh with the given primitives."""
 blob=bytearray();views=[];acc=[]
 def add(a,typ,ct,target=None,mm=False):
  blob.extend(b'\0'*(-len(blob)%4));views.append(dict(buffer=0,byteOffset=len(blob),byteLength=a.nbytes,**({'target':target} if target else {})));blob.extend(a.tobytes())
  d=dict(bufferView=len(views)-1,componentType=ct,count=len(a),type=typ)
  if mm:d.update(min=a.min(0).tolist(),max=a.max(0).tolist())
  acc.append(d);return len(acc)-1
 P=[]
 for k,p in enumerate(prims):
  at=dict(POSITION=add(p['v'].astype('<f4'),'VEC3',5126,34962,True),NORMAL=add(p['n'].astype('<f4'),'VEC3',5126,34962),TEXCOORD_0=add(p['uv'].astype('<f4'),'VEC2',5126,34962))
  for s,(j,w) in enumerate(p['skin']):at[f'JOINTS_{s}']=add(j.astype('<u1'),'VEC4',5121,34962);at[f'WEIGHTS_{s}']=add(w.astype('<f4'),'VEC4',5126,34962)
  P.append(dict(attributes=at,indices=add(p['f'].ravel().astype('<u4'),'SCALAR',5125,34963),material=k))
 step=height/joints;ibm=np.tile(np.eye(4,dtype='<f4'),(joints,1,1));ibm[:,3,1]=-step*np.arange(joints)
 nodes=[dict(name='mesh',mesh=0,skin=0)]+[dict(name=f'j{i}',translation=[0,step if i else 0,0],**({'children':[i+2]} if i+1<joints else {})) for i in range(joints)]
 j=dict(asset=dict(version='2.0'),scene=0,scenes=[dict(nodes=[0,1])],nodes=nodes,meshes=[dict(primitives=P)],materials=[dict(name=f'm{k}',pbrMetallicRoughness=dict(metallicFactor=0)) for k in range(len(prims))],
  skins=[dict(joints=list(range(1,joints+1)),inverseBindMatrices=add(ibm.reshape(joints,16),'MAT4',5126))],accessors=acc,bufferViews=views,buffers=[dict(byteLength=len(blob))])
 if picture:
  blob.extend(b'\0'*(-len(blob)%4));views.append(dict(buffer=0,byteOffset=len(blob),byteLength=len(picture)));blob.extend(picture);j['images']=[dict(bufferView=len(views)-1,mimeType='image/png')];j['buffers']=[dict(byteLength=len(blob))]
 js=json.dumps(j,separators=(',',':')).encode();js+=b' '*(-len(js)%4);blob.extend(b'\0'*(-len(blob)%4))
 pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(blob))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(blob),0x004E4942)+bytes(blob))
def tube(sides,rings,radius,height,joints,parts=1,five=False,only=None):
 """A skinned column; side counts are multiples of 4 so every LOD keeps the same bounds."""
 a=np.arange(sides+1)*2*math.pi/sides;y=np.linspace(0,height,rings+1);A,Y=np.meshgrid(a,y);R=radius*(1-.25*Y/height)
 v=np.stack([R*np.cos(A),Y,R*np.sin(A)],2).reshape(-1,3);n=np.stack([np.cos(A),np.zeros_like(A),np.sin(A)],2).reshape(-1,3);uv=np.stack([A/(2*math.pi),1-Y/height],2).reshape(-1,2)
 i=np.arange((rings+1)*(sides+1)).reshape(rings+1,sides+1);p,q,r,s=i[:-1,:-1].ravel(),i[1:,:-1].ravel(),i[1:,1:].ravel(),i[:-1,1:].ravel();f=np.concatenate([np.c_[p,q,r],np.c_[p,r,s]])
 t=np.clip(v[:,1]/height*joints-.5,0,joints-1);lo=np.floor(t).astype(int);hi=np.minimum(lo+1,joints-1);u=t-lo;J=np.zeros((len(v),4),int);W=np.zeros((len(v),4));J[:,0]=lo;J[:,1]=np.where(u>0,hi,0);W[:,0]=1-u;W[:,1]=u;skin=[(J,W)]
 if five:
  W=W*.6;W[:,2]=W[:,3]=.1;J[:,2]=(lo+2)%joints;J[:,3]=(lo+3)%joints;J2=np.zeros_like(J);W2=np.zeros_like(W);J2[:,0]=(lo+4)%joints;W2[:,0]=.2;skin=[(J,W),(J2,W2)]
  if only is not None:k=np.arange(len(v))!=np.flatnonzero((u>.2)&(u<.8))[only%int(((u>.2)&(u<.8)).sum())];K=np.zeros_like(J);Q=np.zeros_like(W);K[:,0]=lo;K[:,1]=np.where(u>0,hi,0);Q[:,0]=1-u;Q[:,1]=u;J[k]=K[k];W[k]=Q[k];J2[k]=0;W2[k]=0
 out=[]
 for c in np.array_split(f,parts):
  used,inv=np.unique(c,return_inverse=True);out.append(dict(v=v[used],n=n[used],uv=uv[used],skin=[(x[used],w[used]) for x,w in skin],f=inv.reshape(-1,3)))
 return out
LEVELS=[(64,48),(48,28),(32,18),(24,10)]
def brief(r):
 sc=float(r.uniform(.85,1.0));L=[(a,max(4,int(round(b*sc)))) for a,b in LEVELS];J=int(r.integers(16,33))
 tris=[2*a*b for a,b in L];size=int(r.choice([512,1024]))
 # base and normal maps at 1 byte per pixel (BC7, BC5) with mips, plus 30% headroom
 return dict(folder='LOD0.glb .. LOD3.glb (glTF, meters, one skinned mesh), base and normal PNG textures, textures.json {file:{format,mips}}',
  triangle_ceiling=[int(t*1.15) for t in tris],vertex_ceiling=[int((a+1)*(c+1)*1.2) for a,c in L],lod_ratio_max=.6,bounds_tolerance=.05,bone_cap=J,max_influences=4,texture_budget_bytes=int(2*size*size*4/3*1.3),draw_call_cap=2,material_cap=2,
  texture_size=size,radius=round(float(r.uniform(.25,.45)),3),height=round(float(r.uniform(1.5,2.2)),3),sides_rings=L)
def textures(d,size,F=None):
 g=np.linspace(0,255,size).astype(np.uint8);base=np.dstack([np.tile(g,(size,1)),np.tile(g[:,None],(1,size)),np.full((size,size),128,np.uint8)])
 big=size*4 if F=='texture_too_large' else size
 Image.fromarray(base).resize((big,big),Image.NEAREST).save(d/'base.png',compress_level=1);Image.new('RGB',(size,size),(128,128,255)).save(d/'normal.png',compress_level=1)
 (d/'textures.json').write_text(json.dumps({'base.png':dict(format='RGBA8' if F=='left_uncompressed' else 'BC7',mips=True),'normal.png':dict(format='RGBA8' if F=='left_uncompressed' else 'BC5',mips=True)})+'\n')
def lod_set(d,b,F=None):
 shutil.rmtree(d,ignore_errors=True);d.mkdir(parents=True)
 J=b['bone_cap']
 for k,(sides,rings) in enumerate(b['sides_rings']):
  parts=1;joints=J;five=False;rad=b['radius']
  if F=='lod1_barely_reduced' and k==1:sides,rings=b['sides_rings'][0];rings-=2
  if F=='lod0_over_budget' and k==0:rings=int(rings*1.4)
  if F=='last_lod_shrinks' and k==3:rad*=.8
  if F=='too_many_bones' and k==0:joints=J+8
  if F in ('five_influences','fifth_bone_on_one_vertex') and k==0:five=True
  if F=='split_into_materials' and k==0:parts=6
  if F=='one_draw_call_too_many' and k==3:parts=b['draw_call_cap']+1
  P=tube(sides,rings,rad,b['height'],joints,parts,five,99 if F=='fifth_bone_on_one_vertex' else None)
  if F=='unused_vertices':P=[dict(p,v=np.repeat(p['v'],4,0),n=np.repeat(p['n'],4,0),uv=np.repeat(p['uv'],4,0),skin=[(np.repeat(x,4,0),np.repeat(w,4,0)) for x,w in p['skin']],f=p['f']*4) for p in P]
  pic=None
  if F=='texture_hidden_in_mesh' and k==0:o=io.BytesIO();Image.new('RGB',(4096,4096)).save(o,'PNG');pic=o.getvalue()
  glb(d/f'LOD{k}.glb',P,joints,b['height'],pic)
 textures(d,b['texture_size'],F)
 if F=='unlisted_texture':Image.new('RGB',(4096,4096)).save(d/'extra.jpg')
FAULTS=('fifth_bone_on_one_vertex','one_draw_call_too_many','texture_hidden_in_mesh','unused_vertices','unlisted_texture','lod1_barely_reduced','lod0_over_budget','last_lod_shrinks','too_many_bones','five_influences','left_uncompressed','texture_too_large','split_into_materials')
def main(out,seed):
 d=pathlib.Path(out);d.mkdir(parents=True,exist_ok=True);b=brief(np.random.default_rng(seed))
 (d/'performance.json').write_text(json.dumps(dict(lod_set=b))+'\n');lod_set(d/'lod_set',b)
 for F in FAULTS:lod_set(d/f'lod_set--{F}',b,F)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
