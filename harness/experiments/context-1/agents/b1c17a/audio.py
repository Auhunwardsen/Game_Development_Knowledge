import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,lfilter
from scipy.io import wavfile
SR=48000
def bp(x,a,b,o=2):
    if a is None: s=butter(o,b,'low',fs=SR,output='sos')
    elif b is None: s=butter(o,a,'high',fs=SR,output='sos')
    else: s=butter(o,[a,b],'band',fs=SR,output='sos')
    return sosfilt(s,x)
def tp(x): return 20*np.log10(np.abs(resample_poly(x,8,1)).max()+1e-12)
def fade(x,n):
    x=x.copy(); x[-n:]*=.5+.5*np.cos(np.linspace(0,np.pi,n)); return x
def save(n,x,seed=0):
    d=np.random.default_rng(seed).triangular(-1,0,1,x.shape)*(np.abs(x)>0)
    d*= np.abs(x)>2/32768   # keep digital silence clean
    wavfile.write(n,SR,np.clip(np.round(x*32767+d*.5),-32768,32767).astype(np.int16))
def impact(f0,tau,dur,seed,bright=1.):
    r=np.random.default_rng(seed);n=int(round(dur*SR));t=np.arange(n)/SR
    ph=2*np.pi*(f0*t+f0*.7*.011*(1-np.exp(-t/.011)))
    at=1-np.exp(-t/.0006)
    x=np.sin(ph+.5)*np.exp(-t/tau)*at
    for k,a,d in [(1.59,.30,.62),(2.32,.24,.45),(3.47,.19,.32),(5.13,.14,.22),(7.9,.10,.15),(12.3,.08,.10),(19.7,.05,.07)]:
        x+=bright**.5*a*np.sin(k*ph+r.uniform(0,6.28))*np.exp(-t/(tau*d))*at
    w=r.standard_normal(n)
    x+=bright*.55*bp(w,1800,11000)*np.exp(-t/.0045)
    x+=bright*.55*bp(r.standard_normal(n),350,2600)*np.exp(-t/(tau*.24))
    # sparse debris grains following the hit
    for _ in range(14):
        s=.012+r.exponential(tau*.6);i=int(s*SR);m=int(.012*SR)
        if i+m<n:
            g=bp(r.standard_normal(m),r.uniform(1200,3000),r.uniform(4000,8000),1)*np.exp(-np.arange(m)/SR/.002)
            x[i:i+m]+=bright*.13*np.exp(-s/tau)*g
    x=np.tanh(1.3*x); x=bp(x,28,None)
    x*=np.minimum(1,np.arange(n)/12)
    return fade(x,int(.25*n))
def Kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def lufs(x):
    y=Kw(x)**2;L=19200;h=4800
    p=np.array([y[i:i+L].mean() for i in range(0,len(y)-L+1,h)])+1e-15
    l=-.691+10*np.log10(p);p=p[l>-70];l=l[l>-70]
    g=-.691+10*np.log10(p.mean())-10
    return -.691+10*np.log10(p[l>g].mean())
def step(r,surf):
    n=SR//2;t=np.arange(n)/SR;x=np.zeros(n)
    def hit(t0,g,f,br):
        i=int(t0*SR);u=t[:n-i];m=len(u);a=1-np.exp(-u/.0009)
        y=1.0*np.sin(2*np.pi*f*u*(1+.0)+2*np.pi*f*.4*.012*(1-np.exp(-u/.012)))*np.exp(-u/.024)*a
        y+=.35*np.sin(2*np.pi*f*2.63*u+r.uniform(0,6))*np.exp(-u/.014)*a
        y+=.9*bp(r.standard_normal(m),350,1500,1)*np.exp(-u/.016)*a
        y+=br*bp(r.standard_normal(m),1600,7500,1)*np.exp(-u/.009)*a
        x[i:]+=g*y
    f=surf*2**(r.uniform(-1.6,1.6)/12)
    d=r.uniform(.075,.105)
    hit(.004,1.,f,r.uniform(.6,.9)); hit(.004+d,r.uniform(.42,.6),f*r.uniform(1.25,1.45),r.uniform(.7,1.))
    # grit scuff between heel and toe, rolling off after toe
    e=np.interp(t,[0,.015,d,d+.05,d+.19],[0,.5,1,.45,0])**1.5
    x+=.16*bp(r.standard_normal(n),r.uniform(1800,2400),r.uniform(6000,8000),1)*e
    for _ in range(r.integers(12,20)):
        s=r.uniform(.02,d+.11);i=int(s*SR);m=300
        x[i:i+m]+=r.uniform(.08,.3)*bp(r.standard_normal(m),2200,8000,1)*np.exp(-np.arange(m)/45)
    x=bp(np.tanh(x),45,None); x[int(.38*SR):]=0
    x[:int(.38*SR)]=fade(x[:int(.38*SR)],int(.12*SR))
    return x
