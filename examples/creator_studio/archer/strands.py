# ------------------------------------------------------------------ strand hair: thin strips that each carry a wisp, in the form Creator Studio draws and exports (obj.strands)
rs=np.random.default_rng(5); lay=lambda l:float(l)+4*rs.integers(0,3)   # l: 0 lies deep, 3 on top
def strip(K,c,nrm,wd,col,layer,arch=.28,part=(0,1),kk=2):
    n=len(c); T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12; nrm=nrm-T*(nrm*T).sum(1)[:,None]; nrm=nrm/(np.linalg.norm(nrm,axis=1)[:,None]+1e-12); S_=np.cross(T,nrm); b=len(K[0]); u0=lay(layer); s=np.linspace(0,1,n); wd=wd*np.ones(n)
    for xx in np.linspace(-1,1,kk+1): K[0].extend(c+S_*(wd*xx)[:,None]-nrm*(wd*arch*xx*xx)[:,None]); K[1].extend(zip(np.full(n,u0+(col+.015+.97*(xx*.5+.5))/8),part[0]+(part[1]-part[0])*s))
    for i_ in range(kk):
        for q in range(n-1): a=b+i_*n+q; e=a+n; K[2].extend((a,e,a+1,a+1,e,e+1))
def cards(name,bn,K,col): o=add(name,bn,K[0],K[1],K[2],col,.55); o['strands']=True; o['material']='hair'; return o
def midOf(a): b=abs(a); return unit(A([(.95 if b<70 else .75)*math.tanh((a-PART)/26.)*(1. if b<150 else (180-b)/30),np.interp(b,[0,50,90,140,180],[.95,.70,.42,-.35,-.60]),np.interp(b,[0,60,110,180],[-.05,-.15,-.45,-.9])]))
from scipy.ndimage import gaussian_filter as _gf
_cl=_gf(rs.normal(0,1,(720,40)),(4.5,3),mode='wrap'); _cl/=_cl.std(); _cf=_gf(rs.normal(0,1,(720,40)),(1.6,3),mode='wrap'); _cf/=_cf.std()
K=([],[],[])
def comb(a,inset,lift,wd,col,layer,n=13,end=1.,jit=1.):
    """One wisp from its root to the tie. Every wisp starts under the band and rises to its layer, so no square end shows on the crown."""
    a=(a+180)%360-180; d0=unit(hairline(a)*(1-inset)+unit([0,.80,-.35])*inset); m=midOf(a+rs.normal(0,2.2)*jit); gi=int((a+180)*2)%720; ii=min(39,int(inset*60)); L=lift+.0019*_cl[gi,ii]+.0008*_cf[gi,ii]; p,q=path(d0,m,n*2,max(.0012,L),.0008); p,q=p[::2],q[::2]; s=np.linspace(0,1,len(p)); p=p+q*(.0016*np.clip(s*6,0,1)*np.clip((1-s)*5,0,1))[:,None]
    if lift>.004: p=p-q*(np.clip(1-s/.11,0,1)*min(.0060,lift*.62))[:,None]
    S_=np.cross(np.gradient(p,axis=0),q); S_/=np.linalg.norm(S_,axis=1)[:,None]+1e-12; p=p+S_*((np.sin(s*rs.uniform(3,7)+rs.uniform(0,6))*.0011*jit)*np.sin(s*np.pi))[:,None]; k=max(6,int(len(p)*end)); w=wd*np.clip(.35+s*5,0,1)*(1-.42*np.clip((s-.6)/.4,0,1)); v0=.0
    strip(K,p[:k],q[:k],w[:k],col,layer,part=(v0,v0+(1-v0)*k/len(p)))
R=lambda a,b:rs.uniform(a,b)
for a in np.arange(-180,180,2.6): comb(a+R(-1,1),.0,.0026,.0084,rs.integers(0,2),1)
for a in np.arange(-180,180,3.6): comb(a+R(-1.2,1.2),R(.0,.03),.0046,.0076,rs.integers(0,3),2)
for a in np.arange(-128,132,3.0): comb(a+R(-1.2,1.2),R(.0,.03),.0066,.0070,rs.integers(0,3),2)
for a in np.arange(-112,116,3.0): comb(a+R(-1.2,1.2),R(.0,.03),.0086,.0066,rs.integers(1,4),3)
for a in np.arange(-90,94,3.0): comb(a+R(-1.4,1.4),R(.0,.03),.0104,.0062,rs.integers(1,4),3)
for _ in range(60): comb(R(-60,64),R(.0,.03),R(.003,.008),.0066,rs.integers(0,3),2)
for _ in range(90): comb(R(-175,175),R(.0,.03),R(.010,.0135),.0058,rs.integers(5,8),3,end=R(.6,1),jit=2.5)
for _ in range(50): comb(R(-120,120),R(.0,.03),R(.012,.0160),.0052,7,3,end=R(.55,1.),jit=3.5)
cards('Hair Combed','head',K,'#9c4a24'); HCP=A(K[0])[(A(K[1])[:,0]%1)<.62]
# band over the hair
_hv=np.vstack([HCP,HV])-SKC; _hr=np.linalg.norm(_hv,axis=1); _hk=_KD(_hv/_hr[:,None])
def bandp(th):   # lies on the highest hair or skin below it
    y=.1555-.046*(1-math.cos(th))/2-.006*math.sin(th)**2; d=unit(A([math.sin(th)*.078,y-SKC[1],math.cos(th)*.092])); return SKC+d*(np.percentile(_hr[_hk.query_ball_point(d,.055)],90+8*min(1,abs(math.sin(th/2))*1.6))+.0008+.0022*abs(math.sin(th/2)))
