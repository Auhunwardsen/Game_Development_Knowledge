"""Skinned limbs with a resolved spec, plus broken twins, for grade_deformation_topology.py. NumPy only, no Blender. Usage: make_deformation_topology.py OUT SEED
bend_limb: finger to thigh size, any direction in space, a UV seam along it, one of three ways to cut the quads. bend_pole_far: the same with a 6-edge point far from the bend. bend_cage: with its .obj cage. bend_retro: few sides, one bending ring or none, retro limits. bend_rigid: a crate without a skin, or with a lid that rests on it.
The limits come from tools/resolve_spec.py, so a limit made too loose in harness/ontologies/geometry.json lets a twin slip and this exam fails."""
import json,pathlib,sys
import numpy as np
H=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H.parent/'tools')]
from make_interchange import normals
from make_lookdev import box
from make_mesh3d import pack
import resolve_spec
DIAG='same','alternating','random'
def limb(path,b,r,F=None):
 """A tube of quads along Y, bent at its middle ring, then turned as the brief says."""
 S,n=b['sides'],b['rings'];R=b['radius_m'];L=b['spacing']*R*(n-1);m=n//2;y=np.repeat(np.linspace(0,L,n),S);a=np.tile(np.arange(S)*2*np.pi/S,n);k=R*(1-(1-b['taper'])*y/L);v=np.c_[k*np.cos(a),y,b['oval']*k*np.sin(a)];q=[[i*S+j,(i+1)*S+j,(i+1)*S+(j+1)%S,i*S+(j+1)%S] for i in range(n-1) for j in range(S)];j=b['at'];ring=slice(m*S,(m+1)*S);above=slice((m+1)*S,(m+2)*S)
 s=np.clip((y-L/2)/(b['width']*R)+.5,0,1) if b['width'] else (y>=L/2-1e-9)*1.;s=s*s*(3-2*s);pivot=L/2-(0 if b['width'] else b['spacing']*R/2)
 if F=='hard_weights_look_rigid':s=(y>=L/2-1e-9)*1.
 if F=='one_point_left_behind':s[next(i for i in range(n) if s[i*S]>=.95)*S+j]=0 # on the first ring that moves fully, so it is far from the hinge for every size
 if F=='pivot_off_the_crease':pivot+=1.7*R
 if F=='crease_ring_collapsed':v[ring]=v[above]
 if F=='crease_ring_almost_collapsed':v[ring]=v[above]*.998+v[ring]*.002
 if F=='sliver_on_crease':v[m*S+j]=v[m*S+j]*.002+v[m*S+(j+1)%S]*.998
 if F=='crease_pinched_to_40_percent':v[ring]*=[.4,1,.4]
 if b['pole_ring'] or F=='six_pole_on_crease': # a quad closed along its diagonal leaves a point with 6 edges
  k=(b['pole_ring'] or m)*S+j;A,_,C,_=q[k];v[A]=(v[A]+v[C])/2;s[A]=(s[A]+s[C])/2;q=[[A if x==C else x for x in p] for i,p in enumerate(q) if i!=k]
 cut=[i%2 if b['diagonals']=='alternating' else int(r.integers(2)) if b['diagonals']=='random' else 0 for i in range(len(q))];f=np.array([t for (A,B,C,D),c in zip(q,cut) for t in (((A,B,D),(B,C,D)) if c else ((A,B,C),(A,C,D)))]);keep=np.unique(f);new=np.zeros(len(v),int);new[keep]=np.arange(len(keep));cage,faces=v.copy(),[list(p) for p in q]
 if F=='ngon_on_crease':A,B=(next(p for p in faces if p[0]==m*S+x and p[3]==m*S+(x+1)%S) for x in (j,(j+1)%S));faces=[p for p in faces if p is not A and p is not B]+[[A[0],A[1],A[2],B[2],B[3],B[0]]]
 if F=='cage_from_another_mesh':
  if b['other']=='one_point_moved':cage[m*S+j,0]+=.03*R
  if b['other']=='half_a_quad_missing':faces[m*S+j]=faces[m*S+j][:3]
  if b['other']=='one_ring_fewer':faces=faces[:-S]
 # the UV seam: one column of points is written twice
 e=(j+S//2)%S;seam=[i for i in range(len(keep)) if keep[i]%S==e];right=(e+1)%S;copy={x:len(keep)+i for i,x in enumerate(seam)};f=np.array([[copy.get(new[x],new[x]) if any(z%S==right for z in t) else new[x] for x in t] for t in f.tolist()]);u=((keep%S)-e-.5)%S;uv=np.c_[(u+.5)/S%1,y[keep]/L];uv=np.r_[uv,uv[seam]*[0,1]];uv[seam,0]=1.;v,s=np.r_[v[keep],v[keep][seam]],np.r_[s[keep],s[keep][seam]]
 if F=='weights_split_at_uv_seam':z=np.arange(len(s))>=len(keep);z&=(s>.05)&(s<.95);s[z]=np.where(s[z]>.5,s[z]-.25,s[z]+.25)
 if F=='cut_open_between_two_bones': # every triangle follows one bone; the points between the two are written twice
  up=y[keep];up=np.r_[up,up[seam]][f].mean(1)>L/2;w,t=np.unique(f*2+up[:,None],return_inverse=True);v,uv,s,f=v[w//2],uv[w//2],w%2*1.,t.reshape(-1,3)
 if F=='every_triangle_split_in_three':c=np.arange(len(f))+len(v);v,s,uv=(np.concatenate([x,x[f].mean(1)]) for x in (v,s,uv));f=np.concatenate([np.c_[f[:,x],f[:,(x+1)%3],c] for x in range(3)])
 T=np.linalg.qr(np.array(b['turn'],float))[0];T*=np.linalg.det(T);piv=np.array([[0,0,0],[0,pivot,0]])@T.T;v=v@T.T;ib=np.tile(np.eye(4),(2,1,1));ib[:,:3,3]=-piv;w=np.c_[1-s,s,s*0,s*0]*(.8 if F=='weights_add_to_80_percent' else 1)
 pack(path,[dict(name='SK_Limb',mesh=0,skin=0),dict(name='upper',children=[2]),dict(name='lower',translation=piv[1].tolist())],[[dict(v=v,f=f,n=normals(v,f),uv=uv,joints=np.tile([0,1,0,0],(len(v),1)),weights=w)]],skins=[([1,2],ib)])
 if b['cage']:used=sorted({x for p in faces for x in p});at={x:i+1 for i,x in enumerate(used)};pathlib.Path(path).with_suffix('.obj').write_text(''.join('v %.9g %.9g %.9g\n'%tuple(x) for x in cage[used]@T.T)+''.join('f '+' '.join(str(at[x]) for x in p)+'\n' for p in faces))
def rigid(path,b,r,F=None):
 w,h,d=b['size_m'];A=box((0,0,0),(w,h,d),3);B=box((0,h,0),(w,h*1.2,d),3);P=[dict(v=v,f=f,n=normals(v,f),uv=q,**(dict(joints=np.tile([i,0,0,0],(len(v),1)),weights=np.tile([1.,0,0,0],(len(v),1))) if b['skin'] else {})) for i,(v,f,q) in enumerate((A,B))];ib=np.tile(np.eye(4),(2,1,1));ib[1,1,3]=-h
 if b['skin']:pack(path,[dict(name='SM_Crate',mesh=0,skin=0),dict(name='base',children=[2]),dict(name='lid',translation=[0,h,0])],[P],skins=[([1,2],ib)])
 else:pack(path,[dict(name='SM_Crate',mesh=0)],[P])
MAKE=dict(bend_limb=limb,bend_pole_far=limb,bend_cage=limb,bend_retro=limb,bend_rigid=rigid)
def briefs(seed):
 r=np.random.default_rng([seed,83]);u=lambda a,b:round(float(r.uniform(a,b)),4);i=lambda a,b:int(r.integers(a,b));genre=[None,'tactical_fps','stylized_rpg','toy_plastic','aaa_nanite']
 def spec(asset,genre,**o):q=dict(asset=asset,overrides={'geometry.'+k:v for k,v in o.items()})|({'genre':genre} if genre else {});return dict(request=q,geometry=resolve_spec.plain(resolve_spec.resolve(q))['geometry'])
 def one(k,g,**o):S=i(8,21);return spec('soldier',g,**o)|dict(sides=S,rings=2*i(6,10)+1,radius_m=u(.007,.09),spacing=u(.35,.6),width=u(1.8,2.8),taper=u(.75,1),oval=u(.75,1),at=i(0,S),turn=r.normal(size=(3,3)).round(3).tolist(),diagonals=DIAG[(seed+k)%3],pole_ring=0,cage=False)
 low=one(3,'retro_ps1');low.update(sides=i(5,8),rings=2*i(3,5)+1,spacing=u(1,1.4),at=0);low['width']=0 if r.random()<.5 else round(2*low['spacing']*.98,4) # hard weights, or one ring that bends
 return dict(bend_limb=one(0,genre[i(0,5)]),bend_pole_far=one(1,genre[i(0,5)])|dict(pole_ring=1),bend_cage=one(2,genre[i(0,5)],quad_cage_required=True)|dict(cage=True,other=('one_point_moved','half_a_quad_missing','one_ring_fewer')[i(0,3)]),bend_retro=low,bend_rigid=spec('crate',genre[i(1,5)])|dict(size_m=[u(.3,2),u(.3,1),u(.3,2)],skin=bool(r.random()<.5)))
def main(O,seed,only=None):
 import grade_deformation_topology as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'deformation_topology.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]) if only is None else (only,):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,89]),F)
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
