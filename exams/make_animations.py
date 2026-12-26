"""Build rigs and clips in Blender for the animation exam, with broken twins. Usage: BPY_PYTHON make_animations.py OUT SEED [good]   (good: skip the broken twins)"""
import bpy,bmesh,json,math,os,pathlib,sys
import numpy as np
from mathutils import Matrix,Vector,Quaternion
O=pathlib.Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True);R=np.random.default_rng([int(sys.argv[2]),2]);u=lambda a,b,n=3:round(float(R.uniform(a,b)),n);FPS=60
BR=dict(biped=dict(height=u(1.55,1.95),walk_speed=u(1.0,1.5),jog_speed=u(2.4,3.2),sprint_speed=u(5,7),jump_height=u(.35,.6),crate=[u(.42,.5),u(1.0,1.2)]),quadruped=dict(speed=u(1,2)),swimmer=dict(waves=u(.8,1.2)),robot=dict(target=[u(-1.5,1.5),u(-.9,-.3),u(.6,1.4)]))
s=BR['biped']['height']/1.8;OFF=lambda lesson:lesson in os.environ.get('DROP_LESSON','').split(',') # harness/ablate.py removes one lesson to see if it matters
st=lambda x:max(0.,min(1.,x))**2*(3-2*max(0.,min(1.,x)))
ALL=lambda x,kind:() if os.environ.get('ONLY_KIND') not in (None,'',kind) else x if len(sys.argv)<4 else (None,)
def rig(B,name,F=None):
 """B: bone name -> head, tail, parent. Returns the armature with one simple skinned capsule body."""
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=FPS;a=bpy.data.armatures.new(name);o=bpy.data.objects.new(name,a);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
 for n,(h,t,p) in B.items():
  e=a.edit_bones.new(n);e.head,e.tail=h,t;e.parent=a.edit_bones[p] if p else None;d=Vector(t)-Vector(h);e.align_roll(Vector((0,-1,0)) if abs(d.y)<.9*d.length else Vector((0,0,1)))
 bpy.ops.object.mode_set(mode='OBJECT');bm=bmesh.new();own=[]
 for n,(h,t,p) in B.items():
  if n in ('root','base') and F!='control_bone_shows' and not OFF('hide-control-bones'):continue # control bones must not show; one was visible as a stump on the floor
  h,t=Vector(h),Vector(t);k=len(bm.verts);r1,r2={'head':(.07,.1),'neck':(.05,.05),'spine':(.09,.14),'hips':(.12,.1),'thigh':(.075,.055),'shin':(.055,.035),'arm':(.045,.038),'forearm':(.038,.03),'hand':(.035,.025),'foot':(.035,.03),'eye':(.018,.018),'body':(.13,.15),'up':(.055,.04),'low':(.04,.028),'paw':(.035,.03)}.get(n.split('.')[0],(.04,.03));q=(t-h).to_track_quat('Z','Y').to_matrix().to_4x4();bmesh.ops.create_cone(bm,cap_ends=True,segments=8,radius1=r1,radius2=r2,depth=(t-h).length,matrix=Matrix.Translation((h+t)/2)@q);own+=[n]*(len(bm.verts)-k)
 me=bpy.data.meshes.new('Body');bm.to_mesh(me);bm.free();b=bpy.data.objects.new('Body',me);bpy.context.scene.collection.objects.link(b);b.parent=o
 for n in B:b.vertex_groups.new(name=n).add([i for i,w in enumerate(own) if w==n],1,'REPLACE')
 b.modifiers.new('A','ARMATURE').object=o
 for pb in o.pose.bones:pb.rotation_mode='QUATERNION'
 return o
class Pose:
 def __init__(s,o):s.o=o;s.rest={b.name:b.matrix_local.to_3x3() for b in o.data.bones}
 def turn(s,n,axis,a):r=s.rest[n];s.o.pose.bones[n].rotation_quaternion=(r.inverted()@Matrix.Rotation(a,3,axis)@r).to_quaternion()
 def move(s,n,v):s.o.pose.bones[n].location=s.rest[n].inverted()@Vector(v)
 def clear(s):
  for b in s.o.pose.bones:b.rotation_quaternion=(1,0,0,0);b.location=(0,0,0)
