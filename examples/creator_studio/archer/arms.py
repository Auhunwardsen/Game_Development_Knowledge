# arms and hands: one surface from under the sleeve to the knuckles, and one per finger, bent by blended bones
ROW=A([ # x from the shoulder joint, half sizes: up (outer side), down, front (biceps, palm side), back (triceps)
 (-.05,.030,.030,.034,.034),(-.02,.044,.040,.043,.043),(.015,.0515,.045,.0455,.046),(.05,.0530,.044,.045,.0465),(.085,.0495,.041,.0435,.0465),(.12,.0430,.0385,.0440,.0455),(.16,.0385,.0375,.0450,.0425),
 (.205,.0365,.0365,.0425,.0375),(.25,.0360,.0360,.0365,.0340),(.285,.0385,.0385,.0335,.0335),(.305,.0400,.0400,.0330,.0360),(.325,.0408,.0390,.0345,.0350),(.36,.0415,.0365,.0365,.0325),(.395,.0385,.0335,.0345,.0300),
 (.44,.0335,.0290,.0295,.0262),(.49,.0288,.0258,.0232,.0216),(.53,.0264,.0244,.0196,.0190),(.555,.0262,.0242,.0184,.0184),(.575,.0285,.0270,.0182,.0186),(.600,.0345,.0340,.0172,.0180),(.622,.0385,.0392,.0155,.0150),(.635,.0385,.0392,.0125,.0122),(.642,.0350,.0355,.0085,.0085),(.646,.0240,.0250,.0030,.0030)])
def row(x): return A([np.interp(x,_fx,_fr[:,k]) for k in range(4)])
_fx=np.linspace(-.05,.646,300); _fr=A([[0]*4]*300,float)
for k in range(4):
    y=ROW[:,k+1]; h=np.diff(ROW[:,0]); d=np.diff(y)/h; m=np.zeros(len(y))
    for i in range(1,len(y)-1):
        if d[i-1]*d[i]>0: m[i]=2*d[i-1]*d[i]/(d[i-1]+d[i])
    for n,x in enumerate(_fx): i=min(len(h)-1,max(0,int(np.searchsorted(ROW[:,0],x,'right'))-1)); s=(x-ROW[i,0])/h[i]; _fr[n,k]=(2*s**3-3*s*s+1)*y[i]+(s**3-2*s*s+s)*h[i]*m[i]+(-2*s**3+3*s*s)*y[i+1]+(s**3-s*s)*h[i]*m[i+1]
def cyl(xs,g,off=0,sides=28,relief=None,uvr=(1,1),capA=False,capB=True):
    P=[];U=[];I=[]; w=sides+1
    for i,x in enumerate(xs):
        u,d,f,b=row(x)+(off(x) if callable(off) else off)
        for j in range(w):
            t=2*math.pi*j/sides; c,s=math.cos(t),math.sin(t); k=1+(relief(x,c,s) if relief else 0); P.append((g*x,(u if c>0 else d)*c*k,(f if s>0 else b)*s*k)); U.append((j/sides*uvr[0],i/(len(xs)-1)*uvr[1]))
    for i in range(len(xs)-1):
        for j in range(sides): q=i*w+j; I+=[q,q+w,q+1,q+1,q+w,q+w+1]
    for on,i in ((capA,0),(capB,len(xs)-1)):
        if on:
            k=len(P); P.append((g*xs[i],0,0)); U.append((.5,i and uvr[1]))
            for j in range(sides): q=i*w+j; I+=[k,q,q+1] if i==0 else [k,q+1,q]
    I=A(I).reshape(-1,3); return P,U,(I if g<0 else I[:,::-1])
def relief(x,c,s):
    b=lambda x0,w:math.exp(-((x-x0)/w)**2); v=0
    v+=.05*b(.17,.05)*max(0,s)**3; v-=.045*b(.175,.06)*max(0,c*abs(c))*(1-abs(s))          # biceps belly, groove on the outer side
    v-=.06*b(.105,.022)*max(0,c)**2; v+=.045*b(.308,.016)*max(0,-s)**6                     # deltoid insertion, point of the elbow
    v-=.05*b(.300,.022)*max(0,s)**4; v+=.03*b(.545,.012)*max(0,c)**8*(1 if s<0 else .4)    # elbow crease, wrist bone
    v+=.22*b(.634,.012)*max(0,-s)**2*(sum(math.exp(-((c*.0385-y)/.0062)**2) for y in FY.values())-.45)
    v-=.05*b(.60,.03)*max(0,s)**6; v+=.05*b(.588,.02)*max(0,s)*max(0,c)                     # hollow of the palm, thumb pad
    return v
