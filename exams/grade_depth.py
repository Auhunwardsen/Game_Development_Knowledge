"""Grade the five deep-track hand-offs from the finished files and the brief alone."""
import json,math,pathlib,re,sys
import numpy as np
from glb import Glb
from grade_audiotech import read
def safe(names):
 def w(f):
  def g(p,b):
   try:return f(p,b)
   except Exception as e:return [(n,f'unreadable: {type(e).__name__}','a readable, complete file',False) for n in names]
  return g
 return w
LM=['second_uv_is_unique','lightmap_gap']
@safe(LM)
def lightmap_mesh(p,b):
 from scipy.ndimage import distance_transform_edt
 from grade_mesh3d import islands
 g=Glb(p);T=b['lightmap_px'];C=[];P=[p for m in g.j['meshes'] for p in m['primitives']];o=np.cumsum([0]+[g.j['accessors'][p['attributes']['POSITION']]['count'] for p in P]);uv,v=(np.concatenate([g.acc(p['attributes'][k]).astype(float) for p in P]) for k in ('TEXCOORD_1','POSITION'));f=np.concatenate([g.acc(p['indices']).reshape(-1,3).astype(int)+x for p,x in zip(P,o)]);assert np.isfinite(uv).all();S=2;n=T*S;t=uv[f]*n;lab=islands(uv,f,v);M=np.zeros((lab.max()+1,n,n),np.int16)
 for q,k in zip(t,lab):
  lo=np.clip(np.floor(q.min(0)).astype(int),0,n-1);hi=np.clip(np.ceil(q.max(0)).astype(int),0,n);y,x=np.mgrid[lo[1]:hi[1],lo[0]:hi[0]]+.5;z=np.sign((q[1,0]-q[0,0])*(q[2,1]-q[0,1])-(q[1,1]-q[0,1])*(q[2,0]-q[0,0]));M[k,lo[1]:hi[1],lo[0]:hi[0]]+=np.min([((q[(i+1)%3,0]-q[i,0])*(y-q[i,1])-(q[(i+1)%3,1]-q[i,1])*(x-q[i,0]))*z for i in range(3)],0)>1e-6
 lost=int((M.sum(0)>1).sum())/S/S;area=np.abs((t[:,1,0]-t[:,0,0])*(t[:,2,1]-t[:,0,1])-(t[:,1,1]-t[:,0,1])*(t[:,2,0]-t[:,0,0]));e1,e2=v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]];real=np.linalg.norm(np.cross(e1,e2),axis=1);den=np.sqrt(area/np.maximum(real,1e-12));low=float(den.min()/np.median(den));C.append((LM[0],lost,f'0 lightmap texels lit by two places, all inside 0 to 1, no face under a quarter of the usual detail (got {low:.2f})',lost==0 and uv.min()>=0 and uv.max()<=1 and low>=.25))
 gap=min([float(distance_transform_edt(M[k]==0)[(np.delete(M,k,0).sum(0)>0)].min())/S-1/S for k in range(len(M))] or [0.]) if len(M)>1 else T
 C.append((LM[1],round(gap,2),f"{b['gap_px']} lightmap texels or more between islands, half of that at the border",gap>=b['gap_px']-1e-6 and min(uv.min(),1-uv.max())*T>=b['gap_px']/2-1e-3));return C
RC=['weights_capped_and_whole','clip_spans_whole_frames']
@safe(RC)
def rig_clip(p,b):
 g=Glb(p);C=[];worst=0.;top=0
 used=[n for n in g.nodes if 'mesh' in n];skinned=[n for n in used if 'skin' in n];lost=[n.get('name') for n in used if 'skin' not in n and any('JOINTS_0' in q['attributes'] for q in g.j['meshes'][n['mesh']]['primitives'])];assert skinned,'no skinned mesh'
 for node in skinned:
  for q in g.j['meshes'][node['mesh']]['primitives']:
   a=q['attributes'];B=g.j['skins'][node['skin']]['joints'];lost+=[node.get('name')] if max(int(g.acc(a[x]).max()) for x in a if x.startswith('JOINTS_'))>=len(B) else [];k=sorted(x for x in a if x.startswith('WEIGHTS_'));w=np.concatenate([g.acc(a[x]).astype(float) for x in k],1);assert np.isfinite(w).all() and w.min()>=0;top=max(top,int((w>1e-4).sum(1).max()));worst=max(worst,float(np.abs(w.sum(1)-1).max()))
 C.append((RC[0],round(worst,4),f"every point has 1 to {b['max_influences']} bones (got {top}), weights that add to 1 within 0.005, bones that exist in the skin, and a skin on every weighted mesh {lost or ''}",not lost and 0<top<=b['max_influences'] and worst<.005));bad=[]
 A=g.j['animations'];assert A
 for a in A:
  t=[g.acc(s['input']).ravel().astype(float) for s in a['samplers']];s,e=min(x[0] for x in t),max(x[-1] for x in t);k=e*b['fps'];bad+=[f"{a['name']} runs {s*b['fps']:.2f} to {k:.2f}"] if s>1e-6 or abs(k-b['frames'])>.01 else []
 C.append((RC[1],bad or 'ok',f"first key at 0, last key on frame {b['frames']} at {b['fps']} fps",not bad));return C
