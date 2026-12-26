"""Write one small original material in four shader languages, a texture set with a hand-written KTX2, and broken twins.
Usage: make_shaders.py OUT SEED"""
import json,pathlib,shutil,struct,sys,zlib
import numpy as np
from PIL import Image
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
def sources(b):
 """A banded glaze: a tint, stripes across V and a brightness ramp across U."""
 T,B,G=(b['uniforms'][k] for k in ('tint','bands','gain'))
 return {'material.gdshader':f'''shader_type canvas_item;
render_mode unshaded;
uniform mediump vec4 {T} : source_color;
uniform highp float {B};
uniform highp float {G};
void fragment() {{
	highp float stripe = 0.6 + 0.4 * sin(UV.y * {B} * 6.2831853);
	highp float ramp = 0.5 + {G} * UV.x;
	COLOR = vec4({T}.rgb * stripe * ramp, 1.0);
}}
''','material.vert.glsl':'''#version 450
precision highp float;
layout(location = 0) out vec2 uv;
void main() {
	uv = vec2((gl_VertexIndex << 1) & 2, gl_VertexIndex & 2);
	gl_Position = vec4(uv * 2.0 - 1.0, 0.0, 1.0);
}
''','material.frag.glsl':f'''#version 450
precision highp float;
layout(location = 0) in vec2 uv;
layout(location = 0) out vec4 color;
layout(set = 0, binding = 0, std140) uniform Params {{
	vec4 {T};
	float {B};
	float {G};
}} p;
void main() {{
	float stripe = 0.6 + 0.4 * sin(uv.y * p.{B} * 6.2831853);
	float ramp = 0.5 + p.{G} * uv.x;
	color = vec4(p.{T}.rgb * stripe * ramp, 1.0);
}}
''','material.hlsl':f'''cbuffer Params : register(b0) {{
	float4 {T};
	float {B};
	float {G};
}};
struct Varying {{
	float4 position : SV_Position;
	float2 uv : TEXCOORD0;
}};
Varying vs_main(uint id : SV_VertexID) {{
	Varying o;
	o.uv = float2((id << 1) & 2, id & 2);
	o.position = float4(o.uv * 2.0 - 1.0, 0.0, 1.0);
	return o;
}}
float4 ps_main(Varying i) : SV_Target {{
	float stripe = 0.6 + 0.4 * sin(i.uv.y * {B} * 6.2831853);
	float ramp = 0.5 + {G} * i.uv.x;
	return float4({T}.rgb * stripe * ramp, 1.0);
}}
''','material.wgsl':f'''struct Params {{
	{T}: vec4f,
	{B}: f32,
	{G}: f32,
}};
@group(0) @binding(0) var<uniform> p: Params;
struct Varying {{
	@builtin(position) position: vec4f,
	@location(0) uv: vec2f,
}};
@vertex
fn vs_main(@builtin(vertex_index) id: u32) -> Varying {{
	var o: Varying;
	o.uv = vec2f(f32((id << 1u) & 2u), f32(id & 2u));
	o.position = vec4f(o.uv * 2.0 - 1.0, 0.0, 1.0);
	return o;
}}
@fragment
fn fs_main(i: Varying) -> @location(0) vec4f {{
	let stripe = 0.6 + 0.4 * sin(i.uv.y * p.{B} * 6.2831853);
	let ramp = 0.5 + p.{G} * i.uv.x;
	return vec4f(p.{T}.rgb * stripe * ramp, 1.0);
}}
'''}
def shader_set(d,r,b,F=None):
 S=sources(b);T,B=b['uniforms']['tint'],b['uniforms']['bands']
 if F=='missing_semicolon':
  n=list(S)[int(r.integers(0,5))];n='material.frag.glsl' if n=='material.vert.glsl' else n
  L=S[n].split('\n');i=next(i for i,l in enumerate(L) if 'ramp =' in l);L[i]=L[i].rstrip(';');S[n]='\n'.join(L)
 if F=='misspelled_uniform':S['material.gdshader']=S['material.gdshader'].replace(f'UV.y * {B} ',f'UV.y * {B}_x ')
 if F=='precision_removed':S['material.frag.glsl']=S['material.frag.glsl'].replace('precision highp float;\n','')
 for n,s in S.items():(d/n).write_text(s)
def ktx2(path,levels,vk=43,scheme=3):
 """levels: RGBA8 arrays, largest first. Header, index, a basic data format descriptor, then the levels smallest first."""
 h,w=levels[0].shape[:2];blobs=[zlib.compress(a.tobytes(),9) if scheme==3 else a.tobytes() for a in levels]
 samples=b''.join(struct.pack('<HBB4BII',i*8,7,c,0,0,0,0,0,255) for i,c in enumerate((0,1,2,15|(16 if vk==43 else 0))))
 block=struct.pack('<IHH4B4B8B',0,2,24+len(samples),1,1,2 if vk==43 else 1,0,0,0,0,0,4,0,0,0,0,0,0,0)+samples;dfd=struct.pack('<I',4+len(block))+block
 n=len(levels);off=80+24*n;at=off+len(dfd);index=[None]*n
 for i in range(n-1,-1,-1):
  if scheme==0:at+=-at%4
  index[i]=(at,len(blobs[i]),levels[i].size);at+=len(blobs[i])
 out=bytearray(b'\xabKTX 20\xbb\r\n\x1a\n'+struct.pack('<9I',vk,1,w,h,0,0,1,n,scheme)+struct.pack('<4I2Q',off,len(dfd),0,0,0,0))
 for e in index:out+=struct.pack('<3Q',*e)
 out+=dfd
 for i in range(n-1,-1,-1):out+=b'\0'*(index[i][0]-len(out))+blobs[i]
 pathlib.Path(path).write_bytes(bytes(out))
