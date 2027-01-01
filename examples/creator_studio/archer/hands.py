# ------------------------------------------------------------------ bow surface and hands that close until they touch
_LR=A([(0,LP[0]-.02),(0,LP[0]),(LX[1],LP[1]),(LX[2],LP[2]),(-.132,.60),(-.172,.672),(-.180,.704),(-.166,.738),(-.158,.750)])
_lt=np.r_[0,np.cumsum(np.hypot(*np.diff(_LR,axis=0).T))]
def _limbx(y):
    X,Y=_LR.T; h=np.diff(Y); d=np.diff(X)/h; i=min(len(h)-1,max(0,int(np.searchsorted(Y,y))-1)); m=np.r_[0,(d[1:]*h[:-1]+d[:-1]*h[1:])/(h[:-1]+h[1:]),d[-1]]; s=(y-Y[i])/h[i]
    return (2*s**3-3*s*s+1)*X[i]+(s**3-2*s*s+s)*h[i]*m[i]+(-2*s**3+3*s*s)*X[i+1]+(s**3-s*s)*h[i]*m[i+1]
def bowsec(y):
    """Bow cross-section at height y from the arrow: centre x, centre z, half depth, half width. Wood passes beside the arrow."""
    q=abs(y); w=math.exp(-(y/.028)**4); g_=math.exp(-((y+.083)/.050)**4)
    R=A([.004*math.cos(y*9)*(1-g_),.0175*w,.0172-.010*q+.0010*g_,.0128-.006*w+.0022*g_])
    if q<=.15: return R
    k=min(1,(q-.15)/.55); L=A([_limbx(max(q,LP[0]-.02)),0,.0098-.0045*k,.0155-.0095*k]); u=sm((q-.15)/.06); return R*(1-u)+L*u
def chainpts(s,k,ang):
    """Joint positions of one finger in hand space for a list of (rx,ry,rz)."""
    names=[f'{k}_{j}_{s}' for j in (1,2,3)]; P=np.zeros(3); R=np.eye(3); out=[]
    for i_,(n_,a) in enumerate(zip(names,ang)): P=P+R@(A([(1 if s=='L' else -1)*THL[i_-1],0,0]) if k=='thumb' and i_ else A(B[n_]['rest'])); R=R@E(*a); out.append(P)
    L_=FL[k][2] if k in FL else TL; g=1 if s=='L' else -1; out.append(P+R@A([g*L_,0,0])); return out
def radii(k): return [FR[k]*q for q in (1.03,.96,.86,.78)] if k in FR else [.0146,.0106,.0098,.0082]
def seg_gap(s,k,ang,j,cloud):
    """Smallest distance between the skin of phalanx j and a cloud of surface points (negative = cuts in)."""
    Q=chainpts(s,k,ang); a,b=Q[j],Q[j+1]; r=radii(k); d=b-a; t=np.clip(((cloud-a)@d)/(d@d),0.0 if j else .25,1 if j<2 else .85); D=np.linalg.norm(cloud-(a+t[:,None]*d),axis=1)-(r[j]*(1-t)+r[j+1]*t); return float(D.min())
def close(s,k,start,stop,cloud,press=.0007,step=1.):
    """Bend joint by joint until the skin touches with a slight press, never past the human limit in stop."""
    ang=[list(a) for a in start]
    for j in range(3):
        sg=1 if stop[j]>ang[j][1] else -1
        while (stop[j]-ang[j][1])*sg>0 and seg_gap(s,k,ang,j,cloud)>-press: ang[j][1]+=sg*step
        for _ in range(12):   # fine step back to light contact
            if seg_gap(s,k,ang,j,cloud)>=-press: break
            ang[j][1]-=sg*step/8
    return ang
_c=[]
for y in np.arange(-.15,.03,.0015):
    cx,cz,a,b=bowsec(y); o=.0016 if -.1335<y<-.0315 else 0
    for t in np.linspace(0,2*math.pi,48,endpoint=False): _c.append([cx+(a+o)*math.cos(t),y,cz+(b+o)*math.sin(t)])
