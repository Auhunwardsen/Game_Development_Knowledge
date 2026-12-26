import sys,multiprocessing as mp
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G,map_coordinates,distance_transform_edt
def telegraph():
    ss=8;W=256;c=(np.arange(W*ss)+.5)/ss-W/2;x,y=np.meshgrid(c,c);r=np.hypot(x,y);th=np.arctan2(y,x);ppm=W/10
    def cell(R,rim,fill,dark,kind):
        a=np.zeros(r.shape);col=np.zeros(r.shape+(3,))+np.array(rim)
        def put(m,cc,al): col[m]=cc;a[m]=al
        ins=r<=R;a[ins]=.26+.16*(r[ins]/R)**2;col[ins]=fill
        n=12 if kind=='d' else 4
        ang=(th+np.pi/n)%(2*np.pi/n)-np.pi/n;u=r*np.cos(ang);v=r*np.sin(ang)
        if kind=='d':
            # inward spikes from the rim plus hazard cross
            sp=lambda g:(np.abs(v)<(u-(R*.70-g))*.42+0)&(r<R-4)
            k8=np.abs(np.abs(x)-np.abs(y))/np.sqrt(2)
            X=lambda g:(k8<5+g)&(r<R*.36+g)
            put(sp(3)|X(2),dark,.85);put(sp(-2)|X(0),rim,.95)
        else:
            # calm inner ring plus a plus sign
            q=np.minimum(abs(x),abs(y));p=np.maximum(abs(x),abs(y))
            pl=lambda g:(q<6+g)&(p<R*.27+g)
            ri=lambda g:abs(r-R*.62)<2.5+g
            put(pl(2)|ri(2),dark,.8);put(pl(0)|ri(0),rim,.95)
        put((r<=R-6)&(r>R-8),dark,.85);put(ins&(r>R-6),rim,1.)
        pm=(col*a[...,None]).reshape(W,ss,W,ss,3).mean((1,3));A=a.reshape(W,ss,W,ss).mean((1,3))
        C=np.where(A[...,None]>0,pm/np.maximum(A,1e-6)[...,None],np.array(rim))
        return np.dstack([C,A*255])
    im=np.hstack([cell(2.886*ppm,(255,62,24),(235,40,16),(60,4,0),'d'),cell(3.189*ppm,(70,205,255),(30,140,235),(0,26,64),'s')])
    Image.fromarray(np.round(im).clip(0,255).astype('uint8'),'RGBA').save('telegraph.png')
