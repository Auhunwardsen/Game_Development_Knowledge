_G0={k:v for k,v in globals().items() if not k.startswith('__')}
# ------------------------------------------------------------------ head: generic face mesh, sized to measured women, one surface with the skull
_cn=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'canon.json'))); CV=A(_cn['v'])[:,:3].copy(); CT=A(_cn['i'],int)
EYR=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]; EYL=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
for a_,b_ in ((13,14),(82,87),(81,178),(80,88),(191,95),(312,317),(311,402),(310,318),(415,324)):   # mouth closed
    m_=(CV[a_]+CV[b_])/2; CV[a_]=m_+A([0,.012,.0]); CV[b_]=m_+A([0,-.012,.0])
for s_,cx in ((-1,3.155),(1,3.155)):   # opened, slightly longer eyes, set a little closer together
    c_=A([s_*cx,2.66]); d_=(CV[:,:2]-c_); g_=np.exp(-((d_[:,0]/2.6)**2+(d_[:,1]/1.35)**2)**1.5); CV[:,0]+=g_*(d_[:,0]*.20-s_*.12); CV[:,1]+=g_*(d_[:,1]*.68+.10*np.maximum(0,d_[:,0]*s_)*.55)
_y=CV[:,1]; CV[:,0]*=1-.165*np.clip((-1.6-_y)/6.,0,1)**1.1; _nz=np.exp(-((CV[:,0]/2.0)**2+((_y+.9)/1.2)**2)**2); CV[:,0]*=1-.17*_nz
_br=np.exp(-(CV[:,0]/1.5)**4)*np.clip((3.9-_y)/1.6,0,1)*np.clip((_y+2.6)/.9,0,1); CV[:,2]-=_br*(.62+.20*np.exp(-((_y-1.1)/1.0)**2)); CV[:,1]+=.20*np.exp(-((CV[:,0]/1.7)**2+((_y+.9)/1.0)**2))   # smaller, softer nose with a slightly lifted tip
_ck=np.exp(-(((abs(CV[:,0])-4.6)/1.7)**2+((_y+.9)/1.9)**2)); CV[:,2]+=.18*_ck; _by=np.exp(-(((_y-4.2)/1.2)**2))*(CV[:,2]>2); CV[:,2]-=.16*_by; CV[:,1]-=.18*np.clip((-7.-_y)/2.4,0,1)*-1
_lp=np.exp(-((CV[:,0]/2.2)**2+((_y+4.35)/1.1)**2)**1.5); CV[:,2]+=.16*_lp; CV[:,1]+=_lp*(_y+4.27)*.14
def fsp(v): v=A(v,float); return np.stack([v[...,0]*.0094,(v[...,1]+9.4)*.0093-.014,v[...,2]*.0094+.033],-1)
FV=fsp(CV); EC={}
LIPI=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]   # inner edge of the lips: the mouth is a real opening
T0=A([t for t in CT if not (set(t)<=set(EYR) or set(t)<=set(EYL) or set(t)<=set(LIPI))])
def subdiv(V,T):
    """One step of Loop subdivision; open edges follow a smooth curve."""
    n=len(V); e=np.sort(np.vstack([T[:,[0,1]],T[:,[1,2]],T[:,[2,0]]]),1); op=np.concatenate([T[:,2],T[:,0],T[:,1]]); ue,iv,ct=np.unique(e,axis=0,return_inverse=True,return_counts=True); iv=iv.ravel(); so=np.zeros((len(ue),3)); np.add.at(so,iv,V[op]); bd=ct==1
    E_=np.where(bd[:,None],(V[ue[:,0]]+V[ue[:,1]])/2,.375*(V[ue[:,0]]+V[ue[:,1]])+.125*so)
    sb=np.zeros((n,3)); nb=np.zeros(n); isb=np.zeros(n,bool); isb[ue[bd].ravel()]=True; cb=np.zeros((n,3))
    for a,b in ((0,1),(1,0)): np.add.at(sb,ue[:,a],V[ue[:,b]]); np.add.at(nb,ue[:,a],1); np.add.at(cb,ue[bd][:,a],V[ue[bd][:,b]])
    be=np.where(nb==3,3/16,3/(8*np.maximum(nb,1)))[:,None]; N=np.where(isb[:,None],.75*V+.125*cb,(1-nb[:,None]*be)*V+be*sb); m=len(T); a,b,c=n+iv[:m],n+iv[m:2*m],n+iv[2*m:]
    return np.vstack([N,E_]),np.vstack([np.stack(q,1) for q in ((T[:,0],a,c),(T[:,1],b,a),(T[:,2],c,b),(a,b,c))])
