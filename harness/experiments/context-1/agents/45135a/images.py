import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter as G,map_coordinates,distance_transform_edt as edt
ss=lambda a,b,x:(lambda u:u*u*(3-2*u))(np.clip((x-a)/(b-a),0,1))
def bleed(rgb,a,thr=2/255):
    i=edt(a<=thr,return_distances=False,return_indices=True);return rgb[i[0],i[1]]
def u8(x): return np.round(np.clip(x,0,1)*255).astype(np.uint8)

def explosion(cell=96):
    r=np.random.default_rng(8);K=128
    def noise(sig):
        n=G(r.standard_normal((K,)*3),sig,mode='wrap');return (n/n.std()).astype(np.float32)
    n1,n2,n3=noise(9),noise(4.5),noise(2.2)
    fbm=.35*n1+.42*n2+.23*n3; bil=1-(.5*abs(n1)+.32*abs(n2)+.18*abs(n3))   # billow
    S=2;P=cell*S;Z=44;c=(np.arange(P)+.5)/P*2-1;zc=(np.arange(Z)+.5)/Z*2-1
    y,x,z=np.meshgrid(c,c,zc,indexing='ij');y,x,z=[q.astype(np.float32) for q in(y,x,z)]
    ns=22;an=r.uniform(0,2*np.pi,ns);sv=r.uniform(.55,.95,ns);sl=r.uniform(.3,.65,ns)
    sheet=np.zeros((8*cell,8*cell,4));H=[]
    for f in range(64):
        u=f/63;R=.24+.55*(1-np.exp(-(f+.3)/4.5))+.13*u;cy=.05-.10*u
        Y=y-cy;rr=np.sqrt(x*x+Y*Y+z*z)
        q=np.stack([Y/R,x/R,z/R])*36+np.array([30+u*14,90,50],np.float32)[:,None,None,None]
        b=map_coordinates(bil,q,order=1,mode='grid-wrap');n=map_coordinates(fbm,q*1.35+20,order=1,mode='grid-wrap')
        e=R*(1+.30*(b-.45)+.05*n)-rr                                # signed inside distance
        ero=ss(.3,1.05,u)
        den=ss(0,.09+.25*ero,e-ero*.12*(1+1.3*n))*(1-.75*ero)*(.75+.25*b)
        den*=17*(1-ss(.35,1,u))+1.2
        heat=1.45*np.exp(-f/11.)+.25*np.exp(-f/3.)
        T=heat*(1-.5*np.clip(rr/R,0,1.2)**2+.24*n-.28*(b-.5)*(1+u))
        dz=2/Z;tau=np.cumsum(den,2)*dz;tr=np.exp(-(tau-den*dz));ab=1-np.exp(-den*dz);w=tr*ab
        sh=np.exp(-.55*(np.cumsum(den,0)*2/P))                    # light from above
        lit=.17+.42*sh
        em=lambda a,b_:ss(a,b_,T)
        col=[]
        for alb,(a0,a1,g) in zip((.86,.80,.77),((.16,.62,1.25),(.34,.98,1.02),(.66,1.32,.92))):
            e_=em(a0,a1);col.append((w*(alb*lit*(1-e_)+g*e_)).sum(2))
        A=w.sum(2);C=np.stack(col,2)
        fl=np.exp(-f/1.6)                                          # flash glow
        r2=np.sqrt(x[:,:,0]**2+Y[:,:,0]**2);gl=fl*np.exp(-(r2/(R*.95))**2*1.6)*(1-ss(.6,.9,r2))
        ga=.85*gl;C=C*(1-ga[...,None])+ga[...,None]*np.array([1,.9,.62]);A=A*(1-ga)+ga
        if f<30:                                                   # sparks
            t=(f+.6)/30;px,py=x[:,:,0],y[:,:,0]
            for k in range(ns):
                if t>sl[k]*1.5: continue
                d=sv[k]*(1-np.exp(-4*t));X=np.cos(an[k])*d*.9;Yy=cy+np.sin(an[k])*d*.8+.22*t*t
                L=.05*(1-t);dx,dy=px-X,py-Yy;al=dx*np.cos(an[k])+dy*np.sin(an[k]);pe=-dx*np.sin(an[k])+dy*np.cos(an[k])
                s=np.exp(-(al/(L+.012))**2-(pe/.012)**2)*(1-ss(.7,1.5,t/sl[k]))*(1-ss(.86,.93,np.maximum(abs(px),abs(py))))
                s=s[...,None];C=C*(1-s)+s*np.array([1,.72-.3*t,.3-.2*t]);A=A*(1-s[...,0])+s[...,0]
        pool=lambda q:q.reshape(cell,S,cell,S,-1).mean((1,3))
        C=pool(C);A=pool(A)[...,0]
        rgb=np.clip(C/np.maximum(A,1e-4)[...,None],0,1)
        cc=(np.arange(cell)+.5)/cell*2-1;m=np.maximum(abs(cc)[:,None],abs(cc)[None])
        A=A*(1-ss(.86,.94,m))*(1-ss(.5,1.08,u));A[A<1.5/255]=0
        if (A>2/255).any(): rgb=bleed(rgb,A);last=rgb
        else: rgb=last
        i,j=divmod(f,8);sheet[i*cell:(i+1)*cell,j*cell:(j+1)*cell]=np.dstack([rgb,A])
        lum=(rgb@[.2126,.7152,.0722]*A).sum()
        H.append((f,round(A.sum()),round(lum),round(A.max(),3),round((rgb*A[...,None]).sum((0,1))[0]/max((rgb*A[...,None]).sum((0,1))[2],1e-6),2)))
    print(*H[::3],H[-1]);Image.fromarray(u8(sheet),'RGBA').save('explosion.png')

