"""Flaming-arrow practice scene v3 (Creator Studio project). Usage: build_archer_v3.py BASE.json OUT.json
What changed from v2: real limb proportions, arms as one skinned surface with a pure elbow hinge and spread forearm twist,
elbow path solved over the whole clip inside human joint limits, bow driven by a draw-force curve, body motion with overlap.
120 fps so the 15-20 ms the arrow spends on the string is visible."""
import json, math, os, re, sys
import numpy as np
rng=np.random.default_rng(7); A=np.array; FPS=120; G=9.81
S=lambda t:int(round(t*FPS))
GRAB,OUT,NOCK,ANCH,REL,N=S(.95),S(1.62),S(2.2),S(3.6),S(4.1),S(6.6); HIT=REL+40
deg=180/math.pi
def unit(v): v=A(v,float); return v/(np.linalg.norm(v) or 1)
def Rx(a): c,s=math.cos(a/deg),math.sin(a/deg); return A([[1,0,0],[0,c,-s],[0,s,c]])
def Ry(a): c,s=math.cos(a/deg),math.sin(a/deg); return A([[c,0,s],[0,1,0],[-s,0,c]])
def Rz(a): c,s=math.cos(a/deg),math.sin(a/deg); return A([[c,-s,0],[s,c,0],[0,0,1]])
def E(rx,ry,rz): return Ry(ry)@Rx(rx)@Rz(rz)
def euler(R): return (math.asin(max(-1,min(1,-R[1,2])))*deg, math.atan2(R[0,2],R[2,2])*deg, math.atan2(R[1,0],R[1,1])*deg)
def axang(R):
    a=math.acos(max(-1,min(1,(np.trace(R)-1)/2)))
    if a<1e-7: return A([1.,0,0]),0
    return unit([R[2,1]-R[1,2],R[0,2]-R[2,0],R[1,0]-R[0,1]]),a
def rod(k,a): K=A([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]); return np.eye(3)+math.sin(a)*K+(1-math.cos(a))*K@K
def slerp(P,Q,t): k,a=axang(P.T@Q); return P@rod(k,a*t)
def frame_xy(x,y): x=unit(x); z=unit(np.cross(x,y)); return np.column_stack([x,np.cross(z,x),z])
def sm(t): t=max(0,min(1,t)); return t*t*t*(t*(6*t-15)+10)
FR_ALL=np.arange(N+1)
def curve(keys,sig=5):
    """Monotone spline through (second, value) keys: speed carries through a pose instead of stopping at it, then a light low-pass."""
    t=A([k[0]*FPS for k in keys],float); v=A([np.atleast_1d(A(k[1],float)) for k in keys]); h=np.diff(t)[:,None]; d=np.diff(v,axis=0)/h; m=np.zeros_like(v)
    for i in range(1,len(t)-1):
        a,b=d[i-1],d[i]; w1,w2=2*h[i]+h[i-1],h[i]+2*h[i-1]; ok=a*b>0; m[i]=np.where(ok,(w1+w2)/(w1/np.where(ok,a,1)+w2/np.where(ok,b,1)),0)
    out=np.zeros((N+1,v.shape[1]))
    for f in FR_ALL:
        x=min(max(f,t[0]),t[-1]); i=min(len(t)-2,max(0,int(np.searchsorted(t,x,'right'))-1)); s=(x-t[i])/h[i,0]
        out[f]=(2*s**3-3*s*s+1)*v[i]+(s**3-2*s*s+s)*h[i]*m[i]+(-2*s**3+3*s*s)*v[i+1]+(s**3-s*s)*h[i]*m[i+1]
    return smooth(out,sig)
def smooth(a,sig):
    if not sig: return a
    r=int(3*sig); k=np.exp(-.5*(np.arange(-r,r+1)/sig)**2); k/=k.sum(); p=np.concatenate([np.repeat(a[:1],r,0),a,np.repeat(a[-1:],r,0)]); return A([np.convolve(p[:,c],k,'valid') for c in range(a.shape[1])]).T
def spring(x,hz,z,lead=.8,f0=0):
    """Give a target path mass: the part is pulled by a spring and damper, so it builds speed, carries through and settles.
    lead: share of the natural delay that is planned ahead. Lower values drag behind the part they hang from."""
    x=np.asarray(x,float); w=2*math.pi*hz; L=lead*2*z/w*FPS; y=x[f0].copy(); v=np.zeros_like(y); out=x.copy(); n=8; h=1/FPS/n
    for f in range(f0,len(x)):
        out[f]=y
        for k in range(n):
            q=min(len(x)-1,f+k/n+L); i=int(q); j=min(len(x)-1,i+1); t=x[i]+(x[j]-x[i])*(q-i); v=v+(w*w*(t-y)-2*z*w*v)*h; y=y+v*h
    return out