def loops(T):
    nx={}; es=set()
    for t in T:
        for x,y in ((t[0],t[1]),(t[1],t[2]),(t[2],t[0])): es.add((int(x),int(y)))
    for x,y in es:
        if (y,x) not in es: nx[x]=y
    out=[]
    while nx:
        s=next(iter(nx)); l=[s]; c=nx.pop(s)
        while c!=s: l.append(c); c=nx.pop(c)
        out.append(l)
    return out
V_,T_=FV,T0
for _ in range(2): V_,T_=subdiv(V_,T_)
LPS=sorted(loops(T_),key=len,reverse=True); rim=LPS[0]; eyeL=sorted(LPS[1:],key=lambda l:V_[l][:,1].mean()); mouL=eyeL.pop(0); assert len(eyeL)==2
SKC=A([0,.120,-.010]); SKR=A([.0725,.088,.090])
def skull(d):   # the bone of the head, without the face
    d=d/np.linalg.norm(d,axis=-1,keepdims=True); return 1/np.sqrt(((d/SKR)**2).sum(-1))
# skull grown from the edge of the face to the back of the head
P_=[V_]; I_=[T_]; R0=V_[rim]-SKC; r0=np.linalg.norm(R0,axis=1); d0_=R0/r0[:,None]; bk=unit([0,-.16,-1.]); nr=34; prev_=A(rim); base=len(V_); k0=r0/skull(d0_)
for i in range(1,nr+1):
    t=i/nr; w=np.arccos(np.clip(d0_@bk,-1,1)); d=(np.sin((1-t)*w)[:,None]*d0_+np.sin(t*w)[:,None]*bk)/np.sin(w)[:,None]; k=1+(k0-1)*(1-t)**2.2*(1+1.1*t)
    if i<nr: P_.append(SKC+d*(skull(d)*k)[:,None]); cur=base+np.arange(len(rim))
    else: P_.append((SKC+bk*skull(bk))[None]); cur=np.full(len(rim),base)
    a,b=prev_,np.roll(prev_,-1); c,e=cur,np.roll(cur,-1); I_.append(np.stack([b,a,c],1)); 
    if i<nr: I_.append(np.stack([b,c,e],1))
    base+=len(rim) if i<nr else 1; prev_=cur
