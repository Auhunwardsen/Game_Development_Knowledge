import numpy as np, sys
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter, zoom
from multiprocessing import Pool
# ---------- explosion : ray-marched noise volume
N=128; Z=60; SS=2; C=96
def pn(seed,s):
    a=gaussian_filter(np.random.default_rng(seed).normal(size=(64,)*3),s,mode='wrap'); return (a/a.std()).astype(np.float32)
VOL=pn(5,1.3)
def noise(p,f,o): # billowy fbm
    v=0;w=0
    for i in range(o):
        a=.55**i; v=v+a*np.abs(map_coordinates(VOL,[c*f*2**i*6+17.3*i+31 for c in p],order=1,mode='grid-wrap',output=np.float32)); w+=a
    return v/w
S=C*SS
ax=((np.arange(S)+.5)/S*2-1).astype(np.float32); az=((np.arange(Z)+.5)/Z*2-1).astype(np.float32)
Y,X,Zz=np.meshgrid(ax,ax,az,indexing='ij')
sm=lambda a,b,x:(lambda q:q*q*(3-2*q))(np.clip((x-a)/(b-a),0,1))
def frame(i):
    if i==0 or i==63: return np.zeros((C,C,4))
    t=(i-1)/62.
    R=.40+.55*(1-np.exp(-i/3.6))+.10*t; R*=.5+.5*sm(0,3,i)
    cy=.06-.12*t                       # slow rise
    p=(X/R,(Y-cy)/R,Zz/R); r=np.sqrt(p[0]**2+p[1]**2+p[2]**2)
    nz=noise((p[0],p[1]+t*.35,p[2]+t*.5),.62,4)   # ~0..2, mean .8
    d=1.0-r-.42*(nz-.35)*(.7+.6*t)-.30*t**1.5*nz      # signed inner depth
    edge=sm(1.12,.9,r)
    rho=sm(0,.16+.25*t,d)*edge
    heat=np.clip(1.40*np.exp(-i/9.5)+.10-.55*(nz-.6)*(0.5+t)+.35*np.clip(d,0,1)*np.exp(-i/14.)-i*.012,0,1.5)*sm(40,16,i)
    k=rho*(26*(1-t)**1.2+2.5)*sm(63,42,i)*(2./Z)
    # light from upper left, front
    sh=np.zeros_like(k); 
    acc=np.cumsum(k,0)-k*.5; acc2=np.cumsum(k,1)-k*.5; sc=1/(S/Z*1.0)
    lit=np.exp(-.55*(acc*sc*.65+acc2*sc*.35)*1.0)
    T=np.exp(-np.cumsum(k,2)); Tp=np.concatenate([np.ones_like(T[...,:1]),T[...,:-1]],2); w=Tp-T
    h=heat; em=np.stack([np.clip(2.6*h,0,1.6),np.clip(1.75*h-.36,0,.80)+.18*sm(.85,1.3,h),.16*sm(.35,.8,h)+.70*sm(.8,1.35,h)],-1)
    smoke=(.12+.42*lit)[...,None]*np.array([1.,.93,.87],np.float32)
    g=sm(.02,.35,h)[...,None]; col=(smoke*(1-g*.7)+em)
    a=1-T[...,-1]; prem=(w[...,None]*col).sum(2)
    # embers
    rg=np.random.default_rng(3)
    for _ in range(26):
        th=rg.uniform(0,2*np.pi); v=rg.uniform(.68,.86); life=rg.uniform(14,34); q=i/life
        t0=rg.uniform(0,1)
        if q>=1: continue
        L=v*(1-np.exp(-i/6.)); ex=L*np.cos(th); ey=.05+L*np.sin(th)*.92+.10*q*q
        b=(1-q)*sm(0,3,i); s=.021*(1-.4*q)
        bl=np.exp(-((ax[None]-ex)**2+(ax[:,None]-ey)**2)/(2*s*s))*b
        prem=prem*(1-bl[...,None])+bl[...,None]*np.array([1.,.62+.3*(1-q),.2+.5*(1-q)**2]); a=a*(1-bl)+bl
    prem=np.clip(prem,0,a[...,None])if False else prem
    # soft guard band so nothing reaches the cell border
    m=np.maximum(np.abs(ax)[:,None],np.abs(ax)[None]); gd=sm(.95,.86,m); a=a*gd; prem=prem*gd[...,None]
    a=a.reshape(C,SS,C,SS).mean((1,3)); prem=prem.reshape(C,SS,C,SS,3).mean((1,3))
    col=prem/np.maximum(a,1e-4)[...,None]; col=1-np.exp(-1.0*col*1.35) if False else np.clip(col,0,1)
    return np.dstack([col,a])