GRIPC=A(_c)@HG+OFFH
GL={}
for k,sp in dict(index=-2.,middle=0.,ring=1.5,little=3.).items(): 
    _cl=GRIPC[abs(GRIPC[:,1]-FY[k])<.016]; _qf=np.random.default_rng(4)
    def _fc(x):
        a=[(0,-x[0],sp),(0,-x[1],0),(0,-x[2],0)]; g=[seg_gap('L',k,a,j,_cl)+.0006 for j in range(3)]
        return sum((v/.0006)**2*(1 if v<0 else w) for v,w in zip(g,(.05,.6,1.6)))+((x[2]-.62*x[1])/14)**2+over(x[0],30,90)**2+over(x[1],5,108)**2+over(x[2],5,72)**2
    _x=min((A([m_,p_,.62*p_]) for m_ in range(45,91,5) for p_ in range(10,106,5)),key=_fc); _fv=_fc(_x); _sd=8.
    while _sd>.1:
        _h=0
        for _ in range(40):
            y=_x+_qf.normal(size=3)*_sd; v=_fc(y)
            if v<_fv: _x,_fv=y,v; _h+=1
        _sd*=.7 if _h<6 else 1
    GL[k]=[(0,-_x[0],sp),(0,-_x[1],0),(0,-_x[2],0)]
# thumb: searched over its real range so the last two phalanges lie on the handle above the index finger and below the arrow
_ix=[]
for j in range(3):
    Q=chainpts('L','index',GL['index']); r_=radii('index'); _ix+= [Q[j]+(Q[j+1]-Q[j])*t for t in np.linspace(0,1,9)]
_ix=A(_ix); _GC=GRIPC; _q=np.random.default_rng(2)
def segd(s,k,a,j,pts,r): return seg_gap(s,k,a,j,pts)-r
PALMC=[(A([.004,FY[k]*.60+.001,0]),A([.084,FY[k],0]),.0140,.0108) for k in FY]
def palmGap(q,r):
    """How far a ball at q is above the flesh over the palm bones."""
    return min(float(np.linalg.norm(q-a-(b-a)*np.clip((q-a)@(b-a)/((b-a)@(b-a)),0,1)))-ra-r for a,b,ra,_ in PALMC)
def thumbA(x): return [TH1(x[0],x[1],x[2]),(0,-x[3],x[4]),(0,-x[5],0)]
def thumbLim(x): return over(x[0],8,58)**2+over(x[1],0,55)**2+over(x[2],-18,25)**2+over(x[3],-5,50)**2+over(x[4],-7,7)**2+over(x[5],-8,68)**2
def solveThumb(cost,seed=2,n=2500):
    q=np.random.default_rng(seed); b=min((A([q.uniform(8,58),q.uniform(0,55),q.uniform(-15,20),q.uniform(0,45),0,q.uniform(0,60)]) for _ in range(n)),key=cost); v=cost(b); s=10.
    while s>.15:
        hit=0
        for _ in range(70):
            y=b+q.normal(size=6)*s*A([1,1,1,1,.3,1]); w=cost(y)
            if w<v: b,v=y,w; hit+=1
        s*=.75 if hit<8 else 1
    return thumbA(b),b,v
def _tc(x):   # bow hand: the metacarpal passes beside the handle, the pad lies on its far side, below the arrow
    a=thumbA(x); g=[seg_gap('L','thumb',a,j,_GC)+.0003 for j in range(3)]; gi=min(seg_gap('L','thumb',a,j,_ix) for j in (1,2))-.0092; Q=chainpts('L','thumb',a); yb=[float(((q-OFFH)@HG.T)[1]) for q in Q]
    return sum((v/.0006)**2*(1 if v<0 else w) for v,w in zip(g,(.005,.03,.3)))+(over(gi,-.0003,9)/.0005)**2+(over(yb[3],-9,-.0165)/.001)**2+(over(yb[2],-9,-.0165)/.001)**2+thumbLim(x)*2