HV=np.vstack(P_); HT=np.vstack(I_); nf=len(V_)
M_=nbr(HT,len(HV)); hold=np.ones(len(HV)); dr=np.linalg.norm(V_[:,None]-V_[rim][None],axis=2).min(1); hold[:nf]=np.clip(1-dr/.014,0,1); hold[nf:]=1
for _ in range(14): HV=HV+(.6*hold)[:,None]*(M_@HV-HV)
# eyes: 24 mm balls behind real lids
EYE={}; RE=.0122
for l in eyeL:
    p=HV[l]; s='L' if p[:,0].mean()>0 else 'R'; g=1 if s=='L' else -1; cx=(p[:,0].min()+p[:,0].max())/2; cy=(p[:,1].min()+p[:,1].max())/2; up=p[p[:,1]>cy+.35*np.ptp(p[:,1])]
    u_=up[np.argmin(abs(up[:,0]-cx))]; c=A([cx-g*.0006,cy,u_[2]-math.sqrt((RE+.0010)**2-(u_[1]-cy)**2)+.0004]); EYE[s]=c
    bone('eye_'+s,'head',c,.02); bone('lid_'+s,'head',c,.02)
    dd=HV-c; r=np.linalg.norm(dd,axis=1); near=(r<RE+.0011)&(HV[:,2]>c[2]); HV[near]=c+dd[near]/r[near][:,None]*(RE+.0011)   # skin never sinks into the ball
    q=HV[l]; n=len(l); rows=[A(l)]
    for k,(dep,inn) in enumerate(((.0008,.0003),(.0022,.0007),(.0045,.0010),(.0045,0))):   # lid edge has thickness and turns in
        t=q-c; rr=np.linalg.norm(t,axis=1); e=t/rr[:,None]; z=q.copy(); cen=unit([0,0,1.]); z=z-A([0,0,1.])*dep; t=z-c; rr=np.linalg.norm(t,axis=1); z=c+t/np.maximum(rr,1e-9)[:,None]*np.maximum(rr,RE+.0002)[:,None]; z[:,:2]+=(z[:,:2]-c[:2])*(.02+.05*k)
        if k==3: t=HV[rows[-1]]-c; z=c+t/np.linalg.norm(t,axis=1)[:,None]*(RE-.0012)   # closes onto the ball, so nothing shows past it
        ids=len(HV)+np.arange(n); HV=np.vstack([HV,z]); a,b=rows[-1],np.roll(rows[-1],-1); c_,e_=ids,np.roll(ids,-1); HT=np.vstack([HT,np.stack([b,a,c_],1),np.stack([b,c_,e_],1)]); rows.append(ids)
    EYE[s+'rim']=q
# skin picture, drawn on the unrolled face in metres
TW,TH_=768,512; Y0,Y1=-.030,.215; UC=A([0,0,-.005])
def uOf(th): a=np.abs(th)/math.pi; return .5+.5*np.sign(th)*np.where(a<.5,a*1.6,.8+(a-.5)*.4)
def thOf(u): b=np.abs(u-.5)*2; return np.sign(u-.5)*math.pi*np.where(b<.8,b/1.6,.5+(b-.8)/.4)
def fuv(p): th=np.arctan2(p[:,0],p[:,2]-UC[2]); return np.stack([uOf(th),(p[:,1]-Y0)/(Y1-Y0)],1)
RF=.088; X_=lambda p:np.stack([np.arctan2(A(p)[...,0],A(p)[...,2]-UC[2])*RF,A(p)[...,1]],-1)
yy,xx=np.mgrid[0:TH_,0:TW]; GX=thOf((xx+.5)/TW)*RF; GY=Y0+(yy+.5)/TH_*(Y1-Y0); img=np.ones(GX.shape+(3,))*A([228,170,138.])
def mix(m,c):
    global img; m=np.clip(m,0,1)[...,None]; img=img*(1-m)+A(c,float)*m
def blob(p,wx,wy): q=X_(p); return np.exp(-((GX-q[0])/wx)**2-((GY-q[1])/wy)**2)
def inside_(poly):
    m=np.zeros(GX.shape,bool); n=len(poly)
    for i in range(n):
        (x1,y1),(x2,y2)=poly[i],poly[(i+1)%n]; c=((y1>GY)!=(y2>GY)); m^=c&(GX<(x2-x1)*(GY-y1)/((y2-y1) or 1e-12)+x1)
    return m
def segd(pl):
    d=np.full(GX.shape,9.); 
    for a,b in zip(pl[:-1],pl[1:]): ab=b-a; t=np.clip(((GX-a[0])*ab[0]+(GY-a[1])*ab[1])/max(1e-12,ab@ab),0,1); d=np.minimum(d,np.hypot(GX-a[0]-t*ab[0],GY-a[1]-t*ab[1]))
    return d
