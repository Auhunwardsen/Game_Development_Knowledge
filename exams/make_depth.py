"""Five small hand-offs, one for each deep track: a lightmapped mesh, a rigged clip, shader bindings, music stems and rule tables. Each check has one obvious and one subtle broken twin. Usage: make_depth.py OUT SEED"""
import json,pathlib,struct,sys,wave
import numpy as np
from make_mesh3d import pack,quat,normals
from make_unreal import box
def add_uv2(path,uv2):
 """Write a second UV set into a finished GLB."""
 raw=pathlib.Path(path).read_bytes();n=struct.unpack_from('<I',raw,12)[0];J=json.loads(raw[20:20+n]);B=bytearray(raw[28+n:]);B.extend(b'\0'*(-len(B)%4));a=np.ascontiguousarray(uv2,'<f4');J['bufferViews'].append(dict(buffer=0,byteOffset=len(B),byteLength=a.nbytes));B.extend(a.tobytes());J['accessors'].append(dict(bufferView=len(J['bufferViews'])-1,componentType=5126,count=len(a),type='VEC2'));J['meshes'][0]['primitives'][0]['attributes']['TEXCOORD_1']=len(J['accessors'])-1;J['buffers']=[dict(byteLength=len(B))]
 j=json.dumps(J,separators=(',',':')).encode();j+=b' '*(-len(j)%4);pathlib.Path(path).write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+B)
