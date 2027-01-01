# ------------------------------------------------------------------ hair: locks combed from the hairline to the nape, then a plait of three strands
from scipy.spatial import cKDTree as _KD
_dir=HV[:len(HV)]-SKC; _rad=np.linalg.norm(_dir,axis=1); _kd=_KD(_dir/_rad[:,None])
def headR(d):   # skin radius from the middle of the head in any direction
    d=np.atleast_2d(d); d=d/np.linalg.norm(d,axis=1)[:,None]; q,i=_kd.query(d,k=6); w=1/(q+1e-4)**2; return (w*_rad[i]).sum(1)/w.sum(1)
TIEP=A([0,.082,-.104]); tied=unit(TIEP-SKC); rh=np.random.default_rng(11)
def hairline(a):   # a: 0 middle of the forehead, +-180 nape. Gives the direction where hair starts
    b=abs(a); y=np.interp(b,[0,18,36,52,64,76,88,102,120,145,180],[.1535,.1540,.150,.136,.118,.106,.114,.106,.034,.002,-.006]); th=a/deg
    d=A([math.sin(th)*.075,y-SKC[1],math.cos(th)*.088]); return unit(d)
def path(d0,mid,n,lift,sink=.002):
    """Comb a lock along the head: start, a point it passes over, the tie."""
    t=np.linspace(0,1,n); m=unit(mid); q=((1-t)**2)[:,None]*d0+(2*t*(1-t))[:,None]*m*1.0+(t**2)[:,None]*tied; q=q/np.linalg.norm(q,axis=1)[:,None]; r=headR(q); r=np.convolve(np.pad(r,3,'edge'),np.ones(7)/7,'valid'); h=-sink+(lift+sink)*np.sin(np.minimum(1,t*2.6)*math.pi/2)
    p=SKC+q*(r+h)[:,None]; w=np.clip((t-.86)/.14,0,1)[:,None]; w=w*w*(3-2*w); return p*(1-w)+(TIEP+A([0,0,-.004])+(p-TIEP)*.30)*w,q