def speech(dur,r):
    n=int(round(dur*SR));t=np.arange(n)/SR
    nz=int(round(dur/.21));ed=np.linspace(0,dur,nz+1);ed[1:-1]+=r.uniform(-.03,.03,nz-1)
    V=[(700,1150,2500),(300,2200,2950),(480,1850,2550),(520,900,2450),(330,950,2300),(620,1700,2450)]
    kt=[];F=[];amp=np.zeros(n);fr=np.zeros(n)
    for i in range(nz):
        a,b=ed[i],ed[i+1];v=V[r.integers(6)];kt+=[a+.05,b-.05];F+=[v,V[(V.index(v)+r.integers(0,2))%6]]
        u=(t-a)/(b-a);m=(u>=0)&(u<1);acc=r.uniform(.75,1.)
        amp[m]+=(acc*np.minimum(1,np.minimum(u/.18+.05,(1-u)/.3+.10)))[m]
        if r.random()<.55 and i: fr+=r.uniform(.12,.25)*np.exp(-((t-a)/.022)**2)
    F=np.array(F);trk=[np.interp(t,kt,F[:,k]) for k in range(3)]
    f0=118*(1.12-.2*t/dur)*(1+.08*np.sin(2*np.pi*.9*t+1)+.035*np.sin(2*np.pi*2.7*t)+.006*np.sin(2*np.pi*5.3*t))
    ph=2*np.pi*np.cumsum(f0)/SR;x=np.zeros(n)
    for h in range(1,42):
        fh=h*f0
        g=sum(a/(1+((fh-c)/w)**2) for a,c,w in zip((1,.55,.3,.12),trk+[3500],(75,100,140,220)))+.012
        x+=g*h**-.45*np.sin(h*ph+.35*h*h%6.28)*(fh<5000)
    x=x/np.sqrt(np.mean(x**2)); 
    x=x*amp+bp(r.standard_normal(n),3500,8500)*fr*2.2+.02*bp(r.standard_normal(n),1500,6000)*amp
    x=bp(x,80,None)
    x=np.tanh(x*.55)
    k=int(.008*SR);x[:k]*=np.linspace(0,1,k);return fade(x,int(.02*SR))
