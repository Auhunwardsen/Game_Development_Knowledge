import numpy as np,sys
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
from multiprocessing import Pool
ss=lambda a,b,x:(lambda c:c*c*(3-2*c))(np.clip((x-a)/(b-a),0,1))
srgb=lambda x:np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,1e-9)**(1/2.4)-.055)
lin=lambda x:np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
u8=lambda x:np.round(np.clip(x,0,1)*255).astype(np.uint8)
def fbm(shape,beta,seed,lo=1,hi=1e9):
    r=np.random.default_rng(seed);F=np.fft.fftn(r.standard_normal(shape))
    k=np.sqrt(sum(g**2 for g in np.meshgrid(*[np.fft.fftfreq(s)*s for s in shape],indexing='ij')))
    k0=np.maximum(k,1e-9);F*=np.where((k>=lo)&(k<=hi),k0**-beta,0)*np.exp(-(k/hi)**4)
    x=np.fft.ifftn(F).real;return (x-x.mean())/x.std()
# ---------- explosion
NX=192;NZ=56;C=96
N12=None
def frame(i):
    global N12
    if N12 is None:N12=[fbm((64,)*3,2.3,k,2,30).astype(np.float32) for k in(1,2)]
    n1,n2=N12;t=i/30;T=i/63
    ax=(np.arange(NX)+.5)/NX*2-1;az=(np.arange(NZ)+.5)/NZ*2-1
    Y,X,Z=np.meshgrid(-ax,ax,az*.85,indexing='ij');X,Y,Z=[v.astype(np.float32) for v in(X,Y,Z)]
    R=.17+.45*(1-np.exp(-t/.17))+.06*T; Yc=.10*T**1.2-.03
    P=[X/R,(Y-Yc)/R,Z/R];r=np.sqrt(sum(p*p for p in P))
    M=r<1.4
    def s(n,f,o):
        v=np.zeros(X.shape,np.float32);v[M]=map_coordinates(n,[p[M]*f*32+q+16 for p,q in zip(P,o)],order=1,mode='grid-wrap');return v
    a=s(n1,.42,(t*3,-t*7,5));b=s(n2,.95,(t*2,-t*9,t*4))
    nn=.19*a+.10*b
    ero=.50*ss(.25,1.0,T);cap=.45-.20*ss(.25,.7,T)
    d=ss(0,.22+.12*T,np.minimum(1-r,cap)+nn-ero)*(1-ss(1.25,1.4,r))
    d=d*(26*np.exp(-4.2*np.clip((T-.3)/.7,0,1)**1.3))*(.62/R)**.5
    q=np.sqrt(X**2+Y**2);d*=1-ss(.84,.94,q)
    # temperature: hot core cools; noise breaks it up
    heat=1.45*np.exp(-t/.36)
    tm=np.clip(heat*(1.12-.5*r+.33*b+.12*a),0,1.6)*(1-ss(.35,.55,T))
    K=[0,.12,.32,.55,.85,1.2,1.6];cols=[(0,0,0),(.10,.012,.002),(.75,.13,.012),(1.5,.50,.045),(2.0,1.05,.16),(2.4,1.9,.8),(2.6,2.5,2.0)]
    fire=np.stack([np.interp(tm,K,[c[q] for c in cols]) for q in range(3)],-1);hot=ss(.08,.4,tm)[...,None]
    dz=1.7/NZ;dy=2/NX
    sh=np.exp(-.25*(np.cumsum(d,0)-d)*dy)
    alb=np.array([.30,.275,.255])*(1+.0*T)
    smoke=(alb*(.16+.84*sh[...,None]))
    al=1-np.exp(-d*dz);tr=np.cumprod(1-al,2);tr=np.concatenate([np.ones_like(tr[...,:1]),tr[...,:-1]],2)
    w=(al*tr)[...,None];rgb=(w*(smoke*(1-hot)+fire)).sum(2);A=w.sum(2)[...,0]
    dn=lambda v:v.reshape(C,2,C,2,-1).mean((1,3))
    rgb=dn(rgb);A=dn(A[...,None])[...,0]
    A*=1-ss(.90,1.0,T)*.97
    if True:
        rgb=rgb/np.maximum(dn(np.zeros((NX,NX,1)))[...,:1]+(A/(1-ss(.90,1.0,T)*.97))[...,None],1e-4)
    rgb=1-np.exp(-1.35*rgb) if False else rgb/(1+rgb*.18)
    A=np.where(A<.006,0,A)
    m=A>0
    if m.any(): # bleed colour outwards so filtering never shows dark fringes
        ix=distance_transform_edt(~m,return_distances=False,return_indices=True);rgb=rgb[ix[0],ix[1]]
    return np.dstack([u8(srgb(np.clip(rgb,0,1))),u8(A)])