def clip(o,name,sec,f,extra=None):
 a=bpy.data.actions.new(name);a.use_fake_user=True;o.animation_data_create().action=a;n=round(sec*FPS)
 for i in range(n+1):
  P.clear();f(i/FPS)
  for b in o.pose.bones:b.keyframe_insert('rotation_quaternion',frame=i);b.keyframe_insert('location',frame=i)
def save(n):bpy.ops.export_scene.gltf(filepath=str(O/(n+'.glb')),export_format='GLB',export_yup=True,export_animation_mode='ACTIONS',export_force_sampling=True)
# ---- biped. Faces -Y. Hip height, leg and arm lengths scale with height.
L1=L2=.44*s;HIP=.93*s;ANK=.07*s
B={'root':((0,0,0),(0,0,.1),None),'hips':((0,0,HIP),(0,0,HIP+.14*s),'root'),'spine':((0,0,HIP+.14*s),(0,0,1.45*s),'hips'),'neck':((0,0,1.45*s),(0,0,1.53*s),'spine'),'head':((0,0,1.53*s),(0,0,1.8*s),'neck')}
for q,x in (('L',.1*s),('R',-.1*s)):
 B['thigh.'+q]=((x,0,HIP),(x,0,HIP-L1),'hips');B['shin.'+q]=((x,0,HIP-L1),(x,0,HIP-L1-L2),'thigh.'+q);B['foot.'+q]=((x,0,HIP-L1-L2),(x,-.17*s,.02),'shin.'+q)
 B['arm.'+q]=((2*x,0,1.42*s),(2*x,0,1.14*s),'spine');B['forearm.'+q]=((2*x,0,1.14*s),(2*x,0,.88*s),'arm.'+q);B['hand.'+q]=((2*x,0,.88*s),(2*x,0,.78*s),'forearm.'+q);B['eye.'+q]=((x*.35,-.09*s,1.68*s),(x*.35,-.13*s,1.68*s),'head')
def leg(q,f,h,hz,back=False):
 """Put the ankle f meters ahead of and h meters above the ground, with the hip at height hz."""
 d=hz-h;D=min(math.hypot(f,d),(L1+L2)*.9995);a=math.atan2(f,d)+math.acos(max(-1,min(1,(L1*L1+D*D-L2*L2)/(2*L1*D))));k=math.pi-math.acos(max(-1,min(1,(L1*L1+L2*L2-D*D)/(2*L1*L2))));g=math.atan2(f,d);a,k=(2*g-a,-k) if back else (a,k);P.turn('thigh.'+q,'X',-a);P.turn('shin.'+q,'X',k);P.turn('foot.'+q,'X',a-k)
def step(p,v,c,duty,lift):
 half=v*c*duty/2;p%=1
 if p<duty:return half-v*c*p,ANK
 w=(p-duty)/(1-duty);m=-v*c*(1-duty);return -half*(2*w**3-3*w*w+1)+m*(w**3-2*w*w+w)+half*(3*w*w-2*w**3)+m*(w**3-w*w),ANK+lift*math.sin(math.pi*w)**(2 if OFF('lift-foot-first') else 1.2) # rises quickly, so the foot never skims the floor
GA={'walk':(1.0,.6,.1,.05,.012,.03,.42),'jog':(.72 if OFF('whole-frame-cycles') else 44/60,.36,.22,.09,.03,.1,.7),'sprint':(.5,.2,.34,.11,.03,.26,1.05)}
def cycle(n):
 """Seconds per cycle, in whole frames. A short or fast walker takes quicker steps: a stride over three quarters of the body height lifts the foot early."""
 return GA[n][0] if n!='walk' or OFF('step-fits-leg') else min(GA[n][0],math.floor(60*.75*1.8*s/BR['biped']['walk_speed'])/60)