def std140(M):
 """Offsets and size of a uniform block by the std140 rules, for float, vec2, vec3, vec4 and arrays of them."""
 o=0;L={};S=dict(float=4,vec2=8,vec3=12,vec4=16);A=dict(float=4,vec2=8,vec3=16,vec4=16)
 for t,n,c in M:
  a=16 if c else A[t];o=(o+a-1)//a*a;L[n]=o;o+=16*c if c else S[t]
 return L,(o+15)//16*16
SB=['one_binding_each','cpu_layout_matches']
@safe(SB)
def shader_bind(d,b):
 d=pathlib.Path(d);s=re.sub(r'//[^\n]*|/\*.*?\*/','',(d/'material.frag').read_text(),flags=re.S);R=[]
 for q,rest in re.findall(r'layout\s*\(([^)]*)\)\s*(?:readonly\s+|writeonly\s+)?((?:uniform|buffer)[^;{]*)',s):m=dict((k,int(v)) for k,v in re.findall(r'(set|binding)\s*=\s*(\d+)',q));R.append(((m.get('set',0),m.get('binding')),rest.split()[-1]))
 same=[x for i,(x,_) in enumerate(R) if x in [y for y,_ in R[:i]]];loose=[m for m in re.findall(r'(?m)^\s*uniform\s+[^;{]*;',s)];C=[(SB[0],sorted(set(same)) or 'ok','every resource has its own set and binding, and none is without one',len(R)>=2 and not same and not loose and all(x[1] is not None for x,_ in R))]
 num=dict(re.findall(r'(?:const\s+u?int|#define)\s+(\w+)\s*=?\s*(\d+)',s));body=re.search(r'uniform\s+Params\s*{([^}]*)}',s)[1];M=[]
 for line in filter(None,(x.strip() for x in body.split(';'))): # every member has to be understood; an unknown type is not skipped
  t,rest=re.sub(r'^(?:(?:highp|mediump|lowp)\s+)','',line).split(None,1);assert t in ('float','vec2','vec3','vec4'),'member type '+t
  for x in rest.split(','):n,c=re.fullmatch(r'(\w+)\s*(?:\[\s*(\w+)\s*\])?',x.strip()).groups();M.append([t,n,int(num.get(c,c) or 0)])
 L,size=std140(M);j=json.loads((d/'layout.json').read_text());off={n:(j['offsets'].get(n),L[n]) for n in L if j['offsets'].get(n)!=L[n]}
 C.append((SB[1],off or 'ok','the byte offsets the program writes to are the std140 ones, and so is the size',M==[list(x) for x in b['members']] and set(j['offsets'])==set(L) and not off and j['size']==size));return C
ST=['stems_same_length','stems_add_up_to_the_mix']
@safe(ST)
def stem_set(d,b):
 d=pathlib.Path(d);X={k:read(d/f'{k}.wav') for k in (*b['stems'],'mix')};quiet=[k for k,x in X.items() if np.sqrt((x[2]**2).mean())<10**(-60/20)];ch={x[2].shape[1] for x in X.values()};n={k:len(x[2]) for k,x in X.items()};sr={x[0] for x in X.values()};C=[(ST[0],n,'every stem and the mix have the same number of samples, channels and the same rate',len(set(n.values()))==1 and len(ch)==1 and len(sr)==1 and n['mix']==b['seconds']*X['mix'][0])];m=min(n.values());s=sum(X[k][2][:m] for k in b['stems']);e=float(np.abs(s-X['mix'][2][:m]).max());p=float(np.abs(X['mix'][2]).max())
 C.append((ST[1],round(20*math.log10(max(e,1e-6)/max(p,1e-6)),1),'dB: what is left after subtracting the stems from the mix, at most -50 dB of its peak, and no silent stem '+str(quiet or ''),not quiet and p>0 and e<=p*10**(-50/20)));return C