from scipy.ndimage import gaussian_filter
LM=fsp(CV); rs=np.random.default_rng(3); nz_=gaussian_filter(rs.standard_normal(GX.shape),6); mix(.10*np.clip(nz_/nz_.std()*.5+.5,0,1),(206,138,110))
for g in (1,-1):
    k_=lambda a,b:LM[b if g>0 else a]; mix(.34*blob(k_(50,280)*[1,1,1],.020,.014),(214,112,92)); mix(.22*blob(k_(159,386)+A([0,.006,0]),.016,.006),(176,106,88)); mix(.20*blob(k_(145,374)-A([0,.005,0]),.013,.004),(178,112,100))
mix(.30*blob(LM[4],.010,.009),(212,118,96)); mix(.15*blob(LM[152],.02,.01),(208,124,102))
out_=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]; lips=gaussian_filter(inside_(X_(LM[out_])).astype(float),1.5); mix(.80*lips,(196,98,92)); midl=X_(LM[[78,191,80,81,82,13,312,311,310,415,308]]); dm=segd(midl); mix(.35*lips*(GY>np.interp(GX,midl[:,0],midl[:,1])),(160,70,70)); mix(.85*np.clip(1-dm/.0011,0,1),(112,44,44))
for g in (1,-1):   # brows made of single hairs, lashes darken the lid edge
    up=[70,63,105,66,107] if g<0 else [300,293,334,296,336]; lo=[46,53,52,65,55] if g<0 else [276,283,282,295,285]; U_,L_=X_(LM[up]),X_(LM[lo]); t5=np.linspace(0,1,5)
    for _ in range(420):
        t=rs.uniform(0,1)**.9; v=rs.uniform(0,1); w=.50*(.35+.65*min(1,(1-abs(2*t-1)**3)+.25)) if t>.5 else .5*min(1,.30+t*2.2); a=A([np.interp(t,t5,U_[:,i])*(.50+w*(v-.5)*1.15)+np.interp(t,t5,L_[:,i])*(.50-w*(v-.5)*1.15) for i in (0,1)])
        dr_=unit(U_[1]*.5+L_[1]*.5-(U_[3]*.5+L_[3]*.5)); an=(1-t)*-.25+t*1.1; outw=-dr_ if False else dr_; up_=A([-outw[1],outw[0]]); up_=up_ if up_[1]>0 else -up_; h=outw*math.cos(an)+up_*math.sin(an); ln=rs.uniform(.0026,.0044); b=a+h*ln; mix(.42*np.clip(1-segd([a,b])/.00042,0,1),(136,76,48) if rs.random()<.7 else (108,56,36))
    R_=X_(EYE[('L' if g>0 else 'R')+'rim']); cl=np.vstack([R_,R_[:1]]); d=segd(cl); upm=GY>R_[:,1].mean()-.001; mix(.75*np.clip(1-d/.0013,0,1)*upm,(70,38,32)); mix(.35*np.clip(1-d/.0010,0,1)*~upm,(150,84,76)); 
    mix(.50*np.exp(-(segd(R_[np.argsort(R_[:,0])][R_[np.argsort(R_[:,0])][:,1]>R_[:,1].mean()]+A([0,.0040]))/.0009)**2),(168,104,86))
    n_=LM[97 if g<0 else 326]; mix(.0*blob(n_+A([-g*-.0026,.0012,0]),.0022,.0011),(112,56,46))
