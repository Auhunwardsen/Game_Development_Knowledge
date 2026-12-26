import numpy as np,sys
from PIL import Image,ImageDraw
from scipy.ndimage import map_coordinates,gaussian_filter
def fftnoise(N,seed,pw,lo=1,hi=1e9,dim=2):
    r=np.random.default_rng(seed); w=np.fft.fftn(r.standard_normal((N,)*dim)); k=np.fft.fftfreq(N)*N
    g=np.sqrt(sum(a*a for a in np.meshgrid(*[k]*dim,indexing='ij'))); g[(0,)*dim]=1
    f=g**-pw*(g>=lo)*np.exp(-(g/hi)**2); f[(0,)*dim]=0
    x=np.fft.ifftn(w*f).real; return x/x.std()
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
def material():
    N=256;B=.045;paint=np.array([.559,.299,.185])
    big=fftnoise(N,3,1.55,2,26); fine=fftnoise(N,4,.8,6,60); mic=fftnoise(N,5,.3,20,90)
    f=big+.22*fine
    # scratches: wrapped line segments
    r=np.random.default_rng(9); S=4; im=Image.new('L',(N*S,)*2); d=ImageDraw.Draw(im)
    for _ in range(26):
        x,y=r.uniform(0,N*S,2);a=r.normal(.5,.5);L=r.uniform(20,75)*S;w=int(r.integers(4,9));v=int(r.integers(140,256))
        for ox in(-1,0,1):
            for oy in(-1,0,1):
                X,Y=x+ox*N*S,y+oy*N*S; d.line((X,Y,X+L*np.cos(a),Y+L*np.sin(a)),fill=v,width=w)
    scr=gaussian_filter(np.asarray(im)/255.,2,mode='wrap').reshape(N,S,N,S).mean((1,3))
    thr=np.quantile(f,.76)
    chip=np.maximum(ss(thr-.05,thr+.13,f),ss(.45,.8,scr))
    soft=gaussian_filter(chip,2.1,mode='wrap')
    h=.70-.36*soft+.045*big*(1-soft)*.6+.012*fine+.010*mic; h-=.05*scr
    # lifted paint lip round the chips
    h+=.10*np.clip(gaussian_filter(chip,3,mode='wrap')-soft,0,1)
    h=np.clip((h-h.min())/(h.max()-h.min()),0,1)*.9+.05
    du=(np.roll(h,-1,1)-np.roll(h,1,1))/2*N; dv=(np.roll(h,-1,0)-np.roll(h,1,0))/2*N
    n=np.stack([-du*B,dv*B,np.ones_like(h)],-1); n/=np.linalg.norm(n,axis=-1,keepdims=True)
    tone=1+.035*fftnoise(N,21,1.2,2,30)+.018*fftnoise(N,22,.3,15,90)
    fade_=np.clip(fftnoise(N,23,1.6,2,12),-2,2)*.02
    pc=paint*tone[...,None]+fade_[...,None]*np.array([.6,1,1.1])
    mc=np.array([.77,.765,.75])*(1+.03*fftnoise(N,24,.6,4,80))[...,None]
    base=np.clip(pc*(1-chip[...,None])+mc*chip[...,None],0,1)
    ao=np.clip(1-sum(np.clip(gaussian_filter(h,s,mode='wrap')-h,0,1)*k for s,k in((2,1.0),(5,.9),(10,.6))),.3,1)
    rough=np.clip((.56+.05*fftnoise(N,31,1.2,2,40)+.03*mic)*(1-chip)+(.33+.06*fftnoise(N,32,.9,3,80))*chip,.08,.95)
    orm=np.stack([ao,rough,chip],-1)
    out=np.concatenate([base,n*.5+.5,orm,np.repeat(h[...,None],3,2)],1)
    q=np.round(out*255).astype(np.uint8); Image.fromarray(q).save('material.png')
    p=q.reshape(N,4,N,3).swapaxes(0,1)/255.
    paintpx=p[2][...,2]<.05; print('paint median',np.median(p[0][paintpx],0),'mean',p[0][paintpx].mean(0),'metal frac',(p[2][...,2]>.5).mean(),'mid',((p[2][...,2]>.1)&(p[2][...,2]<.9)).mean())
    H=p[3][...,0]; a=(np.roll(H,-1,1)-np.roll(H,1,1))*N/2*B;b=(np.roll(H,-1,0)-np.roll(H,1,0))*N/2*B
    nn=p[1]*2-1; print('nx corr',np.corrcoef(-a.ravel(),(nn[...,0]/nn[...,2]).ravel())[0,1],'ny',np.corrcoef(b.ravel(),(nn[...,1]/nn[...,2]).ravel())[0,1],'slope',np.polyfit(-a.ravel(),(nn[...,0]/nn[...,2]).ravel(),1),'len',np.abs(np.linalg.norm(nn,axis=-1)-1).max(),'minz',nn[...,2].min(),'std xy',nn[...,:2].std())
    for i,l in enumerate(('base','nrm','orm','h')):
        z=p[i]; print(l,'seam x/y',abs(z[:,0]-z[:,-1]).mean(),abs(z[0]-z[-1]).mean(),'inside',abs(np.diff(z,axis=1)).mean(),abs(np.diff(z,axis=0)).mean(),'range',z.min((0,1)),z.max((0,1)))
    print('base lum vs height corr in paint',np.corrcoef(p[0].mean(-1)[paintpx],H[paintpx])[0,1])
    # preview: tiled 2x2 of each plus a lit view
    l=np.array([-.5,.6,.62]);l/=np.linalg.norm(l); lit=(p[0]**2.2*(np.clip((nn*l).sum(-1),0,1)*1.3+.15)[...,None]*p[2][...,:1])
    lit=np.clip(lit,0,1)**(1/2.2); row=np.concatenate([np.tile(a,(2,2,1)) for a in(p[0],p[1],p[2],lit)],1)
    Image.fromarray((row*255).astype(np.uint8)).save('_prev_mat.png')