def mips(a):
 L=[a]
 while max(L[-1].shape[:2])>1:
  x=L[-1].astype(float);L.append(np.round((x[::2,::2]+x[1::2,::2]+x[::2,1::2]+x[1::2,1::2])/4).astype(np.uint8))
 return L
def texture_set(d,r,b,F=None):
 n=b['size'];y,x=np.mgrid[0:n,0:n]/n;H=np.zeros((n,n))
 for _ in range(12):
  k=r.integers(-4,5,2);k=k if abs(k).sum() else np.array([1,2]);H+=np.sin(2*np.pi*(k[0]*x+k[1]*y)+r.uniform(0,6.28))/(1+np.hypot(*k))
 H=(H-H.min())/np.ptp(H);u8=lambda a:np.round(np.clip(a,0,1)*255).astype(np.uint8);save=lambda name,a:Image.fromarray(a).save(d/name)
 dx=(np.roll(H,-1,1)-np.roll(H,1,1))*n/2*.03;dy=(np.roll(H,-1,0)-np.roll(H,1,0))*n/2*.03 # rows run down
 green=1 if b['normal_convention']=='opengl' else -1
 if F=='normal_green_flipped':green=-green
 if F=='green_flipped_on_a_quarter':green=np.full_like(H,green,float);green[:len(H)//2,:len(H)//2]*=-1
 N=np.dstack([-dx,dy*green,np.ones_like(H)]);N/=np.linalg.norm(N,axis=2,keepdims=True)
 metal=(H>np.quantile(H,1-b['metal_fraction'])).astype(float);orm=u8(np.dstack([.6+.4*H,b['roughness']+.05*(H-H.mean()),metal]))
 if F=='orm_channels_swapped':orm=orm[...,::-1]
 albedo=np.dstack([u8(np.array(b['color'])*(.7+.3*H)[...,None]),np.full((n,n),255,np.uint8)])
 g=b['sprite_grid'];c=n//g;yy,xx=np.mgrid[0:c,0:c]-(c-1)/2;sheet=np.zeros((n,n,4),np.uint8)
 for i in range(g):
  for j in range(g):
   R=(c/2-b['padding_px']-2)*(.6+.4*(i*g+j+1)/g**2)
   if F=='sprite_touches_cell_edge' and i==j==0:R=c/2+1
   a=np.clip(R-np.hypot(xx,yy),0,1);sheet[i*c:(i+1)*c,j*c:(j+1)*c]=np.dstack([np.full((c,c),240,np.uint8),np.full((c,c),160,np.uint8),np.full((c,c),60,np.uint8),u8(a)])
 save('height.png',u8(H));save('normal.png',u8(N*.5+.5));save('orm.png',orm[:n-8,:n-8] if F=='not_power_of_two' else orm);save('albedo.png',albedo);save('sprite.png',sheet)
 ktx2(d/'albedo.ktx2',mips(albedo)[:1] if F=='mip_chain_missing' else mips(albedo),b['vk_format'],b['supercompression'])
def main(O,seed):
 import grade_shaders as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,31]);pick=lambda *a:str(a[int(r.integers(len(a)))]);u=lambda a,b:round(float(r.uniform(a,b)),3)
 B=dict(shader_set=dict(uniforms=dict(tint=pick('glaze_tint','base_tint','coat_color'),bands=pick('band_count','stripe_count','ring_total'),gain=pick('light_gain','ramp_gain','side_boost')),values=dict(tint=[u(.3,.9),u(.3,.9),u(.3,.9),1.0],bands=float(r.integers(2,7)),gain=u(.2,.5))),
  texture_set=dict(size=int(r.choice([64,128,256])),normal_convention=pick('opengl','directx'),roughness=u(.3,.7),metal_fraction=u(.2,.4),color=[u(.3,.8),u(.3,.8),u(.3,.8)],sprite_grid=2,padding_px=2,vk_format=43,supercompression=3))
 (O/'shaders.json').write_text(json.dumps(B,indent=1))
 for k,f in dict(shader_set=shader_set,texture_set=texture_set).items():
  for F in (None,*G.FAULTS[k]):
   d=O/(k+('--'+F if F else ''));shutil.rmtree(d,ignore_errors=True);d.mkdir();f(d,np.random.default_rng([seed,32]),B[k],F)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