for _ in range(46): p=A([rs.normal(0,.024),rs.uniform(.052,.082)]); mix(rs.uniform(.18,.40)*np.clip(1.3-np.hypot(GX-p[0],GY-p[1])/rs.uniform(.0006,.0011),0,1),(178,106,78))
faceTex=np.dstack([img,np.full(GX.shape,255.)]).clip(0,255).astype(np.uint8)
img_=faceTex; img_[-10:,:14,:3]=(58,16,16)   # a dark red corner of the picture colors the inside of the mouth
# the inside of the mouth: a dark pocket behind the lips, and two rows of teeth
mq=HV[mouL]; MC=mq.mean(0); mxc=np.ptp(mq[:,0])/2; n_=len(mouL); MP=[mq.copy()]
# the loop runs corner to corner twice: once along the upper lip, once along the lower one
_a,_b=sorted((int(np.argmin(mq[:,0])),int(np.argmax(mq[:,0])))); _in=np.zeros(n_,bool); _in[_a+1:_b]=True; _ot=~_in; _ot[[_a,_b]]=False
LOW=_in if mq[_in][:,1].mean()<mq[_ot][:,1].mean() else _ot; CRN=~(_in|_ot); UPP=~(LOW|CRN)
def chain(x,m): q=mq[m|CRN]; q=q[np.argsort(q[:,0])]; return np.interp(x,q[:,0],q[:,1])
lipY=lambda x:(chain(x,LOW)+chain(x,UPP))/2; print('lip points up',UPP.sum(),'low',LOW.sum(),'gap at rest',abs(chain(mq[:,0],UPP)-chain(mq[:,0],LOW)).max())
for dep,wy in ((.003,.0026),(.0075,.0100),(.016,.0130),(.026,.0090)):
    z_=mq.copy(); z_[:,0]=MC[0]+(z_[:,0]-MC[0])*(1-dep*9); z_[:,1]+=(UPP*1.-LOW*1.)*wy*np.clip(1-(abs(mq[:,0]-MC[0])/mxc)**4,0,1); z_[:,2]-=dep; MP.append(z_)
MP.append(np.tile(MC-A([0,0,.030]),(1,1))); mb=len(HV); HV=np.vstack([HV]+MP); mF=[]
for i in range(4):
    a=mb+i*n_+np.arange(n_); b=np.roll(a,-1); c=a+n_; e=np.roll(c,-1); mF+=[np.stack([b,a,c],1),np.stack([b,c,e],1)]
a=mb+4*n_+np.arange(n_); mF.append(np.stack([np.roll(a,-1),a,np.full(n_,mb+5*n_)],1)); _t=np.vstack(mF); _p=HV[_t]; _n=np.cross(_p[:,1]-_p[:,0],_p[:,2]-_p[:,0]); _c=_p.mean(1); _x=MC-_c; _x[:,2]=np.maximum(_x[:,2],0)*.3+.002; _d=(_n*_x).sum(1)>0; print('mouth pocket faces inward',_d.mean()); mF=[_t if _d.mean()>.5 else _t[:,::-1]]; HT=np.vstack([HT]+mF); HUV=fuv(HV); HUV[mb:]=(.006,.994)
JP=A([0,.075,.008]); bone('jaw','head',JP,.05)
_o=np.argsort(abs(mq[:,0])); zx_=abs(mq[_o,0]); zz_=np.convolve(np.pad(mq[_o,2],4,'edge'),np.ones(9)/9,'valid'); print('mouth half width',mxc,'lip depth',zz_[0]-zz_[-1])
def arch(y,dz,up): return loft([(A([x,y,np.interp(abs(x),zx_,zz_)-dz]),unit([x*1.6,0,.021])*.0016,A([0,up,0])) for x in np.linspace(-.84*mxc,.84*mxc,15)],8)
for nm,bn,y,dz,up,o_ in (('Teeth Upper','head',MC[1]+.0034,.0108,.0038,A([0,0,0.])),('Teeth Lower','jaw',MC[1]-.0098,.0125,.0034,JP)):
    p_,u_,i_=arch(y,dz,up); o=add(nm,bn,A(p_)-o_,u_,i_,'#e6dccb',.35)
MCO={s:mq[np.argmax(mq[:,0]*g)] for s,g in (('L',1),('R',-1))}; BRC={s:LM[q].mean(0) for s,q in (('L',[334,283,282]),('R',[105,53,52]))}; BRC={s:BRC[s] if BRC[s][0]*g>0 else BRC['R' if s=='L' else 'L'] for s,g in (('L',1),('R',-1))}
for s in 'LR': bone('mouth_'+s,'head',MCO[s]-A([0,0,.035]),.03); bone('brow_'+s,'head',BRC[s]-A([0,0,.040]),.03)
# lids open and close on their own bone
W_=np.zeros((len(HV),4)); W_[:,0]=1; J_=np.tile([0,1,2,0],(len(HV),1))
for k,s in ((1,'L'),(2,'R')):
    c=EYE[s]; d=HV-c; q=EYE[s+'rim']; hw=np.ptp(q[:,0])/2; x=d[:,0]/hw; f=np.clip(1.25-x*x*1.0,0,1)**.38; e_=np.interp(HV[:,0],*[z_[np.argsort(q[q[:,1]>c[1]][:,0])] for z_ in (q[q[:,1]>c[1]][:,0],q[q[:,1]>c[1]][:,1])]); u=np.clip(1-(HV[:,1]-e_)/.0075,0,1); u=u*u*(3-2*u); w=f*u*(HV[:,1]>c[1]-.0005)*(d[:,2]>0)*(np.linalg.norm(d,axis=1)<.022); W_[:,k]=w
