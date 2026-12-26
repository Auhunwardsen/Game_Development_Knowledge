import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
def dilate(rgb,a):
    i=distance_transform_edt(a==0,return_distances=False,return_indices=True);return rgb[tuple(i)]
def noise3(N,beta,seed,lo):
    r=np.random.default_rng(seed);F=np.fft.rfftn(r.standard_normal((N,)*3))
    k=np.sqrt(np.fft.fftfreq(N,1/N)[:,None,None]**2+np.fft.fftfreq(N,1/N)[None,:,None]**2+np.fft.rfftfreq(N,1/N)**2);k[0,0,0]=1e9
    v=np.fft.irfftn(F*np.where(k<lo,0,k**-beta)*np.exp(-(k/40)**2),s=(N,)*3,axes=(0,1,2));return (v/v.std()).astype(np.float32)
def explosion():
    C=96;H=192;D=48;N=96
    A=noise3(N,2.6,7,2);B=noise3(N,2.2,8,4)
    lin=0;y,x,z=np.meshgrid((np.arange(H)+.5)/H*2-1,(np.arange(H)+.5)/H*2-1,(np.arange(D)+.5)/D*2-1,indexing='ij')
    x=x.astype(np.float32);y=y.astype(np.float32);z=z.astype(np.float32)
    sheet=np.zeros((C*8,C*8,4),np.uint8)
    for f in range(64):
        u=f/63
        R=.18+.46*(1-np.exp(-u*11))+.13*u
        cy=.05-.13*u**1.1
        yy=y-cy;r=np.sqrt(x*x+yy*yy+z*z)+1e-4
        q=.40*(1+.0*u)/R
        scr=.9*(1-np.exp(-u*3))/r*0
        def smp(V,s,o):
            k=s*q*(1-.22*u)
            return map_coordinates(V,[(yy*k+.25*u+o)*N,(x*k+o)*N,(z*k+.32*u+o)*N],order=1,mode='grid-wrap')
        n=0;a=smp(A,.75,.13);b=smp(B,1.15,.4)
        n=.62*a+.38*b
        bump=1+(.10+.10*ss(0,.25,u))*n
        body=(R*bump-r)/R
        er=-.02+.75*ss(.30,1.,u)          # erosion eats wisps as it dissipates
        den=ss(0,.22,body-er*(.30-.42*np.clip(.5*n+.6*b,-1.6,1.6)))
        den*=ss(.93,.80,np.sqrt(x*x+y*y))
        sig=26*(1-.93*ss(.18,.97,u))*(1-ss(.80,1.,u)*.93)
        s=den*sig*(2/D)
        heat=1.55*np.exp(-u*5.2)+.12*np.exp(-u*2)
        T=np.clip(heat*(1-.35*(r/R)**2)+.27*n*ss(0,.1,u)*np.exp(-u*3.2)-.10*ss(.05,.4,u),0,1.6).astype(np.float32)
        em=np.stack([ss(.12,.60,T)*1.35+1.1*ss(.7,1.3,T),ss(.24,1.05,T)*.72+1.3*ss(.8,1.4,T),ss(.60,1.35,T)*.55+1.4*ss(1.,1.5,T)],-1)*2.0
        sh=np.exp(-.5*(np.cumsum(s,0)*(2/H)/(2/D)))
        lit=(.10+.42*sh)[...,None]*np.array([1,.955,.91],np.float32)
        al=1-np.exp(-s);tr=np.exp(-(np.cumsum(s,2)-s))
        w=(al*tr)[...,None]
        P=(w*(em+lit*(1-.85*ss(.15,.6,T))[...,None])).sum(2);Al=1-np.exp(-s.sum(2))
        ex=P/np.maximum(Al,1e-5)[...,None]
        col=np.where(ex>.7,.7+.3*(1-np.exp(-(ex-.7)/.3*.55)),ex)
        pm=np.concatenate([col*Al[...,None],Al[...,None]],-1).reshape(C,2,C,2,4).mean((1,3))
        a8=np.round(pm[...,3]*255).astype(np.uint8);rgb=pm[...,:3]/np.maximum(pm[...,3:],1e-6)
        rgb=dilate(np.round(np.clip(rgb,0,1)*255).astype(np.uint8),a8)
        i,j=divmod(f,8);sheet[i*C:i*C+C,j*C:j*C+C]=np.dstack([rgb,a8])
        if f%5==0 or f==63:
            m=pm[...,3];yx=np.argwhere(a8>8);print(f,'cov%.3f amax%d lum%.2f'%(m.mean(),a8.max(),(pm[...,:3].sum()/3/m.sum())),yx.min(0) if len(yx) else '',yx.max(0) if len(yx) else '')
    e=max(sheet[::C,:,3].max(),sheet[C-1::C,:,3].max(),sheet[:,::C,3].max(),sheet[:,C-1::C,3].max());print('border alpha',e)
    Image.fromarray(sheet).save('explosion.png')