def telegraph():
    S=8;P=256*S;c=(np.arange(P)+.5)/S-128;x,y=np.meshgrid(c,c);r=np.hypot(x,y);th=np.arctan2(y,x);ppm=25.6
    def comp(R,kind):
        ins=r<=R;a=np.zeros_like(r);col=np.zeros(r.shape+(3,))
        def lay(m,c_,al): a[m]=al;col[m]=c_
        if kind=='danger':
            m_,k_,l_=(.93,.16,.06),(.20,.02,.02),(1.,.62,.30)
            lay(ins,m_,.38)
            lay(ins&(((x+y)/np.sqrt(2)/9)%1<.45),m_,.60)                       # hazard stripes
            n=12;ph=((th/(2*np.pi)*n)%1-.5)*2*np.pi/n*r;dep=r-(R-23)
            lay(ins&(dep>0)&(abs(ph)<dep*.5+0),m_,.95)                          # inward spikes
            lay(ins&(r>R-9),k_,.95);lay(ins&(r>R-7.5),m_,1.);lay(ins&(r>R-1.5),k_,.95)
            for s in(1,-1):
                d=abs(x+s*y)/np.sqrt(2);lay((d<6.5)&(r<24),k_,.9)
            for s in(1,-1):
                d=abs(x+s*y)/np.sqrt(2);lay((d<4.5)&(r<22),l_,1.)
        else:
            m_,k_=(.25,.86,1.),(.01,.13,.22)
            lay(ins,m_,.20)
            lay(ins&(abs(r-R*.62)<1.6)&((th/(2*np.pi)*24)%1<.5),m_,.7)         # dashed inner ring
            lay(ins&(r>R-9),k_,.95);lay(ins&(r>R-7.5),m_,1.);lay(ins&(r>R-1.5),k_,.95)
            lay((abs(r-20)<6),k_,.85);lay(abs(r-20)<4,m_,1.)                    # open circle = stand here
        al=a.reshape(256,S,256,S).mean((1,3));pm=(col*a[...,None]).reshape(256,S,256,S,3).mean((1,3))
        rgb=pm/np.maximum(al,1e-6)[...,None];return np.dstack([bleed(rgb,al),al])
    im=np.concatenate([comp(2.383*ppm,'danger'),comp(3.912*ppm,'safe')],1)
    Image.fromarray(u8(im),'RGBA').save('telegraph.png')
    for k,R in((0,2.383),(1,3.912)):
        a=im[:,k*256:k*256+256,3];print('radius m',np.sqrt((a>.1).sum()/np.pi)/ppm,(np.where(a[128]>=.5)[0].max()-127)/ppm,'want',R)