def blend(stops,x):
    """stops: (x where this bone has full weight, index)"""
    if x<=stops[0][0]: return [(stops[0][1],1.)]
    for (a,i),(b,j) in zip(stops,stops[1:]):
        if x<=b: t=sm((x-a)/(b-a)) if i!=j else 0; return [(i,1-t),(j,t)]
    return [(stops[-1][1],1.)]
def skin(o,bl,fn):
    p=A(o['bakedMesh']['pos']).reshape(-1,3); j=[];w=[]
    for v in p: q=[(a,b) for a,b in fn(v) if b>1e-4][:4]; t=sum(b for _,b in q); q+=[(0,0.)]*(4-len(q)); j+=[int(a) for a,_ in q]; w+=[round(b/t,4) for _,b in q]
    o['skin']=dict(bones=bl,j=j,w=w); return o
rng_=lambda a,b,n:list(np.linspace(a,b,n))
for s,g in (('L',1),('R',-1)):
    AB=['chest']+[x+s for x in ('clavicle_','shoulder_','arm_','elbow_','forearm_','twist1_','twist2_','twist3_','hand_','biceps_','triceps_','flexor_')]
    ST=[(-.12,0),(-.085,1),(-.065,1),(.0,2),(.090,3),(.262,3),(.305,4),(.348,5),(.375,5),(.425,6),(.475,7),(.520,8),(.556,9)]
    def wf(v,g=g):   # bellies of biceps, triceps and forearm ride on their own bones, so they swell as they shorten
        x=v[0]*g; q=blend(ST,x); z=v[2]; gs=lambda x0,w_:math.exp(-((x-x0)/w_)**2); m=[(10,.95*gs(.17,.055)*max(0,min(1,(z+.004)/.03))),(11,.9*gs(.13,.06)*max(0,min(1,(-z-.002)/.03))),(12,.9*gs(.375,.045)*max(0,min(1,z/.025)))]; m=max(m,key=lambda t:t[1])
        return [(i_,w_*(1-m[1])) for i_,w_ in q]+[m]
    skin(add('Arm '+s,'arm_'+s,*cyl(rng_(.050 if LOOK['sleeve']=='none' else .105,.255,15)+rng_(.265,.345,13)+rng_(.36,.515,12),g,0,32,relief),SK,.8),AB,wf)
    band=lambda xs,of,c,nm,**k:skin(add(nm,'arm_'+s,*cyl(xs,g,of,28,None,capB=False),c,**k),AB,wf)
    _q={'none':(.050,.0),'short':(.139,.0),'long':(.372,.0)}[LOOK['sleeve']]
    if LOOK['sleeve']=='long':   # gathers wider above the elbow, closes into the bracer
        _f=max(0,LOOK['fit']); skin(add('Sleeve '+s,'arm_'+s,*cyl(rng_(.094,.255,20)+rng_(.262,.348,16)+rng_(.356,.386,5),g,lambda x:.0150+_f*.7*sm((x-.11)/.10)*(1-sm((x-.33)/.05))+(.004+.5*_f)*math.exp(-((x-.335)/.022)**2)-.0115*sm((x-.345)/.036)+(.0012+.06*_f)*math.sin(x*150)*sm((x-.14)/.05)*(1-sm((x-.35)/.03)),40,None,(3,2),capA=False,capB=False),TUN,.9,slot=1),AB,wf)
    elif LOOK['sleeve']=='short': band([.139,.141,.153,.155],lambda x:(.0165 if .140<x<.154 else .0090)+max(0,LOOK['fit'])*.5,BRZ,'Sleeve Trim '+s,rough=.6,metal=.35)
    skin(add('Bracer '+s,'arm_'+s,*cyl([.372,.3735,.376]+rng_(.39,.515,10)+[.528,.5305,.532],g,lambda x:(.0005 if x==.372 else .0030 if x==.532 else .0052 if .375<x<.529 else .0035)+.0045*max(0,min(1,(x-.47)/.05)),28,None,(2,1),capB=False),LEA,.72,slot=2),AB,wf)
    for x in (.395,.447,.499): band([x-.005,x-.004,x+.004,x+.005],lambda v,x=x:(.0072 if abs(v-x)<.0045 else .0045)+.0045*max(0,min(1,(v-.47)/.05)),BRZ,f'Bracer Lace {s} {x}',rough=.5,metal=.5)