def rspring(Rs,hz,z,lead=.8,f0=0):
    a=spring(A([np.r_[R[:,0],R[:,1]] for R in Rs]),hz,z,lead,f0); return [frame_xy(q[:3],q[3:]) for q in a]
def rcurve(keys,sig=5):
    x=curve([(t,R[:,0]) for t,R in keys],sig); y=curve([(t,R[:,1]) for t,R in keys],sig); return [frame_xy(a,b) for a,b in zip(x,y)]
# ------------------------------------------------------------------ rig (1.72 m: upper arm .305, forearm .25, hand .18)
base=json.load(open(sys.argv[1])); bones=[]; B={}
def bone(i,p,r,l=.1):
    b=dict(id=i,parent=p,rest=[round(float(x),5) for x in r],len=l,assetGroup='actor_1'); bones.append(b); B[i]=b
bone('root',None,[0,0,0]); bone('hips_x','root',[0,0,0]); bone('hips_yz','hips_x',[0,0,0]); bone('pelvis','hips_yz',[0,.915,0],.14); bone('spine_1','pelvis',[0,.10,0]); bone('spine_2','spine_1',[0,.11,0]); bone('chest','spine_2',[0,.13,0],.16)
bone('neck','chest',[0,.165,-.008],.08); bone('head','neck',[0,.068,.008],.2)
TL=.0245
def TH1(al,be,ro=0):
    """Thumb base joint. al: away from the palm, be: away from the index finger, ro: roll. The pad faces across the palm, not along it."""
    al,be=al/deg,be/deg; x=A([math.cos(al)*math.cos(be),math.cos(al)*math.sin(be),math.sin(al)]); a=(60+ro)/deg; z=A([0,-math.sin(a),math.cos(a)]); z=unit(z-x*(z@x)); return euler(np.column_stack([x,np.cross(z,x),z]))
THL=(.043,.031,.0245); D0=E(*TH1(34,38,4)); MX=np.diag([-1,1,1.])   # the thumb rests beside the palm, turned to face it, never flat in line with the fingers
def thumbR(ang,s='L'):
    Q=[E(*ang[0])@D0.T,D0@E(*ang[1])@D0.T,D0@E(*ang[2])@D0.T]; return Q if s=='L' else [MX@q@MX for q in Q]
UA,FA,TH,SH=.305,.25,.41,.405
# hand from photos and measured women: breadth .44 of length, knuckles on an arc, end joints short
FY=dict(index=.0300,middle=.0090,ring=-.0122,little=-.0318); FL=dict(index=(.0390,.0245,.0195),middle=(.0425,.0290,.0205),ring=(.0395,.0270,.0200),little=(.0305,.0195,.0175)); FR=dict(index=.0092,middle=.0095,ring=.0090,little=.0080); FX=dict(index=.0785,middle=.0800,ring=.0770,little=.0720)
for s,g in (('L',1),('R',-1)):
    bone('clavicle_'+s,'chest',[g*.025,.118,.01],.13); bone('shoulder_'+s,'clavicle_'+s,[g*.148,-.006,-.012],.05); bone('arm_'+s,'clavicle_'+s,[g*.148,-.006,-.012],UA); bone('upper_'+s,'clavicle_'+s,[g*.148,-.006,-.012],.05)
    bone('elbow_'+s,'arm_'+s,[g*UA,0,0],.04); bone('forearm_'+s,'arm_'+s,[g*UA,0,0],FA); bone('twist1_'+s,'forearm_'+s,[g*.095,0,0],.05); bone('twist2_'+s,'forearm_'+s,[g*.175,0,0],.05); bone('hand_'+s,'forearm_'+s,[g*FA,0,0],.1)
    for k in FY:
        bone(f'{k}_1_{s}','hand_'+s,[g*FX[k],FY[k],0],FL[k][0]); bone(f'{k}_2_{s}',f'{k}_1_{s}',[g*FL[k][0],0,0],FL[k][1]); bone(f'{k}_3_{s}',f'{k}_2_{s}',[g*FL[k][1],0,0],FL[k][2])
    bone(f'thumb_1_{s}','hand_'+s,[g*.014,.0195,.0065],.043); bone(f'thumb_2_{s}',f'thumb_1_{s}',D0@A([.043,0,0])*A([g,1,1]),.031); bone(f'thumb_3_{s}',f'thumb_2_{s}',D0@A([.031,0,0])*A([g,1,1]),.0245)
    for k in list(FY)+['thumb']:   # a knuckle helper turns half as far as its joint, so skin rounds the corner instead of folding flat
        for j in (1,2,3): bone(f'{k}_h{j}_{s}',B[f'{k}_{j}_{s}']['parent'],B[f'{k}_{j}_{s}']['rest'],.01)
    bone('biceps_'+s,'arm_'+s,[g*.17,0,.02],.05); bone('triceps_'+s,'arm_'+s,[g*.14,0,-.02],.05); bone('flexor_'+s,'forearm_'+s,[g*.07,0,.015],.05)
    bone('thigh_'+s,'pelvis',[g*.085,-.03,0],TH); bone('shin_'+s,'thigh_'+s,[0,-TH,0],SH); bone('foot_'+s,'shin_'+s,[0,-SH,0],.13); bone('toe_'+s,'foot_'+s,[0,-.045,.13],.06)
