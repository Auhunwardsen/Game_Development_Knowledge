"""Grade animation from the .glb alone: joint positions are rebuilt here, not taken from Blender. +Z is forward, +Y is up."""
import math
import numpy as np
from glb import Glb,qmat
FPS=60
def contact(y,tol=.008):return y<y.min()+tol
def runs(b):
 """Lengths in frames of each True stretch of a looping signal."""
 b=np.asarray(b[:-1]);
 if b.all() or not b.any():return [len(b)] if b.any() else []
 b=np.roll(b,-int(np.argmin(b)));e=np.flatnonzero(np.diff(np.r_[0,b.astype(int),0]));return list(e[1::2]-e[::2])
def onset(x,f=.1):x=abs(np.asarray(x)-x[0]);return int(np.argmax(x>f*x.max()))
def yaw(R):f=R@np.array([0,0,1.]);return np.unwrap(np.arctan2(f[:,0],f[:,2]))
MASS={'hips':.15,'spine':.35,'head':.08,'thigh.L':.1,'thigh.R':.1,'shin.L':.05,'shin.R':.05,'foot.L':.015,'foot.R':.015,'arm.L':.03,'arm.R':.03,'forearm.L':.015,'forearm.R':.015}
def biped(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));S=b['height']/1.8
 J=['hips','spine','neck','head','foot.L','foot.R','hand.L','hand.R','thigh.L','thigh.R','shin.L','shin.R','arm.L','arm.R','forearm.L','forearm.R'];X={}
 for c in ('walk','jog','sprint','jump','stand','grab'):X[c]=g.track(c,J,FPS)[1]
 w=X['walk'];sl=[]
 for q in 'LR':
  k=contact(w['foot.'+q][:,1]);v=np.diff(w['foot.'+q][:,2])*FPS;m=k[1:]&k[:-1];sl.append(abs(v[m]/-b['walk_speed']-1).mean())
 add('feet_do_not_slide',max(sl),'under 6% of walking speed',max(sl)<.06)
 seam=max(np.linalg.norm(X[c][j][0]-X[c][j][-1]) for c in ('walk','jog','sprint') for j in J);add('loops_close',seam,'under 3 mm between first and last pose',seam<.003)
 h=w['hips'][:-1,1];pk=((h>np.roll(h,1))&(h>=np.roll(h,-1))).sum();rng=h.max()-h.min();add('walk_hips_rise_twice',pk,'2 rises per cycle of 1 to 6 cm',pk==2 and .01<rng<.06)
 co=max(np.corrcoef(w['hand.'+q][:,2]-w['hips'][:,2],w['foot.'+q][:,2]-w['hips'][:,2])[0,1] for q in 'LR');add('arms_oppose_legs',co,'correlation under -0.7',co<-.7)
 def feet(c):return [contact(X[c]['foot.'+q][:,1],.012) for q in 'LR']
 a,d=feet('walk');add('walk_never_leaves_ground',(~a&~d).sum(),'0 frames in the air',(~a&~d).sum()==0);a,d=feet('jog');fl=int((~a&~d).sum());add('jog_has_flight',fl,'at least 3 frames in the air',fl>=3)
 ct=[np.mean([np.mean(runs(q)) for q in feet(c)])/FPS for c in ('jog','sprint')];le=[np.degrees(np.arctan2((X[c]['neck']-X[c]['spine'])[:,2],(X[c]['neck']-X[c]['spine'])[:,1])).mean() for c in ('jog','sprint')]
 add('sprint_shorter_contact_more_lean',ct[1]/ct[0],'ground contact under 0.75 of jog, and more lean',ct[1]<.75*ct[0] and le[1]>le[0]+3)
 j=X['jump'];y=j['hips'][:,1];fy=np.minimum(j['foot.L'][:,1],j['foot.R'][:,1]);air=np.flatnonzero(fy>fy[0]+.03);air=air[2:-2];t=air/FPS;q=np.polyfit(t,y[air],2);gr=-2*q[0];G=b.get('gravity_mps2',9.81)/9.81;add('jump_follows_gravity',gr,f'{8.3*G:.3g} to {11.3*G:.3g} m/s2',8.3*G<gr<11.3*G)
 dip=y[0]-y[:air[0]].min();add('jump_crouches_first',dip,'hips dip at least 8 cm',dip>.08);land=y[0]-y[air[-1]:].min();add('landing_absorbs',land,'hips dip at least 6 cm',land>.06)
 s=X['stand'];com=sum(m*(s[n]) for n,m in MASS.items())/sum(MASS.values());up=int(np.argmax(s['hips'][:,1]>s['hips'][0,1]+.03));ft=(s['foot.L'][up,2]+s['foot.R'][up,2])/2;off=com[up,2]-ft;tr=s['neck']-s['spine'];pt=np.arctan2(tr[:,2],tr[:,1]);lead=(up-onset(pt,.2))/FPS
 add('rises_after_leaning',lead,f'chest leans at least 0.1 s before the hips leave, weight within 25 cm of the ankles (behind by {-off:.2f} m)',lead>.1 and off>-.25*S and pt.max()-pt[0]>.3)
 T,P,Q=g.track('look',['eye.L','head','spine'],FPS);hd=yaw(Q['head']);sp=yaw(Q['spine']);ey=yaw(Q['eye.L'])-hd;o=[onset(ey),onset(hd-sp),onset(sp)];add('eyes_then_head_then_chest',o[1]-o[0],f'start order eyes, head, chest (frames {o})',o[0]<o[1]<o[2])
 T,P,Q=g.track('grab',['hand.L'],FPS);cr=g.track('crate',['Crate'],FPS)[1]['Crate'];hand=P['hand.L']+np.einsum('tij,j->ti',Q['hand.L'],[0,.05*S,0]);n=min(len(hand),len(cr));hand,cr=hand[:n],cr[:n];mv=np.linalg.norm(np.diff(cr,axis=0),axis=1)*FPS;st=np.flatnonzero(mv>.005);k=st[0] if len(st) else 0
 gap=np.linalg.norm(hand[k:]-cr[k:],axis=1).max();add('object_follows_hand',gap,'hand stays within 2 cm of the grip after contact, no jump on the grab frame',gap<.02 and mv.max()<2)
 m=g.mesh('Body');sk=g.j['skins'][g.nodes[g.name['Body']]['skin']]['joints'];r=sk.index(g.name['root']);n=int(((m['joints']==r)&(m['weights']>.01)).any(1).sum());add('control_bones_hidden',n,'no visible surface follows the root bone',n==0)
 # each side's shin turned the same way about its own axis must move both feet the same way
 z=[]
 for q in 'LR':
  i=g.name['shin.'+q];a=g.trs(i);r=np.array([math.sin(.5),0,0,math.cos(.5)]);x1,y1,z1,w1=a[1];x2,y2,z2,w2=r;pr=np.array([w1*x2+x1*w2+y1*z2-z1*y2,w1*y2-x1*z2+y1*w2+z1*x2,w1*z2+x1*y2-y1*x2+z1*w2,w1*w2-x1*x2-y1*y2-z1*z2]);z.append((g.world({i:(a[0],pr,a[2])})[g.name['foot.'+q]]-g.world()[g.name['foot.'+q]])[2,3])
 add('left_right_axes_match',min(z)/max(z,key=abs),'both sides swing the same way and distance',abs(z[0]-z[1])<.01)
 kn=[]
 for c in X:
  for q in 'LR':h_,k_,f_=(X[c][m+q] for m in ('thigh.','shin.','foot.'));u=f_-h_;u=u/np.linalg.norm(u,axis=1,keepdims=True);v=k_-h_;v=v-(v*u).sum(1)[:,None]*u;fw=np.cross(np.array([1.,0,0]),u)*-1;kn.append((v*fw).sum(1).min())
 add('knees_bend_forward',min(kn),'knee never behind the hip-ankle line by over 1 cm',min(kn)>-.01);return C
