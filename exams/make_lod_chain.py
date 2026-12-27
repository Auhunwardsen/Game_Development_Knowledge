"""Small .glb files with detail levels and a resolved spec, plus broken twins, for grade_lod_chain.py. NumPy only, no Blender. Usage: make_lod_chain.py OUT SEED
A plate with a mast, a crate and a lamp. lod_chain: three or four levels, marked by name, by MSFT_lod or both. lod_small_prop: stops early at the triangle floor. lod_nanite: one mesh, sometimes with levels that are not needed.
Each fault is sized from the limits of its own brief. The lamp covers 11% or more of the front outline and never touches the bounds."""
import json,pathlib,struct,sys
import numpy as np
from make_lookdev import box,write
def tube(x,r,y,h,s,m):
 """Closed cylinder: 2*s*m triangles on the side and 2*(s-2) on the ends."""
 a=2*np.pi*np.tile(np.arange(s),m+1)/s;v=np.c_[x+r*np.cos(a),np.repeat(np.linspace(y,y+h,m+1),s),r*np.sin(a)];i=np.arange(s*m);j=i//s*s+(i+1)%s;c=np.arange(1,s-1);z=c*0;return v,np.r_[np.c_[i,i+s,j],np.c_[j,i+s,j+s],np.c_[z,c,c+1],np.c_[z,c+1,c]+s*m]
def level(b,T,lamp=True,keep=True):
 """Primitives with about T triangles: flat faces and sides take their share, rings on the mast make up the rest."""
 L,H,D=b['size'];z=np.sqrt(T/2000);n=[max(1,int(c*z)) for c in b['cuts']];s=4*max(1 if T<70 else 2,min(6,round(5*z)));B=[((0,0,-D/2),(L,.1*H,D/2),n[0],0),((.5*L,.1*H,-.4*D),(.9*L,.6*H,.4*D),n[1],1)]+[((.22*L,.1*H,-.2*D),(.36*L,(.1+b['lamp'])*H,.2*D),n[2],0)]*lamp
 P=[(*box(*x[:3])[:2],x[3]) for x in B];rest=T-sum(len(f) for _,f,_ in P)-2*(s-2);P.append((*tube(.08*L,.05*L,.1*H,.9*H,s,max(1,round(rest/2/s))),2));S=len(b['slots']);out=[]
 for i in range(S):
  Q=[(v,f) for v,f,m in P if (m%S if keep else 0)==i]
  if Q:o=np.cumsum([0]+[len(v) for v,_ in Q]);out.append(dict(material=i,f=np.concatenate([f+k for (_,f),k in zip(Q,o)]),POSITION=np.concatenate([v for v,_ in Q])))
 return out
tris=lambda P:sum(len(p['f']) for p in P)
def link(path,ids):
 """Add MSFT_lod to node 0 of a finished file."""
 d=path.read_bytes();n=struct.unpack('<I',d[12:16])[0];J=json.loads(d[20:20+n]);J['nodes'][0]['extensions']=dict(MSFT_lod=dict(ids=ids));J['extensionsUsed']=['MSFT_lod'];j=json.dumps(J).encode();j+=b' '*(-len(j)%4);path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+len(d)-20-n)+struct.pack('<II',len(j),0x4E4F534A)+j+d[20+n:])
def move(P,f):return [dict(p,POSITION=f(p['POSITION'])) for p in P]
def chain(path,b,r,F=None):
 g=b['geometry'];floor=g['lod_triangles_min'];X=[level(b,b['last'])]
 for k in b['steps']:X.insert(0,level(b,tris(X[0])/k)) # from the last level up
 T=[tris(x) for x in X];lim=g['lod_bounds_max_percent']/100;long=max(b['size']);style=b['style']
 if F=='level_1_not_reduced':X[1]=X[0]
 if F=='level_1_has_more':X[1]=level(b,1.2*T[0])
 if F=='level_2_repeats_level_1':X[2]=X[1]
 if F=='last_step_keeps_70_percent':X[-1]=level(b,.72*T[-2])
 if F=='level_1_shrunk':X[1]=move(X[1],lambda v:v*(1-1.5*lim))
 if F=='last_level_moved':X[-1]=move(X[-1],lambda v:v+np.eye(3)[int(r.integers(3))]*1.4*lim*long)
 if F=='part_missing_inside_the_bounds':X[1]=level(b,T[1],lamp=False)
 if F=='material_lost_at_level_2':X[2]=level(b,T[2],keep=False)
 if F=='chain_stops_early':X=X[:2]
 if F=='level_under_the_floor':X.append(level(b,min(.5*T[-1],.8*floor)))
 I=[i+(F=='level_1_number_missing' and i>0) for i in range(len(X))]
 if F=='level_1_number_missing':style='names'
 if F=='names_and_links_disagree':style='both'
 N=[(f'SK_Demo_LOD{i}' if style!='links' else 'SK_Demo'+'_far'*i,x) for i,x in zip(I,X)]
 if g['nanite'] and not b['extra']:N=[('SM_Demo',X[0])]
 v=X[0][0]['POSITION'];hull=('UCX_SK_Demo',[dict(f=box((0,0,0),(1,1,1))[1],POSITION=box(v.min(0),v.max(0))[0])]);N=[hull] if F=='only_a_hull' else N+[hull];write(path,N,[dict(name=s['material_name'],pbrMetallicRoughness=dict(roughnessFactor=.7)) for s in b['slots'].values()])
 if style!='names' and len(N)>2:j=list(range(1,len(N)-1));link(pathlib.Path(path),j[::-1] if F=='names_and_links_disagree' else j)
MAKE=dict(lod_chain=chain,lod_small_prop=chain,lod_nanite=chain)
def briefs(seed):
 r=np.random.default_rng([seed,95]);B={};u=lambda a,b:round(float(r.uniform(a,b)),3)
 for k in MAKE:
  small=k=='lod_small_prop';cheap=bool(r.random()<.4);floor=int(100 if small else r.choice([500,200,300]));floor=round(floor*(.6 if cheap else 1));steps=int(r.integers(0,2)) if small else int(r.integers(2,4 if floor<600 else 3));L=u(.4,3)
  B[k]=dict(size=[L,round(L*u(.6,1.4),3),round(L*u(.3,.8),3)],lamp=u(.35,.5),cuts=[int(r.integers(5,8)) for _ in range(3)],last=round(floor*u(*((1.2,1.5) if small else (1.08,1.4)))),steps=[u(.42,.54) for _ in range(steps)],style=str(r.choice(['names','links','both'])),extra=bool(r.random()<.5),slots={x:dict(material_name=f'M_Demo_{x}') for x in ['body','crate','mast'][:int(r.integers(2,4))]},
   geometry=dict(nanite=k=='lod_nanite',lod_chain_required=k!='lod_nanite',lod_levels_min=1 if k=='lod_nanite' else 3,lod_keep_ratio=[.35,.6],lod_bounds_max_percent=5,lod_outline_min=[.97,.95,.9],lod_triangles_min=floor))
 return B
def main(O,seed,only=None):
 import grade_lod_chain as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'lod_chain.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,97]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
