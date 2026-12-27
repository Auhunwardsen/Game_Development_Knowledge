"""Grade a shader folder and a texture folder from their files alone. The Tier A shader checks are a lint for this small style,
not a compiler; Tier B runs real compilers."""
import json,math,pathlib,re,struct,sys,zlib
import numpy as np
from PIL import Image
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
LAB=next((p for p in (H/'lab_shaders',H.parent/'lab'/'shaders') if (p/'check_shader.gd').is_file()),H/'lab_shaders')
NAMES=('material.gdshader','material.vert.glsl','material.frag.glsl','material.hlsl','material.wgsl')
ENTRY={'material.gdshader':(r'shader_type\s+\w+\s*;',r'void\s+fragment\s*\('),'material.vert.glsl':(r'void\s+main\s*\(',),'material.frag.glsl':(r'void\s+main\s*\(',),'material.hlsl':(r'\bvs_main\s*\(',r'\bps_main\s*\('),'material.wgsl':(r'@vertex\s+fn\s',r'@fragment\s+fn\s')}
KNOWN=set('''shader_type canvas_item spatial render_mode unshaded uniform source_color void float int uint vec2 vec3 vec4 in out precision highp mediump lowp return
struct cbuffer float2 float3 float4 fn var let f32 u32 vec2f vec3f vec4f COLOR UV sin cos max min dot normalize clamp mix gl_Position gl_VertexIndex'''.split())
def strip(s):return re.sub(r'//[^\n]*|/\*.*?\*/','',s,flags=re.S)
def bare(s):
 """Remove directives, attributes and binding or semantic notes, leaving code."""
 s=re.sub(r'(?m)^\s*(#|render_mode|shader_type|enable).*$','',s);s=re.sub(r'@\w+(\([^)]*\))?|layout\s*\([^)]*\)|:\s*register\s*\([^)]*\)|:\s*(SV_\w+|TEXCOORD\d|source_color)','',s);return re.sub(r'\b\d+(\.\d+)?[uf]?\b','0',s)
def unfinished(s):
 L=[l.strip() for l in s.split('\n') if l.strip() and not l.strip().startswith('#')];bad=0
 for l,n in zip(L,L[1:]+['']):
  if re.fullmatch(r'@\w+(\([^)]*\))?',l) or l[-1] in ';{},([+-*/=&|?:' or re.match(r'[{).+*/=&|?:-]',n):continue
  bad+=1
 return bad
def files(p):return {n:strip((pathlib.Path(p)/n).read_text()) for n in NAMES}
def shader_set(p,b):
 S=files(p);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)));want=set(b['uniforms'].values())
 bad=[]
 for n,s in S.items():
  st=[];ok=True
  for c in s:
   if c in '([{':st.append(c)
   elif c in ')]}':ok&=bool(st) and st.pop()=='([{'[')]}'.index(c)]
  if not ok or st or unfinished(s) or not all(re.search(e,s) for e in ENTRY[n]):bad.append(n)
 add('syntax',len(bad),'brackets balance, statements end, entry points present in all 5 files',not bad)
 wrong=[]
 for n,s in S.items():
  c=bare(s);decl=set(re.findall(r'\b(?:void|float[234]?|uint|int|vec[234]f?|f32|u32|struct|cbuffer|fn|let|var(?:<\w+>)?|Params|Varying|uniform)\s+(\w+)',c))|set(re.findall(r'(\w+)\s*:',c))|set(re.findall(r'}\s*(\w+)\s*;',c))|set(re.findall(r'\buniform\s+(?:(?:highp|mediump|lowp)\s+)?\w+\s+(\w+)',c))
  unknown={m for m in re.findall(r'(?<![\w.])[A-Za-z_]\w*',c) if m not in KNOWN and m not in decl}
  U=set(re.findall(r'\buniform\s+(?:(?:highp|mediump|lowp)\s+)?(?:float|vec\d)\s+(\w+)',c))
  for body in re.findall(r'(?:uniform|cbuffer|struct)\s+Params[^{]*{([^}]*)}',c):
   U|=set(re.findall(r'(\w+)\s*(?=[;:,])',body) if n!='material.wgsl' else re.findall(r'(\w+)\s*:',body));unknown|={m for m in re.findall(r'\bp\.(\w+)',c) if m not in U}
  if n!='material.vert.glsl' and U!=want:unknown|=U^want
  wrong+=[f'{n}:{x}' for x in unknown]
 add('uniforms_declared',len(wrong),'every name declared; uniform names match the brief '+str(wrong[:3]),not wrong)
 miss=[]
 for n,s in S.items():
  if n.endswith('.glsl') and not re.search(r'\bprecision\s+(highp|mediump)\s+float\s*;',s):miss.append(n)
  if n.endswith('.gdshader') and re.search(r'\b(uniform|varying)\s+(float|vec\d|mat\d)\b',s):miss.append(n)
  if n.endswith('.hlsl') and re.search(r'\bhalf\d?\b',s):miss.append(n)
  if n.endswith('.wgsl') and re.search(r'\bf16\b|\bvec\dh\b',s) and 'enable f16;' not in s:miss.append(n)
 add('precision_declared',len(miss),'GLSL float precision statement, qualified gdshader uniforms, no HLSL half, f16 enabled if used',not miss);return C