pts=A([bandp(t) for t in np.linspace(-math.pi,math.pi,73)])
for _ in range(5): pts[:-1]=.5*pts[:-1]+.25*(np.roll(pts[:-1],1,0)+np.roll(pts[:-1],-1,0)); pts[-1]=pts[0]
add('Hair Band','head',*loft([(p,unit(p-SKC)*.0020,A([0,.0068,0])) for p in pts],10,caps=False,uvr=(.3,9)),RUST,.85)
K=([],[],[])
for _ in range(80):   # fine short hairs along the hairline
    a=R(58,112)*rs.choice([-1,1]); d0=hairline(a+R(-1,1)); d0=unit(d0+A([0,R(-.030,.004),0])); m=midOf(a); k=5; q=np.stack([unit(d0*(1-t)+m*t) for t in np.linspace(0,R(.06,.17),k)]); strip(K,SKC+q*(headR(q)+np.linspace(.0014,R(.0022,.0045),k))[:,None],q,np.full(k,.0036),rs.integers(5,8),3,part=(.5,1.))
cards('Hair Baby Hairs','head',K,'#9c4a24')
# plait: wisps laid along the three strands that pass over and under each other
K=([],[],[])
for k in range(3):
    n=150; S=np.linspace(-top_,LB-.012,n); f=2*math.pi*(S/PER+k/3); tp=(1-.36*np.clip(S/LB,0,1))*np.clip((S+top_+.012)/.035,.35,1); c=np.stack([np.sin(f)*WB*.86*tp,-S,np.sin(2*f)*WB*.50*tp],1); T=np.gradient(c,axis=0); T/=np.linalg.norm(T,axis=1)[:,None]; u_=np.cross(T,A([0,0,1.])); u_/=np.linalg.norm(u_,axis=1)[:,None]; v_=np.cross(u_,T); w=WB*.66*tp; h=WB*.47*tp
    def ln(a,ix,o): a=a*np.ones(len(ix)); return c[ix]+u_[ix]*(np.cos(a)*w[ix]*o)[:,None]+v_[ix]*(np.sin(a)*h[ix]*o)[:,None],u_[ix]*(np.cos(a)*h[ix])[:,None]+v_[ix]*(np.sin(a)*w[ix])[:,None]
    ix=np.unique(np.linspace(0,n-1,64).astype(int)); g_=np.linspace(0,1,len(ix))
    for j in range(12):   # full-length wisps side by side round the strand: cut into short ones they look like scales
        p,nn=ln(j/12*2*math.pi+.10*np.sin(g_*R(6,11)+R(0,6)),ix,1.015+.012*(j%2)); strip(K,p,nn,w[ix]*.36,j%3,2+j%2,arch=.12,part=(.06,.80))
    for _ in range(26):   # short ends that have worked loose
        i0=rs.integers(4,n-22); ix=np.linspace(i0,i0+rs.integers(9,20),5).astype(int); g_=np.linspace(0,1,5); p,nn=ln(R(0,2*math.pi),ix,1.02); nn=nn/np.linalg.norm(nn,axis=1)[:,None]; strip(K,p+nn*(g_**1.7*R(.003,.009))[:,None]+np.cross(nn,T[ix])*(g_**2*rs.normal(0,.004))[:,None],nn,np.full(5,.0030),rs.integers(6,8),3,part=(.3,1.))
skin(cards('Braid Wisps','braid_1',K,'#9c4a24'),BB,lambda v:blend([(.085,0),(.125,1),(.190,1),(.230,2),(.295,2),(.335,3)],-v[1]))
K=([],[],[])
for _ in range(80):   # loose end below the tie
    L=R(.045,.085); n=7; t=np.linspace(0,1,n); a=R(0,2*math.pi); r=.0062*rs.random()**.5; sp=R(.6,1.9); R_=r*(1+1.6*t*sp-.9*t*t)+.0012; strip(K,np.stack([np.sin(a)*R_,-.088-L*t,np.cos(a)*R_+.004*t*t],1),np.tile(A([math.sin(a),0,math.cos(a)]),(n,1)),.0038*(1-.5*t),rs.integers(1,6),rs.integers(1,4),part=(.25,1.))
cards('Braid End','braid_4',K,'#a8552c')
# strands that frame the face: fine wisps that part as they fall, each on its own curve
from scipy.interpolate import CubicSpline as _CS
for s_,g,L in (('L',1,.018),('R',-1,.034)):
    hd=lambda a,y,o: SKC+(lambda d: d*(headR(d)[0]+o))(unit(A([math.sin(a/deg)*.075*g,y-SKC[1],math.cos(a/deg)*.088]))); K=([],[],[]); RT=STR_[s_]
    sp_=_CS(np.linspace(0,1,7),A([hd(58,.146,.0030),hd(55,.126,.0052),hd(54,.100,.0060),hd(57,.070,.0068),hd(59,.050-L*.5,.0092),hd(57,.034-L,.0130),hd(54,.012-L,.0140)]))
    for _ in range(34):
        e=R(.5,1.)**.8; n=12; t=np.linspace(0,e,n); p=sp_(t); o_=rs.normal(0,1,3)*A([.0009,0,.0034]); cur=R(0.,6.28); am=R(.4,1.5); p=p+o_*(.25+t[:,None]**1.3*3.4)+np.stack([(np.sin(t*5.5+cur)*.0022*am+.0010)*t*g,0*t,np.sin(t*5.+cur*1.7)*.0058*am*t**1.1],1); nn=p-SKC; nn=nn/np.linalg.norm(nn,axis=1)[:,None]; strip(K,p-RT,nn,.0040*(1-.5*t/e),rs.integers(3,8),rs.integers(1,4),arch=.1,part=(.12,1.))
    cards('Loose Strand '+s_,'strand_'+s_,K,'#a8552c')