def gait(n,F):
 c,duty,lift,drop,bob,lean,arm=GA[n];v=BR['biped'][n+'_speed'];c=cycle(n)*(1.7 if F=='stride_too_long' and n=='walk' else 1)
 if F=='feet_slide' and n=='walk':v*=.8
 if F=='no_flight' and n=='jog':duty=.6;c=24/60
 if F=='sprint_like_jog' and n=='sprint':duty=.38;lean=.08
 def f(t):
  p=t/c;ph=p if F!='loop_pops' or n!='walk' else p*.93
  # hips are lowest just after each foot lands and highest between steps in a walk; running has them highest in flight
  z=HIP-drop*s-bob*s*math.cos(4*math.pi*(ph-(.05 if n=='walk' else duty/2)));z=HIP-(drop+bob)*s if F=='hips_stay_flat' and n=='walk' else z;P.move('hips',(0,0,z-HIP))
  for q,o in (('L',0),('R',.5)):a,h=step(ph+o,v,c,duty,lift*s);leg(q,a,h,z,back=F=='knees_bend_backward' and n=='walk')
  w=2*math.pi*(ph-duty/2+.25 if OFF('arms-opposite-legs') else ph+.25);P.turn('spine','X',lean);P.turn('head','X',-lean*.7);sg=-1 if F=='arms_same_side' and n=='walk' else 1
  for q,o in (('L',1),('R',-1)):P.turn('arm.'+q,'X',sg*o*arm*math.sin(w)-lean);P.turn('forearm.'+q,'X',-.3-(0 if n=='walk' else 1.1))
 return f
def jump(F):
 H=BR['biped']['jump_height'];g=9.81*(.45 if F=='floaty_jump' else 1);v=math.sqrt(2*g*H);T=2*v/g;t0=.45;dip=.2*s;up=HIP-.03*s
 def f(t):
  if t<t0:
   w=t/t0
   if F=='no_anticipation':z=up
   else:z=up-dip*st(w/.6) if w<.6 else up-dip+dip*((w-.6)/.4)**2
   fl=0
  elif t<t0+T:x=t-t0;fl=v*x-g*x*x/2;z=up+fl
  else:x=(t-t0-T);fl=0;z=up-(0 if F=='stiff_landing' else .18*s*math.sin(math.pi*min(1,x/.45))**1.0*(1-.3*min(1,x/.45)))
  P.move('hips',(0,0,z-HIP));tuck=.12*s*math.sin(math.pi*max(0,min(1,(t-t0)/T)))
  for q in 'LR':leg(q,.02,ANK+fl+tuck,z)
  k=st(t/t0/.6)*(1-st((t-t0*.7)/.2)) if F!='no_anticipation' else 0;P.turn('spine','X',.5*k)
  for q in 'LR':P.turn('arm.'+q,'X',.7*k-1.6*st((t-t0*.75)/.2)*(1-st((t-t0-T)/.4)));P.turn('forearm.'+q,'X',-.3)
 return f,t0+T+.6
def stand(F):
 """Rise from a seat: the chest goes over the feet before the hips leave."""
 seat=.45*s;back=-.31*s
 def f(t):
  a=st(t/.5);b=st((t-(.42 if F!='rises_without_lean' else 0))/.75);lean=(.95*a if F!='rises_without_lean' else 0)*(1-st((t-.55)/.7));z=seat+.03+(HIP-.02*s-seat-.03)*b;y=back*(1-b);P.move('hips',(0,-y,z-HIP))
  for q in 'LR':leg(q,-y,ANK,z);P.turn('arm.'+q,'X',-.5*lean);P.turn('forearm.'+q,'X',-.4)
  P.turn('spine','X',lean);P.turn('head','X',-.6*lean)
 return f
def look(F):
 def f(t):
  A=.9;o=(0.,.1,.25) if F!='head_leads_eyes' else (.25,0,.1);e,h,c=[st((t-.2-x)/d) for x,d in zip(o,(.08,.35,.5))]
  P.turn('spine','Z',.35*A*c);P.turn('head','Z',.65*A*h);eye=max(0,min(.5,e*A-(.35*A*c+.65*A*h)));[P.turn('eye.'+q,'Z',eye) for q in 'LR']
  for q in 'LR':leg(q,0,ANK,HIP-.01*s);P.turn('arm.'+q,'X',.02)
  P.move('hips',(0,0,-.01*s))
 return f
