import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np,sys
from scipy.ndimage import map_coordinates,gaussian_filter,zoom,distance_transform_edt
from PIL import Image,ImageDraw
def pnoise(shape,beta,r,lo=1,hi=None):
    k=np.sqrt(sum(np.square(g) for g in np.meshgrid(*[np.fft.fftfreq(s)*s for s in shape],indexing='ij')))
    a=np.where(k>=lo,1/np.maximum(k,1)**beta,0)
    if hi:a=a*np.exp(-(k/hi)**2)
    x=np.fft.ifftn(np.fft.fftn(r.standard_normal(shape))*a).real
    return (x-x.mean())/x.std()
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))

def telegraph():
    S=8;px=25.6;out=np.zeros((256,512,4))
    c=(np.arange(256*S)+.5)/S-128;X,Y=np.meshgrid(c,c);R=np.hypot(X,Y);A=np.arctan2(Y,X)
    def cell(layers,x0,base):
        rgb=np.zeros((256*S,256*S,3))+base;a=np.zeros((256*S,256*S))
        for m,col,al in layers: rgb[m]=col;a[m]=al
        d=lambda q:q.reshape(256,S,256,S,-1).mean((1,3))
        al=d(a[...,None]);p=d(rgb*a[...,None])
        out[:,x0:x0+256,:3]=np.where(al>0,p/np.maximum(al,1e-9),base);out[:,x0:x0+256,3]=al[...,0]*255
    r=2.886*px;D=R<=r
    tri=np.abs(((A/(2*np.pi)*16)%1)-.5)*2           # 16 inward teeth
    teeth=D&(R>r-9-13*tri)
    ex=((np.abs(X)<=7-(Y+30)*.07)&(Y>-31)&(Y<9))|(np.hypot(X,Y-22)<=7)
    dist=distance_transform_edt(~ex)/S
    Yl=(255,214,64)
    cell([(D,(255,112,24),.62),(teeth|(R>r-9)&D,(64,8,0),1.),(D&(R>r-6.5)|teeth&(R>r-9-13*tri+2.5)&(R<r-9),Yl,1.),
          (dist<=3,(64,8,0),1.),(ex,Yl,1.)],0,(255,112,24))
    r=3.189*px;D=R<=r
    ga=np.abs((A+np.pi/4)%(np.pi/2)-np.pi/4)   # 0 on axes, pi/4 on diagonals
    arc=D&(R>r-12.5)&(R*np.sin(np.pi/4-ga)>11)
    inner=arc&(R<r-8)
    def seg(x0,y0,x1,y1):
        u=np.clip(((X-x0)*(x1-x0)+(Y-y0)*(y1-y0))/((x1-x0)**2+(y1-y0)**2),0,1);return np.hypot(X-x0-u*(x1-x0),Y-y0-u*(y1-y0))
    q=np.minimum(seg(-24,2,-7,19),seg(-7,19,25,-17))
    B=(48,136,255)
    cell([(arc,B,1.),(inner,(0,20,64),1.),(q<=9,(0,20,64),1.),(q<=6,B,1.)],256,B)
    im=np.round(out).clip(0,255).astype(np.uint8);Image.fromarray(im).save('telegraph.png',dpi=(72,72))
    for x0,rr in((0,2.886),(256,3.189)):
        a=im[:,x0:x0+256,3]/255.;h=[]
        for th in np.linspace(0,2*np.pi,360,endpoint=False):
            q=np.arange(60,100,.05);v=map_coordinates(a,[127.5+q*np.sin(th),127.5+q*np.cos(th)],order=1);k=np.where(v>.5)[0]
            if len(k):h.append(q[k[-1]]/px)
        print('radius',rr,'measured',min(h),max(h),'dirs',len(h),'area frac',(a>.1).mean())