GX,GZ,YC=.058,.0345,.066; BRACE=.18; HL=.72; DRAW=.672
bone('bow_riser','hand_L',[GX,YC,GZ],.3)
LP=[.19,.345,.50]; LX=[0,-.018,-.070]; TIP=(-BRACE,HL)
for n,g in (('up',1),('lo',-1)):
    bone(f'bow_{n}_1','bow_riser',[LX[0],g*LP[0],0],.12); bone(f'bow_{n}_2',f'bow_{n}_1',[LX[1]-LX[0],g*(LP[1]-LP[0]),0],.12); bone(f'bow_{n}_3',f'bow_{n}_2',[LX[2]-LX[1],g*(LP[2]-LP[1]),0],.2)
    bone(f'string_{n}',f'bow_{n}_3',[TIP[0]-LX[2],g*(TIP[1]-LP[2]),0],HL)
bone('arrow_x','root',[0,0,0]); bone('arrow_yz','arrow_x',[0,0,0]); bone('arrow','arrow_yz',[0,0,0],.8)
AL=.80
NF=6
FLV=[-.030,.022,.080,.150]; FC=10; FRM=.034   # one living flame: four heights, ten sides that slide in and out
bone('flame','arrow',[0,0,-.085],.05)
for i in range(4):
    bone(f'flame_{i}','flame' if i==0 else f'flame_{i-1}',[0,FLV[i]-(FLV[i-1] if i else 0),0],.05)
for i in range(4):
    for q in range(FC): bone(f'flame_{i}_{q}',f'flame_{i}',[0,0,0],.02)
for i in range(4): bone(f'braid_{i+1}','head' if i==0 else f'braid_{i}',[0,.075,-.088] if i==0 else [0,-.105,0],.105)
for i in range(3): bone(f'scarf_{i+1}','chest' if i==0 else f'scarf_{i}',[.012,.150,.096] if i==0 else [0,-.10,0],.10)
# ------------------------------------------------------------------ bow physics
MA,FMAX,EFF=.045,165.,.68   # flaming arrow 45 g, 37 lb at full draw, share of the stored energy that reaches the arrow
STROKE=DRAW-BRACE
force=lambda d:FMAX*(1-(1-np.clip((d-BRACE)/STROKE,0,1))**1.45)       # recurve: steep start, flatter near full draw
_x=np.linspace(BRACE,DRAW,400); STORED=float(np.sum((force(_x)[1:]+force(_x)[:-1])/2*np.diff(_x))); V0=math.sqrt(2*EFF*STORED/MA)
on=[DRAW]; v=0.; d=DRAW; dt=1/FPS/200; T_SEP=0.; traj=[(0.,DRAW)]
while d>BRACE: v+=EFF*force(d)/MA*dt; d-=v*dt; T_SEP+=dt; traj.append((T_SEP,d))
V0=v; tt,dd=A(traj).T; SEP=REL+math.ceil(T_SEP*FPS)
th0=1.9/deg; d0=A([math.cos(th0),math.sin(th0),0]); up0=A([-math.sin(th0),math.cos(th0),0]); anchor=A([.066,1.505,.0685])
def ballistic(t): return A([V0*math.cos(th0)*t, V0*math.sin(th0)*t-.5*G*t*t,0]), unit([V0*math.cos(th0),V0*math.sin(th0)-G*t,0])
sepNock=anchor+d0*STROKE
dp,hd=ballistic((HIT-REL)/FPS-T_SEP); hitTip=sepNock+d0*AL+dp
TR=.235; PEN=.075; treeC=A([hitTip[0]+TR-.004,0,hitTip[2]])
phys=dict(stored_J=round(STORED,1),speed_mps=round(V0,1),on_string_ms=round(T_SEP*1000,1),flight_ms=round(((HIT-REL)/FPS-T_SEP)*1000),distance_m=round(float(dp[0]),2),drop_cm=round(float(-(dp[1]-math.tan(th0)*dp[0]))*100,1))
def nockDist(f):
    """Nock distance behind the grip line. Negative swing after the shot = string and limbs ringing down."""
    if f<=REL: return float(drawC[f][0])
    t=(f-REL)/FPS
    if t<T_SEP: return float(np.interp(t,tt,dd))
    t-=T_SEP; return BRACE-.030*math.exp(-t*13)*math.sin(2*math.pi*27*t)