def crouch_for(target):
 """How far to lower the body so the arm can reach; found when a tall character missed a low, distant crate."""
 y,z=target.y,B['arm.L'][0][2]-target.z;m=.57*s;return 0 if OFF('lower-body-to-reach') else max(0,z-math.sqrt(max(0,m*m-y*y)))
def reach(q,target,w,low=0):
 """Bend one arm so the grip point meets the target; w blends from hanging."""
 sh=Vector(B['arm.'+q][0])-Vector((0,0,low));a=.28*s;b=(.26+.05)*s;d=Vector(target)-sh;d.x=0;D=min(d.length,(a+b)*.9995);an=math.atan2(-d.y,-d.z);k=math.acos(max(-1,min(1,(a*a+D*D-b*b)/(2*a*D))));e=math.pi-math.acos(max(-1,min(1,(a*a+b*b-D*D)/(2*a*b))));P.turn('arm.'+q,'X',-(an-k)*w);P.turn('forearm.'+q,'X',-e*w)
def grab_target(t):
 y,z=BR['biped']['crate'];y,z=-y*s,z*s;k=st((t-.6)/.7);return Vector((.2*s,y+.1*s*k,z+.22*s*k))
def grab(F):
 def f(t):
  w=st(t/.6);low=max(.01*s,crouch_for(grab_target(t)))*(w if t<.6 else 1);reach('L',grab_target(t),w,low)
  P.turn('head','X',.3*st((t+.1)/.3) if F!='gaze_late' else .3*st((t-.6)/.3));P.move('hips',(0,0,-low))
  for q in 'LR':leg(q,0,ANK,HIP-low)
 return f
WANT={'stride_too_long':'walk','control_bone_shows':'walk','hips_stay_flat':'walk','feet_slide':'walk','loop_pops':'walk','arms_same_side':'walk','no_flight':'jog','sprint_like_jog':'sprint','floaty_jump':'jump','no_anticipation':'jump','stiff_landing':'jump','rises_without_lean':'stand','head_leads_eyes':'look','crate_jumps':'grab','one_axis_flipped':'walk','knees_bend_backward':'walk'}
def biped(F=None):
 global P
 o=rig(B,'Hero',F)
 if F=='one_axis_flipped':
  bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');o.data.edit_bones['shin.R'].roll+=math.pi;bpy.ops.object.mode_set(mode='OBJECT')
 P=Pose(o)
 for n in GA:
  clip(o,n,cycle(n)*(1.7 if F=='stride_too_long' and n=='walk' else 1) if F!='no_flight' or n!='jog' else GA[n][0],gait(n,F))
 f,T=jump(F);clip(o,'jump',T,f);clip(o,'stand',1.5,stand(F));clip(o,'look',1.2,look(F));clip(o,'grab',1.5,grab(F))
 # crate: a separate object that starts on a shelf and follows the grip point after contact
 bm=bmesh.new();bmesh.ops.create_cube(bm,size=.12*s);me=bpy.data.meshes.new('Crate');bm.to_mesh(me);bm.free();c=bpy.data.objects.new('Crate',me);bpy.context.scene.collection.objects.link(c);a=bpy.data.actions.new('crate');a.use_fake_user=True;c.animation_data_create().action=a
 for i in range(91):
  t=i/FPS;c.location=grab_target(max(t,.6))+(Vector((0,-.06*s,.05)) if F=='crate_jumps' and t>=.6 else Vector((0,0,0)));c.keyframe_insert('location',frame=i)
 save('biped'+('--'+F if F else ''))
