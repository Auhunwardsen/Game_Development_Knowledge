"""Motion and camera files with a resolved spec, plus broken twins, for grade_locomotion_camera.py. NumPy and SciPy only. Usage: make_locomotion_camera.py OUT SEED
locomotion: clips by speed and direction, foot locks, springs, a ragdoll. camera_rig: arm, FOV, focus, shake and rail. motion_pack: a folder with both. Each fault is sized from the limits of its own brief."""
import json,math,pathlib,sys
import numpy as np
from make_character_rig import run
BONES=[('pelvis',None,12),('spine','pelvis',14),('head','spine',5),('thigh_l','pelvis',8),('thigh_r','pelvis',8),('calf_l','thigh_l',4),('calf_r','thigh_r',4),('arm_l','spine',3),('arm_r','spine',3)]
def spring(n,how,z,f,dt,m):
 """A spring with damping ratio z and step factor f = omega dt."""
 w=f/dt;return dict(name=n,stiffness=round(m*w*w,6),damping=round(2*z*m*w,6),mass=m,integrator=how)
def clips(b,F=None):
 w,r=b['walk'],b['run'];X=[('idle',0,0),('walk_f',w,0),('run_f',r,0),('walk_b',b['back'],180),('strafe_l',b['side'],-90),('strafe_r',b['side'],90)]
 if b['diagonals'] and F!='run_far_from_every_clip':X+=[('walk_fl',w,-45),('walk_fr',w,45),('walk_bl',b['back'],-135),('walk_br',b['back'],135)]
 if F in('no_left_strafe','no_strafe_at_all'):X=[x for x in X if x[0] not in(('strafe_l','walk_fl','walk_bl') if F=='no_left_strafe' else ('strafe_l','strafe_r'))]
 if F=='strafes_swapped':X=[(n,v,-d if n[:6]=='strafe' else d) for n,v,d in X]
 if F=='run_at_walking_speed':X=[(n,round(1.2*w,3) if n=='run_f' else v,d) for n,v,d in X]
 if F=='run_far_from_every_clip':X=[(n,round(14*w,3) if n=='run_f' else v,d) for n,v,d in X]
 return X
def move(b,r,F=None):
 from scipy.spatial import Delaunay
 e=b['animation'];dt=1/b['hz'];X=clips(b,F);P=np.array([[v*math.sin(math.radians(d)),v*math.cos(math.radians(d))] for _,v,d in X]);T=None
 if (b['triangles'] or F=='triangle_missing') and F!='no_strafe_at_all':
  q=Delaunay(P).simplices;a=P[q];k=abs((a[:,1,0]-a[:,0,0])*(a[:,2,1]-a[:,0,1])-(a[:,1,1]-a[:,0,1])*(a[:,2,0]-a[:,0,0]))>1e-6;T=q[k].tolist()
  if F=='triangle_missing':T.pop(int(r.integers(len(T))))
 u=lambda a,c:round(float(r.uniform(a,c)),4);lo,hi=e['foot_ik']['release_s'];most=e['foot_ik']['lock_speed_max_mps'];swing=hi+u(.02,.2);L=[];stance=u(.25,.6);t=u(0,.1);half=(stance+swing)/2
 for i in range(b['steps']):L.append(dict(foot='LR'[i%2],start_s=round(t+i*half,4),end_s=round(t+i*half+stance,4),speed_mps=u(0,.95*most),**({'release_s':u(lo+1e-3,hi-1e-3)} if b['releases'] else {})))
 i=int(r.integers(1,len(L)-1))
 if F=='same_foot_twice':L[i]['foot']=L[i-1]['foot']
 if F=='locked_foot_slides':L[i]['speed_mps']=round(1.3*most,4)
 if F=='lets_go_too_late':L[i]['end_s']=round(L[i+2]['start_s']-.6*lo,4) if i+2<len(L) else L[i]['end_s'];L[i].pop('release_s',None);L[i-1]['end_s']=round(L[i+1]['start_s']-.6*lo,4);L[i-1].pop('release_s',None)
 a,c=e['spring']['damping_ratio'];top=e['spring']['step_factor_max'];K=[]
 for n in b['springs']:
  how=str(r.choice(['explicit','semi_implicit','exact']));z=u(max(a,.5)*1.02,min(c,1.2)*.98) if how=='explicit' else u(a*1.02,c*.98)
  f=min(z,1/(z+math.sqrt(max(z*z-1,0)))) if how=='explicit' else math.sqrt(z*z+1)-z if how=='semi_implicit' else 1.5 # the largest step factor that is still stable at 2 dt
  K.append(spring(n,how,z,u(.1,.85)*(f if how=='exact' else min(f,top)),dt,u(.2,5)))
 i=int(r.integers(len(K)));n=K[i]['name'];m=K[i]['mass']
 if F in('spring_blows_up','unstable_spring'):z=max(a,.4);K[i]=spring(n,'explicit',z,2.15*z,dt,m)
 if F=='stable_only_at_the_full_rate':z=max(a,.4);K[i]=spring(n,'explicit',z,u(1.15,1.8)*z,dt,m)
 if F=='step_too_long_for_the_spring':K[i]=spring(n,'semi_implicit',a*1.05,1.12*top,dt,m)
 if F=='spring_never_settles':K[i]=spring(n,'exact',.75*a,.3,dt,m)
 low=e['ragdoll']['damping_min'];R=[dict(name=n,parent=p,mass_kg=round(g*b['weight']/70,3),linear_damping=u(low*1.05,low*4),angular_damping=u(low*1.05,low*8),swing_deg=u(20,80),twist_deg=[u(-60,-5),u(5,60)]) for n,p,g in BONES];i=int(r.integers(1,len(R)))
 if F=='ragdoll_without_damping':R[i]['angular_damping']=round(.5*low,4)
 if F=='twist_limits_swapped':R[i]['twist_deg'].reverse()
 if F=='ragdoll_in_two_parts':R[i]['parent']=None
 return dict(dt=dt,blendspace=dict(axes=e['blendspace']['axes'],samples=[dict(clip=n,speed_mps=v,direction_deg=d) for n,v,d in X],triangles=T),foot_ik=dict(locks=L),springs=K,ragdoll=R)
