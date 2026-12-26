"""Grade modeling answers from the .glb alone. Each check: (name, measured, limit text, passed)."""
import math
import numpy as np
from glb import Glb,weld,open_edges,volume,areas,silhouette,iou
def solid(g,n):
 """Surface facts for one part."""
 m=g.mesh(n);v,f=weld(m['v'],m['f']);a=areas(m['v'],m['f']);c=np.cross(m['v'][m['f'][:,1]]-m['v'][m['f'][:,0]],m['v'][m['f'][:,2]]-m['v'][m['f'][:,0]]);k=np.einsum('ij,ij->i',c,m['n'][m['f']].mean(1))
 return dict(open=open_edges(f),vol=volume(v,f),thin=int((a<1e-10).sum()),agree=float((k[a>1e-10]>0).mean()),tris=len(f))
def stretch(m):
 """How unevenly texture is spread: ratio of the 95th to the 5th percentile of texture density, by area."""
 a=areas(m['v'],m['f']);u=np.c_[m['uv'],np.zeros(len(m['uv']))];d=np.sqrt(areas(u,m['f'])/np.maximum(a,1e-12));o=np.argsort(d);c=np.cumsum(a[o])/a.sum();return float(d[o][np.searchsorted(c,.95)]/max(d[o][np.searchsorted(c,.05)],1e-9))
def door(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));vis=[n for n in g.name if 'mesh' in g.nodes[g.name[n]] and 'colonly' not in n];S={n:solid(g,n) for n in vis}
 add('surface_closed',sum(s['open'] for s in S.values()),'0 open edges',all(s['open']==0 for s in S.values()))
 add('faces_point_outward',min(s['vol'] for s in S.values()),'positive volume, normals agree',all(s['vol']>0 and s['agree']>.99 for s in S.values()))
 add('no_degenerate_faces',sum(s['thin'] for s in S.values()),'0',all(s['thin']==0 for s in S.values()));add('triangle_budget',sum(s['tris'] for s in S.values()),f"<= {b['max_triangles']}",sum(s['tris'] for s in S.values())<=b['max_triangles'])
 sc=max(abs(g.trs(i)[2]-1).max() for i in range(len(g.nodes)));add('scale_applied',sc,'< 0.0001',sc<1e-4)
 d=g.mesh('Door');lo,hi=d['v'].min(0),d['v'].max(0);wd=g.mesh('Door',True)['v'];z=wd.max(0)-wd.min(0);e=max(abs(z[0]-b['width']),abs(wd[:,1].max()-b['height']));add('real_size',e,'within 1 cm of the brief',e<.01)
 hinge=min(abs(lo[0]),abs(hi[0]));add('pivot_on_hinge',hinge,'within 2 cm of the door edge',hinge<.02)
 fr=g.mesh('Frame',True)['v'];mid=fr[(fr[:,1]<.01)];x=np.sort(mid[:,0]);inner=(x[x<b['width']/2].max(),x[x>b['width']/2].min());cl=min(wd[:,0].min()-inner[0],inner[1]-wd[:,0].max());add('door_clears_frame',cl,'0.1 to 1 cm gap',.001<=cl<=.01)
 M=g.world()[g.name['Door']];sw=d['v']@np.array([[0,0,1],[0,1,0],[-1,0,0]]).T;sw=sw@M[:3,:3].T+M[:3,3];lk=max(0,sw[:,0].max()-.0)-b['thickness'];add('opens_clear_of_opening',lk,'under 2 cm left in the opening at 90 degrees',lk<.02)
 W=g.world();r=[];ht=[]
 for s in ('Out','In'):q=W[g.name['Socket_Hand_'+s]][:3,3];r.append(np.linalg.norm(np.clip(q,*(lambda v:(v.min(0),v.max(0)))(g.mesh('Grip_'+s,True)['v']))-q));ht.append(q[1])
 add('hand_sockets_on_grip',max(r),'within 2 cm of the grip',max(r)<.02);add('handle_height',np.mean(ht),'0.85 to 1.1 m',all(.85<=h<=1.1 for h in ht))
 c=g.mesh('Door-colonly');cv,cf=weld(c['v'],c['f']);nrm=np.cross(cv[cf[:,1]]-cv[cf[:,0]],cv[cf[:,2]]-cv[cf[:,0]]);nrm/=np.linalg.norm(nrm,axis=1,keepdims=True)+1e-12;dist=(cv@nrm.T-np.einsum('ij,ij->i',cv[cf[:,0]],nrm)).max()
 add('collision_simple',len(cf),'<= 64 triangles, convex',len(cf)<=64 and dist<1e-3)
 gap=max(abs(cv.min(0)-lo).max(),abs(cv.max(0)-hi).max());add('collision_fits',gap,'within 3 cm of the door',gap<.03)
 st=stretch(d);add('texture_even',st,'density ratio <= 2',st<=2 and d['uv'].min()>-1e-4 and d['uv'].max()<1.0001);return C