RT=['layers_agree_both_ways','level_can_be_finished']
@safe(RT)
def rule_tables(p,b):
 d=json.loads(pathlib.Path(p).read_text());L=d['layers'];M=d['mask'];K=b['layers'];assert set(L)==set(K)==set(M) and len({*L.values()})==len(K) and all(type(x) is int and x>0 and x&(x-1)==0 for x in L.values()) and not any(m&~sum(L.values()) for m in M.values());want={frozenset(x) for x in b['must_touch']};bad=[]
 for i,a in enumerate(K):
  for c in K[i:]:
   x,y=bool(M[a]&L[c]),bool(M[c]&L[a]);w=frozenset((a,c)) in want
   if x!=y or x!=w:bad.append(f'{a}/{c}')
 C=[(RT[0],bad[:3] or 'ok','exactly the pairs of the brief touch, and both sides say so',not bad)];R={x['id']:{'lock':None,**x} for x in d['rooms']};twice=len(d['rooms'])-len(R);assert set(R)==set(range(b['rooms'])) and R[0]['from_room'] is None;locks=[x['lock'] for x in R.values() if x['lock']];have=set();seen={0};go=True
 while go:
  go=False
  for i,x in R.items():
   if i not in seen and x['from_room'] in seen and (not x['lock'] or x['lock'] in have):seen.add(i);go=True
  new={k for k,r in d['keys'].items() if r in seen}-have;have|=new;go|=bool(new)
 C.append((RT[1],f'{len(seen)} of {len(R)} rooms','every room is listed once and can be reached, collecting keys on the way',not twice and len(seen)==len(R) and len(locks)==b['locked_doors'] and set(locks)==set(d['keys'])));return C
GRADE=dict(lightmap_mesh=lightmap_mesh,rig_clip=rig_clip,shader_bind=shader_bind,stem_set=stem_set,rule_tables=rule_tables)
EXT=dict(lightmap_mesh='.glb',rig_clip='.glb',shader_bind='',stem_set='',rule_tables='.json')
FAULTS=dict(lightmap_mesh=dict(copy_of_the_first_set=LM[0],islands_cross_by_two_texels=LM[0],islands_touch=LM[1],gap_one_texel_short=LM[1],one_face_squashed=LM[0]),rig_clip=dict(weights_not_normalized=RC[0],one_vertex_adds_to_096=RC[0],skin_lost_two_bones=RC[0],mesh_without_its_skin=RC[0],starts_on_frame_one=RC[1],ends_half_a_frame_late=RC[1]),
 shader_bind=dict(textures_share_a_binding=SB[0],sampler_on_its_texture=SB[0],packed_without_gaps=SB[1],array_step_of_four_bytes=SB[1],member_added_layout_not=SB[1]),stem_set=dict(silence_trimmed_from_a_stem=ST[0],one_sample_shorter=ST[0],stem_missing_from_the_mix=ST[1],stem_two_ms_late=ST[1],one_stem_in_stereo=ST[0],lead_silent_everywhere=ST[1]),
 rule_tables=dict(everything_touches_everything=RT[0],pair_set_on_one_side_only=RT[0],key_behind_its_own_door=RT[1],two_keys_guard_each_other=RT[1],room_listed_twice=RT[1]))
# ---- Tier B ----
def std140_real(work):
 """glslang's own offsets for the block must equal our std140 reading."""
 import make_depth as M,toolbox
 M.main(work,7);b=json.loads((work/'depth.json').read_text())['shader_bind'];_,o=toolbox.sh(toolbox.find('glslangValidator'),'-V','-H',work/'shader_bind/material.frag','-o',work/'a.spv');got=[int(x) for x in re.findall(r'MemberDecorate \d+\(Params\) \d+ Offset (\d+)',o)];want=list(std140(b['members'])[0].values());c,_=toolbox.sh(toolbox.find('glslangValidator'),'-V',work/'shader_bind/material.frag','-o',work/'b.spv');bad=list(json.loads((work/'shader_bind--packed_without_gaps/layout.json').read_text())['offsets'].values());return c==0 and got==want and got!=bad,f'glslang {got}, ours {want}, packed by hand {bad}'
TIER_B=[dict(id='shader_bind/glslang_offsets',needs='glslangValidator',run=std140_real)]
