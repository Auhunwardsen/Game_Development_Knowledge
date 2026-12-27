"""Assets with real KTX2 files and packed geometry, plus broken twins, for grade_vram_compression.py. NumPy only. Usage: make_vram_compression.py OUT SEED
vram_shipping: a .glb with UASTC pictures, whole-number points and meshopt packing. vram_source: a .glb with PNG pictures and float points, as a modeling program writes it. vram_folder: a packed .glb with loose KTX2 files in block formats and textures.json.
The KTX2 headers, level tables and lengths are right, the blocks inside are filler and show no picture. The packing is the plainest legal one: groups without change take no bytes, all others are stored raw."""
import functools,json,pathlib,struct,sys,zlib
import numpy as np
from grade_vram_compression import BASIS,BLOCKS,INST,MB,MODEL,PACK,QUANT,VK,full,gpu_bytes,level_bytes
from make_character_rig import run,sheet
CODE={v:k for k,v in reversed(VK.items())};MODES=dict(UASTC=166,ETC1S=163)
def ktx2(w,h,fmt,srgb,r,levels=None,layers=0,data=None):
 """Bytes of a KTX2 file. data: format whose lengths the levels get, to make a file that contradicts its header."""
 n=full(w,h) if levels is None else levels;move=fmt in MODES;model=MODES.get(fmt) or MODEL.get(fmt.split('_')[0],1);a,b,z=BLOCKS[fmt];one=a==1
 chan=struct.pack('<HBB4BII',0,min(z*8,128)-1,3 if fmt=='UASTC' and srgb else 0,0,0,0,0,0,0xffffffff);block=struct.pack('<IHH4B4B8B',0,2,24+len(chan),model,1 if srgb else 0,2 if srgb else 1,0,a-1,b-1,0,0,z if z<256 else 0,0,0,0,0,0,0,0)+chan;dfd=struct.pack('<I',4+len(block))+block;off=80+24*n;at=off+len(dfd);L=[]
 for i in range(n-1,-1,-1):at+=-at%16;k=level_bytes(w,h,data or fmt,i,layers);L.append((at,k));at+=k
 out=bytearray(at);out[:off]=b'\xabKTX 20\xbb\r\n\x1a\n'+struct.pack('<9I',0 if move else CODE[fmt,int(srgb)],1,w,h,0,layers,1,n,0)+struct.pack('<4I2Q',off,len(dfd),0,0,0,0)+b''.join(struct.pack('<3Q',o,k,k) for o,k in L[::-1]);out[off:off+len(dfd)]=dfd
 for o,k in L:out[o:o+k]=(r.bytes(4096)*(k//4096+1))[:k]
 return bytes(out)
@functools.lru_cache(8)
def png(px,color):
 """One flat color, 8 bits, four channels."""
 ch=lambda t,d:struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d));return b'\x89PNG\r\n\x1a\n'+ch(b'IHDR',struct.pack('>IIBBBBB',px,px,8,6,0,0,0))+ch(b'IDAT',zlib.compress((b'\0'+bytes(color)*px)*px,1))+ch(b'IEND',b'')