for F in ALL((None,*WANT),'biped'):biped(F)
# ---- quadruped: footfall order per gait
Q={'root':((0,0,0),(0,0,.1),None),'body':((0,.4,.7),(0,-.4,.7),'root')}
for n,x,y in (('LF',.15,-.4),('RF',-.15,-.4),('LH',.15,.4),('RH',-.15,.4)):Q['up.'+n]=((x,y,.7),(x,y,.38),'body');Q['low.'+n]=((x,y,.38),(x,y,.06),'up.'+n);Q['paw.'+n]=((x,y,.06),(x,y-.08,.02),'low.'+n)
GAITS={'walk':({'LH':0,'LF':.75,'RH':.5,'RF':.25},1.1,.65),'trot':({'LH':0,'RF':0,'RH':.5,'LF':.5},.6,.45),'gallop':({'LH':0,'RH':.9,'LF':.6,'RF':.48},.45,.25)}
def quad(F=None):
 global P
 o=rig(Q,'Dog');P=Pose(o)
 for n,(off,c,duty) in GAITS.items():
  if F=='pacing_walk' and n=='walk':off={'LH':0,'LF':0,'RH':.5,'RF':.5}
  if F=='trot_not_diagonal' and n=='trot':off={'LH':0,'LF':0,'RH':.5,'RF':.5}
  v=BR['quadruped']['speed']*{'walk':.6,'trot':1.5,'gallop':3}[n]
  def f(t,off=off,c=c,duty=duty,v=v,n=n):
   z=.7-.03;P.move('body',(0,0,-.03))
   for q in off:
    a,h=step(t/c+off[q],v*(.55 if n=='gallop' else 1),c,duty,.1);h=h-ANK+.06;d=z-h;D=min(math.hypot(a,d),.6399);k=math.acos((.32**2+D*D-.32**2)/(2*.32*D));e=math.pi-math.acos((2*.32**2-D*D)/(2*.32**2));g=math.atan2(a,d)+k;P.turn('up.'+q,'X',-g);P.turn('low.'+q,'X',e);P.turn('paw.'+q,'X',g-e)
  clip(o,n,c,f)
 save('quadruped'+('--'+F if F else ''))
for F in ALL((None,'pacing_walk','trot_not_diagonal'),'quadruped'):quad(F)
# ---- swimmer: wave from head to tail that grows
N=10;S={'root':((0,-.6,0),(0,-.7,0),None)};S.update({f'seg{i}':((0,-.5+i*.1,0),(0,-.4+i*.1,0),f'seg{i-1}' if i else 'root') for i in range(N)})
def swim(F=None):
 global P
 o=rig(S,'Fish');P=Pose(o);w=BR['swimmer']['waves']
 def f(t):
  prev=0;P.move('root',(((.02) if F!='stiff_tail' else .06)*math.sin(2*math.pi*t),0,0))
  for i in range(N):
   u_=(i+1)/N;amp=(.02+.1*u_*u_) if F!='stiff_tail' else .05*(1.2-u_);sg=-1 if F!='wave_runs_forward' else 1;y=lambda q:((.02+.1*q*q) if F!='stiff_tail' else .05*(1.2-q))*math.sin(2*math.pi*(t+sg*w*q));a=math.atan2(y(u_)-y(u_-1/N),1/N);P.turn(f'seg{i}','Z',-(a-prev));prev=a
 clip(o,'swim',1,f);save('swimmer'+('--'+F if F else ''))
for F in ALL((None,'stiff_tail','wave_runs_forward'),'swimmer'):swim(F)
# ---- robot arm: one axis per joint, quick start, small overshoot
A={'base':((0,0,0),(0,0,.3),None),'j1':((0,0,.3),(0,0,.5),'base'),'j2':((0,0,.5),(0,0,1.0),'j1'),'j3':((0,0,1.0),(0,0,1.4),'j2')}
def robot(F=None):
 global P
 o=rig(A,'Arm');P=Pose(o);G=BR['robot']['target']
 def f(t):
  for i,(j,ax) in enumerate((('j1','Z'),('j2','X'),('j3','X'))):
   x=max(0,t-.1-i*.12);w=1-math.exp(-9*x)*(math.cos(13*x)+9/13*math.sin(13*x)) if F!='floats_to_stop' else st(x/1.0);P.turn(j,ax,G[i]*w)
  if F=='joint_twists_two_ways':q=o.pose.bones['j2'];r=P.rest['j2'];q.rotation_quaternion=q.rotation_quaternion@(r.inverted()@Matrix.Rotation(.3*math.sin(5*t),3,'Z')@r).to_quaternion()
 clip(o,'move',1.6,f);save('robot'+('--'+F if F else ''))
for F in ALL((None,'joint_twists_two_ways','floats_to_stop'),'robot'):robot(F)
(O/'animations.json').write_text(json.dumps(BR,indent=1))