def read_ktx2(p):
 b=pathlib.Path(p).read_bytes();assert b[:12]==b'\xabKTX 20\xbb\r\n\x1a\n','bad identifier'
 vk,ts,w,h,depth,layers,faces,n,scheme=struct.unpack_from('<9I',b,12);do,dl=struct.unpack_from('<2I',b,48);assert struct.unpack_from('<I',b,do)[0]==dl,'descriptor length'
 assert faces==1 and depth==0 and layers==0 and 1<=n<=16,'not a plain 2D texture';levels=[]
 for i in range(n):
  o,ln,un=struct.unpack_from('<3Q',b,80+24*i);d=b[o:o+ln];assert len(d)==ln,'level cut short';d=zlib.decompress(d) if scheme==3 else d;assert len(d)==un,'level size';levels.append(d)
 return vk,w,h,scheme,levels
def flipped_somewhere(slope,rise):
 """Does the green channel run against the height map in any quarter of the picture? Weak agreement alone is a matter of style."""
 n,m=(k//2 for k in rise.shape);return any(np.corrcoef(slope[i:i+n,j:j+m].ravel(),rise[i:i+n,j:j+m].ravel())[0,1]<-.5 for i in (0,n) for j in (0,m))
def texture_set(p,b):
 p=pathlib.Path(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));load=lambda n:np.asarray(Image.open(p/n)).astype(float)/255
 T={n:load(n+'.png') for n in ('albedo','height','normal','orm','sprite')};n=b['size']
 odd=sum(not all(s==n and s&(s-1)==0 for s in a.shape[:2]) for a in T.values());add('power_of_two',odd,f'all five maps are {n} px, a power of two',odd==0)
 h=T['height'];O=T['orm'];m=O.shape[0];hs=h[:m,:m];M=O[...,2]
 def fit(o,g,M):return max(abs(g.mean()-b['roughness'])/.03,abs(M.mean()-b['metal_fraction'])/.03,((M>.1)&(M<.9)).mean()/.05,(.9-np.corrcoef(o.ravel(),hs.ravel())[0,1])/.1+1)
 err=fit(O[...,0],O[...,1],M);swapped=any(fit(*(O[...,i] for i in k))<=1 for k in ((0,2,1),(1,0,2),(1,2,0),(2,0,1),(2,1,0))) # the right maps in the wrong channels
 C.append(('orm_packing',round(float(err),4),'R occlusion follows height, G mean roughness and B metal share match the brief (score at most 1)',bool(err<=1),swapped))
 v=T['normal']*2-1;gx=np.roll(h,-1,1)-np.roll(h,1,1);gy=np.roll(h,1,0)-np.roll(h,-1,0);sign=1 if b['normal_convention']=='opengl' else -1
 cx=np.corrcoef((-v[...,0]/v[...,2]).ravel(),gx.ravel())[0,1];cy=np.corrcoef((-v[...,1]/v[...,2]*sign).ravel(),gy.ravel())[0,1]
 C.append(('normal_y_direction',round(float(min(cx,cy)),4),f"agrees with the height map, {b['normal_convention']} green",bool(min(cx,cy)>.9),bool(min(cx,cy)<0 or flipped_somewhere(-v[...,1]/v[...,2]*sign,gy))))
 try:
  vk,w,hh,scheme,L=read_ktx2(p/'albedo.ktx2');want=int(math.log2(n))+1
  good=(vk,w,hh,scheme,len(L))==(b['vk_format'],n,n,b['supercompression'],want) and all(len(q)==max(1,n>>i)**2*4 for i,q in enumerate(L)) and L[0]==np.asarray(Image.open(p/'albedo.png')).tobytes();got=len(L)
 except Exception as e:good=False;got=0
 add('compressed_format',got,f"KTX2 vkFormat {b['vk_format']}, scheme {b['supercompression']}, full mip chain, level 0 equals albedo.png",good)
 A=T['sprite'][...,3];g=b['sprite_grid'];c=A.shape[0]//g;k=b['padding_px'];edge=0;cover=1
 for i in range(g):
  for j in range(g):
   q=A[i*c:(i+1)*c,j*c:(j+1)*c];border=np.ones(q.shape,bool);border[k:-k,k:-k]=False;edge=max(edge,q[border].max());cover=min(cover,(q>.5).mean())
 add('sprite_alpha_bounds',edge,f'no alpha within {k} px of a cell edge; each cell at least 10% filled',edge<.02 and cover>=.1);return C