def telegraph():
    S=8;n=256;c=(np.arange(n*S)+.5)/S-128;x,y=np.meshgrid(c,c);r=np.hypot(x,y);th=np.arctan2(y,x);ppm=25.6
    out=[]
    for kind,R in (('d',2.631*ppm),('s',3.551*ppm)):
        inn=r<=R
        if kind=='d':
            br=np.array([1,.20,.06]);hi=np.array([1,.62,.12]);dk=np.array([.20,.01,.0])
            a=.34+.16*(r/R)**2;col=np.broadcast_to(br,(*r.shape,3)).copy()
            k=12;p=(th/(2*np.pi)*k+.5)%1-.5                       # inward spikes
            rr=r/R;tri=(rr<.90)&(rr>.60)&(np.abs(p)<.40*(rr-.60)/.30)
            a[tri]=.85;col[tri]=hi
            tip=(rr>.25)&(rr<.31);a[tip]=.8;col[tip]=hi
            dl=(r<R-5)&(r>R-7);a[dl]=.8;col[dl]=dk
            rim=inn&(r>=R-5);a[rim]=1;col[rim]=np.array([1,.27,.08])
        else:
            br=np.array([.10,.70,1]);hi=np.array([.72,.96,1]);dk=np.array([0,.10,.22])
            a=.14+.10*(r/R)**2;col=np.broadcast_to(br,(*r.shape,3)).copy()
            rr=r/R
            seg=(rr>.80)&(rr<.835)&(np.abs((th/(2*np.pi)*4)%1-.5)<.36);a[seg]=.75;col[seg]=hi
            ax,ay=np.abs(x),np.abs(y);w=.055*R;L=.22*R
            plus=((ax<w)&(ay<L))|((ay<w)&(ax<L));a[plus]=.8;col[plus]=hi
            dl=(r<R-4)&(r>R-6);a[dl]=.7;col[dl]=dk
            rim=inn&(r>=R-4);a[rim]=1;col[rim]=np.array([.35,.88,1])
        a=np.where(inn,a,0)
        pm=np.dstack([col*a[...,None],a]).reshape(n,S,n,S,4).mean((1,3))
        a8=np.round(pm[...,3]*255).astype(np.uint8);rgb=np.round(pm[...,:3]/np.maximum(pm[...,3:],1e-6)*255).clip(0,255).astype(np.uint8)
        out.append(np.dstack([dilate(rgb,a8),a8]))
        q=np.argwhere(a8>127);rad=(q.max(0)-q.min(0)+1)/2;print(kind,'r px',rad,'want',R,'m',rad/ppm,'ctr',(q.max(0)+q.min(0)+1)/2)
    Image.fromarray(np.hstack(out)).save('telegraph.png')