def music(n,r):
    t=np.arange(n)/SR;x=np.zeros(n);ch=[[45,57,60,64,71],[41,57,60,65,72],[48,55,60,64,67],[43,55,59,62,69]]
    for c in range(-1,5):
        s=c*2.5;u=t-s;e=np.clip(u/.5,0,1)*np.clip((3.-u)/.5,0,1);e=np.sin(e*np.pi/2)
        for j,m in enumerate(ch[c%4]):
            f=440*2**((m-69)/12)
            for det in (-.0025,.0025):
                for h in range(1,9):
                    if f*h<5000:x+=e*(.9 if j==0 else .55)*h**-1.5*np.sin(2*np.pi*f*h*(1+det)*t+r.uniform(0,6.28))
    b=.3125
    for i in range(int(12/b)):
        m=ch[int(i*b//2.5)%4][1+[0,2,1,3][i%4]]+12;f=440*2**((m-69)/12);u=t-i*b;q=u>=0;v=u[q]
        x[q]+=1.0*np.exp(-v/.22)*(1-np.exp(-v/.004))*(np.sin(2*np.pi*f*v)+.35*np.sin(4*np.pi*f*v)*np.exp(-v/.1))
    x=bp(x,45,None);ed=int(.03*SR);x[:ed]*=np.linspace(0,1,ed);return fade(x,int(.12*SR))
if __name__=='__main__':
    x=impact(108.61,.117,1.4,3);x*=10**((-1.5-tp(x))/20);save('impact.wav',x,1)
    r=np.random.default_rng(11);out=[]
    lv=[0,-1.1,.5,-.5,.9,-.9]
    for i in range(6):
        s=step(r,92);e=np.sqrt(np.mean(Kw(s)**2));out.append(s/e*10**(lv[i]/20))
    x=np.concatenate(out);x*=10**((-3-tp(x))/20);save('footsteps.wav',x,2)
    n=12*SR;t=np.arange(n)/SR;r=np.random.default_rng(5)
    sp=[(1.249,4.249),(6.249,9.249)];ev=[(4.949,1.),(5.649,.25),(10.049,1.),(10.749,.25)]
    S=np.zeros(n)
    for a,b in sp:
        y=speech(b-a,r);i=round(a*SR);S[i:i+len(y)]=y
    M=music(n,r)
    d=np.zeros(n)
    sm=lambda u:u*u*(3-2*u)
    for a,b in sp: d=np.minimum(d,-12*sm(np.clip((t-a+.12)/.12,0,1))*sm(np.clip((b+.5-t)/.45,0,1)))
    for a,g in ev: d+=-4*g*sm(np.clip((t-a+.01)/.01,0,1))*sm(np.clip((a+.4-t)/.3,0,1))
    E=np.zeros(n)
    for k,(a,g) in enumerate(ev):
        y=impact(96,.10,.65,40+k);y*=g*10**(-tp(y)/20);i=round(a*SR);E[i:i+len(y)]+=y
    act=lambda x,m:-.691+10*np.log10(np.mean(Kw(x)[m]**2))
    q=np.zeros(n,bool)
    for a,b in sp:q|=(t>=a)&(t<b)
    S*=10**((-15.5-act(S,q))/20); M*=10**((-22.5-act(M,~q))/20);M*=10**(d/20);E*=10**(-4.2/20)
    T=np.stack([S,M,E],1)
    for _ in range(4): T*=10**((-16-lufs(T.sum(1)))/20)
    save('mix.wav',T,4)
    def rd(f):return wavfile.read(f)[1]/32768
    x=rd('impact.wav');print('impact',x.shape,tp(x),'dc',x.mean())
    env=np.sqrt(sosfiltfilt(butter(2,25,'low',fs=SR,output='sos'),x**2).clip(1e-12))
    i=slice(int(.06*SR),int(.45*SR));p=np.polyfit(np.arange(len(x))[i]/SR,np.log(env[i]),1);print('tau',-1/p[0],'onset',np.argmax(abs(x)>.1)/SR,'peak t',abs(x).argmax()/SR)
    X=abs(np.fft.rfft(x,1<<19));fq=np.fft.rfftfreq(1<<19,1/SR);print('f0',fq[X.argmax()],'centroid',(fq*X**2).sum()/(X**2).sum(),'centroid mag',(fq*X).sum()/X.sum())
    x=rd('footsteps.wav');print('steps',x.shape,tp(x))
    q2=x.reshape(6,-1);print([(round(20*np.log10(abs(s).max()),1),round(-.691+10*np.log10(np.mean(Kw(s)**2)),1),round(np.argmax(abs(s)>.05)/48,1),float(abs(s[-2400:]).max())) for s in q2])
    X=abs(np.fft.rfft(q2,axis=1));fq=np.fft.rfftfreq(24000,1/SR);print('cent',(X*fq).sum(1)/X.sum(1),'maxcorr',np.sort(np.corrcoef(q2)-np.eye(6),axis=None)[-1])
    T=rd('mix.wav');m=T.sum(1);print('mix',T.shape,lufs(m),tp(m),'stem tp',[tp(T[:,k]) for k in range(3)])
    g=(t>1.5)&(t<4);o=(t>.2)&(t<1);o2=(t>9.9)&(t<10.03)
    print('speech',act(T[:,0],q),'mus in',act(T[:,1],g),act(T[:,1],(t>6.5)&(t<9)),'mus out',act(T[:,1],o),act(T[:,1],(t>11.1)&(t<11.8)),'ev pk',[20*np.log10(abs(T[int(a*SR):int((a+.3)*SR),2]).max()) for a,_ in ev])
    print('speech peak/rms dB in 50ms max gap', 'silence outside',abs(T[~q,0]).max())