def material():
    N=256;r=np.random.default_rng(21);bump=.028
    big=pnoise((N,N),1.7,r,2,40);mid=pnoise((N,N),1.1,r,6,70);fine=pnoise((N,N),.3,r,20,90);w=.8*big+.45*mid
    scr=np.zeros((N,N))
    for _ in range(16):                                   # wrapping scratches
        L=r.uniform(20,75);th=r.normal(.5,.35);x,y=r.uniform(0,N,2);q=np.arange(0,L,.25)
        xs=x+q*np.cos(th);ys=y+q*np.sin(th)+3*np.sin(q/L*3)*r.normal()
        np.maximum.at(scr,(ys.astype(int)%N,xs.astype(int)%N),np.sin(np.pi*q/L)**.5)
    scr=gaussian_filter(scr,.7,mode='wrap');scr/=scr.max()
    w=w+scr*1.9
    th=np.quantile(w,.80);paint=1-ss(th-.09,th+.09,w)      # 1 paint, 0 bare metal
    film=gaussian_filter(paint,1.2,mode='wrap')
    h=.30+.36*film+.035*film*pnoise((N,N),1.4,r,3,30)+.012*film*fine+.014*(1-film)*fine+.03*(1-film)*mid-.05*scr*(1-film)
    h=(h-h.min())/(h.max()-h.min())*.9+.05
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*N*bump;dy=(np.roll(h,-1,0)-np.roll(h,1,0))/2*N*bump
    n=np.stack([-dx,dy,np.ones_like(h)],-1);n/=np.linalg.norm(n,axis=-1,keepdims=True)
    cav=sum(np.clip(gaussian_filter(h,s,mode='wrap')-h,0,None) for s in(2,5,10))
    ao=np.clip(1-1.1*cav,.45,1)
    m=1-paint;grime=pnoise((N,N),1.5,r,2,30)
    rough=paint*(.58+.045*grime+.025*fine)+m*(.34+.05*mid+.03*fine)
    P=np.array([.322,.296,.297]);M=np.array([.77,.76,.74])
    tint=1+.030*np.clip(pnoise((N,N),1.4,r,2,30),-2.5,2.5)+.012*fine
    mt=1+.03*np.clip(grime,-2,2)+.02*fine
    b=P*tint[...,None]*paint[...,None]+M*mt[...,None]*m[...,None]
    pan=[b,n*.5+.5,np.stack([ao,rough,m],-1),np.repeat(h[...,None],3,-1)]
    im=np.round(np.concatenate(pan,1)*255).clip(0,255).astype(np.uint8);Image.fromarray(im).save('material.png')
    k=paint>.99;q=im[:,:256][k]/255
    print('paint median',np.median(q,0),'metal frac',(m>.5).mean(),'mixed',((m>.1)&(m<.9)).mean(),'nz min',n[...,2].min(),'tilt p50/95',np.degrees(np.arccos(np.percentile(n[...,2],[50,5]))),'ao',ao.min(),ao.mean(),'rough',rough.min(),rough.max())
    for i,p in enumerate(pan):
        p=p.reshape(N,N,3)
        for ax in(0,1):
            d=np.abs(p-np.roll(p,1,ax)).mean((1-ax,2));print('panel',i,'axis',ax,'seam/avg',round(d[0]/d.mean(),2),end='; ')
    print()
    Image.fromarray(im).resize((2048,512),0).save('prev_mat.png')