bone('tree','root',treeC,1); hy=hitTip[1]
bone('bark_U','tree',[-TR+.01,hy+.03,0],.2); bone('bark_D','tree',[-TR+.01,hy-.03,0],.2); bone('bark_A','tree',[-TR+.012,hy,.03],.2); bone('bark_B','tree',[-TR+.012,hy,-.03],.2)
NC=25; chips=[]
for i in range(NC):
    yaw=rng.uniform(-62,62)-90; sp=rng.uniform(.9,2.5)*(1 if i<11 else 1.5); vy=rng.uniform(.2,2.4)*(1 if i<11 else 1.35); bone(f'chip_{i}_dir','tree',[-TR-.005,hy+rng.uniform(-.05,.05),rng.uniform(-.03,.03)],.05); bone(f'chip_{i}',f'chip_{i}_dir',[0,0,0],.05); chips.append((yaw,sp,vy,rng.uniform(-900,900),rng.uniform(.011,.02) if i<11 else .0032))
bone('impact_fx','tree',[-TR-.02,hy-.5,0],.1)
# ------------------------------------------------------------------ authored beats (seconds)
drawC=curve([(0,BRACE),(2.50,BRACE),(2.95,.30),(3.25,.50),(3.6,DRAW-.006),(4.1,DRAW),(5.7,DRAW)],4); drawC[:S(2.45)]=BRACE; drawC[S(4.05):]=DRAW
aimR=frame_xy(d0,up0); GY=25.; GR=11.; HG=Ry(-GY)@Rx(GR); OFFH=A([GX,0,.0345+.020*math.tan(GR/deg)])+HG.T@A([0,YC,0]); OFF=HG@OFFH; B['bow_riser']['rest']=[round(float(x),5) for x in OFFH]
idleR=frame_xy([.86,-.50,.08],[.42,.90,.04]); nockR=frame_xy([.95,-.28,.12],[.16,.95,.16]); midR=frame_xy([.99,-.08,.05],[.06,.99,.08])
idleP=A([.440,1.060,.325]); aimP=anchor+d0*DRAW-aimR@OFF
bowP=curve([(0,idleP),(.5,idleP),(1.0,idleP+[.005,.012,.0]),(1.9,[.410,1.110,.345]),(2.25,[.425,1.120,.345]),(2.62,[.535,1.230,.290]),(2.95,[.585,1.430,.150]),(3.3,aimP+[-.045,.002,.070]),(3.62,aimP),(4.1,aimP),(4.95,aimP+[0,-.012,0]),(5.7,idleP)],6)
bowR=rcurve([(0,idleR),(.9,idleR),(1.9,nockR),(2.35,nockR),(2.95,midR),(3.45,aimR),(4.15,aimR),(4.9,aimR),(5.7,idleR)],6)
w=np.array([sm((f-S(3.30))/S(.16)) if f<S(4.5) else 1-sm((f-S(4.5))/S(.3)) for f in FR_ALL]); bowP=bowP*(1-w[:,None])+aimP*w[:,None]; bowR=[slerp(a,aimR,x) for a,x in zip(bowR,w)]
bowP=spring(bowP,2.7,.52,.85); bowR=rspring(bowR,3.0,.50,.75)
w=np.array([sm((f-S(3.42))/S(.30)) if f<S(4.4) else 1-sm((f-S(4.4))/S(.2)) for f in FR_ALL]); bowP=bowP*(1-w[:,None])+aimP*w[:,None]; bowR=[slerp(a,aimR,x) for a,x in zip(bowR,w)]
for f in FR_ALL:
    t=f/FPS
    if S(3.3)<f<=REL: k=sm((t-3.3)/.3); bowP[f]+=A([.0,.0011*math.sin(t*52)+.0007*math.sin(t*83),.0010*math.sin(t*61)])*k*(1-sm((t-4.02)/.06))   # muscle tremor under 37 lb, quiet at release
    if f>=SEP:  # limbs stop, bow jumps to the target, then the top limb tips forward in a loose hand
        t=(f-SEP)/FPS; bowP[f]+=A([.007*math.exp(-t*10)*math.sin(t*26),-.010*(1-math.exp(-t*7))*math.exp(-t*2),0]); a=-.17*(1-math.exp(-t*6)*(1+t*6))*(1-sm((t-.55)/.8)); bowR[f]=rod(A([0,0,1.]),a)@bowR[f]