ax=abs(HV[:,0]); ym=lipY(HV[:,0]); out_x=np.maximum(0,ax-mxc); hh=.0006+out_x*1.3; jw=np.clip(.5+(ym-HV[:,1])/(2*hh),0,1); jw=jw*jw*(3-2*jw); z_=np.clip((HV[:,2]-.004)/.045,0,1); jw*=z_*z_*(3-2*z_); jw[mb:mb+n_]=LOW+.5*CRN
for k_ in range(1,5): jw[mb+k_*n_:mb+(k_+1)*n_]=jw[mb:mb+n_]
jw[-1]=.5; low_=np.zeros(len(HV),bool); low_[mouL]=True; jw[mouL]=jw[mb:mb+n_]
free=1-W_[:,1]-W_[:,2]; mw={s:.85*np.exp(-((HV-MCO[s])**2).sum(1)/.0125**2) for s in 'LR'}; bw={s:.95*np.exp(-((HV[:,0]-BRC[s][0])/.021)**2-((HV[:,1]-BRC[s][1])/.0095)**2)*(HV[:,2]>.03) for s in 'LR'}
WW=np.stack([W_[:,1],W_[:,2],free*mw['L'],free*mw['R'],free*bw['L'],free*bw['R']],1); WW/=np.maximum(1,WW.sum(1))[:,None]; rest_=1-WW.sum(1); WW=np.column_stack([rest_*(1-jw),WW,rest_*jw]); od=np.argsort(-WW,1)[:,:4]; J_=od; W_=np.take_along_axis(WW,od,1); W_/=W_.sum(1)[:,None]
_h=add('Head and Face','head',HV,HUV,HT[:,[0,1,2]],SK,.62,tex=faceTex); _h['skin']=dict(bones=['head','lid_L','lid_R','mouth_L','mouth_R','brow_L','brow_R','jaw'],j=[int(x) for x in J_.ravel()],w=[round(float(x),4) for x in W_.ravel()])
# eyeballs: wet, with a clear ring around the iris
ES=128; yy,xx=np.mgrid[0:ES,0:ES]; rr=(yy+.5)/ES*1.7; an=(xx+.5)/ES*2*math.pi; img=np.ones(rr.shape+(3,))*A([236,228,220.]); aa=lambda d,w:np.clip(.5-d/w,0,1)   # rows: angle from the pupil, in units where the iris edge is .5
mix(np.clip((rr-.55)*1.6,0,.5),(206,150,136)); mix(aa(rr-.53,.05),(34,58,46)); fib=.5+.5*np.sin(an*37+3*np.sin(an*5))*np.sin(an*23+1); mix(aa(rr-.475,.05),(74,128,92)); mix(aa(rr-.475,.05)*.5*fib,(138,176,120)); mix(aa(rr-.28,.10)*.55,(150,138,74)); mix(aa(rr-.20,.035),(12,12,14))
eyeTex=np.dstack([img,np.full(rr.shape,255.)]).clip(0,255).astype(np.uint8)
for s in 'LR':
    P=[];U=[];I=[]; na,nb_=40,36
    for i in range(na+1):
        v=i/na*1.7; a=v*math.asin(.0059/RE)/.5; bul=1+.035*max(0,1-(v/.52)**2)
        for j in range(nb_+1): f=2*math.pi*j/nb_; P.append(A([math.sin(a)*math.cos(f),math.sin(a)*math.sin(f),math.cos(a)])*RE*bul); U.append((j/nb_,min(.995,max(.005,i/na))))
    for i in range(na):
        for j in range(nb_): q=i*(nb_+1)+j; I+=[q,q+nb_+1,q+1,q+1,q+nb_+1,q+nb_+2]
    add('Eyeball '+s,'eye_'+s,P,U,I,'#ffffff',.12,tex=eyeTex)
    q=EYE[s+'rim']; c=EYE[s]; g=1 if s=='L' else -1; u_=q[q[:,1]>c[1]+.0006]; u_=u_[np.argsort(u_[:,0]*g)]; n=46; x0,x1=u_[0,0],u_[-1,0]; P=[];I=[];U=[]
    for i in range(n):   # upper lashes: curved points, longer towards the temple
        t=(i+.5)/n; x=x0+(x1-x0)*t; o_=np.argsort(u_[:,0]); b=A([x]+[np.interp(x,u_[o_,0],u_[o_,k]) for k in (1,2)])+A([0,.0001,.0003]); L=.0042+.0042*t**1.5; sd=A([g*(.10+.75*(t-.35)),0,0]); w=abs(x1-x0)/n*.85; k=len(P)
        pts=[b+ (A([0,.05,1.])+sd)*L*e+A([0,1.,0])*L*.75*e*e for e in (0,.4,.75,1)]
        for m,p in enumerate(pts): hw=w*(1,.75,.4,.05)[m]; P+=[p-A([hw,0,0])-c,p+A([hw,0,0])-c]; U+=[(0,m/3),(1,m/3)]
        for m in range(3): z=k+2*m; I+=[z,z+2,z+1,z+1,z+2,z+3]
    k=len(P); up_=A([0,.00018,-.00006]); P=P+[p+up_ for p in P]; U=U+U; I=I+[k+x for t in range(0,len(I),3) for x in (I[t],I[t+2],I[t+1])]; P[:k],P[k:]=P[k:],P[:k]
    add('Lashes '+s,'lid_'+s,P,U,I,'#120a08',1.)
