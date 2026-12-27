#!/usr/bin/env python3
"""Plan, and on request run, the step from a source .glb to a shipping .glb: KTX2 pictures with all detail levels, whole-number points, packed geometry.
optimize_asset.py IN.glb [--spec SPEC.json] [--out DIR] [--run] [--with gltfpack|gltf-transform]
Without --run it only prints the plan: same file and spec, same plan. Sizes in it are marked "estimate". Without --spec the starting points for a prop on a mid-range PC are used and the plan says so.
With --run (needs --out) it carries the plan out with the programs it finds, writes DIR/NAME.optimized.glb and grades that file with exams/grade_vram_compression.py in shipping mode. The input is never written: no output may be the input, also through a link, and its hash is compared at the end. A missing program is "SKIPPED (... not available)" and never a pass. Exit 0: done and all checks pass (or only planned), 1: a step failed, or a check of a complete run, 2: something was skipped, so the result can't be complete, 3: refused.
Steps: 1 pictures out of the .glb as PNG (this file). 2 PNG to KTX2 in UASTC with toktx or ktx, both from KTX-Software. 3 KTX2 back in, as KHR_texture_basisu (this file). 4 geometry with gltfpack, or with gltf-transform if asked.
Where the flags come from: gltfpack 1.3, its own -h and https://github.com/zeux/meshoptimizer/blob/master/gltf/README.md; ktx create, reference 5.0.0, https://github.khronos.org/KTX-Software/ktxtools/ktx_create.html; toktx, https://github.khronos.org/KTX-Software/ktxtools/toktx.html (page without a version); gltf-transform 4.5.1, its own "help meshopt".
Choices: UASTC for every picture, because it becomes a 16-byte block format at the best quality; "uastc" is the old spelling of uastc-ldr-4x4 in ktx 5, kept because older versions only know that one. Normal maps stay three-channel, because glTF needs X, Y and Z; a loader that makes BC5 takes X and Y. gltfpack resamples clips to 30 a second, drops node names, extras and attributes no material uses unless told otherwise, hence -af 0 -ac, -kn, -km, -ke and, where a lightmap needs its UVs, -kv.
gltfpack's -kn switches instancing off. -mi is planned only where no node name matters: no rig, clip, hull or empty node.
Cannot prove: that the result looks the same (render both), that an engine loads these extensions, frame rate or real memory. An estimate is no measurement."""
import argparse,hashlib,io,json,os,pathlib,re,shlex,struct,sys
from PIL import Image
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H.parent/'exams'))
import toolbox
import grade_vram_compression as V
from grade_uv_forensics import Unfit,levels
TOOLS={'gltfpack':('GLTFPACK_BIN',('gltfpack',),('gltfpack','node/node_modules/.bin/gltfpack')),'toktx':('TOKTX_BIN',('toktx',),('ktx/bin/toktx',)),'ktx':('KTX_BIN',('ktx',),('ktx/bin/ktx',))}
for k,v in TOOLS.items():toolbox.WHERE.setdefault(k,v)
DEFAULT=dict(kind='prop',optimization=dict(tier='mid_range_pc_8_10gb',shipping=True,asset_texture_mb_max=6,texture_px_max=2048,small_prop_m=.5,small_prop_px_max=1024,formats_allowed=['BC7','BC5','BC4','BC1','BC6H'],transfer_formats=['UASTC','ETC1S'],transcode_format='BC7',normal_format='BC5',mips_required=True,ktx2_required_when_shipping=True,meshopt_required_when_shipping=True,instancing_min_copies=4))
class Refuse(Exception):pass
sha=lambda p:hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def shrink(P,cap,fmt):
 """Target size of each picture: nearest power of two, inside the pixel limit, then the largest halved (data first, then normals, then color) until all fit."""
 rank=dict(data=0,normal=1,color=2);cost=lambda p:V.gpu_bytes(*p['to'],fmt)
 while sum(map(cost,P))>cap*V.MB:
  big=max(max(p['to']) for p in P)
  if big<=64:break
  p=min((p for p in P if max(p['to'])==big),key=lambda p:(rank[p['role']],p['name']));p['to']=[max(4,x//2) for x in p['to']]
def plan(path,spec=None,out=None,way='gltfpack'):
 """The whole plan as a table; nothing is written."""
 path=pathlib.Path(path);S=V.plain(spec) if spec else DEFAULT;need=lambda k,*a:V.need(S,'optimization.'+k,*a);a=V.Asset(path);j=a.j;name=re.sub(r'[^\w.-]','_',path.stem);out=pathlib.PurePosixPath(pathlib.Path(out).as_posix() if out else 'OUT');work=out/f'{name}_work';notes=[];P=[]
 if len(j.get('buffers',[]))>1 or any(x in j.get('extensionsUsed',[]) for x in(*V.PACK,'KHR_draco_mesh_compression')):raise Refuse('the input is already packed; start from the source file')
 size,sure=a.size();top=need('texture_px_max','number');fmt=need('transcode_format')
 if S.get('kind') in('prop','throwable') and sure and size<=need('small_prop_m','number'):top=min(top,need('small_prop_px_max','number'))
 for i,(_,n,b) in a.pics.items():
  p=V.read_picture(b);r=a.used.get(i,set())
  if p['kind']=='KTX2':notes.append(f'{n} is KTX2 already and stays');continue
  if len(r)!=1:notes.append(f"{n} stays as it is: used "+('by nothing' if not r else 'as '+' and '.join(sorted(r))+', make two files'));continue
  P.append(dict(image=i,name=f'{i:02d}_'+re.sub(r'\W','_',n),role=next(iter(r)),at=[p['w'],p['h']],to=[min(top,max(4,2**round(V.math.log2(x)))) for x in(p['w'],p['h'])],now=V.gpu_bytes(p['w'],p['h'],p['fmt'])))
 shrink(P,need('asset_texture_mb_max','number'),fmt);K={}
 for p in P:
  png,ktx=work/f"{p['name']}.png",work/f"{p['name']}.ktx2";c=p['role']=='color';w,h=p['to'];same=p['to']==p['at']
  K[p['name']]=dict(toktx=['toktx','--t2','--encode','uastc','--uastc_quality','2','--zcmp','18','--genmipmap','--assign_oetf','srgb' if c else 'linear','--assign_primaries','bt709' if c else 'none',*([] if same else ['--resize',f'{w}x{h}']),*(['--normalize'] if p['role']=='normal' else []),str(ktx),str(png)],
   ktx=['ktx','create','--format','R8G8B8A8_SRGB' if c else 'R8G8B8A8_UNORM','--encode','uastc','--uastc-quality','2','--zstd','18','--generate-mipmap','--assign-tf','srgb' if c else 'linear','--assign-primaries','bt709' if c else 'none',*([] if same else ['--width',str(w),'--height',str(h)]),*(['--normalize'] if p['role']=='normal' else []),str(png),str(ktx)])
 # geometry
 N=a.g.nodes;L,_=levels(a.g);first=[i for i,(_,l) in L.items() if not l];chain=any(l for _,l in L.values());count=lambda i:sum((j['accessors'][p['indices']] if 'indices' in p else j['accessors'][p['attributes']['POSITION']])['count']//3 for p in j['meshes'][N[i]['mesh']]['primitives']);tri=sum(count(i) for i in first);rig='skins' in j or 'animations' in j or any('mesh' not in n and not n.get('children') or n.get('name','').startswith(V.HULL) for n in N);least=need('instancing_min_copies','number');many=[v for v in a.repeats()[0].values() if len(v)>=least];src=work/f'{name}_ktx2.glb';dst=work/f'{name}_packed.glb'
 flags=['-c','-km','-ke'];flags.insert(1,'-mi' if many and not rig else '-kn')
 if 'animations' in j:flags+=['-af','0','-ac']
 if S.get('rendering',{}).get('lightmap',{}).get('baked') is True:flags.append('-kv')
 if not a.pics and any(k.startswith('TEXCOORD') for *_,p in a.prims() for k in p['attributes']):flags=flags+['-kv'] if '-kv' not in flags else flags;notes.append('no pictures inside: UV sets are kept for loose ones (-kv)')
 most=S.get('geometry',{}).get('triangles_max')
 if type(most) in(int,float) and tri>most:
  if chain or rig or any('targets' in p for *_,p in a.prims()):notes.append(f'{tri} triangles, the spec allows {most}: simplify in a modeling program, because this file has levels of detail, a rig or shapes that gltfpack would thin out alike')
  else:flags+=['-si',f'{int(most/tri*1000)/1000:g}'];notes.append('-si stops early at 1% error, so look at the result and count again')
 if many and rig:notes.append(f'{len(many[0])} copies of one mesh stay single: node names matter here and gltfpack turns instancing off with -kn')
 if many and not rig:notes.append('-mi joins copies: their node names are lost')
 alt=[['gltf-transform','instance',str(src),str(work/f'{name}_inst.glb'),'--min',str(least)]] if many and not rig else [];alt.append(['gltf-transform','meshopt',alt[0][3] if alt else str(src),str(dst),'--level','medium'])
 verts={x:j['accessors'][x]['count'] for *_,p in a.prims() for x in[p['attributes']['POSITION']]};width={'POSITION':8,'NORMAL':4,'TANGENT':4,'TEXCOORD_0':4,'JOINTS_0':4,'WEIGHTS_0':4};geo=sum(verts[p['attributes']['POSITION']]*sum(width.get(k,4) for k in p['attributes']) for *_,p in a.prims());stay=sum(V.gpu_bytes(q['w'],q['h'],fmt if q['moves'] else q['fmt'],q['levels']) for i,(_,_,b) in a.pics.items() if i not in {p['image'] for p in P} for q in[V.read_picture(b)])
 return dict(input=path.name,sha256=sha(path),tier=need('tier'),spec='given' if spec else 'none: starting points for a prop on a mid-range PC',output=str(out/f'{name}.optimized.glb'),work=str(work),pictures=P,encode=K,pack=str(src),geometry=[['gltfpack','-i',str(src),'-o',str(dst),*flags]] if way=='gltfpack' else alt,packed=str(dst),way=way,
  sizes=dict(textures_now_mb=V.mb(stay+sum(p['now'] for p in P)),textures_after_mb_estimate=V.mb(stay+sum(V.gpu_bytes(*p['to'],fmt) for p in P)),limit_mb=need('asset_texture_mb_max','number'),vertices_after_mb_estimate=V.mb(geo),triangles=tri),notes=notes)
def show(p):
 e=p['sizes'];print(f"plan for {p['input']} (sha256 {p['sha256'][:16]}), tier {p['tier']}, spec {p['spec']}");print(f"textures on the GPU: {e['textures_now_mb']} MB now, {e['textures_after_mb_estimate']} MB after (estimate), limit {e['limit_mb']} MB; vertices {e['vertices_after_mb_estimate']} MB after (estimate); {e['triangles']} triangles")
 print(f"1 write {len(p['pictures'])} pictures as PNG to {p['work']}");line=lambda c:print('  '+shlex.join(c))
 for q in p['pictures']:print(f"  {q['name']}: {q['role']}, {q['at'][0]} x {q['at'][1]}"+('' if q['at']==q['to'] else f" to {q['to'][0]} x {q['to'][1]}"))
 print('2 KTX2 with toktx');[line(c['toktx']) for c in p['encode'].values()];print('  or with ktx 4.4 or newer');[line(c['ktx']) for c in p['encode'].values()];print('3 put them back as KHR_texture_basisu:',p['pack']);print('4 geometry with',p['way']);[line(c) for c in p['geometry']];print('5 grade',p['output'],'with exams/grade_vram_compression.py --shipping')
 for n in p['notes']:print('note:',n)
def put_back(path,out,files):
 """A copy of the .glb whose pictures {image number: KTX2 bytes} replace the old ones."""
 a=V.Asset(path);j=json.loads(json.dumps(a.j));B=bytearray();drop={j['images'][i].get('bufferView') for i in files};keep=[i for i in range(len(j.get('bufferViews',[]))) if i not in drop];new=[]
 def store(d):o=len(B);B.extend(d+b'\0'*(-len(d)%4));return o
 for i in keep:v=dict(j['bufferViews'][i]);o=v.get('byteOffset',0);v['byteOffset']=store(a.g.bin[o:o+v['byteLength']]);new.append(v)
 at={o:n for n,o in enumerate(keep)}
 def walk(x):
  if isinstance(x,dict):
   for k,v in x.items():
    if k=='bufferView' and v in at:x[k]=at[v]
    elif k!='extras':walk(v)
  elif isinstance(x,list):[walk(v) for v in x]
 walk({k:v for k,v in j.items() if k!='bufferViews'})
 for i,d in files.items():im=j['images'][i];im.pop('uri',None);new.append(dict(buffer=0,byteOffset=store(d),byteLength=len(d)));im.update(mimeType='image/ktx2',bufferView=len(new)-1)
 for t in j.get('textures',[]):
  if t.get('source') in files:t.setdefault('extensions',{})[V.BASIS]=dict(source=t.pop('source'))
 for k in('extensionsUsed','extensionsRequired'):
  if files:j[k]=sorted({*j.get(k,[]),V.BASIS})
 j.update(bufferViews=new,buffers=[dict(byteLength=len(B))]);s=json.dumps(j,separators=(',',':')).encode();s+=b' '*(-len(s)%4);pathlib.Path(out).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(s)+len(B))+struct.pack('<II',len(s),0x4E4F534A)+s+struct.pack('<II',len(B),0x004E4942)+bytes(B))
def picture(b,out):
 im=Image.open(io.BytesIO(b))
 if im.mode.startswith('I'):im=im.convert('I').point(lambda x:x/257).convert('L')
 im.convert('RGBA').save(out,'PNG',compress_level=1) # no gamma or color profile goes along
def run(path,spec,out,way='gltfpack',say=print):
 """Carry the plan out. Returns 0, 1 or 2 as described above."""
 path=pathlib.Path(path).resolve();out=pathlib.Path(out);p=plan(path,spec,out,way);final=pathlib.Path(p['output']);work=pathlib.Path(p['work']);skipped=failed=False
 mine=[final,pathlib.Path(p['pack']),pathlib.Path(p['packed']),*[work/f"{q['name']}{e}" for q in p['pictures'] for e in('.png','.ktx2')],*[pathlib.Path(x) for c in p['geometry'] for x in c if x.startswith(str(work))]]
 for f in mine:
  if f.exists() and os.path.samefile(f,path) or f.resolve()==path:raise Refuse(f'{f} is the input; choose another --out')
 if work.is_symlink():raise Refuse(f'{work} is a link')
 work.mkdir(parents=True,exist_ok=True)
 for f in mine:f.unlink(missing_ok=True)
 def call(c,made):
  code,log=toolbox.sh(toolbox.find(c[0]),*c[1:],timeout=600);ok=code==0 and pathlib.Path(made).is_file();say(('done ' if ok else 'FAIL ')+shlex.join(c)+('' if ok else f' | exit {code} '+log.strip()[-300:]));return ok
 a=V.Asset(path);files={};enc=next((t for t in('toktx','ktx') if toolbox.find(t)),None)
 if p['pictures'] and not enc:say('SKIPPED (toktx or ktx not available): pictures stay as they are');skipped=True
 elif p['pictures']:
  for q in p['pictures']:
   picture(a.pics[q['image']][2],work/f"{q['name']}.png");f=work/f"{q['name']}.ktx2"
   if call(p['encode'][q['name']][enc],f):files[q['image']]=f.read_bytes()
   else:failed=True
 put_back(path,p['pack'],files);done=pathlib.Path(p['pack']);tool=p['geometry'][0][0]
 if not toolbox.find(tool):say(f'SKIPPED ({tool} not available): geometry stays as it is');skipped=True
 else:
  good=all(call(c,c[4] if tool=='gltfpack' else c[3]) for c in p['geometry']);failed|=not good
  if good:done=pathlib.Path(p['packed'])
 if sha(path)!=p['sha256']:raise Refuse('the input changed while this ran')
 if done==pathlib.Path(p['pack']) and not files:say('nothing was done, no output written');return 1 if failed else 2
 os.replace(done,final);say(f'wrote {final}, {final.stat().st_size} bytes, input had {path.stat().st_size}');broke=failed
 for c,v,l,k in V.measure(final,spec or DEFAULT,True)[0]:say('PASS' if k else 'FAIL',c,v,'| needs',l);failed|=not k
 return 1 if broke else 2 if skipped else int(failed)
def main(a=None):
 q=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);q.add_argument('input');q.add_argument('--spec');q.add_argument('--out');q.add_argument('--run',action='store_true');q.add_argument('--with',dest='way',choices=('gltfpack','gltf-transform'),default='gltfpack');a=q.parse_args(a)
 try:
  spec=json.loads(pathlib.Path(a.spec).read_text(encoding='utf-8')) if a.spec else None
  if a.run and not a.out:raise Refuse('--run needs --out')
  show(plan(a.input,spec,a.out,a.way));return run(a.input,spec,a.out,a.way) if a.run else 0
 except (Refuse,Unfit,OSError,AssertionError,ValueError,LookupError,TypeError,AttributeError,struct.error) as e:print(f'REFUSED: {type(e).__name__}: {e}',file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
