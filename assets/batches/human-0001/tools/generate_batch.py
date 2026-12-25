"""Original skeletal prototypes; no source choreography copied. SI units, Y up.
Full spatial two-bone leg IK, explicit world ankle anchors, authored upper-body poses.
"""
import json, hashlib, math, warnings
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from generate_walk import make_rig,traverse,write_hierarchy
from analyze_bvh import read_bvh,fk
BASE=Path(__file__).resolve().parent.parent
FPS=30
# Pose tuple: root x,y,z; spine pitch and chest yaw; left/right arm Z,Y,X; elbow X; head yaw/pitch.
# Z rotation signs: positive for left abduction, negative for right. Negative X lifts toward +Z.
def pose(x=0,y=.94,z=0,pitch=0,twist=0,L=(12,0,0),R=(-12,0,0),le=-15,re=-15,head=0,nod=0):
 return [x,y,z,pitch,twist,*L,*R,le,re,head,nod]
N=pose()
# unique action compositions, no mirrored or speed-only variants
P=[
 ('stunt','brace_crouch_recover','notice imaginary falling scenery; brace; lower; recover',
 [(0,N),(.55,pose(y=.78,pitch=-10,L=(28,0,-30),R=(-28,0,-30),le=-65,re=-65)),(1.2,pose(y=.60,pitch=25,L=(40,0,-55),R=(-40,0,-55),le=-60,re=-60)),(1.75,pose(y=.66,pitch=15,L=(35,0,-35),R=(-35,0,-35),le=-45,re=-45)),(2.7,N)],None),
 ('stunt','dramatic_recoil_recover','theatrical surprise recoil; compress; regain posture',
 [(0,N),(.55,pose(y=.80,z=-.06,pitch=-14,L=(36,0,-15),R=(-40,0,-18),le=-40,re=-40)),(1.0,pose(y=.72,z=-.04,pitch=14,twist=18,L=(25,0,-28),R=(-30,0,-10),le=-60,re=-40)),(1.7,pose(y=.80,pitch=5,head=-12)),(2.7,N)],None),
 ('fighting','stage_duel_salute_bow','fictional noncontact stage salute; theatrical bow; reset',
 [(0,N),(.7,pose(R=(-36,0,-35),re=-75,head=-10)),(1.3,pose(y=.80,pitch=19,R=(-25,0,-15),re=-80,L=(20,0,5))), (2.0,pose(y=.83,R=(-35,0,-30),re=-50)),(2.9,N)],None),
 ('fighting','sparring_round_end_acknowledge','fictional round end; relax raised arms; acknowledge imaginary partner',
 [(0,pose(L=(30,0,-30),R=(-30,0,-30),le=-75,re=-75,y=.78)),(.8,pose(y=.82,L=(24,0,-12),R=(-24,0,-12),le=-35,re=-35)),(1.4,pose(head=12,nod=14,R=(-28,0,-30),re=-55)),(2.5,N)],None),
 ('movement','lateral_step_and_look','shift weight; step to side; turn gaze; settle',
 [(0,N),(.5,pose(x=-.075,y=.79)),(1.15,pose(x=-.035,y=.78,twist=12,head=25,L=(20,0,-8),R=(-18,0,8))), (1.7,pose(x=.14,y=.82,head=15)),(2.5,pose(x=.13,y=.84))],('Left',.5,1.15,.24,0)),
 ('movement','forward_step_and_pause','anticipate; step forward; transfer; pause',
 [(0,N),(.5,pose(x=.075,y=.79,pitch=5)),(1.15,pose(x=.015,y=.78,z=.13,pitch=7,L=(15,0,-18),R=(-15,0,13))), (1.8,pose(y=.83,z=.14,head=10)),(2.6,pose(y=.84,z=.13))],('Right',.5,1.15,0,.28)),
 ('emote','wave_then_nod','raise hand; two wave accents; nod; lower',
 [(0,N),(.65,pose(R=(-58,0,-35),re=-85,head=-8)),(.95,pose(R=(-70,0,-28),re=-83)),(1.25,pose(R=(-48,0,-39),re=-87)),(1.55,pose(R=(-70,0,-28),re=-83,nod=10)),(1.95,pose(R=(-50,0,-20),re=-60,nod=-5)),(2.6,N)],None),
 ('emote','shrug_then_open_palms','uncertainty shrug; open arms; let shoulders fall',
 [(0,N),(.7,pose(y=.85,L=(30,0,-18),R=(-30,0,-18),le=-70,re=-70,head=10)),(1.4,pose(L=(44,0,-8),R=(-44,0,-8),le=-35,re=-35,head=-10)),(2.0,pose(L=(28,0,0),R=(-28,0,0),le=-20,re=-20)),(2.8,N)],None),
 ('combat','victory_raise_and_relax','fictional game victory; two-arm cheer; bow head; reset',
 [(0,N),(.5,pose(y=.79,L=(25,0,-10),R=(-25,0,-10),le=-55,re=-55)),(1.15,pose(y=.85,L=(42,0,-105),R=(-42,0,-105),le=-30,re=-30,nod=-8)),(1.8,pose(L=(35,0,-75),R=(-35,0,-75),le=-55,re=-55,nod=10)),(2.9,N)],None),
 ('combat','game_alarm_scan_and_signal','fictional alert reaction; gaze scan; hand signal; settle',
 [(0,N),(.65,pose(y=.78,pitch=8,head=-32,twist=-12,L=(22,0,-25),R=(-22,0,-25),le=-65,re=-65)),(1.3,pose(y=.80,head=30,twist=15,L=(28,0,-25),R=(-35,0,-50),le=-40,re=-70)),(2.0,pose(y=.82,R=(-40,0,-20),re=-65,head=8)),(2.9,N)],None),
 ('everyday','look_down_pick_and_inspect','look down; bend; reach imaginary item; inspect; return',
 [(0,N),(.55,pose(y=.82,pitch=12,nod=18)),(1.25,pose(y=.62,pitch=31,nod=18,R=(-20,0,-20),re=-12,L=(22,0,-8))), (2,pose(y=.82,pitch=4,R=(-22,0,-45),re=-65,nod=12)),(2.65,pose(R=(-25,0,-35),re=-55,head=-12)),(3.5,N)],None),
 ('everyday','stretch_and_release','shoulder stretch; overhead reach; release and exhale posture',
 [(0,N),(.7,pose(y=.83,L=(35,0,-35),R=(-35,0,-35),le=-40,re=-40)),(1.5,pose(y=.85,pitch=-5,L=(40,0,-105),R=(-40,0,-105),le=-25,re=-25,nod=-8)),(2.25,pose(L=(45,0,-60),R=(-45,0,-60),le=-35,re=-35)),(3.3,N)],None),
]
def sm(u):u=np.clip(u,0,1);return u**3*(10-15*u+6*u*u)
def interpolate(keys,t):
 for (ta,a),(tb,b) in zip(keys,keys[1:]):
  if t<=tb:return np.array(a)+(np.array(b)-np.array(a))*sm((t-ta)/(tb-ta))
 return np.array(keys[-1][1])