def pack_rows(a):
 """EXT_meshopt_compression, ATTRIBUTES, version 0. a: rows of bytes."""
 n,z=a.shape;d=np.diff(np.r_[a[:1],a].astype(np.int16),axis=0).astype(np.uint8);d=(d<<1)^np.where(d&128,255,0).astype(np.uint8);k=min(8192//z&~15,256);O=[b'\xa0']
 for o in range(0,n,k):
  x=d[o:o+k];g=-(-len(x)//16);x=np.r_[x,np.zeros((g*16-len(x),z),np.uint8)].T.reshape(z,g,16);full_=x.any(2)
  for c in range(z):m=np.r_[full_[c]*3,np.zeros(-g%4,int)].reshape(-1,4);O+=[(m@[1,4,16,64]).astype(np.uint8).tobytes(),x[c][full_[c]].tobytes()]
 return b''.join(O)+b'\0'*max(0,32-z)+a[0].tobytes()
def pack_list(i):
 """The same extension, INDICES."""
 O=bytearray(b'\xd1')
 for d in np.diff(np.r_[0,i.astype(np.int64)]).tolist():
  v=(d<<1^d>>63)<<1
  while v>127:O.append(v&127|128);v>>=7
  O.append(v)
 return bytes(O)+b'\0'*4
def body(b,seed=0):
 """A lumpy closed lathe, longest side b['size'] meters, with one UV sheet."""
 n,m=b['cols'],b['rows'];u,t=np.meshgrid(np.arange(n+1)/n,np.arange(m+1)/m);w=.02+np.sin(np.pi*t)*(1+.1*np.sin(6*np.pi*t+seed));v=np.stack([w*np.sin(2*np.pi*u),2.6*t,w*np.cos(2*np.pi*u)],-1).reshape(-1,3);v-=(v.min(0)+v.max(0))/2;v*=b['size']/np.ptp(v,0).max();k=v/np.linalg.norm(v,axis=1,keepdims=True).clip(1e-9);return v,k,np.stack([u*.96+.02,t*.96+.02],-1).reshape(-1,2),sheet(n,m)
def write(path,b,pics,F=None,quant=True,pack=True,extra={},drop=None,places=None,apart=1,twice=False):
 """pics: (name, bytes, slot). extra: more attributes. places: points for instances. apart: copies as nodes of their own; twice: each with its own mesh."""
 J=dict(asset=dict(version='2.0',generator='gdk exam'),scene=0,scenes=[{}],nodes=[],meshes=[],materials=[dict(name='M_Master',pbrMetallicRoughness=dict(roughnessFactor=.7))],accessors=[],bufferViews=[]);B=bytearray();spare=0;U=set()
 def store(d):o=len(B);B.extend(d+b'\0'*(-len(d)%4));return o
 def acc(a,kind,norm=False,box=False,packed=pack):
  nonlocal spare
  a=np.asarray(a);T=a.dtype;row=a.reshape(len(a),-1);z=row.shape[1]*T.itemsize;s=z if kind=='SCALAR' else z+-z%4;raw=np.zeros((len(a),s),np.uint8);raw[:,:z]=np.ascontiguousarray(row).view(np.uint8);v=dict(byteLength=raw.size)
  if kind!='SCALAR':v['byteStride']=s
  if packed:d=pack_list(row[:,0]) if kind=='SCALAR' else pack_rows(raw);v.update(buffer=1,byteOffset=spare,extensions={PACK[0]:dict(buffer=0,byteOffset=store(d),byteLength=len(d),byteStride=s,count=len(a),mode='INDICES' if kind=='SCALAR' else 'ATTRIBUTES')});spare+=raw.size+-raw.size%4;U.add(PACK[0])
  else:v.update(buffer=0,byteOffset=store(raw.tobytes()))
  J['bufferViews'].append(v);J['accessors'].append(dict(bufferView=len(J['bufferViews'])-1,componentType={'i1':5120,'u1':5121,'i2':5122,'u2':5123,'u4':5125,'f4':5126}[T.str[1:]],count=len(a),type=kind,**(dict(normalized=True) if norm else {}),**(dict(min=row.min(0).tolist(),max=row.max(0).tolist()) if box else {})));return len(J['accessors'])-1
 v,k,q,f=body(b);top=float(abs(v).max())
 def mesh():
  A=dict(POSITION=acc(np.round(v/top*32767).astype('<i2'),'VEC3',True,True),NORMAL=acc(np.round(k*127).astype('i1'),'VEC3',True),TEXCOORD_0=acc(np.round(q*65535).astype('<u2'),'VEC2',True)) if quant else dict(POSITION=acc(v.astype('<f4'),'VEC3',False,True),NORMAL=acc(k.astype('<f4'),'VEC3'),TEXCOORD_0=acc(q.astype('<f4'),'VEC2'))
  A.update({n:acc(x(len(v)),f'VEC{x(1).shape[1]}',x(1).dtype.kind=='u') for n,x in extra.items()});J['meshes'].append(dict(name='SM_Demo',primitives=[dict(attributes=A,indices=acc(f.ravel().astype('<u2'),'SCALAR'),material=0)]));return len(J['meshes'])-1
 if quant:U.add(QUANT)
 first=mesh()
 for i in range(apart):J['nodes'].append(dict(name=f'SM_Demo_{i}',mesh=first if not i or not twice else mesh(),translation=[i*1.5*b['size'],0,0],**(dict(scale=[top]*3) if quant else {})))
 if places is not None:J['nodes'][0]['extensions']={INST:dict(attributes=dict(TRANSLATION=acc(places.astype('<f4'),'VEC3',packed=False)))};U.add(INST)
 m=J['materials'][0]
 for i,(n,d,slot) in enumerate(pics):
  o=store(d);J['bufferViews'].append(dict(buffer=0,byteOffset=o,byteLength=len(d)));K=d[:4]==b'\xabKTX';J.setdefault('images',[]).append(dict(name=n,mimeType='image/ktx2' if K else 'image/png',bufferView=len(J['bufferViews'])-1));J.setdefault('textures',[]).append(dict(extensions={BASIS:dict(source=i)}) if K else dict(source=i));K and U.add(BASIS)
  if slot in('baseColorTexture','metallicRoughnessTexture'):m['pbrMetallicRoughness'][slot]=dict(index=i)
  elif slot:m[slot]=dict(index=i)
 if 'emissiveTexture' in m:m['emissiveFactor']=[1,1,1]
 J['scenes'][0]['nodes']=list(range(len(J['nodes'])));J['buffers']=[dict(byteLength=len(B))]+([dict(byteLength=spare,extensions={PACK[0]:dict(fallback=True)})] if spare else [])
 if U:J['extensionsUsed']=sorted(U);J['extensionsRequired']=sorted(U-{drop})
 if U=={drop}:del J['extensionsRequired']
 j=json.dumps(J).encode();j+=b' '*(-len(j)%4);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+bytes(B))
SLOTS=dict(BC='baseColorTexture',N='normalTexture',ORM='metallicRoughnessTexture',E='emissiveTexture',AO='occlusionTexture')
white=lambda n:np.full((n,4),255,'u1');tangent=lambda n:np.tile(np.array([1,0,0,1],'<f4'),(n,1));second=lambda n:np.random.default_rng(n).random((n,2)).astype('<f4');shade=lambda n:np.random.default_rng(n).integers(0,200,(n,4)).astype('u1')
def shipping(path,b,r,F=None):
 o=b['optimization'];px=b['px'];K=list(SLOTS)[:b['maps']];hit=K[int(r.integers(len(K)))];kw=dict(extra=dict(COLOR_0=shade) if b['colors'] else {});P=[]
 for k in K:
  w=h=px;s=k in('BC','E');n=None
  if k==hit and F=='not_a_power_of_two':w=h=1000
  if k==hit and F=='size_2048_by_1500':w,h=2048,1500
  if k==hit and F=='big_map_on_a_small_prop':w=h=2*o['small_prop_px_max']
  if k==hit and F=='one_level_missing':n=full(w,h)-1
  if k=='BC' and F=='color_stored_linear' or k=='N' and F=='normal_marked_srgb':s=not s
  P.append((f'T_Demo_{k}',ktx2(w,h,'UASTC',s,r,n),SLOTS[k]))
 if F=='equal_picture_twice': # the same bytes under new names, just enough to pass the limit
  one=gpu_bytes(px,px,'BC7');[P.append((f'T_Copy_{i}',P[0][1],None)) for i in range(int((o['asset_texture_mb_max']*MB-one*len(K))//one)+1)]
 if F=='white_vertex_colors':kw['extra']=dict(COLOR_0=white)
 if F=='float_positions':kw['quant']=False
 if F=='geometry_not_packed':kw['pack']=False
 m=o['instancing_min_copies']
 if F=='copies_not_instanced':kw.update(apart=m,twice=b['own_meshes'])
 elif b['copies']>=m:kw['places']=np.c_[np.arange(b['copies'])*1.5,np.zeros((b['copies'],2))]
 else:kw['apart']=b['copies']
 if F=='used_but_not_required':kw['drop']=str(r.choice([QUANT,BASIS,PACK[0]]+([INST] if 'places' in kw else [])))
 write(path,b,P,F,**kw)
def source(path,b,r,F=None):
 K=list(SLOTS)[:b['maps']];hit=K[int(r.integers(len(K)))];X={}
 if F=='tangents_without_a_normal_map':K=[k for k in K if k!='N'];X=dict(TANGENT=tangent)
 elif b['tangents']:X=dict(TANGENT=tangent)
 if F=='second_uv_set_unused' or b['rendering']['lightmap']['baked']:X['TEXCOORD_1']=second
 if F=='second_uv_set_unused' and b['rendering']['lightmap']['baked']:X['TEXCOORD_2']=second
 write(path,b,[(f'T_Demo_{k}',png(4096 if F=='uncompressed_4k' and k==hit else b['px'],(40*i,90,200,255)),SLOTS[k]) for i,k in enumerate(K)],F,quant=False,pack=False,extra=X)
def folder(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);o=b['optimization'];px=b['px'];mobile=o['normal_format']!='BC5';L={'BC':(b['color_format'],True,'base_color'),'N':(o['normal_format'],False,'normal'),'ORM':('ASTC_6x6' if mobile else 'BC7',False,'orm')}
 if b['maps']>3 and not mobile:L['M']=('BC4',False,'mask')
 hit=list(L)[int(r.integers(len(L)))];T={}
 for k,(f,s,role) in L.items():
  kw={}
  if k=='N' and F=='normal_as_bc7_srgb':f,s='ASTC_8x8' if mobile else 'BC7',True
  if k==hit and F=='left_uncompressed':f='RGBA8'
  if k=='ORM' and F=='data_shorter_than_the_header_says':kw['data']='ASTC_8x8' if mobile else 'BC1'
  if k==hit and F=='array_layers_forgotten':kw['layers']=int(o['asset_texture_mb_max']*MB//gpu_bytes(px,px,f))+1
  n=f'T_Demo_{k}.ktx2';(path/n).write_bytes(ktx2(px,px,f,s,r,**kw));T[n]=dict(role=role)
 (path/'textures.json').write_text(json.dumps(T,indent=1));write(path/'SM_Demo.glb',b,[],F)
MAKE=dict(vram_shipping=shipping,vram_source=source,vram_folder=folder)
PC=dict(formats_allowed=['BC7','BC5','BC4','BC1','BC6H'],normal_format='BC5',transcode_format='BC7');ON=dict(formats_allowed=['ASTC_4x4','ASTC_6x6','ASTC_8x8','ETC2_RGB','ETC2_RGBA'],normal_format='ASTC_4x4',transcode_format='ASTC_4x4')
TIER=dict(handheld_60fps=(3,2048,PC),mid_range_pc_8_10gb=(6,2048,PC),high_end_pc_16gb=(12,2048,PC),mobile_astc=(1.5,1024,ON)) # MB and pixels of a prop
def briefs(seed):
 r=np.random.default_rng([seed,141]);B={};u=lambda a,b:round(float(r.uniform(a,b)),3)
 for k in MAKE:
  t=str(r.choice(list(TIER)));cap,top,form=TIER[t];maps=int(r.integers(3,6)) if k!='vram_folder' else int(r.integers(3,5));f='RGBA8' if k=='vram_source' else 'BC7';px=1024
  while maps*gpu_bytes(px,px,f)>cap*MB:px//=2
  px=int(r.choice([px,px//2])) if r.random()<.3 else px
  B[k]=dict(kind='prop',rendering=dict(lightmap=dict(baked=bool(k=='vram_source' and r.random()<.4),uv_set='TEXCOORD_1')),optimization=dict(tier=t,shipping=k!='vram_source',asset_texture_mb_max=cap,texture_px_max=top,small_prop_m=.5,small_prop_px_max=1024,transfer_formats=['UASTC','ETC1S'],mips_required=True,ktx2_required_when_shipping=True,meshopt_required_when_shipping=True,instancing_min_copies=4,**form),
   size=u(.05,.49),cols=int(r.integers(12,40)),rows=int(r.integers(8,30)),px=px,maps=maps,copies=int(r.choice([1,2,3,4,30])),colors=bool(r.random()<.4),tangents=bool(r.random()<.5),own_meshes=bool(r.random()<.5),color_format=str(r.choice(['BC7','BC1'] if form is PC else ['ASTC_4x4','ASTC_6x6','ETC2_RGB'])))
 return B
def main(O,seed,only=None):
 import grade_vram_compression as G
 run(O,seed,only,'vram_compression',G,MAKE,briefs,143)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
