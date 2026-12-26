import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt,zoom
ss=lambda a,b,x:(lambda z:z*z*(3-2*z))(np.clip((x-a)/(b-a),0,1))
def bleed(im):   # im float rgba; fill RGB of clear pixels from nearest visible
    a=im[...,3]
    if (a>0).any():
        i=distance_transform_edt(a<=0,return_distances=False,return_indices=True); im[...,:3]=im[i[0],i[1],:3]
    return im
def explosion():
    r=np.random.default_rng(3777); C=96; n=144; nz=72; F=64
    def vol(m,s):
        v=gaussian_filter(r.standard_normal((m,m,m)),s,mode='wrap'); return (v/v.std()).astype(np.float32)
    v1,v2,v3=vol(48,2.6),vol(48,1.5),vol(64,1.0)
    c=(np.arange(n)+.5)/n*2-1; cz=(np.arange(nz)+.5)/nz*2-1
    Y,X,Z=np.meshgrid(c,c,cz,indexing='ij'); Y,X,Z=[a.astype(np.float32) for a in(Y,X,Z)]
    smp=lambda v,p,s,o:map_coordinates(v,[(q*s+k)%v.shape[0] for q,k in zip(p,o)],order=1,mode='grid-wrap')
    sheet=np.zeros((8*C,8*C,4))
    for k in range(1,F-1):
        t=k/(F-1); R=.745*(1-np.exp(-(k)/4.0))**.9+.13*t; cy=.03-.06*t
        P=(Y-cy,X,Z); rad=np.sqrt(P[0]**2+P[1]**2+P[2]**2)+1e-4
        q=[p/R for p in P]; ro=.05*k
        a=smp(v1,q,13,(3-ro*3,5,9)); b=smp(v2,q,17,(7-ro*4,2,ro*2)); d=smp(v3,q,24,(1-ro*5,4,ro*3))
        bil=.17*(1-1.3*np.abs(a))+.10*(1-1.3*np.abs(b))+.05*d
        sd=(1+bil-.04-rad/R)                       # >0 inside, normalised
        er=ss(.25,1.0,t)                          # smoke breaks up and thins
        den=ss(0,.16,sd-er*(.12+.42*(.5+.30*b+.28*d+.2*a)))
        den*=26*(1-er)**1.4*np.minimum(1,1.5*np.exp(-t*1.5))
        edge=1-ss(.84,.93,np.maximum(np.abs(X),np.abs(Y))); den=den*edge
        dz=2/nz; tau=den*dz
        T=1.35*np.exp(-k/11.)+.55*np.exp(-k/9.)*np.clip(sd*1.3,0,1)+.13*a*np.exp(-k/16.)+.05*b*np.exp(-k/16.)
        T=np.clip(T+.05*d*np.exp(-k/16.),0,1.6)
        em=np.stack([ss(.16,.60,T)*.98,ss(.24,1.15,T)*.86+.05*ss(.16,.4,T),ss(.55,1.6,T)*.80+.02*ss(.2,.5,T)],-1)
        L=np.exp(-.55*np.cumsum(den,0)*2/n*1.0)    # light from above
        sm=(np.array([.15,.138,.13])+np.array([.36,.345,.33])*L[...,None])*(.95-.32*ss(.3,.72,t))
        hot=ss(.15,.5,T)[...,None]; col=sm*(1-hot*.8)+em
        tr=np.exp(-(np.cumsum(tau,2)-tau)); w=tr*(1-np.exp(-tau))
        A=w.sum(2); rgb=(w[...,None]*col).sum(2)
        A2=zoom(A,C/n,order=1,grid_mode=True,mode='nearest'); A2=gaussian_filter(A2,.35)
        rgb=np.stack([gaussian_filter(zoom(rgb[...,i],C/n,order=1,grid_mode=True,mode='nearest'),.35) for i in range(3)],-1)
        cell=np.dstack([np.clip(rgb/np.maximum(A2,1e-4)[...,None],0,1),np.clip(A2,0,1)])
        cell[...,3][cell[...,3]<2/255]=0
        j=k; sheet[j//8*C:j//8*C+C,j%8*C:j%8*C+C]=bleed(cell)
    Image.fromarray(np.round(sheet*255).astype(np.uint8),'RGBA').save('explosion.png')
def telegraph():
    S=8; N=256; ppm=25.6; g=(np.arange(N*S)+.5)/S-128; X,Y=np.meshgrid(g,g); R=np.hypot(X,Y); th=np.arctan2(Y,X)
    def cell(layers):
        rgb=np.zeros((N*S,N*S,3)); a=np.zeros((N*S,N*S))
        for m,c,al in layers: rgb[m]=np.array(c)/255; a[m]=al
        ap=a.reshape(N,S,N,S).mean((1,3)); p=(rgb*a[...,None]).reshape(N,S,N,S,3).mean((1,3))
        return bleed(np.dstack([p/np.maximum(ap,1e-6)[...,None],ap]))
    D=2.631*ppm; hot=(255,222,110); red=(255,74,18); dk=(38,4,0)
    tri=lambda s,oy:(Y-oy<s*.5)&(Y-oy>-s+np.abs(X)*1.732)
    spk=(R<D-7)&(R>D-7-13*(1-np.abs(((th/(2*np.pi)*20)%1)*2-1)))
    ex=((np.abs(X)<4.6-(Y+18)*.075)&(Y>-18)&(Y<6))|(np.hypot(X,Y-13)<4.4)
    danger=cell([(R<D,red,.62),(spk,red,.95),(R<D-3.6,red,.62),(spk,red,.95),((R<D)&(R>D-7),dk,1),((R<D-1.5)&(R>D-5),hot,1),
        (tri(42,3),dk,1),(tri(36,3),hot,1),(ex,dk,1)])
    Q=3.551*ppm; blue=(38,128,235); nv=(4,14,44)
    gap=np.abs(((th/(2*np.pi)*4)%1)-.5)*2*np.pi/4*Q   # arc distance from the 4 axes
    arc=(R<Q)&(R>Q-10)&(gap>15); arcin=(R<Q-1.5)&(R>Q-8)&(gap>17.5)
    def seg(p,q,w):
        p,q=np.array(p,float),np.array(q,float); v=q-p; u=np.clip(((X-p[0])*v[0]+(Y-p[1])*v[1])/(v@v),0,1); return np.hypot(X-p[0]-u*v[0],Y-p[1]-u*v[1])<w
    ck=lambda w:seg((-20,1),(-6,16),w)|seg((-6,16),(22,-16),w)
    safe=cell([(arc,nv,1),(arcin,blue,1),(ck(8),nv,1),(ck(5),blue,1)])
    Image.fromarray(np.round(np.hstack([danger,safe])*255).astype(np.uint8),'RGBA').save('telegraph.png')
def material():
    n=256; S=4; r=np.random.default_rng(377)
    def noise(m,beta,lo,hi=1e9,rr=r):
        f=np.fft.fftfreq(m,1/m); k=np.hypot(*np.meshgrid(f,f)); A=np.where((k>=lo)&(k<=hi),np.maximum(k,1)**-beta,0)
        x=np.fft.ifft2(np.fft.fft2(rr.standard_normal((m,m)))*A).real; return (x-x.mean())/x.std()
    M=n*S; dn=lambda x:x.reshape(n,S,n,S).mean((1,3)); g=(np.arange(M)+.5)/M; X,Y=np.meshgrid(g,g)
    f=noise(M,1.75,4,110)+.25*noise(M,1.0,20,120)
    scr=np.zeros((M,M))
    for _ in range(26):                          # wrapped scratches
        x0,y0=r.random(2); an=r.normal(.5,.5); L=r.uniform(.06,.24); w=r.uniform(.0014,.0030)
        dx=(X-x0+.5)%1-.5; dy=(Y-y0+.5)%1-.5; u=dx*np.cos(an)+dy*np.sin(an); v=-dx*np.sin(an)+dy*np.cos(an)+.15*(u**2)
        scr=np.maximum(scr,ss(1,.35,np.abs(v)/(w*np.sqrt(np.clip(1-(2*u/L)**2,1e-4,1))))*(np.abs(u)<L/2))
    thr=np.quantile(f,.85); bare=(f>thr)|(scr>.5)
    m=ss(.2,.8,dn(bare.astype(float)))
    wr=lambda x,s:gaussian_filter(x,s,mode='wrap')
    d1,d2,d3,d4=[noise(n,b,lo,hi) for b,lo,hi in((1.2,4,60),(.6,16,100),(1.4,3,30),(.5,20,110))]
    ms=wr(m,.8); lip=np.clip(wr(m,2.2)-m,0,1)*(1-m)
    h=.70+.035*d1+.010*d2+.10*lip-ms*(.34-.02*d4)
    lo,hi=h.min(),h.max(); h=.04+.92*(h-lo)/(hi-lo)
    dx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*n*.025; dr=(np.roll(h,-1,0)-np.roll(h,1,0))/2*n*.025
    N=np.dstack([-dx,dr,np.ones_like(h)]); N/=np.linalg.norm(N,axis=2,keepdims=True)
    paint=np.array([.427,.452,.358]); vv=1+.035*d3+.018*d2
    P=paint*vv[...,None]; near=np.clip(wr(m,3)*2,0,1)*(1-m); P=P*(1-.10*near[...,None])
    P*=paint/np.median(P[m<.02],0)
    Mt=np.array([.775,.765,.745])*(1+.022*d4+.02*d3)[...,None]
    base=P*(1-m[...,None])+Mt*m[...,None]
    cav=np.clip(wr(h,5)-h,0,1)+.6*np.clip(wr(h,2)-h,0,1); ao=np.clip(1-1.5*cav,.35,1)
    ro=np.clip((.60+.045*d3+.03*d2+.06*near)*(1-m)+(.36+.05*d4+.04*d1)*m,.08,.95)
    out=np.hstack([base,N*.5+.5,np.dstack([ao,ro,m]),np.repeat(h[...,None],3,2)])
    Image.fromarray(np.round(np.clip(out,0,1)*255).astype(np.uint8),'RGB').save('material.png')
if __name__=='__main__': telegraph(); material(); explosion()