def norm(x):return x/np.linalg.norm(x)
def frame_for(d,bend):
 # local -Y along segment; local +X parallel to knee plane normal.
 y=-norm(d);x=norm(np.cross(bend,y));z=np.cross(x,y)
 return np.column_stack((x,y,z))
def leg(h,f):
 d=f-h;r=np.linalg.norm(d)
 if not .05<r<.8999:raise ValueError(f'unreachable ankle {r}')
 u=d/r;v=norm(np.array([0,0,1.])-u*u[2]);k=h+d*.5+v*math.sqrt(.45**2-(r/2)**2)
 A=frame_for(k-h,v);B=frame_for(f-k,v)
 return [Rotation.from_matrix(q).as_euler('ZYX',degrees=True) for q in (A,A.T@B,B.T)]
def generate(i,cat,name,phases,keys,step):
 clipid=f'HAN-20261225-B0001-{i:04d}'; path=BASE/'clips'/f'{clipid}_{name}.bvh';rig=make_rig();names=list(traverse(rig));frames=[];targets=[];contacts=[];roots=[]
 for j in range(round(keys[-1][0]*FPS)+1):
  t=j/FPS;v=interpolate(keys,t);root=v[:3];roots.append(root);rot={n:np.zeros(3) for n in names}
  rot['Spine']=[0,0,v[3]*.55];rot['Chest']=[0,v[4],v[3]*.45];rot['Neck']=[0,v[13]*.5,v[14]*.5];rot['Head']=[0,v[13]*.5,v[14]*.5]
  rot['LeftArm']=v[5:8];rot['RightArm']=v[8:11];rot['LeftForeArm']=[0,0,v[11]];rot['RightForeArm']=[0,0,v[12]]
  fs=[];cs=[]
  for side,sign in [('Left',1),('Right',-1)]:
   f=np.array([sign*.12,.07,0.]);c=True
   if step and step[0]==side:
    _,a,b,dx,dz=step;u=np.clip((t-a)/(b-a),0,1);f+=np.array([dx*sm(u),.085*math.sin(math.pi*u)**2,dz*sm(u)]);c=not a<t<b
   h=root+np.array([sign*.095,0,0])
   for n,r in zip(('UpLeg','Leg','Foot'),leg(h,f)):rot[side+n]=r
   fs.append(f);cs.append(c)
  targets.append(fs);contacts.append(cs);frames.append([*root,*np.concatenate([rot[n] for n in names])])
 path.write_text('\n'.join(['HIERARCHY',*write_hierarchy(rig),'MOTION',f'Frames: {len(frames)}',f'Frame Time: {1/FPS:.12f}',*(' '.join(f'{x:.7f}' for x in f) for f in frames)])+'\n')
 joints,ch,vals,dt,sha=read_bvh(path);pos,rots=fk(joints,ch,vals,1);ids={n:k for k,(n,p,o) in enumerate(joints)};feet=pos[:,[ids['LeftFoot'],ids['RightFoot']]];contacts=np.array(contacts);target=np.array(targets)
 err=float(np.linalg.norm(feet-target,axis=-1).max());pair=contacts[1:] & contacts[:-1];slip=float(np.linalg.norm(np.diff(feet,axis=0),axis=-1)[pair].max());bone=max(float(np.abs(np.linalg.norm(pos[:,n]-pos[:,p],axis=-1)-np.linalg.norm(o)).max()) for n,(_,p,o) in enumerate(joints) if p>=0)
 angular=np.rad2deg(np.arccos(np.clip((np.einsum('fmij,fmij->fm',rots[:-1],rots[1:])-1)/2,-1,1)))/dt
 knee_angles=[float(np.max(np.rad2deg(np.arccos(np.clip((np.trace(rots[:,ids[s+'Leg']],axis1=1,axis2=2)-1)/2,-1,1))))) for s in ['Left','Right']]
 # Geometric proxy only: root horizontal lies within expanded stance bounds; not COM dynamics.
 root=np.array(roots);balance=[]
 for j in range(len(root)):
  support=feet[j,contacts[j]][:,[0,2]];x=root[j,[0,2]]
  balance.append(float(np.linalg.norm(np.maximum(np.maximum(support.min(0)-x,x-support.max(0)),0))))
 floor=float(pos[:,[ids['LeftToe'],ids['RightToe']],1].min())
 hand_clear=min(float(np.linalg.norm(pos[:,ids[s+'Hand']]-pos[:,ids['Chest']],axis=1).min()) for s in ['Left','Right'])
 metrics=dict(ankle_target_error_m=err,planted_frame_slip_m=slip,bone_length_error_m=bone,max_local_angular_speed_deg_s=float(angular.max()),knee_rotation_max_deg=max(knee_angles),root_outside_support_bbox_max_m=max(balance),toe_floor_min_m=floor,minimum_hand_to_chest_center_m=hand_clear)
 checks=dict(ankle=err<.0001,slip=slip<.0001,bones=bone<.0001,angular_speed=angular.max()<720,knee=max(knee_angles)<150,root_balance_proxy=max(balance)<.20,toe_floor=floor>-.001,hand_chest_proxy=hand_clear>.05)
 return dict(id=clipid,category=cat,name=name,phase_description=phases,file='clips/'+path.name,sha256=sha,frames=len(vals),fps=FPS,duration_s=(len(vals)-1)/FPS,original_synthetic=True,source='Hand-authored pose curves and spatial IK; no mocap/video sequence copied',numerical_checks={k:bool(x) for k,x in checks.items()},metrics=metrics,numerical_validated=bool(all(checks.values())),visually_reviewed=False,training_approved=False,limitations=['Simplified skeleton without mesh, fingers, actual props or measured COM; collision/balance proxies only. Requires visual/retarget review and training acceptance.'])
def main():
 results=[]
 for i,x in enumerate(P,1):
  try:
   r=generate(i,*x);results.append(r);print(r['id'],r['category'],r['numerical_validated'],r['metrics'],flush=True)
  except Exception as e:print('FAILED',i,str(e),flush=True)
 (BASE/'batch-manifest.json').write_text(json.dumps({'batch_id':'B0001','clips':results,'counts':{'authored':len(P),'exported':len(results),'numerically_validated':sum(r['numerical_validated'] for r in results),'visually_reviewed':0,'training_approved':0,'training_gate_target':5000,'training_executed':False}},indent=2)+'\n')
if __name__=='__main__':main()