def explosion():
    C=96;S=2;M=C*S;Z=40;F=64
    n1=fftnoise(64,41,1.9,2,14,3).astype(np.float32); n2=fftnoise(64,42,1.5,5,24,3).astype(np.float32)
    ax=(np.arange(M)+.5)/M*2-1; az=(np.arange(Z)+.5)/Z*2-1
    y,x,z=np.meshgrid(-ax,ax,az,indexing='ij'); y,x,z=[v.astype(np.float32) for v in (y,x,z)];P=np.stack([y,x,z])
    sheet=np.zeros((8*C,8*C,4)); 
    def nz(v,p,s,off): return map_coordinates(v,(p*s+np.array(off).reshape(3,1,1,1)).astype(np.float32)*32,order=1,mode='grid-wrap')
    for f in range(1,F-1):
        t=f/30.; T=(F-1)/30.; u=f/(F-1)
        R=.20+.57*(1-np.exp(-(t)/.085)) +.03*u
        rise=.05*u
        q=P-np.array([rise,0,0]).reshape(3,1,1,1).astype(np.float32); rad=np.sqrt((q**2).sum(0))
        w=q/R; a=nz(n1,w,.62,(.1,.3+.24*t,.2)); b=nz(n2,w,.75,(.4-.34*t,.2,.7+.18*t))
        nn=.62*a+.38*b
        amp=.115+.02*u
        sd=R*(1+amp*np.clip(nn,-2,1.45))-rad          # >0 inside
        er=ss(.12,.8,u)
        dens=ss(0,.11+.22*er,sd)*ss(-.35,.35,.75*b+.35*a+1.1*sd/R+1.0-2.55*ss(.06,1.15,u))*(1-ss(.40,1.0,u))
        dens*=1-ss(.86,.955,np.sqrt(P[0]**2+P[1]**2))  # safety margin inside the cell
        dens*=ss(0,2.2,f+.6)
        # heat: hot core, cooling from outside
        cool=np.exp(-t/.30); heat=np.clip(cool*(1.05+.9*np.clip(sd/R,0,1)+.32*nn)-.10*(1-cool),0,1.6)
        k=dens*(15-9*ss(.2,.8,u)); dz=2./Z
        al=1-np.exp(-k*dz); tr=np.cumprod(np.concatenate([np.ones((M,M,1),np.float32),1-al[...,:-1]],2),2)
        # smoke light from the upper left: cheap density gradient plus self shadow
        shade=np.clip(.52+.42*((q[0]*.75-q[1]*.45+q[2]*.45)/(rad+.05))+.13*nn,.12,1)
        smoke=np.stack([.36*shade+.05,.335*shade+.048,.32*shade+.05],-1)
        e=heat[...,None]; fire=np.concatenate([ss(.10,.55,e)*1.0,ss(.28,.95,e)*.93,ss(.62,1.35,e)*.80],-1)
        mixh=ss(.12,.42,heat)[...,None]
        col=np.maximum(smoke*(1-.35*mixh),fire*1.12*ss(.05,.3,heat)[...,None])
        wt=(tr*al)[...,None]; rgb=(wt*col).sum(2); A=wt.sum(2)[...,0]
        rgb=rgb.reshape(C,S,C,S,3).mean((1,3));A=A.reshape(C,S,C,S).mean((1,3))
        A=np.where(A<.006,0,A); c=np.clip(rgb/np.maximum(A,1e-3)[...,None],0,1)
        i,j=divmod(f,8); 
        # bleed colour under transparent pixels to avoid dark fringes
        W=A[...,None]+1e-4; bl=gaussian_filter(c*W,(5,5,0))/gaussian_filter(W,(5,5,0)); c=np.where(A[...,None]>.02,c,bl)
        sheet[i*C:i*C+C,j*C:j*C+C]=np.concatenate([c,A[...,None]],-1)
    q=np.round(np.clip(sheet,0,1)*255).astype(np.uint8); Image.fromarray(q,'RGBA').save('explosion.png'); chkexp()