def kit(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),5),l,bool(k)));G=b['grid'];ln=[];pv=[];E=[]
 for n in b['pieces']:
  v=g.mesh(n,True)['v'];ln.append(abs(v[:,0].max()-v[:,0].min()-G));pv.append(abs(v[:,0].min()))
  for x in (v[:,0].min(),v[:,0].max()):E.append(np.unique(np.round(v[abs(v[:,0]-x)<1e-4][:,1:],4),axis=0))
 h=lambda a,c:max(np.linalg.norm(a[:,None]-c[None],axis=2).min(1).max(),np.linalg.norm(a[:,None]-c[None],axis=2).min(0).max())
 add('length_on_grid',max(ln),'within 1 mm',max(ln)<1e-3);add('pivot_on_grid_corner',max(pv),'within 1 mm',max(pv)<1e-3);e=max(h(E[0],q) for q in E);add('edge_profiles_match',e,'within 1 mm',e<1e-3)
 s=[solid(g,n) for n in b['pieces']];add('surface_closed',sum(q['open'] for q in s),'0 open edges',all(q['open']==0 and q['vol']>0 for q in s))
 w=g.mesh('WallDoor',True)['v'];q=w[(w[:,1]<.01)&(w[:,0]>.01)&(w[:,0]<G-.01)][:,0];top=w[(w[:,0]>.01)&(w[:,0]<G-.01)&(w[:,1]>1)&(w[:,1]<b['height']-.01)][:,1];o=(q.max()-q.min() if len(q) else 0,top.min() if len(top) else 0);add('player_fits_doorway',min(o[0]-.9,o[1]-2),'at least 0.9 x 2.0 m',o[0]>=.9 and o[1]>=2);return C
def curve(c,u):
 x=np.linspace(0,1,len(c));w=np.clip((u[:,None]-x[:-1])/(x[1]-x[0]),0,1);w=w*w*(3-2*w);return c[0]+(np.diff(c)*w).sum(1)
def vase(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));H=b['height'];m=[g.mesh(f'Vase_LOD{i}',True) for i in range(3)];lo,hi=np.array([-.5*H,0,-.5*H]),np.array([.5*H,H,.5*H]);u=np.linspace(0,1,241)
 def ref(c):r=curve(np.array(c),u)*H;pt=np.r_[np.c_[r,u*H],np.c_[-r,u*H][::-1]];return pt
 from PIL import Image,ImageDraw
 def img(pt):im=Image.new('1',(200,200));ImageDraw.Draw(im).polygon([tuple(q) for q in (pt-[-.5*H,0])*199/H],fill=1);return np.array(im)
 f,s=silhouette(m[0]['v'],m[0]['f'],2,lo,hi),silhouette(m[0]['v'],m[0]['f'],0,lo,hi).T;a,c=iou(f,img(ref(b['front']))),iou(s,img(ref(b['side'])).T if s.shape!=(200,200) else img(ref(b['side'])).T.T)
 add('front_outline_matches',a,'overlap >= 0.96',a>=.96);add('side_outline_matches',c,'overlap >= 0.96',c>=.96)
 v=m[0]['v'];er=[]
 for i,q in enumerate(b['front']):
  z=v[abs(v[:,1]-H*i/(len(b['front'])-1))<H*.012];er+=[abs(z[:,0].max()/H/q-1),abs(z[:,2].max()/H/b['side'][i]-1)]
 add('key_ratios',max(er),'within 4%',max(er)<.04);t=[len(x['f']) for x in m];sh=max(t[i]/t[0]/b['lod_max_share'][i] for i in (1,2));add('detail_levels_cheaper',sh,'each level within its triangle share',sh<=1)
 L=[min(iou(silhouette(m[i]['v'],m[i]['f'],ax,lo,hi),silhouette(m[0]['v'],m[0]['f'],ax,lo,hi)) for ax in (0,1,2)) for i in (1,2)];add('detail_levels_keep_outline',min(L),'overlap >= 0.96',min(L)>=.96)
 # sculpting: away from the sharp rims, smooth the surface and see whether the big form is still there
 w,fa=weld(v,m[0]['f']);e=np.unique(np.sort(np.concatenate([fa[:,[0,1]],fa[:,[1,2]],fa[:,[2,0]]]),1),axis=0);x=w.copy();dg=np.bincount(e.ravel(),minlength=len(w))[:,None]
 for _ in range(12):
  for k in (.5,-.53):
   y=np.zeros_like(x);np.add.at(y,e[:,0],x[e[:,1]]);np.add.at(y,e[:,1],x[e[:,0]]);x=x+k*(y/np.maximum(dg,1)-x)
 mid=(w[:,1]>.05*H)&(w[:,1]<.95*H);d=float(np.sqrt(((x-w)[mid]**2).sum(1).mean())/H);k=min(iou(silhouette(x,fa,ax,lo,hi),silhouette(w,fa,ax,lo,hi)) for ax in (0,2));add('form_survives_smoothing',d,'fine detail only: under 0.4% of height moves, and some detail exists',.0002<d<.004 and k>.97);return C
FAULTS={'door':{'pivot_in_middle':'pivot_on_hinge','hole_in_mesh':'surface_closed','door_jams_in_frame':'door_clears_frame','hand_socket_floats':'hand_sockets_on_grip','collision_is_full_mesh':'collision_simple','collision_too_big':'collision_fits','scale_not_applied':'scale_applied','inside_out':'faces_point_outward','stretched_texture':'texture_even'},
'kit':{'piece_too_short':'length_on_grid','edge_profile_differs':'edge_profiles_match','pivot_off_grid':'pivot_on_grid_corner'},
'vase':{'side_view_ignored':'side_outline_matches','too_wide':'key_ratios','lod_not_reduced':'detail_levels_cheaper','lod_ruins_outline':'detail_levels_keep_outline','detail_breaks_the_form':'form_survives_smoothing'}}
GRADE={'door':door,'kit':kit,'vase':vase}
from grade_interchange import prop as portable_prop # Track 3, Tier A: checks for any .glb, from Blender or elsewhere; run.py lists them under their own area