def lightmap_mesh(path,b,r,F=None):
 """A box whose first UVs repeat a tile on every side and whose second UVs give each side its own place."""
 v,f=box((-b['size_m'][0]/2,0,-b['size_m'][2]/2),(b['size_m'][0]/2,b['size_m'][1],b['size_m'][2]/2),2);n=9;T=b['lightmap_px'];gap=b['gap_px']+1;c=(T-4*gap)/3;q=np.array([[i/2,j/2] for i in range(3) for j in range(3)]);u1=np.tile(q*2,(6,1));u2=[]
 e=v[f];A=np.linalg.norm(np.cross(e[:,1]-e[:,0],e[:,2]-e[:,0]),axis=1);D=np.array([A[f[:,0]//n==k].sum()**-.5 for k in range(6)]);thin=min(1,(.18*np.median(np.delete(D,4))/D[4])**2) # 18% of the usual detail, whatever the shape of the box
 for k in range(6):
  o=np.array([gap+(k%3)*(c+gap),gap+(k//3)*(c+gap)],float)
  if F=='islands_cross_by_two_texels' and k==1:o[0]-=gap+2
  if F=='islands_touch' and k%3:o[0]-=gap*(k%3)
  if F=='gap_one_texel_short' and k==1:o[0]-=2
  u2.append((o+q*[c*(thin if F=='one_face_squashed' and k==4 else 1),c])/T)
 pack(path,[dict(name='SM_Box',mesh=0)],[[dict(v=v,f=f,n=normals(v,f),uv=u1)]]);add_uv2(path,u1/2 if F=='copy_of_the_first_set' else np.concatenate(u2))
def rig_clip(path,b,r,F=None):
 """A bone chain with four influences or fewer, and a clip from 0 to a whole number of frames."""
 J=b['bones'];st=.2;y=np.repeat(np.linspace(0,J*st,J*4+1),8);a=np.tile(np.arange(8)*np.pi/4,J*4+1);v=np.c_[.06*np.cos(a),y,.06*np.sin(a)];R=J*4+1;f=[]
 for i in range(R-1):
  for j in range(8):p,q=i*8+j,i*8+(j+1)%8;f+=[(p,p+8,q),(q,p+8,q+8)]
 f=np.array(f);D=np.exp(-((y[:,None]/st-.5-np.arange(J))/.8)**2);o=np.argsort(-D,1)[:,:4];w=np.take_along_axis(D,o,1);w/=w.sum(1,keepdims=True)
 if F=='weights_not_normalized':w*=.8
 if F=='one_vertex_adds_to_096':w[len(w)//2]*=.96
 nodes=[dict(name='SK_Chain',mesh=0,skin=0)]+[dict(name=f'bone_{i}',translation=[0,st if i else 0,0],**(dict(children=[i+2]) if i+1<J else {})) for i in range(J)];ib=np.tile(np.eye(4),(J,1,1));ib[:,1,3]=-st*np.arange(J);N=b['frames'];s=1. if F=='starts_on_frame_one' else 0.;e=N+.5 if F=='ends_half_a_frame_late' else N;t=np.linspace(s,s+e if s else e,N+1)/b['fps'];ph=np.arange(N+1)/N*2*np.pi
 if F=='mesh_without_its_skin':nodes[0].pop('skin');nodes.append(dict(name='SK_Other',mesh=0,skin=0))
 keep=J-2 if F=='skin_lost_two_bones' else J
 pack(path,nodes,[[dict(v=v,f=f,n=normals(v,f),joints=o,weights=w)]],skins=[(list(range(1,keep+1)),ib[:keep])],clips=[('idle-loop',t,{i+1:dict(rotation=quat(0,.1*np.sin(ph+.4*i))) for i in range(J)})])
def shader_bind(d,b,r,F=None):
 d=pathlib.Path(d);d.mkdir(parents=True,exist_ok=True);M=b['members'];B={'params':0,'albedo':1,'albedo_sampler':2,'orm':3,'orm_sampler':4}
 if F=='textures_share_a_binding':B['orm']=1
 if F=='sampler_on_its_texture':B['orm_sampler']=3
 g='#version 450\nlayout(location=0) in vec2 uv;\nlayout(location=0) out vec4 o;\nlayout(std140,set=0,binding=%d) uniform Params {\n%s\n} params;\n'%(B['params'],'\n'.join(f'    {t} {n}{f"[{c}]" if c else ""};' for t,n,c in M))+''.join(f'layout(set=0,binding={B[k]}) uniform {"sampler" if k.endswith("sampler") else "texture2D"} {k};\n' for k in list(B)[1:])+'void main() {\n    vec4 a = texture(sampler2D(albedo,albedo_sampler),uv);\n    vec4 m = texture(sampler2D(orm,orm_sampler),uv);\n    o = a * m.g * params.%s;\n}\n'%next(n for t,n,c in M if t=='float' and not c)
 (d/'material.frag').write_text(g);from grade_depth import std140;L,size=std140(M)
 if F=='packed_without_gaps':
  o=0;L={}
  for t,n,c in M:L[n]=o;o+=dict(float=4,vec2=8,vec3=12,vec4=16)[t]*(c or 1)
  size=o
 if F=='array_step_of_four_bytes':
  k=[n for t,n,c in M if c][0];after=[n for t,n,c in M][[n for t,n,c in M].index(k)+1:];c=[c for t,n,c in M if c][0]
  for n in after:L[n]-=16*c-(4*c+15)//16*16
  size-=16*c-(4*c+15)//16*16
 if F=='member_added_layout_not':(d/'material.frag').write_text(g.replace('\n} params;','\n    mat3 uv_xform;\n} params;'))
 (d/'layout.json').write_text(json.dumps(dict(offsets=L,size=size),indent=1)+'\n')
def stem_set(d,b,r,F=None):
 d=pathlib.Path(d);d.mkdir(parents=True,exist_ok=True);sr=48000;n=int(b['seconds']*sr);t=np.arange(n)/sr;S={'drums':sum(np.exp(-np.maximum(t-k*.5,0)*30)*(t>=k*.5)*np.sin(2*np.pi*90*(t-k*.5)) for k in range(int(b['seconds']*2)))*.3,'bass':.2*np.sin(2*np.pi*r.uniform(50,80)*t),'lead':.15*np.sin(2*np.pi*r.uniform(300,600)*t)*(.6+.4*np.sin(2*np.pi*.5*t))};S={k:np.round(x*32767*(0 if F=='lead_silent_everywhere' and k=='lead' else 1)).astype('<i2') for k,x in S.items()};mix=sum(x.astype(int) for x in S.values()).astype('<i2')
 if F=='silence_trimmed_from_a_stem':S['lead']=S['lead'][int(.25*sr):]
 if F=='one_sample_shorter':S['bass']=S['bass'][:-1]
 if F=='stem_missing_from_the_mix':mix=(S['drums'].astype(int)+S['bass']).astype('<i2')
 if F=='stem_two_ms_late':S['drums']=np.r_[np.zeros(96,'<i2'),S['drums'][:-96]]
 for k,x in {**S,'mix':mix}.items():
  with wave.open(str(d/f'{k}.wav'),'wb') as q:two=F=='one_stem_in_stereo' and k=='bass';q.setnchannels(1+two);q.setsampwidth(2);q.setframerate(sr);q.writeframes(np.repeat(np.asarray(x,'<i2'),1+two).tobytes())
def rule_tables(path,b,r,F=None):
 """Collision layers with masks, and a level of rooms, locked doors and keys."""
 L=list(b['layers']);bit={k:1<<i for i,k in enumerate(L)};mask={k:sum(bit[o] for p in b['must_touch'] for o in (p if k in p else ()) if o!=k or p[0]==p[1]) for k in L}
 if F=='everything_touches_everything':mask={k:sum(bit.values()) for k in L}
 if F=='pair_set_on_one_side_only':a,c=b['must_touch'][0];mask[c]&=~bit[a]
 n=b['rooms'];par=[None]+[int(r.integers(max(0,i-3),i)) for i in range(1,n)];D=sorted(r.choice(np.arange(2,n-1),b['locked_doors'],replace=False).tolist());lock={d:f'key_{k}' for k,d in enumerate(D)}
 def reach(have):
  s={0}
  for i in range(1,n):
   if par[i] in s and (i not in lock or lock[i] in have):s.add(i)
  return s
 key={};have=set()
 for k in range(len(D)):R=sorted(reach(have));key[f'key_{k}']=int(r.choice(R));have.add(f'key_{k}')
 if F=='key_behind_its_own_door':key['key_0']=D[0]
 if F=='two_keys_guard_each_other':
  a,c=D[0],D[1]
  if par[c]!=0 or par[a]!=0:par[a]=par[c]=0
  key[lock[a]]=c;key[lock[c]]=a
 rooms=[dict(id=i,from_room=par[i],lock=lock.get(i)) for i in range(n)]
 if F=='room_listed_twice':rooms.append(dict(id=n-1,from_room=0,lock=None))
 pathlib.Path(path).write_text(json.dumps(dict(layers=bit,mask=mask,rooms=rooms,keys=key),indent=1)+'\n')
MAKE=dict(lightmap_mesh=lightmap_mesh,rig_clip=rig_clip,shader_bind=shader_bind,stem_set=stem_set,rule_tables=rule_tables)
def briefs(seed):
 r=np.random.default_rng([seed,51]);u=lambda a,b:round(float(r.uniform(a,b)),3);M=[['vec3','tint',0],['float','roughness',0],['vec2','tiling',0],['float','bands',int(r.integers(2,6))],['vec4','rim',0],['float','height',0]];k=r.permutation(3).tolist();M=[M[i] for i in k]+M[3:]
 return dict(lightmap_mesh=dict(size_m=[u(.5,2),u(.5,2),u(.5,2)],lightmap_px=int(r.choice([128,256])),gap_px=int(r.integers(2,5))),rig_clip=dict(bones=int(r.integers(5,10)),frames=int(r.integers(20,60)),fps=int(r.choice([24,30,60])),max_influences=4),shader_bind=dict(members=M),stem_set=dict(seconds=int(r.integers(2,5)),stems=['drums','bass','lead']),
  rule_tables=dict(layers=['world','player','enemy','pickup','trigger'],must_touch=[['player','world'],['enemy','world'],['player','enemy'],['player','pickup'],['player','trigger']],rooms=int(r.integers(8,16)),locked_doors=3))
def main(O,seed,only=None):
 import grade_depth as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'depth.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,52]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