def material():
    n=256
    def nz(seed,lo,hi,beta=1.2,ax=1.):
        r=np.random.default_rng(seed);F=np.fft.fft2(r.standard_normal((n,n)));fy=np.fft.fftfreq(n,1/n)[:,None];fx=np.fft.fftfreq(n,1/n)[None]
        k=np.hypot(fx*ax,fy);k[0,0]=1e9;v=np.fft.ifft2(F*k**-beta*(k>=lo)*np.exp(-(k/hi)**2)).real;return v/v.std()
    g=lambda v,s:gaussian_filter(v,s,mode='wrap')
    chip=nz(1,3,42,1.35)+.35*nz(2,14,70,.8)
    th=np.quantile(chip,.86);bare=ss(th-.05,th+.05,chip)
    # wrapped scratches
    r=np.random.default_rng(9);Y,X=np.mgrid[:n,:n].astype(float);sc=np.zeros((n,n))
    for _ in range(34):
        x0,y0=r.uniform(0,n,2);an=r.normal(.5,.5);L=r.uniform(10,45);w=r.uniform(.45,.9)
        dx=(X-x0+n/2)%n-n/2;dy=(Y-y0+n/2)%n-n/2
        u=dx*np.cos(an)+dy*np.sin(an);v=-dx*np.sin(an)+dy*np.cos(an)+.0025*u*u*r.uniform(-1,1)
        sc=np.maximum(sc,r.uniform(.5,1)*np.exp(-(v/w)**2)*ss(L/2,L/2-6,np.abs(u)))
    metal=np.maximum(bare,ss(.6,.85,sc))
    near=np.clip(g(bare,3.5)*2,0,1)*(1-metal)
    rust=ss(.55,1.5,nz(4,5,60,1.)) *bare*.75
    fine=nz(5,20,90,.5);big=nz(6,2,10,1.);br=nz(7,6,110,.4,ax=.12)
    paint=1-metal
    h=.62+.045*big+.022*fine*paint+.05*near-.34*g(bare,.9)-.13*g(sc,.6)*(1-bare)+.018*br*metal+.05*g(rust,1)
    h=(h-h.min())/(h.max()-h.min())*.92+.04
    h8=np.round(h*255)/255
    P=np.array([.427,.452,.358])
    v=1+.028*big+.018*fine+.07*near-.05*ss(.8,2,nz(8,3,30,1.2))
    pc=P*v[...,None]; pc/=np.median(pc[paint>.98],0)/P
    mc=np.array([.76,.755,.74])*(1+.025*br+.015*fine)[...,None]
    rc=np.array([.42,.25,.15])*(1+.12*fine)[...,None]
    base=pc*(1-metal[...,None])+(mc*(1-rust[...,None])+rc*rust[...,None])*metal[...,None]
    sl=n*.025
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*sl;gr=(np.roll(h,-1,0)-np.roll(h,1,0))/2*sl
    N=np.dstack([-gx,gr,np.ones_like(h)]);N/=np.linalg.norm(N,axis=2,keepdims=True)
    cav=sum(np.clip(g(h,s)-h,0,1)*w for s,w in((2,1.6),(5,1.3),(12,.8)))
    ao=np.clip(1-cav,.35,1)
    ro=paint*(.56+.035*big+.03*fine+.10*near)+metal*((1-rust)*(.33+.04*br+.03*big)+rust*.85)
    me=metal*(1-rust)
    im=np.hstack([base,N*.5+.5,np.dstack([ao,ro.clip(.08,1),me]),np.repeat(h[...,None],3,2)])
    im=np.round(im.clip(0,1)*255).astype(np.uint8);Image.fromarray(im).save('material.png')
    print('bare',metal.mean(),'paint med',np.median(base[paint>.98],0),'Nz min/mean',N[...,2].min(),N[...,2].mean(),'ao',ao.min(),ao.mean(),'ro',ro.min(),ro.max(),'mid metal frac',((me>.1)&(me<.9)).mean())
    for a,b in((0,'base'),(1,'nrm'),(2,'orm'),(3,'h')):
        p=im[:,a*n:a*n+n].astype(float);print(b,'seam',abs(p[:,0]-p[:,-1]).mean(),abs(p[0]-p[-1]).mean(),'inner',abs(np.diff(p,axis=1)).mean(),abs(np.diff(p,axis=0)).mean())
import sys
for k in sys.argv[1:] or['explosion','telegraph','material']:globals()[k]()