def corner(n,w,ax,q=16/9):t=math.tan(math.radians(w/2));h,v=(t,t/q) if ax=='horizontal' else (t*q,t);return n*math.sqrt(1+h*h+v*v)
def camera(b,r,F=None):
 e=b['camera'];u=lambda a,c:round(float(r.uniform(a,c)),4);most,s=e['fov_kick_deg_max'],e['fov_kick_s_max'];base=u(*e['fov_base_deg']);K=[dict(event=n,add_deg=u(.2*most,.98*most),in_s=u(.03,.6*s),out_s=u(.3*s,.98*s)) for n in('sprint','dash','landing')[:b['kicks']]];w=base+max(k['add_deg'] for k in K);n=e['near_clip_m'] if F or r.random()<.5 else round(.6*e['near_clip_m'],4)
 A=dict(length_m=u(*e['arm_length_m']),probe_radius_m=round(max(e['arm_probe_radius_m'],corner(n,w,e['fov_axis']))*u(1.01,1.4),4),return_s=u(*e['arm_return_s']),collision_layers=['world','vehicles'][:b['layers']],near_clip_m=n);d=e['dof_pull_s_min'];D=[dict(from_m=u(1,4),to_m=u(5,20),pull_s=u(1.02*d,6*d),aperture=float(r.choice([1.4,2.8,4,5.6]))) for _ in range(b['pulls'])];q=e['shake_deg_max'];H=[dict(event=k,pitch_deg=u(.1*q,.97*q),yaw_deg=u(.1*q,.97*q),roll_deg=u(0,.6*q),seconds=u(.1,.6),hz=u(8,25)) for k in('explosion','landing')]
 m=b['rail_points'];x=np.linspace(0,1,m);way=x*x*(3-2*x)*b['rail_m'] if b['ease'] else x*b['rail_m'];g=b['bend'];P=np.c_[way,1.6+.2*np.sin(way/b['rail_m']*np.pi),g*np.sin(way/b['rail_m']*np.pi/2)];t=np.r_[0,x[1:]*b['rail_s']]
 i=int(r.integers(len(K)))
 if F in('probe_smaller_than_the_near_plane','probe_forgets_the_kick'):
  # a longer near plane is allowed by this brief's own limit, so only the probe is wrong
  A['probe_radius_m']=round(max(e['arm_probe_radius_m'],corner(n,base,e['fov_axis'])) if F=='probe_forgets_the_kick' else .8*max(e['arm_probe_radius_m'],corner(n,w,e['fov_axis'])),4)
 if F=='no_collision_layer':A['collision_layers']=[]
 if F=='arm_too_long':A['length_m']=round(1.15*e['arm_length_m'][1],3)
 if F=='arm_snaps_back':A['return_s']=round(.5*e['arm_return_s'][0],4)
 if F=='kick_too_strong':K[i]['add_deg']=round(1.2*most,3)
 if F=='kick_too_slow':K[i]['out_s']=round(1.3*s,3)
 if F=='focus_jumps':D[int(r.integers(len(D)))]['pull_s']=round(.6*d,4)
 if F=='shake_too_strong':H[int(r.integers(2))]['yaw_deg']=round(-1.25*q,3)
 if F=='rail_time_runs_back':j=int(r.integers(1,m-1));t[j]=t[j+1]+.05*b['rail_s']/m
 if F=='rail_speed_doubles':j=m//2;P=np.c_[x*b['rail_m'],0*x+1.6,0*x];t=np.r_[x[:j+1],x[j]+(x[j+1:]-x[j])/2]*b['rail_s']
 J=dict(arm=A,fov=dict(base_deg=base,kicks=K),dof=D,shake=H,rails=[dict(name='intro',points=P.round(5).tolist(),times=t.round(6).tolist())])
 if F=='key_misspelled':J['arm']['probe_radius']=.3
 return J