# ears: rim, inner fold, bowl and lobe in one grown piece
def poly(p,pts,rad,k):
    from scipy.interpolate import CubicSpline
    u=np.arange(len(pts)); n=(len(pts)-1)*4+1; w=np.linspace(0,len(pts)-1,n); pts=CubicSpline(u,A(pts,float))(w); rad=CubicSpline(u,rad)(w); k=.0008   # a smooth curve, not a chain of beads
    d=np.full(len(p),9.)
    for a,b,ra,rb in zip(pts[:-1],pts[1:],rad[:-1],rad[1:]): d=smin(d,cone(p,A(a,float),A(b,float),ra,rb),k)
    return d
def earF(p):   # local: x outwards, y up, z forwards (metres)
    hx=poly(p,[(.004,.006,.010),(.008,.018,.012),(.010,.028,.006),(.011,.031,-.005),(.012,.026,-.014),(.012,.013,-.018),(.010,0,-.015),(.008,-.012,-.008)],[.0027,.0030,.0031,.0032,.0032,.0030,.0029,.0032],.0045)
    an=poly(p,[(.0085,.020,-.006),(.0100,.010,-.0095),(.0095,-.002,-.0075),(.0075,-.010,-.001)],[.0022,.0027,.0028,.0030],.003); lo=cone(p,A([.006,-.016,-.001]),A([.0055,-.022,.002]),.0050,.0048); tr=cone(p,A([.005,.002,.0095]),A([.005,-.005,.008]),.0030,.0028)
    q=(p-A([.0035,.005,-.004]))/A([.0032,.027,.0155]); pl=(np.linalg.norm(q,axis=1)-1)*.0030; st=cone(p,A([-.008,.006,.002]),A([.002,.004,.000]),.011,.009)
    return smin(smin(smin(smin(hx,an,.0025),pl,.004),lo,.006),smin(tr,st,.004),.004)