def explosion():
    C=96;S=2;G=C*S;Dz=48;r=np.random.default_rng(8)
    n1=pnoise((96,)*3,2.3,r,2,28).astype('f');n2=pnoise((96,)*3,1.9,r,3,30).astype('f')
    c=((np.arange(G)+.5)/G*2-1);z=((np.arange(Dz)+.5)/Dz*2-1)
    c=c.astype('f');z=z.astype('f');Z,Y,X=np.meshgrid(z,c,c,indexing='ij',copy=False)
    sheet=np.zeros((768,768,4));met=[]
    ns=34;ang=r.uniform(0,6.283,ns);sp=r.uniform(.5,.86,ns);life=r.uniform(12,26,ns);sg=r.uniform(.5,1,ns)
    for f in range(1,63):
        u=(f-1)/61.;g=(f)/62.
        rad=.13+.55*(1-np.exp(-(f-1)/5.))+.05*u
        cy=.04-.07*u                                       # buoyant rise
        q=np.sqrt(X**2+(Y-cy)**2+Z**2)
        smp=lambda n,s,o:map_coordinates(n,[((Z/rad*s+o[0])*48),(((Y-cy)/rad*s+o[1]+.25*u)*48),((X/rad*s+o[2])*48)],order=1,mode='grid-wrap')
        a=smp(n1,.62,(.3,.1,.7));b=smp(n2,1.25,(.8+.12*u,.4,.2))
        er=.95*ss(.22,1.,g)                                 # erosion
        d=(1-q/rad)*2.6+.42*a+.24*b-er*1.5+.12
        rho=ss(0,.55,d)*(1-ss(.80,.93,np.sqrt(X**2+Y**2)))
        temp=np.exp(-(f-1)/9.5)*1.35+.20*np.clip(a*.6+b*.5,-1.5,1.5)*min(1,f/5)+.28*(1-q/rad)*np.exp(-f/16)-.25*u-.03
        heat=ss(.12,1.15,temp)*(1-ss(.32,.6,u))
        cr=np.array([[.0,.0,.0],[.55,.09,.01],[1.,.36,.05],[1.,.74,.24],[1.,.97,.82]],'f')
        hx=np.clip(heat*4,0,3.999);i=hx.astype(np.int8);w=(hx-i)[...,None]
        em=cr[i]*(1-w)+cr[i+1]*w
        op=(26*np.exp(-u*1.1))*(1-ss(.45,1.,g)*.85)
        tau=rho*op*2/Dz
        # top-left soft light on smoke
        sh=np.cumsum(rho,1)*2/G*4.0
        lit=.13+.34*np.exp(-sh);smoke=lit[...,None]*np.array([1.,.93,.87],'f')
        T=np.exp(-np.cumsum(tau,0));T0=np.concatenate([np.ones((1,G,G)),T[:-1]]);wgt=(T0-T)[...,None]
        col=(wgt*np.maximum(em,smoke*(1-heat[...,None]))).sum(0);al=1-T[-1]
        # sparks
        R=np.zeros((G,G))
        for k in range(ns):
            if f>=life[k] or f<2:continue
            for j in range(7):
                tt=max(0,f-1-j*.16);dd=sp[k]*(1-np.exp(-tt/5.5));px=np.cos(ang[k])*dd;py=np.sin(ang[k])*dd+.0004*tt*tt
                if np.hypot(px,py)>.88:continue
                R+=sg[k]*(1-f/life[k])**.7*(1-j/7)*np.exp(-((c[None]-px)**2+(c[:,None]-py)**2)/(2*.0085**2))
        R=np.clip(R,0,1);col=col*(1-R[...,None])+R[...,None]*np.array([1.,.72,.28]);al=al*(1-R)+R
        fade=1-ss(.80,1.02,(f-1)/61.5);al=al*fade;col=col*fade
        dn=lambda q:q.reshape(C,S,C,S,-1).mean((1,3))
        P=dn(col);Al=dn(al[...,None]);lum=(P@[.2126,.7152,.0722]).mean()
        rgb=np.where(Al>.004,P/np.maximum(Al,1e-6),0)
        if (Al>.004).any():                               # bleed colour outward
            from scipy.ndimage import distance_transform_edt as E
            ix=E(Al[...,0]<=.004,return_distances=False,return_indices=True);rgb=rgb[ix[0],ix[1]]
        A8=np.where(Al<.006,0,Al)
        yy,xx=divmod(f,8);sheet[yy*C:yy*C+C,xx*C:xx*C+C]=np.concatenate([rgb,A8],-1)
        k=np.argwhere(A8[...,0]>.03);bb=(k.min(0).tolist(),k.max(0).tolist()) if len(k) else None
        met.append((f,round(lum,4),round(float(Al.mean()),4),bb))
    im=np.round(sheet*255).clip(0,255).astype(np.uint8);Image.fromarray(im).save('explosion.png')
    for m in met:print(*m)
    e=[im[y*96:y*96+96,x*96:x*96+96,3] for y in range(8) for x in range(8)]
    print('edge max',max(max(q[:2].max(),q[-2:].max(),q[:,:2].max(),q[:,-2:].max()) for q in e),'first/last',e[0].max(),e[-1].max())
    bg=Image.new('RGBA',(768,768),(70,90,110,255));bg.alpha_composite(Image.fromarray(im));bg.save('prev_exp.png')
for a in sys.argv[1:]:globals()[a]()
if 'telegraph' in sys.argv:
    bg=Image.new('RGBA',(512,256),(110,110,100,255));bg.alpha_composite(Image.open('telegraph.png'));bg.resize((1024,512)).save('prev_tel.png')