put=lambda f:lambda path,b,r,F=None:pathlib.Path(path).write_text(json.dumps(f(b,r,F),indent=1))
def both(path,b,r,F=None):path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);put(move)(path/'locomotion.json',b,r,F);put(camera)(path/'camera.json',b,r,F)
MAKE=dict(locomotion=put(move),camera_rig=put(camera),motion_pack=both)
# damping ratio, lock speed, arm, FOV, kick in degrees and seconds, shake, near clip, FOV axis
STYLE=dict(tactical=([.3,1.5],.05,[1.5,4],[60,90],10,.3,2,.05,'horizontal'),stylized=([.25,1.5],.05,[2,6],[50,80],15,.4,3,.05,'horizontal'),retro=([.3,1.5],.1,[1.5,4],[45,70],5,.4,2,.05,'horizontal'),vertical=([.3,1.5],.03,[1.5,4],[55,75],15,.4,3,.1,'vertical'))
def briefs(seed):
 r=np.random.default_rng([seed,131]);u=lambda a,b:round(float(r.uniform(a,b)),3);B={}
 for k in MAKE:
  s=str(r.choice(list(STYLE)));z,lock,arm,fov,kd,ks,sh,near,ax=STYLE[s];w=u(1.2,1.8)
  if k=='motion_pack':s='vertical';z,lock,arm,fov,kd,ks,sh,near,ax=STYLE[s]
  B[k]=dict(style=s,animation=dict(blendspace=dict(axes=['speed','direction'],required=['idle','walk_f','run_f','walk_b','strafe_l','strafe_r'],gap_max=.5),foot_ik=dict(lock_speed_max_mps=lock,release_s=[.05,.3]),spring=dict(damping_ratio=z,step_factor_max=1.),ragdoll=dict(damping_min=.05)),camera=dict(arm_length_m=arm,arm_probe_radius_m=.15,arm_return_s=[.1,.6],near_clip_m=near,fov_axis=ax,fov_base_deg=fov,fov_kick_deg_max=kd,fov_kick_s_max=ks,dof_pull_s_min=.2,shake_deg_max=sh),
   hz=int(r.choice([30,60,120])),walk=w,run=round(w*u(1.8,4.2),3),back=round(w*u(.8,1),3),side=round(w*u(.85,1),3),diagonals=bool(r.random()<.5),triangles=bool(r.random()<.6),steps=int(r.integers(4,9)),releases=bool(r.random()<.6),springs=['weapon_sway','hair_tip','camera_bob','antenna'][:int(r.integers(1,5))],weight=u(50,110),kicks=int(r.integers(1,4)),layers=int(r.integers(1,3)),pulls=int(r.integers(1,4)),rail_points=int(r.integers(10,31)),rail_m=u(3,20),rail_s=u(2,9),ease=bool(r.random()<.6),bend=u(0,2))
 return B
def main(O,seed,only=None):
 import grade_locomotion_camera as G
 run(O,seed,only,'locomotion_camera',G,MAKE,briefs,133)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
