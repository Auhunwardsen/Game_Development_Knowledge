import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,sosfiltfilt,sosfilt,lfilter,resample_poly
SR=48000
def bp(x,lo,hi,o=2):
    return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def save(n,x): wavfile.write(n,SR,np.round(np.clip(x,-1,1)*32767).astype(np.int16))
def tp(x): return np.abs(resample_poly(x,8,1)).max()
def fades(n,a,r):
    w=np.ones(n);a=max(1,int(a*SR));r=int(r*SR)
    w[:a]*=.5-.5*np.cos(np.pi*np.arange(a)/a);w[-r:]*=.5+.5*np.cos(np.pi*np.arange(1,r+1)/r);return w
def rms(x): return np.sqrt(np.mean(x*x))
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def lufs(x):
    y=kw(x)**2;n=int(.4*SR);h=n//4
    p=np.array([y[i:i+n].mean() for i in range(0,len(y)-n+1,h)])+1e-15
    L=lambda q:-.691+10*np.log10(q)
    p=p[L(p)>-70];p=p[L(p)>L(p.mean())-10];return L(p.mean())

def impact():
    r=np.random.default_rng(11);f0,tau=79.464,.082;n=int(1.4*SR);t=np.arange(n)/SR
    f=f0*(1+.55*np.exp(-t/.007));ph=2*np.pi*np.cumsum(f)/SR
    x=np.sin(ph)*np.exp(-t/tau)
    for m,a,k in [(2.0,.24,.6),(3.17,.16,.42),(4.71,.11,.3),(7.3,.07,.2)]:
        x+=a*np.sin(m*ph+r.uniform(0,6))*np.exp(-t/(tau*k))
    w=r.standard_normal(n)
    q=bp(w,1500,9000);x+=.42*q/rms(q)*np.exp(-t/.0045)
    q=bp(r.standard_normal(n),250,1600);x+=.2*q/rms(q)*np.exp(-t/.022)
    q=bp(r.standard_normal(n),150,2500);x+=.012*q/rms(q)*np.exp(-t/.17)*(1-np.exp(-t/.02))
    x=np.tanh(1.1*x)/np.tanh(1.1)
    x=hp(x,22)*fades(n,.0004,.25)
    save('impact.wav',x*10**(-1.2/20)/tp(x))

def footsteps(takes=6):
    r=np.random.default_rng(5);n=SR//2;t=np.arange(n)/SR;out=[]
    for k in range(takes):
        x=np.zeros(n);toe=r.uniform(.095,.13)
        for t0,g,ff in [(.004,1,r.uniform(88,102)),(toe,r.uniform(.42,.58),r.uniform(120,145))]:
            u=np.clip(t-t0,0,None);on=t>=t0
            x+=on*g*.55*np.sin(2*np.pi*ff*u*(1+.15*np.exp(-u/.01)))*np.exp(-u/.026)*(1-np.exp(-u/.0012))
            q=bp(r.standard_normal(n),350,5200);x+=on*g*.17*q/rms(q)*np.exp(-u/.02)
            for _ in range(int(r.integers(30,40))):      # gravel grains
                d=t0+r.exponential(.028)
                if d>.3: continue
                i=int(d*SR);m=int(.02*SR);v=np.arange(m)/SR
                fc=np.exp(r.uniform(np.log(1100),np.log(6200)))
                x[i:i+m]+=g*.33*r.uniform(.25,1)*np.exp(-(d-t0)/.05)*np.sin(2*np.pi*fc*v+r.uniform(0,6))*np.exp(-v/r.uniform(.0008,.003))*(1-np.exp(-v/.0001))
        q=bp(r.standard_normal(n),900,5000)              # scuff between heel and toe
        x+=.045*q/rms(q)*np.exp(-((t-.07)/.035)**2)
        w=np.ones(n);a,b=int(.32*SR),int(.45*SR);w[a:b]=.5+.5*np.cos(np.pi*np.arange(b-a)/(b-a));w[b:]=0
        x=hp(x,40)*w*np.minimum(1,t/.002);out.append(x/rms(x))
    g=10**(np.array([.5,-.9,.2,-.4,.9,-.3])/20)
    x=np.concatenate([a*b for a,b in zip(out,g)])
    save('footsteps.wav',x*10**(-3/20)/tp(x))