def material(n=256,bump=.021,paint=(.609,.219,.314)):
    r=np.random.default_rng(31);k=np.fft.fftfreq(n)*n;kr=np.hypot(k[:,None],k[None]);kr[0,0]=1
    def nz(lo,hi,p):
        F=np.fft.fft2(r.standard_normal((n,n)))*kr**-p*(kr>=lo)*np.exp(-(kr/hi)**2);F[0,0]=0
        q=np.fft.ifft2(F).real;return q/q.std()
    big=nz(3,60,1.7);det=nz(12,90,.8);fine=nz(40,110,.2);dirt=nz(2,30,1.5);orange=nz(14,34,.3)
    # periodic scratches
    sc=np.zeros((n,n));yy,xx=np.mgrid[:n,:n]
    for _ in range(26):
        a=r.normal(.5,.5);L=r.uniform(12,45);cx,cy=r.uniform(0,n,2);dx=(xx-cx+n/2)%n-n/2;dy=(yy-cy+n/2)%n-n/2
        al=dx*np.cos(a)+dy*np.sin(a);pe=-dx*np.sin(a)+dy*np.cos(a)+.002*al**2*r.choice([-1,1])
        sc=np.maximum(sc,ss(1.5,.4,pe*0+1.5-0)*0+(1-ss(.4,1.5,abs(pe)))*(1-ss(L*.6,L,abs(al)))*r.uniform(.5,1))
    f=big+.28*det;t=np.quantile(f,.80)
    chip=ss(t-.10,t+.10,f);metal=np.maximum(chip,ss(.55,.8,sc))
    near=np.clip(ss(t-.75,t-.05,f)-chip,0,1)                        # worn rim of the paint
    h=.74+.035*orange+.03*dirt-.05*near
    h=h*(1-metal)+metal*(.26+.045*det+.03*fine)-.10*sc*(1-metal)
    h=G(h,.7,mode='wrap');h=(h-h.min())/(h.max()-h.min());h=.03+.94*h
    # normal from the height as stored
    gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2;gr=(np.roll(h,-1,0)-np.roll(h,1,0))/2;s=bump*n
    N=np.dstack([-gx*s,gr*s,np.ones_like(h)]);N/=np.linalg.norm(N,axis=2,keepdims=True)
    cav=sum(np.clip(G(h,q,mode='wrap')-h,0,None)*w for q,w in((2,.9),(5,.8),(11,.5)));ao=np.clip(1-1.1*cav,.35,1)
    P=np.array(paint)*(1+.045*np.clip(dirt,-2,2)+.02*fine)[...,None]
    P=P*(1-.10*near[...,None])+.10*near[...,None]*.62
    M=np.array([.77,.765,.75])*(1+.025*det+.02*fine)[...,None]
    m=metal[...,None];B=P*(1-m)+M*m
    ro=(.46+.05*dirt+.02*fine+.12*near)*(1-metal)+metal*(.31+.045*det+.03*fine)
    ro=np.clip(ro,.12,.9)
    im=np.concatenate([B,N*.5+.5,np.dstack([ao,ro,metal]),np.dstack([h]*3)],1)
    Image.fromarray(u8(im),'RGB').save('material.png')
    pm=metal<.05;print('metal frac',(metal>.5).mean(),'mid',((metal>.1)&(metal<.9)).mean(),'paint median',np.median(B[pm],0),'ao',ao.min(),ao.mean(),'rough',ro[pm].mean(),ro[metal>.9].mean(),'nz min',N[...,2].min())
import sys
for q in sys.argv[1:] or ['explosion','telegraph','material']: globals()[q]()