def explosion():
    F=[frame(i) for i in range(64)]
    out=np.zeros((768,768,4),np.uint8)
    for i,f in enumerate(F):
        a=np.round(f[...,3]*255); a[a<2]=0; rgb=np.round(f[...,:3]*255)
        rgb[a==0]=0
        out[i//8*96:i//8*96+96,i%8*96:i%8*96+96]=np.dstack([rgb,a])
    Image.fromarray(out,'RGBA').save('explosion.png')
# ---------- telegraph
def telegraph(cm=10,dr=2.383,sr=3.912):
    s=8; n=256*s; c=(np.arange(n)+.5)/n*cm-cm/2; x,y=np.meshgrid(c,-c); r=np.hypot(x,y); an=np.degrees(np.arctan2(y,x))
    px=cm/256
    def comp(L):
        rgb=np.zeros((n,n,3));a=np.zeros((n,n))
        for m,col,al in L: rgb[m]=np.array(col)/255; a[m]=al
        A=a.reshape(256,s,256,s).mean((1,3)); P=(rgb*a[...,None]).reshape(256,s,256,s,3).mean((1,3))
        fb=np.array(L[-1][1])/255
        return np.dstack([np.where(A[...,None]>0,P/np.maximum(A,1e-9)[...,None],0),A])
    AM=(255,190,0); FI=(255,160,0); DK=(60,8,0)
    e=(np.abs(x)<np.interp(y,[-.25,1.25],[.13,.27]))&(y>-.25)&(y<1.25); dot=np.hypot(x,y+.78)<.27
    notch=(r>dr-.62)&(r<dr-.30)&(np.abs((an+7.5)%30-7.5)<7.5) # inward teeth
    D=comp([(r<=dr,FI,.62),(notch,AM,1.),((r<=dr-.20)&(r>dr-.30),DK,1.),((r<=dr)&(r>dr-.20),AM,1.),(e|dot,DK,1.)])
    BL=(30,110,220)
    ring=(r<=sr)&(r>sr-.30)&(np.abs((an%90)-45)>13)
    # check mark in the middle
    def seg(ax_,ay,bx,by,w):
        dx,dy=bx-ax_,by-ay; q=np.clip(((x-ax_)*dx+(y-ay)*dy)/(dx*dx+dy*dy),0,1); return np.hypot(x-ax_-q*dx,y-ay-q*dy)<w
    ck=seg(-.8,0,-.2,-.65,.17)|seg(-.2,-.65,.95,.7,.17)
    G=comp([(ring|ck,BL,1.)])
    Image.fromarray(np.round(np.hstack([D,G])*255).astype(np.uint8),'RGBA').save('telegraph.png')
# ---------- material
def material(n=256,bump=.021,paint=(.609,.219,.314)):
    fx=np.fft.fftfreq(n)*n; fr=np.hypot(fx[:,None],fx[None])
    def fb(seed,lo,hi,b):
        w=np.fft.fft2(np.random.default_rng(seed).normal(size=(n,n))); f=np.where((fr>=lo)&(fr<=hi),np.maximum(fr,1)**-b,0)
        a=np.fft.ifft2(w*f).real; return (a-a.mean())/a.std()
    big=fb(1,2,60,1.45); brk=fb(2,6,90,1.2); fine=fb(3,30,110,.4); mid=fb(4,3,24,1.)
    f=big+.30*brk
    # scratches (wrapped)
    r=np.random.default_rng(8); yy,xx=np.mgrid[:n,:n]; scr=np.zeros((n,n))
    for _ in range(26):
        cx,cy=r.uniform(0,n,2); th=r.normal(.5,.5); L=r.uniform(14,55); w=r.uniform(.5,1.0)
        dx=(xx-cx+n/2)%n-n/2; dy=(yy-cy+n/2)%n-n/2; u=dx*np.cos(th)+dy*np.sin(th); v=-dx*np.sin(th)+dy*np.cos(th)
        scr=np.maximum(scr,np.exp(-(v/w)**2/2)*np.clip((L-np.abs(u))/8,0,1)*r.uniform(.5,1))
    f=f+1.3*scr*(brk>-.6)
    th=np.quantile(f,.76); d=gaussian_filter(f-th,.5,mode='wrap')
    M=np.clip(d/.06+.5,0,1); Hm=gaussian_filter((d>0).astype(float),1.0,mode='wrap')
    rim=np.clip(1-np.abs(d+.10)/.14,0,1)*(1-M)      # lifted paint lip / worn thin
    h=.74-.46*Hm+.05*rim+.030*mid*(1-Hm)+.022*fine*(.6*(1-Hm)+.5*Hm)-.10*scr*(1-Hm)+.03*mid*Hm
    h=(h-h.min())/(h.max()-h.min())*.9+.05
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*n*bump; gr=(np.roll(h,-1,0)-np.roll(h,1,0))/2*n*bump
    N_=np.dstack([-gx,gr,np.ones_like(h)]); N_/=np.linalg.norm(N_,axis=2,keepdims=True)
    cav=gaussian_filter(h,5,mode='wrap')-h; ao=np.clip(1-1.5*np.clip(cav,0,1),.35,1)
    pc=np.array(paint)*(1+.035*mid+.025*fine)[...,None]; pc=pc*(1-.12*rim[...,None])
    mc=np.array([.76,.75,.73])*(1+.035*brk+.02*fine)[...,None]
    bc=np.clip(pc*(1-M[...,None])+mc*M[...,None],0,1)
    ro=np.clip((.52+.05*mid+.03*fine+.10*rim)*(1-M)+(.34+.05*brk+.03*fine)*M,.12,.95)
    out=np.hstack([bc,N_*.5+.5,np.dstack([ao,ro,M]),np.repeat(h[...,None],3,2)])
    Image.fromarray(np.round(np.clip(out,0,1)*255).astype(np.uint8),'RGB').save('material.png')
if __name__=="__main__":
    for k in sys.argv[1:] or['telegraph','material','explosion']: globals()[k]()