_ep,_et=grow(earF,(-.0204,-.0323,-.0272),(.020,.040,.022),.0016)
_em=nbr(_et,len(_ep))
for _ in range(7): _ep=_ep+.5*(_em@_ep-_ep); _ep=_ep-.52*(_em@_ep-_ep)
for s,g in (('L',1),('R',-1)):
    R_=Ry(24)@Rx(-9); q=_ep@R_.T; q=q+A([.0655,.078,-.006]); q=q*A([g,1,1]); sh=np.clip((.008-_ep[:,0])/.006,0,1)[:,None]; t=_et if g>0 else _et[:,::-1]
    o=add('Ear '+s,'head',q,np.stack([np.full(len(q),.5),sh[:,0]*.9+.05],1),t,'#ffffff',.62,tex=np.dstack([np.linspace(a,b,16)[:,None].repeat(4,1) for a,b in ((229,212),(168,140),(138,112),(255,255))]).astype(np.uint8))

# gaze: eyes jump to what matters and then hold still; the lids follow and blink with the big jumps
_g=[]
for f in FR_ALL:
    X_h,R_h=world(f,'head',{}); t=f/FPS; far=A(hitTip) if 'hitTip' in globals() else A([13,1.5,0]); near=A(nockW[f])
    want=far if (t<.35 or t>2.30) else (X_h+R_h@A([-.25,-.42,.45]) if t<.95 else near)
    d=R_h.T@(want-X_h)-A([0,.085,.07]); y=max(-30,min(30,math.atan2(d[0],max(d[2],.02))*deg)); p=max(-22,min(18,-math.atan2(d[1],math.hypot(d[0],d[2]))*deg)); _g.append((p,y))
_g=A(_g); h_=_g[0].copy(); out=[]
for q in _g:   # small drifts are ignored until they are worth a jump
    if np.abs(q-h_).max()>4.5: h_=q.copy()
    out.append(h_.copy())
_g=smooth(A(out),2.2); bl=np.zeros(len(FR_ALL))
for t0 in (.40,2.28,4.95):
    for f in FR_ALL:
        u=(f/FPS-t0)/.20; bl[f]=max(bl[f],0 if u<0 or u>1 else sm(u/.35) if u<.35 else 1-sm((u-.35)/.65))
aim_=np.array([sm((f/FPS-3.3)/.6)*(1-sm((f/FPS-4.3)/.5)) for f in FR_ALL])
for f in FR_ALL:
    for s in 'LR': setk(f,'eye_'+s,e=(_g[f][0],_g[f][1],0)); setk(f,'lid_'+s,e=(max(-4,_g[f][0]*.45)*(1-bl[f])+37*bl[f]+3.5*aim_[f],0,0))

# the rest of the face acts: a breath in through parted lips, lips pressed and brows down while she holds the aim, a breath out with the arrow, a small smile at the hit
_r=REL/FPS; _e=N/FPS; _jw=curve([(0,.5),(1.2,.5),(2.5,3.0),(3.2,1.0),(3.65,.15),(_r-.04,.15),(_r+.13,5.2),(_r+.75,1.5),(_r+1.5,.7),(_e,.6)]); _sm=curve([(0,0),(3.2,0),(3.7,-1.),(_r-.02,-1.),(_r+.15,0),(_r+.55,.4),(_r+1.1,3.6),(_e-.3,3.0),(_e,2.6)]); _bw=curve([(0,0),(2.9,0),(3.6,2.6),(_r-.02,2.8),(_r+.14,-1.8),(_r+.7,-.6),(_e,0)])
for f in FR_ALL:
    setk(f,'jaw',e=(float(_jw[f][0]),0,0))
    for s,g in (('L',1),('R',-1)): v=float(_sm[f][0]); setk(f,'mouth_'+s,e=(-v*1.3,g*max(0,v)*1.1,0)); setk(f,'brow_'+s,e=(float(_bw[f][0]),-g*max(0,float(_bw[f][0]))*.5,0))