def quadruped(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,v if isinstance(v,str) else round(float(v),4),l,bool(k)));N=['LH','LF','RH','RF'];D={}
 for c in ('walk','trot','gallop'):
  T,P,_=g.track(c,['paw.'+n for n in N],FPS);n=len(T)-1;K={q:contact(P['paw.'+q][:-1,1],.01) for q in N};D[c]=({q:float(np.flatnonzero(k&~np.roll(k,1))[0])/n for q,k in K.items()},K)
 r=D['walk'][0];o=''.join(q+' ' for q in sorted(N,key=lambda q:(r[q]-r['LH'])%1)).strip();sep=np.diff(sorted((r[q]-r['LH'])%1 for q in N)).min();add('walk_footfall_order',o,'LH LF RH RF, evenly spread',o=='LH LF RH RF' and sep>.15)
 d=lambda a,c:abs((a-c+.5)%1-.5);r=D['trot'][0];e=max(d(r['LH'],r['RF']),d(r['RH'],r['LF']),abs(d(r['LH'],r['RH'])-.5));add('trot_uses_diagonal_pairs',e,'pairs land within 6% of the cycle',e<.06)
 K=D['gallop'][1];air=float((~np.any([K[q] for q in N],0)).mean());add('gallop_has_flight',air,'all feet off the ground 5 to 40% of the time',.05<air<.4);return C