def material():
    N=256;r=np.random.default_rng(8);fx=np.fft.fftfreq(N)*N;K=np.hypot(*np.meshgrid(fx,fx))
    def noise(lo,hi,b=1.):
        s=np.fft.fft2(r.standard_normal((N,N)))*np.where((K>=lo)&(K<=hi),1/np.maximum(K,1)**b,0);v=np.fft.ifft2(s).real;return v/v.std()
    sm=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    wr=lambda a,s:G(a,s,mode='wrap')
    w=noise(2,60,1.5)+.2*noise(12,60,.6)
    # scratches on the torus
    yy,xx=np.mgrid[:N,:N];scr=np.zeros((N,N))
    for _ in range(34):
        x0,y0=r.uniform(0,N,2);an=r.normal(.5,.45);L=r.uniform(12,55);dx=(xx-x0+N/2)%N-N/2;dy=(yy-y0+N/2)%N-N/2
        u=dx*np.cos(an)+dy*np.sin(an);v=-dx*np.sin(an)+dy*np.cos(an)+.002*u*u
        scr=np.maximum(scr,np.clip(1.25-abs(v)/r.uniform(.8,1.3),0,1)*np.clip((L/2-abs(u))/8,0,1)*r.uniform(.5,1))
    th=np.quantile(w,.83);chip=(w>th)|(scr>.72)
    m=np.clip(wr(chip.astype(float),.55),0,1);m=sm(m,.25,.75)          # metal mask, crisp AA
    tile=np.tile(chip,(3,3));d=distance_transform_edt(~tile)[N:2*N,N:2*N]
    edge=np.exp(-(d/2.2)**2)*(1-m)                                      # primer rim round chips
    soft=wr(m,1.3)
    peel=noise(18,48,.3);fine=noise(40,110,0);big=noise(1,5,1)
    paintH=.74+.022*peel+.02*big+.008*fine+.05*np.exp(-(d/5)**2)*(1-m)
    metH=.36+.02*noise(3,30,.8)+.012*fine
    h=paintH*(1-soft)+metH*soft-.10*wr(scr,.7)*(1-soft)
    h=(h-h.min())/(h.max()-h.min());h=.04+.92*h
    h8=np.round(h*255)/255
    s=.028*N;gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2*s;gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2*s
    n=np.dstack([-gx,gy,np.ones_like(h)]);n/=np.linalg.norm(n,axis=2,keepdims=True)
    ao=np.ones_like(h)
    for sg,k in((2,.9),(5,.7),(11,.4)): ao-=k*np.clip(wr(h,sg)-h,0,None)
    ao=np.clip(ao,.35,1)
    P=np.array([.322,.296,.297]);tone=1+.035*big+.025*noise(6,40,.8)+.012*fine
    paint=P*(tone/np.median(tone))[...,None]
    paint=paint*(P/np.median((paint*(1-.55*edge[...,None])+np.array([.36,.23,.17])*.55*edge[...,None])[m<.02],0))
    paint=paint*(1-.55*edge[...,None])+np.array([.36,.23,.17])*.55*edge[...,None]
    metal=np.array([.775,.765,.75])*(1+.025*noise(4,50,.7)+.015*fine)[...,None]
    base=paint*(1-m[...,None])+metal*m[...,None]
    ro=(.56+.045*noise(3,30,.9)+.02*fine+.14*edge)*(1-m)+(.34+.05*noise(3,40,.8)+.02*fine)*m
    orm=np.dstack([ao,np.clip(ro,.12,.95),m])
    im=np.hstack([base,n*.5+.5,orm,np.repeat(h8[...,None],3,2)])
    Image.fromarray(np.round(im*255).clip(0,255).astype('uint8'),'RGB').save('material.png')
    q=np.dstack([base,h,orm]);cx=np.abs(q-np.roll(q,1,1)).mean((0,2));cy=np.abs(q-np.roll(q,1,0)).mean((1,2))
    im=np.hstack([np.roll(p,(-cy.argmin(),-cx.argmin()),(0,1)) for p in np.split(im,4,1)])
    Image.fromarray(np.round(im*255).clip(0,255).astype('uint8'),'RGB').save('material.png')
    print('metal',m.mean(),'nz min',n[...,2].min(),'ao',ao.min(),ao.mean(),'paint med',np.median(base[m<.02],0))
