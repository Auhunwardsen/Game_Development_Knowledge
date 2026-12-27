"""Grade texture memory, picture sizes and formats, vertex layout and shipping extensions of one asset against its resolved_spec.json. grade_vram_compression.py FILE.glb|FOLDER SPEC.json [--shipping | --source] [--save FILE]; exit 1 when a check fails. The two switches replace optimization.shipping of the spec.
A folder holds at least one .glb and may hold loose .ktx2, .png and .jpg files. A loose picture that no .glb names needs a line in textures.json: {"T_Crate_BC.ktx2": {"role": "base_color"}}; roles are listed in ROLES. "format" and "mips" are allowed there, but they are only claims: they are shown as declared and never replace what the file holds.
All limits come from optimization.*. This file owns the memory arithmetic (gpu_bytes). 1 MB is 1,048,576 bytes.
texture_memory: bytes on the GPU of every picture with every stored detail level. A PNG or JPEG is counted as it lands on the GPU without an import step: uncompressed, 4 bytes per pixel, all levels. A file that several materials use counts once; equal pictures under two names count twice and are named. UASTC and ETC1S are transfer formats: they count as the format they become (transcode_format, normal maps normal_format).
texture_sizes: powers of two, multiples of 4 for block formats, not above texture_px_max; a prop or throwable no longer than small_prop_m only gets small_prop_px_max.
texture_formats: a damaged KTX2 fails in every mode. When shipping: KTX2, a format of formats_allowed, all detail levels stored, normal maps in normal_format, color marked sRGB and all other data linear. Not shipping: "not required: source file".
vertex_layout: attributes that nothing reads (TANGENT without a normal map, an all-white COLOR_n, UV sets no material uses, JOINTS without a skin). TEXCOORD_1 may stay as lightmap UVs unless the spec says nothing is baked; TEXCOORD_0 may wait for pictures in a source file. When shipping, float32 positions fail.
shipping_extensions: what is used is listed in extensionsUsed, and in extensionsRequired when a reader without it would show nothing or something wrong. When shipping: pictures through KHR_texture_basisu (which only takes UASTC and ETC1S), points and indices through EXT_meshopt_compression or KHR_meshopt_compression, and EXT_mesh_gpu_instancing for an unanimated mesh with instancing_min_copies copies.
Compressed geometry is not decoded here: sizes and colors then come from the JSON ("declared") or are "not checkable". Collision hulls (UCX_ and so on) are not drawn and are left out of the layout.
Cannot prove: frame rate, the real memory in an engine (heaps, alignment, streaming pools, render targets), that an engine picks the format named here, that a compressed picture looks good, that a block holds a picture at all."""
import base64,hashlib,io,json,math,pathlib,struct,sys,urllib.parse,zlib
import numpy as np
from PIL import Image
from glb import Glb,CT,NC
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain
from grade_uv_forensics import Unfit,need,show
CHECKS=['texture_memory','texture_sizes','texture_formats','vertex_layout','shipping_extensions'];MB=1<<20
# block width, block height, bytes per block; formats without blocks are 1 x 1
BLOCKS=dict(BC1=(4,4,8),BC2=(4,4,16),BC3=(4,4,16),BC4=(4,4,8),BC5=(4,4,16),BC6H=(4,4,16),BC7=(4,4,16),ETC2_RGB=(4,4,8),ETC2_RGBA1=(4,4,8),ETC2_RGBA=(4,4,16),EAC_R11=(4,4,8),EAC_RG11=(4,4,16),UASTC=(4,4,16),R8=(1,1,1),RG8=(1,1,2),RGB8=(1,1,3),RGBA8=(1,1,4),R16=(1,1,2),RG16=(1,1,4),RGBA16=(1,1,8),R16F=(1,1,2),RG16F=(1,1,4),RGBA16F=(1,1,8),RGBA32F=(1,1,16));ASTC=[(4,4),(5,4),(5,5),(6,5),(6,6),(8,5),(8,6),(8,8),(10,5),(10,6),(10,8),(10,10),(12,10),(12,12)];BLOCKS.update({f'ASTC_{a}x{b}':(a,b,16) for a,b in ASTC})
# Vulkan format number: (format, sRGB)
VK={9:('R8',0),15:('R8',1),16:('RG8',0),22:('RG8',1),23:('RGB8',0),29:('RGB8',1),37:('RGBA8',0),43:('RGBA8',1),44:('RGBA8',0),50:('RGBA8',1),70:('R16',0),76:('R16F',0),77:('RG16',0),83:('RG16F',0),91:('RGBA16',0),97:('RGBA16F',0),109:('RGBA32F',0),131:('BC1',0),132:('BC1',1),133:('BC1',0),134:('BC1',1),135:('BC2',0),136:('BC2',1),137:('BC3',0),138:('BC3',1),139:('BC4',0),140:('BC4',0),141:('BC5',0),142:('BC5',0),143:('BC6H',0),144:('BC6H',0),145:('BC7',0),146:('BC7',1),147:('ETC2_RGB',0),148:('ETC2_RGB',1),149:('ETC2_RGBA1',0),150:('ETC2_RGBA1',1),151:('ETC2_RGBA',0),152:('ETC2_RGBA',1),153:('EAC_R11',0),154:('EAC_R11',0),155:('EAC_RG11',0),156:('EAC_RG11',0),**{157+2*i+s:(f'ASTC_{a}x{b}',s) for i,(a,b) in enumerate(ASTC) for s in(0,1)}}
MODEL=dict(BC1=128,BC2=129,BC3=130,BC4=131,BC5=132,BC6H=133,BC7=134,ETC2=161,EAC=161,ASTC=162) # color model in the data format descriptor
ROLES=dict(base_color='color',emissive='color',specular_color='color',sheen_color='color',sprite='color',normal='normal',clearcoat_normal='normal',orm='data',mask='data',height='data',roughness='data',metallic='data',occlusion='data',lightmap='data',environment='data')
QUANT='KHR_mesh_quantization';BASIS='KHR_texture_basisu';INST='EXT_mesh_gpu_instancing';PACK=('EXT_meshopt_compression','KHR_meshopt_compression');HULL=('UCX_','UBX_','USP_','UCP_');mb=lambda x:round(x/MB,2)
def full(w,h,d=1):return int(math.log2(max(w,h,d)))+1
def level_bytes(w,h,fmt,i=0,layers=1,faces=1,depth=1):
 a,b,n=BLOCKS[fmt];w,h,depth=(max(1,x>>i) for x in(w,h,depth));return -(-w//a)*-(-h//b)*n*max(1,layers)*faces*depth
def gpu_bytes(w,h,fmt,levels=None,layers=1,faces=1,depth=1):
 """Bytes on the GPU, added up level by level. levels=None: all of them."""
 return sum(level_bytes(w,h,fmt,i,layers,faces,depth) for i in range(full(w,h,depth) if levels is None else levels))
def zstd_size(b):
 """Unpacked size that a Zstandard frame states in its own header, or None."""
 if b[:4]!=b'\x28\xb5\x2f\xfd':return -1
 k=b[4];one=k>>5&1;o=5+(not one)+(0,1,2,4)[k&3];n=(one,2,4,8)[k>>6];return int.from_bytes(b[o:o+n],'little')+(256 if n==2 else 0) if n else None
def read_ktx2(b):
 """What a KTX2 file really holds: size, format, levels, and everything that contradicts itself."""
 if b[:12]!=b'\xabKTX 20\xbb\r\n\x1a\n':raise Unfit('not a KTX2 file')
 vk,_,w,h,d,layers,faces,n,scheme=struct.unpack_from('<9I',b,12);do,dl,_,_=struct.unpack_from('<4I',b,48);so,sl=struct.unpack_from('<2Q',b,64);h,d=max(h,1),max(d,1);bad=[]
 if not 0<w<=65536 or h>65536 or d>16384 or faces not in(1,6) or n>32 or layers>65536 or dl<44 or do+dl>len(b) or 80+24*n>len(b):raise Unfit('damaged KTX2 header')
 model,prim,tf=b[do+12],b[do+13],b[do+14];chan=[b[o+3]&15 for o in range(do+28,do+dl-15,16)];moves=False
 if vk:
  if vk not in VK:raise Unfit(f'KTX2 format number {vk} is not known here')
  fmt,s=VK[vk];srgb=bool(s);want=MODEL.get(fmt.split('_')[0])
  if want and model!=want:bad.append(f'format number says {fmt}, the descriptor says color model {model}')
  if (tf==2)!=srgb:bad.append(f"format number says {'sRGB' if srgb else 'linear'}, the descriptor says transfer {tf}")
 else:
  fmt={163:'ETC1S',166:'UASTC'}.get(model);srgb=tf==2;moves=True
  if not fmt:raise Unfit(f'KTX2 without a format number, color model {model}')
  if scheme not in {'ETC1S':(1,),'UASTC':(0,2)}[fmt]:bad.append(f'{fmt} with packing scheme {scheme}')
  if fmt=='ETC1S' and (not sl or so+sl>len(b)):bad.append('ETC1S without its codebook')
 seen=0
 for i in range(max(1,n)):
  o,ln,un=struct.unpack_from('<3Q',b,80+24*i)
  if not ln or o+ln>len(b):bad.append(f'level {i} is cut short');continue
  if fmt=='ETC1S':continue
  want=level_bytes(w,h,fmt,i,layers,faces,d);got=ln
  if scheme==2:
   got=zstd_size(b[o:o+18]);got=un if got is None else got
   if got<0:bad.append(f'level {i} is not a Zstandard frame')
  elif scheme==3:
   try:got=len(zlib.decompress(b[o:o+ln]))
   except zlib.error:got=-1
  elif scheme:raise Unfit(f'packing scheme {scheme} is not known here')
  if got!=want or un!=want:seen+=1;seen==1 and bad.append(f'level {i} holds {got} bytes, a {fmt} level of {max(1,w>>i)} x {max(1,h>>i)} needs {want}')
 return dict(kind='KTX2',w=w,h=h,d=d,layers=layers,faces=faces,levels=n,fmt=fmt,srgb=srgb,moves=moves,alpha=15 in chan if fmt=='ETC1S' else 3 in chan if fmt=='UASTC' else True,bad=bad)
def read_picture(b):
 if b[:4]==b'\xabKTX':return read_ktx2(b)
 with Image.open(io.BytesIO(b)) as im:w,h=im.size;kind=im.format;im.verify()
 return dict(kind=kind,w=w,h=h,d=1,layers=1,faces=1,levels=None,fmt=('R16' if b[25]==0 else 'RGBA16') if kind=='PNG' and b[24]==16 else 'RGBA8',srgb=None,moves=False,alpha=True,bad=[])
def infos(m):
 """(texture info, role) of every picture slot of a material, extensions too."""
 color=('baseColorTexture','emissiveTexture','diffuseTexture','specularColorTexture','sheenColorTexture','specularGlossinessTexture','diffuseTransmissionColorTexture','multiscatterColorTexture')
 def walk(x):
  for k,v in x.items():
   if isinstance(v,dict):
    if k.endswith('Texture') and 'index' in v:yield v,'normal' if 'ormalTexture' in k else 'color' if k in color else 'data'
    elif k!='extras':yield from walk(v)
 return list(walk(m))
class Asset:
 """One .glb: the drawn nodes, the pictures of its materials, and which accessors can be read."""
 def __init__(s,path):
  s.g=g=Glb(path);s.j=j=g.j;s.path=pathlib.Path(path);s.W=g.world();s.draw=[i for i,n in enumerate(g.nodes) if 'mesh' in n and not s.title(i).startswith(HULL)]
  if not s.draw:raise Unfit('nothing found: no drawn mesh in '+s.path.name)
  s.mats=j.get('materials',[]);s.used={};s.pics={};s.how=set()
  T=j.get('textures',[]);s.tex=[]
  for t in T:
   e=t.get('extensions',{});k=next((x for x in(BASIS,'EXT_texture_webp','EXT_texture_avif') if x in e),None);s.tex.append((e[k]['source'] if k else t.get('source'),k,t.get('source') if k else None))
  back={f for i,k,f in s.tex if k and f is not None}-{i for i,*_ in s.tex} # second copy for readers without the extension: never on the GPU together with the first
  for m in s.mats:
   for v,r in infos(m):
    i=s.tex[v['index']][0]
    if i is None:raise Unfit(f"texture {v['index']} has no picture")
    s.used.setdefault(i,set()).add(r)
  for i,im in enumerate(j.get('images',[])):
   if i in back:s.how.add('has a PNG or JPEG copy for readers without KTX2');continue
   if 'bufferView' in im:v=j['bufferViews'][im['bufferView']];o=v.get('byteOffset',0);b=g.bin[o:o+v['byteLength']];key=(s.path.name,o)
   elif im.get('uri','').startswith('data:'):b=base64.b64decode(im['uri'].split(',',1)[1]);key=(s.path.name,'image',i)
   else:
    u=urllib.parse.unquote(im.get('uri',''));q=(s.path.parent/u).resolve()
    if not u or not q.is_relative_to(s.path.parent.resolve()) or not q.is_file():raise Unfit(f'picture {u!r} is not next to the .glb')
    b=q.read_bytes();key=str(q)
   s.pics[i]=(key,im.get('name') or (pathlib.Path(im['uri']).name if len(im.get('uri','data:'))<200 and 'uri' in im else f'image {i}'),b)
 def title(s,i):
  """Name of a node, or of the nearest parent with one: gltfpack hangs a mesh under a nameless node."""
  k=i
  while k is not None and not s.g.nodes[k].get('name'):k=s.g.parent.get(k)
  return f'node {i}' if k is None else s.g.nodes[k]['name']
 def material(s,p):return s.mats[p['material']] if 'material' in p else {}
 def prims(s):return [(i,k,p) for i in s.draw for k,p in enumerate(s.j['meshes'][s.g.nodes[i]['mesh']]['primitives'])]
 def view(s,a):
  """(meshopt entry or None, view) of an accessor."""
  v=s.j['bufferViews'][a['bufferView']];return next((v['extensions'][k] for k in PACK if k in v.get('extensions',{})),None),v
 def readable(s,i):
  a=s.j['accessors'][i];return ('bufferView' in a or 'sparse' in a) and ('bufferView' not in a or (lambda e,v:e is None and v['buffer']==0 and 'uri' not in s.j['buffers'][0])(*s.view(a)))
 def bounds(s,i):
  a=s.j['accessors'][i];q=1/np.iinfo(CT[a['componentType']]).max if a.get('normalized') else 1
  if s.readable(i):v=s.g.acc(i).astype(float);return v.min(0),v.max(0),True
  if 'min' not in a:return None
  return np.maximum(np.array(a['min'],float)*q,-1 if a.get('normalized') else -np.inf),np.array(a['max'],float)*q,False
 def repeats(s):
  """Names of the drawn nodes that show the same mesh in the same materials and never move by themselves, and the number of instanced batches. Equal points in two meshes count as one mesh."""
  j=s.j;moving={c['target'].get('node') for x in j.get('animations',[]) for c in x['channels']};C={};batch=0;H={}
  def key(x):
   if x is None:return None
   if x not in H:
    q=j['accessors'][x]
    if 'bufferView' not in q:H[x]=x
    else:
     e,_=s.view(q);H[x]=(hashlib.sha256(s.g.bin[e.get('byteOffset',0):][:e['byteLength']]).hexdigest(),q.get('byteOffset',0),q['count']) if e else hashlib.sha256(s.g.acc(x).tobytes()).hexdigest()
   return H[x]
  for i in s.draw:
   n=s.g.nodes[i];u=i;run='skin' in n
   while not run and u is not None:run=u in moving;u=s.g.parent.get(u)
   if INST in n.get('extensions',{}):batch+=1
   elif not run:C.setdefault(tuple((p.get('material'),key(p['attributes']['POSITION']),key(p.get('indices'))) for p in j['meshes'][n['mesh']]['primitives']),[]).append(s.title(i))
  return C,batch
 def white(s,i):
  """True or False for a color accessor, None when it is packed in a way that hides it. A packed list without any change from row to row has one fixed length, and its last bytes are the color."""
  a=s.j['accessors'][i]
  if s.readable(i):return bool((s.g.acc(i).astype(float)>=.998).all())
  if 'bufferView' not in a:return None
  e,v=s.view(a)
  if not e or e['buffer'] or e['mode']!='ATTRIBUTES' or e.get('filter','NONE')!='NONE' or a.get('byteOffset',0) or a['count']!=e['count'] or not a.get('normalized'):return None
  d=s.g.bin[e.get('byteOffset',0):][:e['byteLength']];z=e['byteStride'];n=e['count'];k=min(8192//z&~15,256)
  if not d or d[0]!=0xa0:return None
  if len(d)>1+sum(z*-(-min(k,n-o)//64) for o in range(0,n,k))+max(32,z):return False
  T=np.dtype(CT[a['componentType']]);return bool((np.frombuffer(d[-z:],T,NC[a['type']])>=.998*np.iinfo(T).max).all())
 def size(s):
  """(longest side in meters, whether everything needed could be read). Copies of a mesh count once: a row of ten cups is as small as a cup."""
  P=[];sure=True;first={}
  for i,_,p in s.prims():
   n=s.g.nodes[i]
   if first.setdefault(n['mesh'],i)!=i:continue
   M=s.W[i];b=s.bounds(p['attributes']['POSITION'])
   if 'skin' in n:
    k=s.j['skins'][n['skin']];z=k.get('inverseBindMatrices');P+=[[s.W[q][:3,3]]*2 for q in k['joints']]
    if z is not None and not s.readable(z):sure=False;continue
    M=s.W[k['joints'][0]]@(np.eye(4) if z is None else s.g.acc(z)[0].reshape(4,4).T.astype(float))
   if b is None:sure=False;continue
   c=np.array([[b[x][0],b[y][1],b[z][2]] for x in(0,1) for y in(0,1) for z in(0,1)])@M[:3,:3].T+M[:3,3];P.append([c.min(0),c.max(0)])
  P=np.array(P);return (float((P.reshape(-1,3).max(0)-P.reshape(-1,3).min(0)).max()) if len(P) else 0.),sure
def measure(path,spec,shipping=None):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);O=lambda k,*a:need(S,'optimization.'+k,*a);R={}
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};folder=path.is_dir();F=sorted(path.glob('*.glb')) if folder else [path];assert F,'no .glb in the folder';A=[Asset(f) for f in F]
 except Exception as e:return broken(CHECKS,e,'a readable .glb, or a folder with one'),{}
 @once
 def ship():return O('shipping','bool') if shipping is None else shipping
 @once
 def pics():
  """{name: picture}; each stored file once, with every role it has."""
  D={};L={}
  for a in A:
   for i,(key,n,b) in a.pics.items():L.setdefault(key,[n,b,set()])[2].update(a.used.get(i,()))
  if folder:
   f=path/'textures.json';T=json.loads(f.read_text(encoding='utf-8')) if f.is_file() else {}
   if not isinstance(T,dict):raise Unfit('textures.json is not a table')
   loose=[q for q in sorted(path.iterdir()) if q.suffix.lower() in('.ktx2','.png','.jpg','.jpeg','.webp','.tga','.exr','.hdr','.dds','.ktx')];gone=[k for k in T if k not in {q.name for q in loose}]
   if gone:raise Unfit(f'textures.json names files that are not there: {gone[:4]}')
   for q in loose:
    e=L.setdefault(str(q.resolve()),[q.name,q.read_bytes(),set()]);t=T.get(q.name)
    if t is not None:
     if not isinstance(t,dict) or t.get('role') not in ROLES:raise Unfit(f"textures.json: the role of {q.name} is {t.get('role') if isinstance(t,dict) else t!r}; known are {', '.join(ROLES)}")
     e[2].add(ROLES[t['role']]);e+=[{k:t[k] for k in('format','mips') if k in t}]
  for n,b,r,*c in L.values():
   try:p=read_picture(b)
   except Exception as e:raise Unfit(f'{n}: {e if isinstance(e,Unfit) else "unreadable picture, "+type(e).__name__}')
   while n in D:n+=' (again)'
   D[n]=dict(p,roles=r,hash=hashlib.sha256(b).hexdigest(),declared=c[0] if c and c[0] else None)
  return D
 def becomes(p):
  """The format on the GPU: transfer formats are turned into another one while loading."""
  if not p['moves']:return p['fmt']
  if 'normal' in p['roles']:return O('normal_format')
  return O('transcode_format')
 cost=lambda p,f=None:gpu_bytes(p['w'],p['h'],f or becomes(p),(p['levels'] or None) if not f else None,p['layers'],p['faces'],p['d'])
 def texture_memory():
  P=pics();lim=O('asset_texture_mb_max','number');t=sum(map(cost,P.values()));raw=[n for n,p in P.items() if p['fmt'] in('RGBA8','RGBA16','R16') and p['kind']!='KTX2'];V=dict(mb=mb(t),pictures={n:f"{p['w']} x {p['h']} {p['kind']} as {becomes(p)}: {mb(cost(p))}" for n,p in P.items()});H={}
  for n,p in P.items():H.setdefault(p['hash'],[]).append(n)
  same=[v for v in H.values() if len(v)>1]
  if same:V['equal pictures, each counted']=same
  if raw:V['uncompressed']=f"{len(raw)} counted as they land on the GPU without an import step; as {O('transcode_format')} (estimate) the asset would need {mb(sum(cost(p,O('transcode_format')) if n in raw else cost(p) for n,p in P.items()))}"
  said={n:p['declared'] for n,p in P.items() if p['declared']}
  if said:V['declared, not measured']=said
  if not P:V='no pictures: 0 MB'
  return V,f"at most {lim} MB for a {need(S,'kind')} on {O('tier')}, detail levels included",t<=lim*MB
 def texture_sizes():
  P=pics();top=O('texture_px_max','number');V={};bad=[];kind=need(S,'kind');small,low=O('small_prop_m','number'),O('small_prop_px_max','number');small_one=False
  if not P:return 'no pictures',f'at most {top} px',True
  if kind in('prop','throwable'):
   z=[a.size() for a in A];m=max(x for x,_ in z);sure=all(x for _,x in z);V['longest side in m']=round(m,3) if sure else f'at least {m:.3f}; not checkable: compressed skin'
   if m<=small and low<top:
    if sure:top=low;small_one=True
    elif any(max(p['w'],p['h'])>low for p in P.values()):bad.append(f'cannot tell whether this is small enough for {low} px')
  for n,p in P.items():
   w,h=p['w'],p['h'];V[n]=f'{w} x {h}';a,b,_=BLOCKS[becomes(p)]
   if w&(w-1) or h&(h-1):bad.append(f'{n}: not a power of two')
   if (ship() or a>1) and (w%4 or h%4):bad.append(f'{n}: not a multiple of 4')
   if max(w,h)>top:bad.append(f'{n}: above {top}')
  return {**V,**({'problems':bad[:6]} if bad else {})},f"powers of two, multiples of 4, at most {top} px"+(f' (a {kind} up to {small} m)' if small_one else ''),not bad
 def texture_formats():
  P=pics();bad=[f'{n}: {x}' for n,p in P.items() for x in p['bad']]
  if not ship():
   if bad:return bad[:6],'undamaged KTX2 files',False
   raise Skip(f"not required: source file ({', '.join(sorted({p['kind'] for p in P.values()})) or 'no pictures'})")
  G=O('formats_allowed');N=O('normal_format');mips=O('mips_required','bool');ktx=O('ktx2_required_when_shipping','bool');V={}
  if not isinstance(G,list) or N not in BLOCKS:raise Unfit('optimization.formats_allowed is not a list or normal_format is unknown')
  for n,p in P.items():
   f=becomes(p);r=p['roles'];V[n]=f"{p['kind']} {p['fmt']}"+(f' becomes {f}' if p['moves'] else '')+('' if p['srgb'] is None else ' sRGB' if p['srgb'] else ' linear')+f", {p['levels'] if p['levels'] is not None else 0} of {full(p['w'],p['h'],p['d'])} levels"
   if not r:bad.append(f'{n}: used by no material and without a role')
   if len(r)>1:bad.append(f"{n}: used as {' and '.join(sorted(r))}")
   if p['kind']!='KTX2':
    if ktx:bad.append(f"{n}: {p['kind']}, not KTX2");continue
    c=p['declared'] or {};f=c.get('format');V[n]+=f"; declared {f}, mips {c.get('mips')}"
    if f not in G or mips and c.get('mips') is not True:bad.append(f'{n}: no allowed format with mips, not even declared')
    if r=={'normal'} and f!=N:bad.append(f'{n}: normal map declared {f}, not {N}')
    continue
   if p['moves'] and p['fmt'] not in (O('transfer_formats',None,True) or []):bad.append(f"{n}: {p['fmt']} is not a transfer format of this tier")
   if BLOCKS[f][0]==1:bad.append(f'{n}: {f} is uncompressed')
   elif f not in G:bad.append(f'{n}: {f} is not allowed on this tier')
   if mips and p['levels']!=full(p['w'],p['h'],p['d']):bad.append(f"{n}: {p['levels']} of {full(p['w'],p['h'],p['d'])} detail levels stored")
   if 'normal' in r and f!=N:bad.append(f'{n}: normal map as {f}, not {N}')
   if 'color' in r and not p['srgb'] and f not in('BC6H','RGBA16F'):bad.append(f'{n}: color stored as linear')
   if r and 'color' not in r and p['srgb']:bad.append(f'{n}: {next(iter(r))} stored as sRGB')
  return {**V,**({'problems':bad[:8]} if bad else {})} or 'no pictures',f"KTX2, one of {G}, "+('all detail levels, ' if mips else '')+f'normal maps {N}, color sRGB, other data linear',not bad
 def vertex_layout():
  go=ship();bad={};note=set();worst=0;geo={};uv2=None;baked=None
  try:uv2=need(S,'rendering.lightmap.uv_set');baked=need(S,'rendering.lightmap.baked','bool')
  except Unfit:pass
  light=() if baked is False else (uv2 or 'TEXCOORD_1',);loose=folder and any(not a.pics for a in A) and bool(pics())
  def flag(a,i,x):q=bad.setdefault(x,[]);n=a.title(i);n in q or q.append(n)
  seen={}
  for a in A:
   for i,k,p in a.prims():
    T=p['attributes'];m=infos(a.material(p));n=a.g.nodes[i];sets={'TEXCOORD_%d'%(v.get('extensions',{}).get('KHR_texture_transform',{}).get('texCoord',v.get('texCoord',0))) for v,_ in m}|({'TEXCOORD_0'} if loose or not m and not go else set());size=0
    for t,x in {**T,**({'indices':p['indices']} if 'indices' in p else {})}.items():
     q=a.j['accessors'][x];z=NC[q['type']]*np.dtype(CT[q['componentType']]).itemsize;z=z if t=='indices' else -(-z//4)*4;geo[a.path,x]=q['count']*z;size+=0 if t=='indices' else z
     if t=='TANGENT' and not any(r=='normal' for _,r in m) and not (loose and any('normal' in y['roles'] for y in pics().values())):flag(a,i,'TANGENT without a normal map')
     if t.startswith('TEXCOORD_') and t not in sets and t not in light:flag(a,i,f'{t} that no material uses'+(' (nothing is baked)' if t==(uv2 or 'TEXCOORD_1') else ''))
     if t.startswith(('JOINTS_','WEIGHTS_')) and 'skin' not in n:flag(a,i,f'{t} without a skin')
     if t.startswith('COLOR_'):
      if (a.path,x) not in seen:seen[a.path,x]=a.white(x)
      if seen[a.path,x]:flag(a,i,f'{t} is all white')
      elif seen[a.path,x] is None:note.add(f'{t} is compressed: colors not checkable')
      elif t!='COLOR_0':note.add(f'{t} is only read by a shader of your own')
     if t=='POSITION' and go and q['componentType']==5126:flag(a,i,f'float32 positions without {QUANT}')
     if t[0]=='_':note.add(f'{t} is only read by a shader of your own')
    worst=max(worst,size)
  R['geometry_mb_from_the_counts']=mb(sum(geo.values()))
  return {'bytes per vertex, at most':worst,**({'unused or too wide':{k:v[:3] for k,v in bad.items()}} if bad else {}),**({'notes':sorted(note)} if note else {})},'only attributes that something reads'+('; quantized positions' if go else '; quantized positions not required: source file'),not bad
 def shipping_extensions():
  go=ship();bad=[];V={};least=O('instancing_min_copies','number') if go else None;kt=go and O('ktx2_required_when_shipping','bool');mo=go and O('meshopt_required_when_shipping','bool')
  for a in A:
   j=a.j;U=set(j.get('extensionsUsed',[]));Q=set(j.get('extensionsRequired',[]));E=set();tag=a.path.name+': ' if len(A)>1 else ''
   def walk(x):
    if isinstance(x,dict):
     for k,v in x.items():
      if k=='extensions' and isinstance(v,dict):E.update(v)
      if k!='extras':walk(v)
    elif isinstance(x,list):[walk(v) for v in x]
   walk(j);allp=[(i,p) for i,n in enumerate(a.g.nodes) if 'mesh' in n for p in j['meshes'][n['mesh']]['primitives']]
   if any(j['accessors'][x]['componentType']!=5126 for _,p in allp for t,x in p['attributes'].items() if t in('POSITION','NORMAL','TANGENT')) or any(j['accessors'][x]['componentType']!=5126 and not j['accessors'][x].get('normalized') for _,p in allp for t,x in p['attributes'].items() if t.startswith('TEXCOORD')):E.add(QUANT)
   must={x for x in(QUANT,INST) if x in E}|({BASIS} if any(k==BASIS and f is None for _,k,f in a.tex) else set())
   for k in PACK:
    if k in E and any(b.get('uri') is None and (i or not a.g.bin) for i,b in enumerate(j.get('buffers',[]))):must.add(k)
   bad+=[f'{tag}{x} is used but not listed in extensionsUsed' for x in sorted(E-U)]+[f'{tag}{x} is used without a fallback but not listed in extensionsRequired' for x in sorted(must-Q)]+[f'{tag}{x} is required but not listed in extensionsUsed' for x in sorted(Q-U)]
   for x in sorted(E|U):V[x]='required' if x in Q else 'used'+('' if x in E else ' (listed only)')
   for i,(im,k,f) in enumerate(a.tex):
    if im is None or im not in a.pics:continue
    p=pics()[next(n for n,q in pics().items() if q['hash']==hashlib.sha256(a.pics[im][2]).hexdigest())]
    if p['kind']=='KTX2' and k!=BASIS:bad.append(f'{tag}texture {i} is KTX2 without {BASIS}')
    if k==BASIS and p['kind']!='KTX2':bad.append(f"{tag}texture {i}: {BASIS} points to a {p['kind']}")
    if k==BASIS and p['kind']=='KTX2' and not p['moves']:bad.append(f"{tag}texture {i} is {p['fmt']}: {BASIS} only takes UASTC and ETC1S; ship other formats as loose files")
    if kt and p['kind']!='KTX2' and k!=BASIS:bad.append(f"{tag}texture {i} is {p['kind']} without {BASIS}")
   for v in j.get('bufferViews',[]): # what the JSON says about packed geometry must fit the bytes
    for k in PACK:
     e=v.get('extensions',{}).get(k)
     if e:
      o,n=e.get('byteOffset',0),e['byteLength'];d=a.g.bin[o:o+n] if e['buffer']==0 else b''
      if len(d)!=n or not n or e['count']*e['byteStride']!=v['byteLength'] or d[0]>>4 not in {'ATTRIBUTES':(10,),'TRIANGLES':(14,),'INDICES':(13,)}.get(e['mode'],()):bad.append(f"{tag}{k}: a packed view does not fit its description")
   if mo:
    loose={t for _,p in allp for t,x in(('points',p['attributes']['POSITION']),('indices',p.get('indices'))) if x is not None and ('bufferView' not in j['accessors'][x] or a.view(j['accessors'][x])[0] is None)}
    if loose:bad.append(f"{tag}{' and '.join(sorted(loose))} are not packed with {PACK[0]}")
   if go:
    C,batch=a.repeats()
    for i in a.draw:
     x=a.g.nodes[i].get('extensions',{}).get(INST)
     if x is not None:
      k={j['accessors'][y]['count'] for y in x.get('attributes',{}).values()}
      if len(k)!=1 or 0 in k:bad.append(f'{tag}{INST} without one list of places')
    V['mesh repeated, at most']=max(map(len,C.values()),default=0);V['instanced batches']=V.get('instanced batches',0)+batch
    bad+=[f"{tag}{len(v)} copies of one mesh without {INST}: {v[:3]}" for v in C.values() if len(v)>=least]
   if a.how:V['pictures']=sorted(a.how)
  if not go and not bad:
   if V:return {**V,'shipping':'not required: source file'},'listed correctly; the shipping extensions only where the spec asks for them',True
   raise Skip('not required: source file')
  return {**V,**({'problems':bad[:8]} if bad else {})},('listed correctly'+(f'; {BASIS} for pictures' if kt else '')+(f'; {PACK[0]} for geometry' if mo else '')+f'; {INST} from {least} copies' if go else 'listed correctly'),not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),R
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('vram_shipping','vram_source','vram_folder'),grade);EXT=dict(vram_shipping='.glb',vram_source='.glb',vram_folder='')
FAULTS=dict(
 vram_shipping=dict(one_level_missing='texture_formats',color_stored_linear='texture_formats',normal_marked_srgb='texture_formats',not_a_power_of_two='texture_sizes',size_2048_by_1500='texture_sizes',big_map_on_a_small_prop='texture_sizes',equal_picture_twice='texture_memory',white_vertex_colors='vertex_layout',float_positions='vertex_layout',used_but_not_required='shipping_extensions',geometry_not_packed='shipping_extensions',copies_not_instanced='shipping_extensions'),
 vram_source=dict(uncompressed_4k='texture_memory',tangents_without_a_normal_map='vertex_layout',second_uv_set_unused='vertex_layout'),
 vram_folder=dict(normal_as_bc7_srgb='texture_formats',data_shorter_than_the_header_says='texture_formats',left_uncompressed='texture_formats',array_layers_forgotten='texture_memory'))
def main(a):
 m=[x for x in('--shipping','--source') if x in a];return show(lambda p,s:measure(p,s,{'--shipping':True,'--source':False}[m[0]] if m else None),__doc__,[x for x in a if x not in m])
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