def swimmer(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));N=[f'seg{i}' for i in range(1,10)];_,P,_=g.track('swim',N,FPS);x=np.array([P[n][:-1,0] for n in N]);a=x.max(1)-x.min(1);add('tail_swings_more_than_head',a[-1]/a[:3].max(),'at least 2 times',a[-1]>2*a[:3].max())
 t=np.arange(x.shape[1])/x.shape[1];ph=np.unwrap(np.angle((x*np.exp(-2j*np.pi*t)).sum(1)));k=np.polyfit(range(4,9),ph[4:],1)[0];add('wave_travels_to_tail',k,'later segments lag',k<-.1);return C
def robot(p,b):
 g=Glb(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));_,P=g.clip('move',FPS);off=[];ov=[];ha=[]
 for i,j in enumerate(('j1','j2','j3')):
  k=g.name[j];Q=qmat([q[k][1] for q in P]);r=Q[0].T@Q;v=np.stack([r[:,2,1]-r[:,1,2],r[:,0,2]-r[:,2,0],r[:,1,0]-r[:,0,1]],1)/2;m=np.linalg.norm(v,axis=1)>.05
  if not m[-1]:continue # this brief asks the joint to stay almost still, so there is no turn to judge
  ax=v[m]/np.linalg.norm(v[m],axis=1,keepdims=True);ref=ax[-1];off.append(np.degrees(np.arccos(np.clip(abs(ax@ref),0,1))).max());an=np.arctan2(v@ref,(np.trace(r,axis1=1,axis2=2)-1)/2);an=an/an[-1];ov.append(an.max()-1);s=int(np.argmax(abs(an)>.02));ha.append((int(np.argmax(an>.9))-s)/FPS)
 add('one_axis_per_joint',max(off),'axis drifts under 1 degree',max(off)<1);add('mechanical_snap',min(ov),'2 to 25% overshoot, 90% reached within 0.3 s',min(ov)>.02 and max(ov)<.25 and max(ha)<.3);return C
GRADE={'biped':biped,'quadruped':quadruped,'swimmer':swimmer,'robot':robot}
FAULTS={'biped':{'stride_too_long':'walk_never_leaves_ground','control_bone_shows':'control_bones_hidden','hips_stay_flat':'walk_hips_rise_twice','feet_slide':'feet_do_not_slide','loop_pops':'loops_close','arms_same_side':'arms_oppose_legs','no_flight':'jog_has_flight','sprint_like_jog':'sprint_shorter_contact_more_lean','floaty_jump':'jump_follows_gravity','no_anticipation':'jump_crouches_first','stiff_landing':'landing_absorbs','rises_without_lean':'rises_after_leaning','head_leads_eyes':'eyes_then_head_then_chest','crate_jumps':'object_follows_hand','one_axis_flipped':'left_right_axes_match','knees_bend_backward':'knees_bend_forward'},
'quadruped':{'pacing_walk':'walk_footfall_order','trot_not_diagonal':'trot_uses_diagonal_pairs'},'swimmer':{'stiff_tail':'tail_swings_more_than_head','wave_runs_forward':'wave_travels_to_tail'},'robot':{'joint_twists_two_ways':'one_axis_per_joint','floats_to_stop':'mechanical_snap'}}
from grade_interchange import mocap as portable_bvh # Track 3, Tier A: checks for any .bvh; run.py lists them under their own area