def explosion():
    with Pool(2) as p:F=p.map(frame,range(64),chunksize=2)
    im=np.zeros((768,768,4),np.uint8)
    for i,f in enumerate(F):im[i//8*96:i//8*96+96,i%8*96:i%8*96+96]=f
    Image.fromarray(im).save('explosion.png')
    A=[f[...,3]/255. for f in F]
    print('area',[int((a>.1).sum()) for a in A]);print('mean a',[round(a.mean(),3) for a in A])
    print('lum',[round(float((f[...,:3].mean(-1)*a).sum()/max(a.sum(),1e-6))) for f,a in zip(F,A)])
    print('border max',max(max(a[:3].max(),a[-3:].max(),a[:,:3].max(),a[:,-3:].max()) for a in A))
    print('step diff',[round(float(np.abs(A[i+1]-A[i]).mean()),3) for i in range(63)])
# ---------- telegraph
def telegraph():
    S=8;ppm=25.6
    ax=(np.arange(256*S)+.5)/S-128;X,Y=np.meshgrid(ax,ax);r=np.hypot(X,Y);an=np.arctan2(Y,X)
    def cell(R,col,fill,parts,edge):
        rgb=np.empty(X.shape+(3,));rgb[:]=col;A=np.where(r<=R,fill+.14*(r/R)**3,0.)
        for m in parts(R):
            A[m]=.80;
        ink=(r<=R-5)&(r>R-8);rgb[ink]=(.05,.04,.06);A[ink]=.85
        rim=(r<=R)&(r>R-5);rgb[rim]=edge;A[rim]=1
        d=lambda v:v.reshape(256,S,256,S,-1).mean((1,3))
        a=d(A[...,None]);c=d(rgb*A[...,None]);c=np.where(a>0,c/np.maximum(a,1e-6),np.array(edge));return np.dstack([u8(c),u8(a)])
    def dang(R):
        yield (r<R-12)&(r>R*.52)&(((X+Y)/np.sqrt(2)+4.5)%18<9)      # hazard stripes
        u,v=(X+Y)/2**.5,(X-Y)/2**.5;h=R*.32
        yield ((abs(u)<5)&(abs(v)<h))|((abs(v)<5)&(abs(u)<h))         # X
    def safe(R):
        yield (r<R*.30)&(r>R*.30-4)
        for x,y in((X,Y),(-X,Y),(Y,X),(-Y,X)):                         # chevrons pointing in
            q=x-R*.46-abs(y)*.9;yield (q>0)&(q<8)&(abs(y)<R*.2)
    a=cell(3.756*ppm,(1,.22,.08),.30,dang,(1,.30,.12));b=cell(3.387*ppm,(.15,.75,1),.20,safe,(.20,.75,1))
    im=np.hstack([a,b]);Image.fromarray(im).save('telegraph.png')
    for c,R in((a,3.756),(b,3.387)):
        al=c[...,3]/255.;yy,xx=np.mgrid[:256,:256]+.5
        # subpixel edge along rows/cols through centre
        print('tele r(m)',(al[128]>=.5).sum()/2/ppm,'area r',np.sqrt((al>.1).sum()/np.pi)/ppm,'want',R,'centroid',(al*xx).sum()/al.sum(),(al*yy).sum()/al.sum())
# ---------- material
def material():
    N=256;B=.045;paint=np.array([.559,.299,.185])
    big=fbm((N,N),1.7,31,3,60);mid=fbm((N,N),1.3,32,8,90);fine=fbm((N,N),.4,33,20,110);dirt=fbm((N,N),1.6,34,3,50);pit=fbm((N,N),.9,35,14,100)
    f=big+.30*mid
    # scratches, wrapped
    r=np.random.default_rng(8);S=np.zeros((N,N));yy,xx=np.mgrid[:N,:N]
    for _ in range(26):
        cx,cy=r.uniform(0,N,2);th=r.normal(.5,.35);L=r.uniform(12,45);dx=(xx-cx+N/2)%N-N/2;dy=(yy-cy+N/2)%N-N/2
        u=dx*np.cos(th)+dy*np.sin(th);v=-dx*np.sin(th)+dy*np.cos(th)+.0015*u*u
        S=np.maximum(S,np.exp(-(v/.9)**2)*ss(L,L*.6,abs(u)) if False else np.exp(-(v/.9)**2)*(1-ss(L*.6,L,abs(u)))*r.uniform(.5,1))
    th=np.quantile(f,.77);f=f+S*1.1
    g=np.hypot(*(np.roll(f,-1,k)-np.roll(f,1,k) for k in(0,1)))/2
    sd=(f-th)/np.maximum(gaussian_filter(g,2,mode='wrap'),.02)       # ~pixels to chip edge
    m=ss(-.8,.8,sd)                                                   # 1 = bare metal
    chip=ss(-2.2,2.2,sd)
    lip=np.exp(-((sd+3.5)/2.2)**2)                                    # paint curls up at chip edge
    h=(1-chip)*(.70+.035*dirt.clip(-2.5,2.5)+.018*fine)+chip*(.30+.03*pit.clip(-3,3)+.012*fine)+.10*lip-.10*S*(1-chip)
    h=gaussian_filter(h,.9,mode='wrap');h=(h-h.min())/(h.max()-h.min());h=.02+.96*h
    dxh=(np.roll(h,-1,1)-np.roll(h,1,1))/2*N*B;dyh=(np.roll(h,-1,0)-np.roll(h,1,0))/2*N*B
    n=np.dstack([-dxh,dyh,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2,keepdims=True)
    ao=1-1.5*np.maximum(gaussian_filter(h,2.5,mode='wrap')-h,0)-1.0*np.maximum(gaussian_filter(h,8,mode='wrap')-h,0);ao=np.clip(ao,.3,1)
    v=1+.055*dirt.clip(-2,2)+.035*fine.clip(-2.5,2.5)+.10*lip;v/=np.average(v,weights=(1-m))
    pc=paint*v[...,None]
    mc=np.array([.775,.765,.75])*(1+.022*pit.clip(-2,2)+.015*fine.clip(-2.5,2.5))[...,None]
    bc=srgb(lin(pc)*(1-m[...,None])+lin(mc)*m[...,None])
    ro=(1-m)*(.62+.05*dirt.clip(-2,2)+.025*fine.clip(-2.5,2.5)-.05*lip)+m*(.36+.05*pit.clip(-2,2)+.025*fine.clip(-2.5,2.5))
    P=[bc,n*.5+.5,np.dstack([ao,ro,m]),np.repeat(h[...,None],3,2)]
    Q=np.dstack(P)
    def line(a):
        D=np.abs(np.roll(Q,1,a)-Q);return np.max([D[...,c].mean((1-a,2))/D[...,c].mean() for c in ([0,1,2],[3,4],[6,7],[9])],0).argmin()
    P=[np.roll(p,(-int(line(0)),-int(line(1))),(0,1)) for p in P]   # start the tile on its calmest line
    im=np.hstack([u8(p) for p in P]);Image.fromarray(im).save('material.png')
    print('mat metal frac',m.mean(),'mid frac',((m>.1)&(m<.9)).mean(),'nz min',n[...,2].min(),'ao',ao.min(),ao.mean(),'paint mean',bc[m<.02].mean(0),'bc min/max',bc.min(),bc.max())
    q=im/255.
    for k in range(4):
        p=q[:,k*N:k*N+N];print(' seam/interior',np.abs(p[:,0]-p[:,-1]).mean()/np.abs(np.diff(p,axis=1)).mean(),np.abs(p[0]-p[-1]).mean()/np.abs(np.diff(p,axis=0)).mean())
if __name__=='__main__':
    for k in sys.argv[1:] or ['telegraph','material','explosion']:globals()[k]()
    from PIL import Image as I
    e=I.open('explosion.png').convert('RGBA');bg=I.new('RGBA',e.size,(95,105,120,255));bg.alpha_composite(e);bg.convert('RGB').resize((1152,1152)).save('_e.png')
    t=I.open('telegraph.png');o=I.new('RGB',(1024,512))
    for k,c in enumerate([(60,65,50),(200,195,180)]):
        b=I.new('RGBA',t.size,c+(255,));b.alpha_composite(t);o.paste(b.convert('RGB').resize((1024,512)).crop((0,0,1024,512)).resize((512,256)) if 0 else b.convert('RGB'),(0,k*256));o.paste(b.convert('L').convert('RGB'),(512,k*256))
    o.save('_t.png');mm=I.open('material.png');o=I.new('RGB',(1536,1536))
    for k in range(4):o.paste(mm.crop((k*256,0,k*256+256,256)).resize((768,768),I.NEAREST),((k%2)*768,k//2*768))
    o.save('_m.png')