# body: eyes and head lead, pelvis and ribs follow, hand last. (rx forward lean, ry turn to target, rz side bend)
k_=dict(
 pelvis=curve([(0,(1,4,0)),(.35,(1,4,0)),(.90,(3,-7,-2)),(1.6,(2,-2,-1)),(2.2,(3,6,0)),(3.0,(1,2,0)),(3.6,(0,0,.5)),(4.1,(0,0,.5)),(4.3,(0,-1,1.0)),(4.9,(0,-1,.5)),(5.7,(1,4,0))],5),
 spine_1=curve([(0,(2,2,0)),(.40,(2,2,0)),(.92,(5,-6,-3)),(1.6,(2,-3,-1)),(2.2,(5,4,0)),(3.0,(0,3,1)),(3.6,(-2,1,1.5)),(4.1,(-2.5,0,1.5)),(4.28,(-3,-1,2)),(4.9,(-2,0,1)),(5.7,(2,2,0))],5),
 spine_2=curve([(0,(2,2,0)),(.43,(2,2,0)),(.94,(5,-6,-3)),(1.6,(1,-3,0)),(2.2,(5,4,0)),(3.0,(0,2,1)),(3.6,(-2,-1,1)),(4.1,(-2.5,-2,1)),(4.28,(-3,-4,1.5)),(4.9,(-2,-2,1)),(5.7,(2,2,0))],5),
 chest=curve([(0,(1,2,0)),(.46,(1,2,0)),(.95,(4,-6,-3)),(1.6,(0,-3,0)),(2.2,(4,4,0)),(3.0,(0,1,.5)),(3.6,(-3,0,0)),(4.1,(-4,0,0)),(4.26,(-4,-4,.5)),(4.9,(-3,-2,0)),(5.7,(1,2,0))],5),
 neck=curve([(0,(1,26,0)),(.15,(1,26,0)),(.55,(10,-4,0)),(1.05,(9,-2,0)),(1.5,(8,8,0)),(2.2,(12,14,0)),(2.65,(0,31,0)),(3.6,(-2,37,0)),(4.9,(-2,38,0)),(5.5,(1,26,0)),(5.7,(1,26,0))],4),
 head=curve([(0,(2,32,0)),(.10,(2,32,0)),(.48,(16,-12,0)),(1.0,(15,-10,0)),(1.45,(12,10,0)),(2.2,(17,16,0)),(2.55,(2,44,0)),(3.6,(0,51,-2)),(4.9,(0,52,-2)),(5.45,(2,32,0)),(5.7,(2,32,0))],4),
 clavicle_L=curve([(0,(0,0,-3)),(1.0,(0,0,-3)),(2.2,(0,-6,-1)),(3.0,(0,14,0)),(3.6,(0,22,0)),(4.1,(0,23,-1)),(4.9,(0,22,-1)),(5.7,(0,0,-3))],5),
 clavicle_R=curve([(0,(0,0,3)),(.45,(0,0,3)),(.95,(0,-6,1)),(1.6,(0,4,-19)),(2.2,(0,14,-2)),(3.0,(0,4,-10)),(3.6,(0,-20,-14)),(4.1,(0,-25,-14)),(4.25,(0,-30,-12)),(4.9,(0,-25,-9)),(5.7,(0,0,3))],5))
hipT=curve([(0,(.0,-.024,0)),(.35,(.0,-.024,0)),(.92,(-.028,-.040,.004)),(1.6,(-.012,-.030,.0)),(2.2,(.004,-.030,.008)),(3.0,(.014,-.024,0)),(3.6,(.022,-.024,-.004)),(4.1,(.024,-.024,-.004)),(4.25,(.010,-.026,-.004)),(4.9,(.014,-.026,0)),(5.7,(.0,-.024,0))],10)
hipT=hipT*A([1.5,1.15,1.3]); hipT[:,1]+=.0036; hipT[:,0]+=.007*A([sm((f/FPS-2.5)/.6)*(1-sm((f/FPS-4.5)/.6)) for f in FR_ALL])
for b_ in ('pelvis','spine_1','spine_2','chest'):   # fuller body in the grab and the nock
    for f in range(S(2.9)): k_[b_][f]=k_[b_][0]+(k_[b_][f]-k_[b_][0])*(1+.28*(1-sm((f/FPS-2.2)/.7)))
hipT=spring(hipT,2.0,.58,.85)
# each part drags behind the one that carries it: head and hips plan ahead, ribs and shoulder blades arrive later
for b_,(hz,z,ld) in dict(pelvis=(2.3,.60,.90),spine_1=(2.7,.58,.84),spine_2=(3.0,.56,.76),chest=(3.3,.56,.68),neck=(3.8,.62,.95),head=(4.3,.60,.90),clavicle_L=(4.2,.55,.62),clavicle_R=(4.2,.55,.58)).items(): k_[b_]=spring(k_[b_],hz,z,ld)
# the shot kicks the bow shoulder first, then runs down through ribs, spine and hips, each later and weaker
for b_,(dl,hz,dc,am) in dict(clavicle_L=(.0,5.0,9,(0,2.4,1.6)),clavicle_R=(.005,4.2,8,(0,-3.5,1.2)),chest=(.02,3.6,7,(-1.3,-2.0,.5)),spine_2=(.045,3.2,6.5,(-.9,-1.2,.3)),spine_1=(.07,2.9,6,(-.6,-.8,.2)),pelvis=(.10,2.5,5.5,(-.3,-.7,.2)),neck=(.05,3.4,7,(1.1,.6,0))).items():
    for f in range(SEP,N+1):
        t=(f-SEP)/FPS-dl
        if t>0: k_[b_][f]=k_[b_][f]+A(am)*math.exp(-t*dc)*math.sin(2*math.pi*hz*t)