def chkexp():
    q=np.asarray(Image.open('explosion.png'))/255.;C=96
    fr=q.reshape(8,C,8,C,4).swapaxes(1,2).reshape(64,C,C,4); A=fr[...,3]; L=(fr[...,:3]@[.2126,.7152,.0722]*A)
    print('f  alphasum lum(mean) maxA extent margin rowctr')
    for f in range(64):
        a=A[f]>.03; 
        if a.any(): ys,xs=np.where(a); m=min(ys.min(),xs.min(),95-ys.max(),95-xs.max()); e=(np.ptp(xs)+1,np.ptp(ys)+1); c=(A[f].sum(0)@np.arange(96)/A[f].sum(),A[f].sum(1)@np.arange(96)/A[f].sum())
        else: m=e=c=None
        print(f,round(A[f].mean(),3),round(L[f].mean(),3),round(A[f].max(),2),e,m,None if c is None else np.round(c,1), 'd',round(abs(fr[f][...,3:]*fr[f][...,:3]-fr[f-1][...,3:]*fr[f-1][...,:3]).mean(),4) if f else '')
    e=np.concatenate([A[:,0],A[:,-1],A[:,:,0],A[:,:,-1]],1); print('edge max',e.max())
    bg=np.full((768,768,3),.35); Image.fromarray(((bg*(1-q[...,3:])+q[...,:3]*q[...,3:])*255).astype(np.uint8)).save('_prev_exp.png')
def telegraph():
    S=8;N=256*S;px=25.6; ax=((np.arange(N)+.5)/S-128)/px; x,y=np.meshgrid(ax,ax); r=np.hypot(x,y)
    out=[]
    def comp(layers):
        c=np.zeros((N,N,3));a=np.zeros((N,N))
        for m,col,al in layers:
            aa=m*al; na=aa+a*(1-aa); c=np.where(na[...,None]>0,(np.array(col)/255*aa[...,None]+c*(a*(1-aa))[...,None])/np.maximum(na,1e-9)[...,None],0); a=na
        P=(c*a[...,None]).reshape(256,S,256,S,3).mean((1,3)); A=a.reshape(256,S,256,S).mean((1,3))
        flat=np.array(layers[0][1])/255
        return np.concatenate([np.where(A[...,None]>0,P/np.maximum(A,1e-6)[...,None],flat),A[...,None]],-1)
    D=3.756; dark=(28,8,4); hot=(255,122,16); yel=(255,214,64)
    k=((x+y)/np.sqrt(2)/.62)%1<.5
    tri=lambda s:np.maximum(np.maximum(y-.5*s,-.5*y-s*.5+np.sqrt(3)/2*x+0*s),-.5*y-s*.5-np.sqrt(3)/2*x)
    bar=(y>-1.35)&(y<.45)&(np.abs(x)<.30-.10*(y+1.35-.0)/1.8); dot=np.hypot(x,y-1.0)<.29
    from scipy.ndimage import binary_dilation,distance_transform_edt
    g=bar|dot; gd=distance_transform_edt(~g)/S/px
    out.append(comp([(r<=D,hot,.40),((r<D-.42)&(r>1.95)&k,hot,.45),(gd<.09,dark,.95),(g,yel,1),
        ((r<=D)&(r>D-.42),dark,.95),((r<=D-.06)&(r>D-.36),hot,1)]))
    R=3.387; safe=(30,132,214); dk=(4,16,36); m=(np.abs(x)+np.abs(y)); q=(R-m)/np.sqrt(2) # distance to edge
    # check mark
    def seg(ax_,ay,bx,by):
        vx,vy=bx-ax_,by-ay; h=np.clip(((x-ax_)*vx+(y-ay)*vy)/(vx*vx+vy*vy),0,1); return np.hypot(x-ax_-h*vx,y-ay-h*vy)
    ck=np.minimum(seg(-.75,.05,-.2,.6),seg(-.2,.6,.85,-.55))
    out.append(comp([(q>=0,safe,.28),(ck<.27,dk,.9),(ck<.18,safe,1),((q>=0)&(q<.36),dk,.95),((q>=.06)&(q<.30),safe,1)]))
    im=np.round(np.concatenate(out,1)*255).astype(np.uint8); Image.fromarray(im,'RGBA').save('telegraph.png')
    A=im[...,3]/255.
    for nme,a,Rm in(('danger',A[:,:256],D),('safe',A[:,256:],R)):
        for th in(.05,.2,.5):
            ys,xs=np.where(a>th); rr=np.hypot(xs+.5-128,ys+.5-128)/px; print(nme,th,'max r',rr.max(),'bbox r',(np.ptp(xs)+1)/2/px,(np.ptp(ys)+1)/2/px,'area r',np.sqrt((a>th).sum()/np.pi)/px,'want',Rm)
    c=im[...,:3]/255.; lin=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)@[.2126,.7152,.0722]
    for nme,s in(('d',slice(0,256)),('s',slice(256,512))): print(nme,'alpha-wtd lum',(lin*A)[:,s].sum()/A[:,s].sum(),'max',lin[:,s].max())
    pv=[]
    for v in(.12,.45,.85): pv.append(v*(1-A[...,None])+c*A[...,None])
    Image.fromarray((np.concatenate(pv,0)*255).astype(np.uint8)).save('_prev_tel.png')
for a in sys.argv[1:]: globals()[a]()