GL['thumb'],_b,_v=solveThumb(_tc); print('thumb grip',_b.round(1),round(float(_v),2))
for k,a in GL.items(): print('grip',k,[round(x[1]) for x in a],'gap mm',[round(seg_gap('L',k,a,j,GRIPC)*1000,1) for j in range(3)])
def stringCloud(f,c):
    P,Q=c['hand_R']; n=nockW[f]; out=[]
    for m,g in (('up',1),('lo',-1)):
        T,_=world(f,'string_'+m,c); d=unit(T-n); out+= [Q.T@(n+d*t-P) for t in np.arange(.0,.075,.002)]
    return A(out)
def hookSolve(k,cloud):
    """String lies in the crook of the middle phalanx: touching, on the palm side, with a clearly bent finger."""
    q=np.random.default_rng(6); sp=SPR[k]
    def cost(x):
        a=[(0,x[0],sp),(0,x[1],0),(0,x[2],0)]; g=[seg_gap('R',k,a,j,cloud)-.0022 for j in range(3)]; Q=chainpts('R',k,a); d=unit(Q[2]-Q[1]); n_=A([-d[2],0,d[0]]); s_=cloud[np.argmin(abs(cloud[:,1]-Q[1][1]))]; side=float((s_-Q[1])@n_)*-1; along=float((s_-Q[1])@d)
        return (g[1]/.0006)**2+sum((min(0,v)/.0006)**2 for v in (g[0],g[2]))+(over(side,.006,.05)/.001)**2+(over(along,.004,.026)/.002)**2+(over(x[2],5,68)**2+over(x[1],22,100)**2+over(x[0],-10,45)**2)*.5+((x[1]-66)/14)**2+((x[2]-46)/14)**2+((x[0]-14)/16)**2
    b=min((A([m_,p_,.7*p_]) for m_ in range(-10,41,5) for p_ in range(24,96,6)),key=cost); v=cost(b); sd=8.
    while sd>.1:
        h=0
        for _ in range(60):
            y=b+q.normal(size=3)*sd; w=cost(y)
            if w<v: b,v=y,w; h+=1
        sd*=.72 if h<7 else 1
    return b,v

def capS(k,ang): return chainpts('L',k,ang),radii(k)
def fingerCloud(ks,ang):
    o=[]
    for k in ks:
        Q,r=capS(k,ang[k])
        for j in range(3): o+=[(Q[j]+(Q[j+1]-Q[j])*t,r[j]*(1-t)+r[j+1]*t) for t in np.linspace(0,1,7)]
    return A([p for p,_ in o]),A([x for _,x in o])
def thumbTo(target,rad,fing,w=1.):
    """Thumb pad rests on a target of radius rad without entering the fingers or the palm."""
    FP,Fr=fingerCloud(list(fing),fing)
    def cost(x):
        a=thumbA(x); Q=chainpts('L','thumb',a); r=radii('thumb'); R3=E(*a[0])@E(*a[1])@E(*a[2]); m=Q[2]*.4+Q[3]*.6; pad=m+R3[:,2]*r[3]; c=(float(np.linalg.norm(pad-target))-rad)
        g=[]; 
        for j in (1,2):
            for t in np.linspace(0,1,5): p=Q[j]+(Q[j+1]-Q[j])*t; rr=r[j]*(1-t)+r[j+1]*t; g+=[float((np.linalg.norm(FP-p,axis=1)-Fr).min())-rr,palmGap(p,rr)]
        return w*(c/.001)**2*.3+sum((min(0,v+.0008)/.0006)**2 for v in g)+thumbLim(x)*2+((x[3]-20)/30)**2+((x[5]-25)/30)**2
    return solveThumb(cost,3,1500)