for f in range(SEP,N+1): t=max(0,(f-SEP)/FPS-.06); hipT[f]=hipT[f]+A([-.007,-.003,0])*math.exp(-t*5)*math.sin(2*math.pi*2.2*t)
breath=A([math.sin(2*math.pi*f/FPS/2.9-.6)*(1-sm((f/FPS-2.6)/.4)+sm((f/FPS-4.5)/.5)) for f in FR_ALL])
# standing is never frozen: a slow shift over the feet and breathing, which the hanging hands follow a moment later
idleW=A([1-sm((f/FPS-.25)/.5)+sm((f/FPS-5.1)/.6) for f in FR_ALL]); swx=A([.008*math.sin(2*math.pi*f/FPS/3.3+.5) for f in range(-12,N+1)])
hipT[:,0]+=idleW*swx[12:]; IDLE=np.column_stack([idleW*swx[:-12]*1.1,idleW*.0045*np.r_[breath[:10]*0+breath[0],breath[:-10]],idleW*0]); bowP=bowP+IDLE*A([1,1,1])
_u=A([sm((f/FPS-1.75)/.75)*(1-sm((f/FPS-4.95)/.65)) for f in FR_ALL]); _hx,_hz=hipT[:,0].copy(),hipT[:,2].copy(); hipT[:,0]=_hx*(1-_u)+_hz*_u; hipT[:,2]=_hz*(1-_u)+_hx*_u   # settles square behind the bow for the draw
qAx=unit([-.05,-1,-.62]); qMouth=A([-.258,.845,.085]); inQ=qMouth-qAx*.20
REST_P=A([0,.915,0])
def qf(f):
    R=E(*k_['pelvis'][min(f,GRAB+60)]); h=hipT[min(f,GRAB+60)]; return R,REST_P+h
def inQ_(f): R,p=qf(f); return p+R@(inQ-REST_P)
def qAx_(f): return qf(f)[0]@qAx
def hookR(fing,up): y=unit(up); x=unit(-A(fing,float)+y*np.dot(fing,y)); return np.column_stack([x,y,np.cross(x,y)])
flip=np.diag([-1,1,-1.]); NL=A([-.1095,.0195,.0215])
qR=hookR([.0,-.50,.86],-qAx); upR=hookR([.38,.0,.92],[.10,1,.12])
ris=lambda f:bowP[f]+bowR[f]@OFF
fG=S(1.62); outP=inQ_(fG)-qAx_(fG)*(AL-.255); nockP=ris(NOCK)-bowR[NOCK]@A([BRACE,0,0]); HC=Ry(2)@Rz(-3)@Rx(21)@Ry(13); nkR=bowR[NOCK]@flip@HC
restH,restR=A([-.365,.925,-.02]),frame_xy([.04,1,-.16],[.12,.14,1])
grabH=inQ_(GRAB)-qR@NL
# right hand before the nock: fall, reach, pause while the fingers close, pull along the quiver, swing level
nkTrack=curve([(.95,inQ_(GRAB)),(1.05,inQ_(GRAB)+qAx_(GRAB)*.012),(1.30,inQ_(GRAB)+(outP-inQ_(GRAB))*.55),(1.62,outP),(1.76,outP*.76+nockP*.24+A([-.055,.065,.118])),(1.90,outP*.42+nockP*.58+A([-.05,.075,.15])),(2.2,nockP)],3)
_nk=nkTrack.copy(); _nk[:GRAB]=_nk[GRAB]; nkTrack=spring(_nk,4.2,.72,.95,GRAB)
R1=rcurve([(.95,qR),(1.10,qR),(1.62,upR),(2.16,nkR),(2.2,nkR)],4); R1=rspring([R1[max(f,GRAB)] for f in FR_ALL],4.6,.70,1.0,GRAB)
hp0=curve([(0,restH),(.28,restH),(.62,restH*.45+grabH*.55+A([-.055,.055,.02])),(.95,grabH)],4); hp0=hp0+IDLE*(1-np.clip((FR_ALL-S(.5))/S(.3),0,1))[:,None]; hR0=rcurve([(0,restR),(.28,restR),(.90,qR),(.95,qR)],5)
handP,handR,nockW=[None]*(N+1),[None]*(N+1),[None]*(N+1); free=0.
for f in range(REL+1):
    if f<=GRAB: handP[f],handR[f]=hp0[f],hR0[f]; nockW[f]=inQ_(f)
    elif f<=NOCK:
        k=sm((f-(NOCK-22))/22); b=sm((GRAB+14-f)/14); R=slerp(R1[f],bowR[f]@flip@HC,k); n=nkTrack[f]*(1-k)+(ris(f)-bowR[f]@A([BRACE,0,0]))*k; n=n*(1-b)+inQ_(f)*b
        u=float(np.dot(n-inQ_(f),-qAx_(f)))
        free=max(free,sm((f-S(1.50))/S(.22))); ax_=inQ_(f)-qAx_(f)*max(-.015,u); n=ax_+(n-ax_)*free if free<1 else n   # stays on the quiver axis until the head is out
        nockW[f]=n; handR[f]=R; handP[f]=n-R@NL
    else: nockW[f]=ris(f)-bowR[f]@A([nockDist(f),0,0]); handR[f]=bowR[f]@flip@HC; handP[f]=nockW[f]-handR[f]@NL