def lockMesh(p,q,wd,th,P,U,I,sh,tw=0.,sides=8,bulge=.35):
    n=len(p); T=np.gradient(p,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; k0=len(P)
    for i in range(n):
        t=i/(n-1); nrm=q[i]-T[i]*(q[i]@T[i]); nrm=unit(nrm); sd=np.cross(T[i],nrm); w=wd*(min(1,.30+t*5))*(1-.45*max(0,(t-.6)/.4)); h=th*min(1,.25+t*6); a_=tw*math.sin(t*math.pi)
        for j in range(sides+1):
            f=2*math.pi*j/sides; x=math.cos(f)*w; y=math.sin(f)*h*(1+bulge*(abs(math.cos(2*f))-.5)); P.append(p[i]+sd*(x*math.cos(a_)-y*math.sin(a_))+nrm*(x*math.sin(a_)+y*math.cos(a_))); U.append((sh+j/sides*.25,t*1.3))
    for i in range(n-1):
        for j in range(sides): z=k0+i*(sides+1)+j; I+=[z,z+sides+1,z+1,z+1,z+sides+1,z+sides+2]
    for e,i in ((0,0),(1,n-1)):
        c=len(P); P.append(p[i]); U.append((sh,e*1.3)); z=k0+i*(sides+1)
        for j in range(sides): I+=[c,z+j,z+j+1] if e==0 else [c,z+j+1,z+j]
# a thin layer on the scalp, so no skin shows between locks
P=[];U=[];I=[]; ha,hb=72,26
for i in range(hb+1):
    for j in range(ha+1):
        a=-180+360*j/ha; d0=hairline(a); t=i/hb; top_=unit(A([0,.45,-.80])); w=math.acos(max(-1,min(1,d0@top_))); d=(math.sin((1-t)*w)*d0+math.sin(t*w)*top_)/math.sin(w); P.append(SKC+d*(headR(d)[0]+.0032*min(1,t*7)-.0012*(t==0))); U.append((j/ha*6,t*2))
for i in range(hb):
    for j in range(ha): z=i*(ha+1)+j; I+=[z,z+1,z+ha+1,z+1,z+ha+2,z+ha+1]
add('Hair Under Layer','head',P,U,I,'#7d3a1c',.75,slot=3)
# three layers of locks, each over the one below; the parting sits a little to her left
PART=10
def locks(name,angs,inset,lift,wd,th,col,jit=1.):
    P=[];U=[];I=[]
    for a in angs:
        a=a+rh.uniform(-1.6,1.6)*jit; d0=unit(hairline(a)*(1-inset)+unit([0,.80,-.35])*inset); g=1 if a>PART else -1; b=abs(a)
        mid=unit(A([g*(.95 if b<70 else .75)*min(1,(abs(a-PART))/38+.12),np.interp(b,[0,50,90,140,180],[.95,.70,.42,-.35,-.60]),np.interp(b,[0,60,110,180],[-.05,-.15,-.45,-.9])]))
        p,q=path(d0,mid,30,lift*(1+rh.uniform(-.18,.22)*jit)); lockMesh(p,q,wd*rh.uniform(.85,1.2),th*rh.uniform(.85,1.15),P,U,I,rh.uniform(0,1),rh.uniform(-.18,.18))
    return add(name,'head',P,U,I,col,.55,slot=3)
locks('Hair Locks Low',list(np.arange(-178,180,9.5)),.0,.0048,.0092,.0036,'#8f4422')
locks('Hair Locks Mid',list(np.arange(-112,116,8.7)),.10,.0092,.0086,.0036,'#a04e28')
locks('Hair Locks Top',list(np.arange(-66,70,8.2)),.26,.0128,.0080,.0034,'#ad5a30')
# loose strands that frame the face: they fall, curl a little and end in points
def strand(name,pts,r0,col,tw):
    from scipy.interpolate import CubicSpline
    pts=A(pts,float); n=34; s=np.linspace(0,1,n); c=CubicSpline(np.linspace(0,1,len(pts)),pts)(s); P=[];U=[];I=[]; T=np.gradient(c,axis=0)
    for k in range(6):
        o=rh.uniform(-1,1,3)*A([.0010,0,.0026]); q=c+o*(.5+s[:,None]*2.4)+np.stack([(np.sin(s*8+k*1.1)*.0016+.0016)*s*np.sign(pts[0][0]),0*s,np.sin(s*7.5+k*.5)*.0042*s**.8],1); w=r0*(1-.9*s**2.2)*rh.uniform(.8,1.1); cut=int(n*rh.uniform(.58,1.)); b=len(P)
        for i in range(cut):
            t_=unit(T[i]); u_=unit(np.cross(t_,[0,0,1.])); v_=np.cross(u_,t_); e=max(.06,1-((i/(cut-1))**5)*.95)
            for j in range(7): f=2*math.pi*j/6; P.append(q[i]+u_*math.cos(f)*w[i]*e+v_*math.sin(f)*w[i]*e*.55); U.append((k*.3+j/6*.2,i/n*1.2))
        for i in range(cut-1):
            for j in range(6): z=b+i*7+j; I+=[z,z+7,z+1,z+1,z+7,z+8]
    return add(name,'head',P,U,I,col,.55,slot=3)
for s,g,L in (('L',1,.018),('R',-1,.034)):
    hd=lambda a,y,o: SKC+(lambda d: d*(headR(d)[0]+o))(unit(A([math.sin(a/deg)*.075*g,y-SKC[1],math.cos(a/deg)*.088])))
    q_=[hd(56,.141,.0035),hd(53,.126,.0050),hd(53,.100,.0042),hd(56,.070,.0050),hd(57,.050-L*.5,.0080),hd(55,.034-L,.0115)]; RT=q_[1]; bone('strand_'+s,'head',RT,.05)
    o=strand('Loose Strand '+s,q_,.0021,'#a8552c',.3); p_=A(o['bakedMesh']['pos']).reshape(-1,3)-RT; o['bakedMesh']['pos']=[round(float(x),5) for x in p_.ravel()]; o['bone']='strand_'+s
    dn=[]; 
    for f in FR_ALL: R_=world(f,'head',{})[1]; d=R_.T@A([0,-1.,0]); d=A([g*max(-.02,g*d[0]*.8),-1,max(-.45,min(.35,d[2]*.8))]); dn.append(unit(d))
    dn=spring(A(dn),2.6,.38,.35)
    for f in FR_ALL: d=unit(dn[f]); d=unit(A([g*max(-.03,g*d[0]),d[1],d[2]])); c_=np.cross([0,-1.,0],d); n_=np.linalg.norm(c_); setk(f,'strand_'+s,np.eye(3) if n_<1e-9 else rod(c_/n_,math.atan2(n_,-d[1])))
# band over the hair
_hv=np.vstack([A(o['bakedMesh']['pos']).reshape(-1,3) for o in objs if o['name'].startswith(('Hair Locks','Hair Under'))]+[HV])-SKC; _hr=np.linalg.norm(_hv,axis=1); _hk=_KD(_hv/_hr[:,None])
def bandp(th):   # lies on the highest hair or skin below it
    y=.1555-.046*(1-math.cos(th))/2-.006*math.sin(th)**2; d=unit(A([math.sin(th)*.078,y-SKC[1],math.cos(th)*.092])); return SKC+d*(max(_hr[_hk.query_ball_point(d,.075)])+.0012)
pts=A([bandp(t) for t in np.linspace(-math.pi,math.pi,73)])
for _ in range(5): pts[:-1]=.5*pts[:-1]+.25*(np.roll(pts[:-1],1,0)+np.roll(pts[:-1],-1,0)); pts[-1]=pts[0]
add('Hair Band','head',*loft([(p,unit(p-SKC)*.0020,A([0,.0068,0])) for p in pts],10,caps=False,uvr=(.3,9)),RUST,.85)
# plait: three strands that really pass over and under each other (x = sin, depth = sin of twice the angle)
WB=.0205; LB=.42; PER=.088; BB=[f'braid_{i+1}' for i in range(4)]; top_=.030; org=A(B['braid_1']['rest'])
for k in range(3):
    P=[];U=[];I=[]; n=150; S=np.linspace(-top_,LB-.012,n); f=2*math.pi*(S/PER+k/3); tp=(1-.36*np.clip(S/LB,0,1))*np.clip((S+top_+.012)/.035,.35,1); X=np.sin(f)*WB*.86*tp; Z=np.sin(2*f)*WB*.50*tp; c=np.stack([X,-S,Z],1); T=np.gradient(c,axis=0); sh=rh.uniform(0,1)
    for i in range(n):
        t_=unit(T[i]); u_=unit(np.cross(t_,[0,0,1.])); v_=np.cross(u_,t_); w=WB*.66*tp[i]; h=WB*.47*tp[i]; e=.25 if i in (0,n-1) else 1
        for j in range(13): a=2*math.pi*j/12; lo=1+.05*math.cos(5*a+S[i]*60); P.append(c[i]+(u_*math.cos(a)*w+v_*math.sin(a)*h)*lo*e); U.append((sh+j/12*.5,S[i]*9))
    for i in range(n-1):
        for j in range(12): z=i*13+j; I+=[z,z+13,z+1,z+1,z+13,z+14]
    for i in (0,n-1):
        z=i*13; q=len(P); P.append(c[i]); U.append((sh,S[i]*9))
        for j in range(12): I+=[q,z+j,z+j+1] if i==0 else [q,z+j+1,z+j]
    skin(add(f'Braid Strand {k+1}','braid_1',P,U,I,('#9a4a24','#a8552c','#8f4422')[k],.55,slot=3),BB,lambda v:blend([(.085,0),(.125,1),(.190,1),(.230,2),(.295,2),(.335,3)],-v[1]))
add('Braid Root Wrap','braid_1',*loft([((math.sin(t)*.0215,-.004+.003*math.sin(2*t),math.cos(t)*.0175),A([math.sin(t),0,math.cos(t)])*.0042,A([0,.0085,0])) for t in np.linspace(0,2*math.pi,33)],10,caps=False,fn=lambda v,t:1+.08*math.sin(t*3+v*19)),RUST,.85)
add('Braid Tie','braid_4',*loft([((math.sin(t)*.0115,-.092,math.cos(t)*.0105),A([math.sin(t),0,math.cos(t)])*.0038,A([0,.0085,0])) for t in np.linspace(0,2*math.pi,25)],10,caps=False,fn=lambda v,t:1+.08*math.sin(t*3+v*19)),RUST,.85)
P=[];U=[];I=[]
for k in range(9):   # the loose end: nine small points
    a=2*math.pi*k/9; r=.0055 if k else 0; n=12; b=len(P); L=rh.uniform(.055,.078); sp=rh.uniform(.6,1.3)
    for i in range(n):
        t=i/(n-1); c=A([math.sin(a)*r*(1+1.3*t*sp-.9*t*t),-.088-L*t,math.cos(a)*r*(1+1.3*t*sp-.9*t*t)]); w=.0062*(1-t**1.8)+.0004
        for j in range(7): f=2*math.pi*j/6; P.append(c+A([math.cos(f)*w,0,math.sin(f)*w])); U.append((k*.13+j/6*.15,t))
    for i in range(n-1):
        for j in range(6): z=b+i*7+j; I+=[z,z+1,z+7,z+1,z+8,z+7]
add('Braid End','braid_4',P,U,I,'#b0602f',.55,slot=3)