def safe(f,names):
 def g(p,b):
  try:return f(p,b)
  except Exception as e:return [(n,str(e)[:80],'readable files',False) for n in names]
 return g
FAULTS=dict(shader_set={'missing_semicolon':'syntax','misspelled_uniform':'uniforms_declared','precision_removed':'precision_declared'},
 texture_set={'not_power_of_two':'power_of_two','orm_channels_swapped':'orm_packing','normal_green_flipped':'normal_y_direction','green_flipped_on_a_quarter':'normal_y_direction','mip_chain_missing':'compressed_format','sprite_touches_cell_edge':'sprite_alpha_bounds'})
GRADE={k:safe(f,list(FAULTS[k].values())) for k,f in dict(shader_set=shader_set,texture_set=texture_set).items()}
EXT=dict(shader_set='',texture_set='')
# ---- Tier B: real compilers and the real engine ----
def toolbox_():import toolbox;return toolbox
def made(w):
 import make_shaders as M
 M.main(pathlib.Path(w),7);w=pathlib.Path(w);return w/'shader_set',json.loads((w/'shaders.json').read_text())
def broken(src,dst):
 """Same file with an undeclared name, which a lint can miss but a compiler cannot."""
 s=src.read_text();i=s.rindex('stripe * ramp');dst.write_text(s[:i]+'stripe * ramq'+s[i+13:]);return dst
def run_spirv(w):
 T=toolbox_();d,_=made(w);w=pathlib.Path(w)
 if not T.find('spirv-val'):return 'SKIPPED','spirv-val'
 g=T.find('glslangValidator');res=[]
 for stage in ('vert','frag'):
  spv=w/f'{stage}.spv';rc,o=T.sh(g,'-V','--target-env','vulkan1.1','-S',stage,d/f'material.{stage}.glsl','-o',spv);rc2,o2=T.sh(T.find('spirv-val'),'--target-env','vulkan1.1',spv) if rc==0 else (1,o);res.append(rc==0 and rc2==0)
 rc,_=T.sh(g,'-V','-S','frag',broken(d/'material.frag.glsl',w/'bad.glsl'),'-o',w/'bad.spv');(w/'junk.spv').write_bytes(b'\x03\x02\x23\x07'+b'\0'*8);rc2,_=T.sh(T.find('spirv-val'),w/'junk.spv')
 return all(res) and rc!=0 and rc2!=0,f"vert and frag compiled and validated {res}; broken source refused {rc!=0}; broken module refused {rc2!=0}"
def run_hlsl_glslang(w):
 """glslang's HLSL front end: a second opinion, not the same compiler as dxc."""
 T=toolbox_();d,_=made(w);w=pathlib.Path(w);g=T.find('glslangValidator')
 go=lambda f,stage,entry:T.sh(g,'-D','-V','--auto-map-bindings','--auto-map-locations','-S',stage,'-e',entry,f,'-o',w/f'{entry}.spv')[0]
 ok=go(d/'material.hlsl','vert','vs_main')==0 and go(d/'material.hlsl','frag','ps_main')==0;bad=go(broken(d/'material.hlsl',w/'bad.hlsl'),'frag','ps_main')!=0
 return ok and bad,f"both stages compiled {ok}; broken source refused {bad}"
def run_naga(w):
 T=toolbox_();d,_=made(w);w=pathlib.Path(w);g=T.find('naga')
 rc,o=T.sh(g,d/'material.wgsl');rc2,_=T.sh(g,broken(d/'material.wgsl',w/'bad.wgsl'))
 return rc==0 and rc2!=0,f"validated {rc==0}; broken source refused {rc2!=0}"