for f in (GRAB-1,): pass
# release: fingers let go, back tension throws the hand along the jaw to behind the ear, then the arm folds down
p0,R0=handP[REL],handR[REL]; backP=p0+A([-.145,-.028,.030]); backR=R0@Ry(-16)@Rz(8)
fall=curve([(4.1,backP),(4.75,backP+[-.004,-.012,0]),(5.25,[-.345,1.22,.12]),(5.55,restH)],5); fall=spring(fall,2.1,.42,.75)+IDLE; fallR=rcurve([(4.1,backR),(4.85,backR),(5.6,restR),(5.7,restR)],5); fallR=rspring(fallR,2.8,.45,.45)
for f in range(REL+1,N+1):
    t=(f-REL)/FPS; u=1-math.exp(-t*13.5)*(math.cos(t*18)+.75*math.sin(t*18)); handP[f]=p0*(1-u)+fall[f]*u; handR[f]=slerp(R0,fallR[f],u)
handP=A(handP); pre=smooth(handP,4)
for f in range(0,GRAB-3): handP[f]=pre[f]
keys={f:{} for f in range(N+1)}
headW=curve([(0,0),(2.6,0),(3.4,1),(4.12,1),(4.35,.55),(4.9,.55),(5.3,0),(5.7,0)],5)[:,0]; neckF=curve([(0,0),(2.8,0),(3.95,10),(4.9,10),(5.5,0),(5.7,0)],6)[:,0]
mir=lambda e:(e[0],-e[1],-e[2])
def setk(f,i,R=None,ty=0,tz=0,e=None):
    rx,ry,rz=e if e is not None else euler(R) if R is not None else (0,0,0); keys[f][i]=dict(rx=rx,ry=ry,rz=rz,ty=float(ty),tz=float(tz))
def world(f,i,c):
    if i in c: return c[i]
    b=B[i]; k=keys[f].get(i,dict(rx=0,ry=0,rz=0,ty=0,tz=0)); l=A(b['rest'])+A([0,k['ty'],k['tz']]); R=E(k['rx'],k['ry'],k['rz'])
    if b['parent']: P,Q=world(f,b['parent'],c); c[i]=(P+Q@l,Q@R)
    else: c[i]=(l,R)
    return c[i]
for f in FR_ALL:
    for b,a in k_.items(): setk(f,b,e=tuple(a[f]+(A([-1.1*breath[f],0,0]) if b=='chest' else A([0,0,(1 if b[-1]=='L' else -1)*.8*breath[f]]) if b[:4]=='clav' else 0)))
    if headW[f]>1e-4:   # head holds the aim while the neck reaches forward to the string
        c={}; Rn=E(keys[f]['neck']['rx'],keys[f]['neck']['ry'],keys[f]['neck']['rz']); old=world(f,'head',c)[1]; cR=world(f,'chest',c)[1]; nn=Rx(neckF[f])@Rn; setk(f,'neck',nn); setk(f,'head',(cR@nn).T@slerp(old,E(0,74,-1),headW[f]))
    setk(f,'hips_x',e=(0,90,0),tz=0); setk(f,'hips_yz',e=(0,-90,0),ty=hipT[f][1],tz=hipT[f][0]); keys[f]['pelvis']['tz']=float(hipT[f][2])
# ------------------------------------------------------------------ arms: choose the elbow path over the whole clip
LIM=dict(flex=(2,148),pron=(-10,160),wrist=58)
def pose_arm(f,s,phi,c):
    g=1 if s=='L' else -1; p,R=(bowP[f],bowR[f]@HG) if s=='L' else (handP[f],handR[f]); Sp=c[s][0]; D=p-Sp; d0_=np.linalg.norm(D); d=min(d0_,(UA+FA)*.9995); u=unit(D)
    a=(UA**2-FA**2+d*d)/(2*d); h=math.sqrt(max(0,UA**2-a*a)); e1=unit(A([0,-1.,0])+u*u[1]); e2=np.cross(u,e1); v=e1*math.cos(phi)+e2*math.sin(phi); el=Sp+u*a+v*h
    def fr(x,zref): x=unit(x)*g; z=unit(zref-x*np.dot(zref,x)); return np.column_stack([x,np.cross(z,x),z])
    U=fr(el-Sp,-v); fd=unit(p-el); x=fd*g; F=np.column_stack([x,U[:,1],np.cross(x,U[:,1])])
    rel=F.T@R; pron=math.atan2(rel[2,1]-rel[1,2],rel[1,1]+rel[2,2])*deg; sw=math.acos(max(-1,min(1,rel[0,0])))*deg; flex=math.acos(max(-1,min(1,float(np.dot(unit(el-Sp),fd)))))*deg
    return d0_/(UA+FA),el,U,F,pron,sw,flex