def mix():
    r=np.random.default_rng(23);N=12*SR;T=np.arange(N)/SR
    segs=[(1.369,4.369),(6.369,9.369)];ev=[(5.069,1.),(5.769,.25),(10.169,1.),(10.869,.25)]
    V=[(730,1090,2440),(530,1840,2480),(300,2200,2950),(570,840,2410),(440,1020,2240),(660,1720,2410),(390,1990,2550)]
    sp=np.zeros(N)
    for a,b in segs:
        i0,n=int(round(a*SR)),int(round((b-a)*SR));t=np.arange(n)/SR;s=np.zeros(n)
        d=r.uniform(.8,1.2,14);c=np.r_[0,np.cumsum(d)/d.sum()]*n
        f0=128*(1-.13*t/t[-1])*(1+.07*np.sin(2*np.pi*.8*t+1)+.012*np.sin(2*np.pi*5.1*t))
        ph=np.cumsum(f0)/SR;src=np.zeros(n)
        for h in range(1,38): src+=np.sin(2*np.pi*h*ph)/h**1.1*(h*f0<5000)
        last=-1
        for j in range(14):
            p,q=int(c[j]),int(c[j+1]);m=q-p;v=r.integers(len(V))
            if v==last: v=(v+1)%len(V)
            last=v;pad=2000;lo=max(0,p-pad);y=np.zeros(q-lo)
            for F,g,B in zip(V[v],(1,.55,.3),(90,120,180)):
                R=np.exp(-np.pi*B/SR);y+=g*lfilter([1-R],[1,-2*R*np.cos(2*np.pi*F/SR),R*R],src[lo:q])
            y=y[p-lo:];y/=rms(y);z=np.arange(m)/SR;L=m/SR
            e=np.clip(z/.03,0,1)*np.clip((L-z)/.05,0,1);e=.1+.9*np.sin(np.pi/2*e)**2
            s[p:q]+=y*e*r.uniform(.85,1.1)
            if j%3==1:
                q2=bp(r.standard_normal(m),3200,8000);s[p:q]+=.35*q2/rms(q2)*np.exp(-((z-.03)/.018)**2)
        s=hp(s,85)*fades(n,.012,.03);s=1.6*np.tanh(s/1.6)
        sp[i0:i0+n]=s
    # music bed: sustained chords with soft pulse, low-mid focused
    mu=np.zeros(N);ch=[(110,164.81,220,261.63,329.63),(87.31,174.61,220,261.63,349.23),(130.81,196,261.63,329.63,392),(98,196,246.94,293.66,392)]
    for k in range(4):
        z=T-3*k;e=np.clip((z+.15)/.3,0,1)*np.clip((3.15-z)/.3,0,1);e=np.sin(np.pi/2*e)
        for f in ch[k]:
            for det in (-.0025,.0025):
                p0=r.uniform(0,6)
                for h in range(1,6): mu+=e*np.sin(2*np.pi*f*h*(1+det)*T+p0*h)/h**1.8*(110/f)**.3
    for b in range(24):
        z=T-.5*b;f=ch[b//6][[2,3,4,3][b%4]]*2;zz=np.clip(z,0,None)
        mu+=(z>=0)*1.1*np.sin(2*np.pi*f*zz)*np.exp(-zz/.22)*(1-np.exp(-zz/.004))
    mu=hp(mu,50);mu/=rms(mu);mu*=fades(N,.03,.03)
    # ducking gain in dB: 90 ms look-ahead attack, 400 ms release, -10 dB
    D=np.zeros(N)
    for a,b in segs:
        x=np.interp(T,[a-.09,a+.02,b+.08,b+.48],[0,1,1,0]);D+=.5-.5*np.cos(np.pi*x)
    fx=np.zeros(N)
    n=int(.6*SR);t=np.arange(n)/SR;q=bp(r.standard_normal(n),700,7000);q2=bp(r.standard_normal(n),300,3000)
    hit=.8*np.sin(2*np.pi*(95*t+1.2*(1-np.exp(-t/.02))))*np.exp(-t/.09)+.3*q/rms(q)*np.exp(-t/.018)+.17*q2/rms(q2)*np.exp(-t/.08)
    hit=np.tanh(1.3*hit)*fades(n,.0005,.15);hit/=np.abs(hit).max()
    for a,g in ev:
        i=int(round(a*SR));fx[i:i+n]+=g*hit[:N-i]
    def lev(x,m,L): return x*10**((L-(-.691+10*np.log10((kw(x)**2)[m].mean())))/20)
    sm=(sp!=0);S=lev(sp,sm,-15.2);M=lev(mu,np.ones(N,bool),-26.8)*10**(-10*D/20);F=.62*fx
    for _ in range(6):
        g=10**((-16-lufs(S+M+F))/20);S*=g;M*=g;F*=g
    X=np.stack([S,M,F],1);s=X.sum(1)
    print('mix lufs',lufs(s),'TP dB',20*np.log10(tp(s)),'fx peak',np.abs(F).max(),'speech pk',np.abs(S).max())
    d=lambda y,a,b:round(20*np.log10(rms(y[int(a*SR):int(b*SR)])),1)
    print('speech/music in speech',d(S,1.5,4.3),d(M,1.5,4.3),'music open',d(M,.2,1.2),d(M,4.95,6.2),d(M,10,11.8))
    for a,g in ev: print('event',g,'fx',d(F,a,a+.1),'music',d(M,a,a+.1))
    save('mix.wav',X)
impact();footsteps();mix()