def run_dxc(w):
 T=toolbox_();d,_=made(w);w=pathlib.Path(w);g=T.find('dxc')
 ok=all(T.sh(g,'-T',t,'-E',e,d/'material.hlsl','-Fo',w/f'{e}.dxil')[0]==0 for t,e in (('vs_6_0','vs_main'),('ps_6_0','ps_main')));bad=T.sh(g,'-T','ps_6_0','-E','ps_main',broken(d/'material.hlsl',w/'bad.hlsl'))[0]!=0
 return ok and bad,f"both stages compiled {ok}; broken source refused {bad}"
def project(w):
 w=pathlib.Path(w);(w/'project.godot').write_text('config_version=5\n[application]\nconfig/name="shader_check"\n')
 for f in LAB.glob('*.gd'):(w/f.name).write_text(f.read_text())
def run_godot_compile(w):
 T=toolbox_();d,_=made(w);project(w);w=pathlib.Path(w);broken(d/'material.gdshader',w/'bad.gdshader')
 def go(f):
  rc,o=T.sh(T.find('godot'),'--headless','--path',w,'-s','check_shader.gd','--',f);m=re.search(r'RESULT (\d+)',o);return int(m[1]) if m else -1,'SHADER ERROR' in o
 n,e=go(d/'material.gdshader');n2,e2=go(w/'bad.gdshader')
 return n==3 and not e and n2==0 and e2,f"headless shader language compile only (no GPU backend): {n} uniforms, errors {e}; broken gave error {e2}"
def predict(b,n=64):
 """The material formula in numpy, at pixel centers."""
 v=b['values'];y,x=(np.mgrid[0:n,0:n]+.5)/n;s=.6+.4*np.sin(y*v['bands']*6.2831853);return np.clip(np.array(v['tint'][:3])*(s*(.5+v['gain']*x))[...,None],0,1)*255
def run_godot_render(w):
 """Visual regression: the engine draws the .gdshader with a software GL driver; pixels must match the formula."""
 import shutil
 T=toolbox_();x=shutil.which('xvfb-run')
 if not x:return 'SKIPPED','xvfb-run'
 d,B=made(w);project(w);w=pathlib.Path(w);b=B['shader_set'];(w/'values.json').write_text(json.dumps({b['uniforms'][k]:v for k,v in b['values'].items()}))
 def diff(src,out):
  rc,o=T.sh(x,'-a',T.find('godot'),'--rendering-driver','opengl3','--audio-driver','Dummy','--path',w,'-s','render_shader.gd','--',src,w/'values.json',w/out)
  if not (w/out).is_file():return None,o
  import pixels;return pixels.difference(w/out,predict(b)),o
 good,o=diff(d/'material.gdshader','good.png')
 if good is None:return False,'no picture: '+o[-160:]
 s=(d/'material.gdshader').read_text().replace('0.6 + 0.4 *','0.6 - 0.4 *');(w/'wrong.gdshader').write_text(s);bad,_=diff(w/'wrong.gdshader','wrong.png')
 return good<1.5 and bad is not None and bad>8,f"mean difference {good:.2f} of 255 (limit 1.5); changed shader {bad if bad is None else round(bad,1)} (must exceed 8)"
def run_godot_ktx2(w):
 T=toolbox_();made(w);project(w);w=pathlib.Path(w);B=json.loads((w/'shaders.json').read_text())['texture_set'];n=B['size']
 def go(f):
  rc,o=T.sh(T.find('godot'),'--headless','--path',w,'-s','check_ktx2.gd','--',f);m=re.search(r'RESULT (\d+) (\d+) (\d+) (\d+)',o);return tuple(map(int,m.groups())) if m else None
 r=go(w/'texture_set'/'albedo.ktx2');(w/'cut.ktx2').write_bytes((w/'texture_set'/'albedo.ktx2').read_bytes()[:90]);bad=go(w/'cut.ktx2')
 return bool(r and r[0]==0 and r[1:3]==(n,n) and r[3]>0 and (bad is None or bad[0]!=0)),f"engine KTX loader: error, width, height, mipmaps = {r}; cut file {bad}"
TIER_B=[dict(id='shader_set/glslang_spirv_val',needs='glslangValidator',run=run_spirv),dict(id='shader_set/glslang_hlsl',needs='glslangValidator',run=run_hlsl_glslang),dict(id='shader_set/naga',needs='naga',run=run_naga),
 dict(id='shader_set/dxc',needs='dxc',run=run_dxc),dict(id='shader_set/godot_compile',needs='godot',run=run_godot_compile),dict(id='shader_set/godot_render',needs='godot',run=run_godot_render),dict(id='texture_set/godot_ktx2',needs='godot',run=run_godot_ktx2)]