prefK=dict(L=curve([(0,(.1,-.6,-.8)),(1.9,(.5,-.8,-.3)),(2.3,(.5,-.8,-.3)),(3.3,(0,-.55,-.85)),(4.9,(0,-.55,-.85)),(5.7,(.1,-.6,-.8))],9),
 R=curve([(0,(-.35,-.1,-1)),(.95,(-.25,-.45,-1)),(1.35,(-.6,-.5,-.7)),(1.7,(-1,-.55,-.2)),(2.25,(-1,-.5,-.1)),(2.95,(-1,.05,-.2)),(3.6,(-1,.28,-.35)),(4.9,(-1,.15,-.5)),(5.7,(-.35,-.1,-1))],9))
CH=[{} for _ in FR_ALL]; rep={}
for f in FR_ALL: c={}; CH[f]=dict(L=world(f,'arm_L',c),R=world(f,'arm_R',c),chest=world(f,'chest',c),PL=world(f,'clavicle_L',c)[1],PR=world(f,'clavicle_R',c)[1],pelvis=world(f,'pelvis',c))
NP=72; PH=np.linspace(-math.pi,math.pi,NP,endpoint=False); phis={}
over=lambda x,lo,hi:max(0,lo-x,x-hi)
for s in 'LR':
    C=np.zeros((N//4+1,NP))
    for n,f in enumerate(range(0,N+1,4)):
        pr=unit(prefK[s][f])
        for j,ph in enumerate(PH):
            r,el,U,F,pron,sw,flex=pose_arm(f,s,ph,CH[f]); Sp=CH[f][s][0]; ax=unit((bowP[f] if s=='L' else handP[f])-Sp); v=unit(el-Sp-ax*np.dot(el-Sp,ax)); pv=unit(pr-ax*np.dot(pr,ax)); q=CH[f]['chest'][1].T@(el-CH[f]['chest'][0]); body=max(0,1.25-math.hypot(q[0]/.15,(q[2])/.12)) if -.35<q[1]<.12 else 0
            C[n,j]=.8*(1-float(v@pv))+(over(pron,5,150)/10)**2+(over(sw,0,24)/8)**2+(sw/22)**2+30*body**2+(1.6*(max(0,el[1]-Sp[1]+.13)/.1)**2 if s=='R' and f<S(1.75) else 0)
    D=np.abs(PH[:,None]-PH[None]); D=np.minimum(D,2*math.pi-D); Tm=(D/(9/deg))**2*.5; best=C[0].copy(); back=[]
    for n in range(1,len(C)): M_=best[:,None]+Tm; i=M_.argmin(0); back.append(i); best=M_[i,np.arange(NP)]+C[n]
    j=int(best.argmin()); path=[j]
    for i in reversed(back): j=int(i[j]); path.append(j)
    a=np.unwrap(PH[path[::-1]]); phis[s]=smooth(np.interp(FR_ALL,np.arange(0,N+1,4),a)[:,None],8)[:,0]; phis[s]=spring(phis[s][:,None],3.6,.62,.80)[:,0]
qxx=lambda a:Rx(a)
J={s:[] for s in 'LR'}
for f in FR_ALL:
    for s in 'LR':
        r,el,U,F,pron,sw,flex=pose_arm(f,s,phis[s][f],CH[f]); R=bowR[f]@HG if s=='L' else handR[f]; La=CH[f]['P'+s].T@U
        setk(f,'arm_'+s,La); gx_=A([1. if s=='L' else -1.,0,0]); ax_=La@gx_; kx_=np.cross(gx_,ax_); Sw=rod(unit(kx_),math.atan2(np.linalg.norm(kx_),float(gx_@ax_))); setk(f,'upper_'+s,Sw); setk(f,'shoulder_'+s,rod(unit(kx_),math.atan2(np.linalg.norm(kx_),float(gx_@ax_))*.5)); Lf=U.T@F; setk(f,'forearm_'+s,Lf); setk(f,'elbow_'+s,slerp(np.eye(3),Lf,.5)); setk(f,'hand_'+s,F.T@R); setk(f,'twist1_'+s,Rx(pron*.33)); setk(f,'twist2_'+s,Rx(pron*.72)); fl_=sm((flex-15)/110); setk(f,'biceps_'+s,tz=.0085*fl_); setk(f,'triceps_'+s,tz=-.0055*(1-fl_)); setk(f,'flexor_'+s,tz=.0035)
        J[s].append((r,flex,pron,sw)); 
J={s:A(v) for s,v in J.items()}