def explosion():
    S=112;Z=64;r=np.random.default_rng(31);C=96
    ax=((np.arange(S)+.5)/S*2-1).astype('f4');az=((np.arange(Z)+.5)/Z*2-1).astype('f4')
    z,y,x=np.meshgrid(az,ax,ax,indexing='ij');y=-y  # y up
    def vol(b,n=96):
        k=np.fft.fftfreq(n)*n;kk=np.sqrt(k[:,None,None]**2+k[None,:,None]**2+k[None,None,:]**2)
        v=np.fft.ifftn(np.fft.fftn(r.standard_normal((n,)*3))*np.where((kk>=2.5)&(kk<=26),1/np.maximum(kk,1)**b,0)).real;return (v/v.std()).astype('f4')
    na,nb=vol(2.1),vol(2.3)
    def samp(v,p,s): return map_coordinates(v,[(q*s*96)%96 for q in p],order=1,mode='grid-wrap')
    np_=46;dirs=r.standard_normal((np_,3)).astype('f4');dirs/=np.linalg.norm(dirs,axis=1)[:,None];dirs[:,1]=dirs[:,1]*.9+.08
    rad=r.uniform(.25,1,np_)**.6;size=r.uniform(.24,.36,np_);sp=r.uniform(.85,1.1,np_);life=r.uniform(.75,1.05,np_)
    sheet=np.zeros((C*8,C*8,4));ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
    global frame
    def frame(f):
        t=f/63.;E=.40+.72*(1-np.exp(-t*8.5));E+=.13*t;rise=.15*t
        D=np.full(x.shape,-1.,'f4')
        for i in range(np_):
            c=dirs[i]*rad[i]*sp[i]*.44*E;c=c+[0,rise*(.6+.8*rad[i])-.07,0];R=size[i]*E*(1+.12*t)
            d=1-np.sqrt((x-c[0])**2+(y-c[1])**2+(z-c[2])**2)/R
            D=np.maximum(D,d)
        q=(x/E+3,(y-rise)/E+3,z/E+3)
        wx=samp(nb,(q[0]+.0,q[1]+t*.12,q[2]),.22)*.05
        n1=samp(na,(q[0]+wx,q[1]-t*.18+wx,q[2]+t*.05),.33);n2=samp(nb,(q[0]-wx,q[1]-t*.25,q[2]+.4),.8)
        nn=.17*n1+.08*n2
        ero=.62*ss(t,.36,1.1)
        core=D+nn*(1+1.1*ss(t,.25,.9))-ero
        dens=ss(core,.0,.22+.2*t)*(1-.95*ss(t,.36,.97))
        rr=np.sqrt(x*x+(y-rise)**2+z*z)/(E*.72)
        dens*=1-ss(np.sqrt(x*x+y*y),.84,.95)
        # temperature: cools with time and first in the noise crests
        T=1.30*np.exp(-t*3.6)+.30*np.exp(-t*4)*np.clip(core,0,1)-.20*nn*4*ss(t,.02,.2)*np.exp(-t*2.2)-.22*rr*ss(t,0,.12)*np.exp(-t*1.5)
        T=np.clip(T,0,1.4)
        em=np.stack([ss(T,.12,.50)*1.9,ss(T,.20,.80)*1.45,ss(T,.55,1.12)*1.25],-1)*(.55+.9*np.clip(T,0,1.2))[...,None]
        dz=2/Z;dy=2/S;sig=15.
        up=np.cumsum(dens,axis=1)*dy;up=G(up,(3,2,3))  # above (row 0 is top)
        L=np.exp(-up*3.2);lit=((.045+.24*L)*(1-.8*ss(T,.12,.4)))[...,None]*np.array([.62,.57,.54])
        a=1-np.exp(-sig*dens*dz);Tr=np.cumprod(1-a,axis=0);Tr=np.concatenate([np.ones_like(Tr[:1]),Tr[:-1]])
        w=(a*Tr)[...,None];pm=(w*(lit+em)).sum(0);A=1-np.prod(1-a,axis=0)
        im=np.dstack([pm,A]);im=np.asarray([np.asarray(Image.fromarray(im[...,k].astype('f4')).resize((C,C),Image.BOX if 0 else Image.LANCZOS)) for k in range(4)]).transpose(1,2,0).clip(0)
        A=im[...,3].clip(0,1);col=im[...,:3]/np.maximum(A,1e-4)[...,None]
        col=(1-np.exp(-1.25*col))**(1/1.9)
        A=np.where(A<.006,0,A)
        fade=1-ss(t,.93,1.);A=A*fade
        ok=A>.02
        if ok.any():
            ix=distance_transform_edt(~ok,return_distances=False,return_indices=True);col=col[ix[0],ix[1]]
        else: col=np.zeros((C,C,3))+[.2,.18,.17]
        return np.dstack([col,A]).astype('f4')
    with mp.get_context('fork').Pool(min(4,mp.cpu_count())) as p: fr=p.map(frame,range(64),1)
    for f in range(64):
        i,j=divmod(f,8);sheet[i*C:i*C+C,j*C:j*C+C]=fr[f]
    Image.fromarray(np.round(sheet*255).clip(0,255).astype('uint8'),'RGBA').save('explosion.png')
if __name__=='__main__': [globals()[k]() for k in (sys.argv[1:] or ['telegraph','material','explosion'])]
