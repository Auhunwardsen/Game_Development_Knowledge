import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,lfilter,resample_poly
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from scipy.io import wavfile
SR=48000; rng=np.random.default_rng(3777)
def bp(x,lo,hi,o=2):
    if lo is None: s=butter(o,hi,'low',fs=SR,output='sos')
    elif hi is None: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    return sosfilt(s,x)
def norm(x): return x/np.abs(x).max()
def fade(x,a,b):
    x=x.copy(); a=int(a*SR); b=int(b*SR)
    if a: x[:a]*=np.sin(np.linspace(0,np.pi/2,a))**2
    if b: x[-b:]*=np.cos(np.linspace(0,np.pi/2,b))**2
    return x
def save(n,x):
    x=np.round(x*32767); assert np.abs(x).max()<32767
    wavfile.write(n,SR,x.astype(np.int16))
def tp(x): return 20*np.log10(np.abs(resample_poly(x,8,1)).max())
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,0.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,0.99007225036621],x)
def lufs(x):
    y=kw(x)**2; w=19200; h=4800
    p=np.array([y[i:i+w].mean() for i in range(0,len(y)-w+1,h)])+1e-15
    L=-.691+10*np.log10(p); g=p[L>-70]
    r=-.691+10*np.log10(g.mean())-10
    return -.691+10*np.log10(p[(L>-70)&(L>r)].mean())

def hit(f,tau,n,r):
    t=np.arange(n)/SR
    ph=2*np.pi*(f*t+f*.6*.006*(1-np.exp(-t/.006)))      # fast settling pitch
    body=np.sin(ph)*np.exp(-t/tau)
    for k,a,d in[(2,.30,.7),(3.02,.20,.55),(5.13,.30,.5),(7.4,.26,.42),(11.2,.20,.32),(16.7,.13,.24)]:
        body+=a*np.sin(k*ph+r.uniform(0,.5))*np.exp(-t/(tau*d))
    body*=1-np.exp(-t/.0008)
    nz=r.standard_normal(n)
    click=norm(bp(nz,2200,11000))*np.exp(-t/.0035)
    crack=norm(bp(r.standard_normal(n),500,3500))*np.exp(-t/.018)
    tail=norm(bp(r.standard_normal(n),250,2400))*np.exp(-t/(tau*.8))
    x=.8*body+2.6*click+2.3*crack+.09*tail
    return np.tanh(1.1*x)

if __name__=='__main__':
    # ---- impact
    n=int(1.4*SR); x=hit(108.61,.117,n,rng)
    x=sosfiltfilt(butter(2,30,'high',fs=SR,output='sos'),x); x[:24]*=np.linspace(0,1,24)
    x=fade(x,0,.25); x-=x.mean()*np.hanning(n)*2; save('impact.wav',norm(x)*10**(-1.5/20))
    # ---- footsteps: gravelly dirt path
    S=SR//2; takes=[]
    def take(r):
        f=r.uniform(95,165); dt=r.uniform(.05,.17); hv=r.uniform(.45,1); tv=r.uniform(.25,1.05); br=r.uniform(.8,1.35)
        d1,d2=r.uniform(.010,.026),r.uniform(.014,.045); th0=r.uniform(.2,.5)
        t=np.arange(S)/SR; y=np.zeros(S); t0=.004
        def add(t0,sig):
            k=int(t0*SR); m=min(S-k,len(sig)); y[k:k+m]+=sig[:m]
        def contact(f,a,d):
            th=np.sin(2*np.pi*(f*t+f*.005*(1-np.exp(-t/.01)))+r.uniform(0,6))*np.exp(-t/.022)*th0
            return a*(1-np.exp(-t/.0012))*(th+norm(bp(r.standard_normal(S),380*br,2600*br))*np.exp(-t/d))
        add(t0,contact(f,hv,d1)); add(t0+dt,contact(f*1.35,tv,d2))
        c=r.uniform(.02,.17); w=r.uniform(.02,.05)
        for _ in range(r.integers(38,64)):          # grit grains
            tg=t0+abs(r.normal(c,w)); fc=r.uniform(1400,5200)*br**.5
            if tg>.33: continue
            tt=np.arange(600)/SR
            add(tg,r.lognormal(-1.8,.6)*np.sin(2*np.pi*fc*tt+r.uniform(0,6))*np.exp(-tt/r.uniform(.0008,.0025))*np.minimum(1,tt/.0002))
        return fade(bp(y,60,None),.002,.12)
    def feat(y):
        e=np.sqrt(np.maximum(0,uniform_filter1d(y**2,480)))[::48]; m=np.sqrt(np.maximum(0,uniform_filter1d(np.abs(np.fft.rfft(y))**2,50)))[::25][:400]
        z=lambda v:(v-v.mean())/np.linalg.norm(v-v.mean()); return z(e),z(m),(np.arange(400)*50*m**2).sum()/(m**2).sum()
    pool=[take(np.random.default_rng(9000+i)) for i in range(260)]; ft=[feat(y) for y in pool]
    # same surface (similar brightness) and an immediate heel strike, then least-alike six
    ok=[i for i in range(260) if 1050<ft[i][2]<1900 and np.argmax(np.abs(pool[i])>.25*np.abs(pool[i]).max())<720]
    D=np.array([[max(ft[i][0]@ft[j][0],ft[i][1]@ft[j][1]) for j in ok] for i in ok]); best=(9,None)
    for s0 in range(len(ok)):
        c=[s0]
        while len(c)<6: q=D[:,c].max(1); q[c]=9; c.append(int(q.argmin()))
        v=max(D[i,j] for i in c for j in c if i!=j); best=min(best,(v,c),key=lambda z:z[0])
    print('pool',len(ok),'worst likeness',best[0]); takes=[pool[ok[i]] for i in best[1]]
    lv=[0,-.6,.4,-.9,-.3,.6]; out=[]
    for y,l in zip(takes,lv):
        y=y/np.sqrt((kw(y)**2).mean())*10**(l/20); pk=np.abs(y).max(); out.append(y)
    # soft-tame the peaks so takes sit level
    m=np.median([np.abs(y).max() for y in out])
    out=[np.tanh(y/m*1.1) for y in out]
    out=[y/np.sqrt((kw(y)**2).mean())*10**(l/20) for y,l in zip(out,lv)]
    out=[fade(y-y.mean(),.002,.1) for y in out]
    x=np.concatenate(out); save('footsteps.wav',norm(x)*10**(-2/20))
    # ---- mix
    N=12*SR; T=np.arange(N)/SR
    sp_t=[(1.249,4.249),(6.249,9.249)]; ev=[(4.949,1),(5.649,.25),(10.049,1),(10.749,.25)]
    F=[(730,1090,2440),(530,1840,2480),(300,2200,2950),(570,840,2410),(440,1020,2240),(490,1350,1690),(660,1720,2410),(320,900,2240)]
    speech=np.zeros(N)
    for li,(a,b) in enumerate(sp_t):
        r=np.random.default_rng(50+li); i0=round(a*SR); n=round((b-a)*SR); t=np.arange(n)/SR
        ns=14; ed=np.cumsum(r.uniform(.8,1.25,ns)); ed=np.r_[0,ed/ed[-1]]*(b-a)
        f0=(128 if li==0 else 122)*(1.12-.2*t/(b-a))*(1+.05*np.sin(2*np.pi*1.3*t+li)+.012*np.sin(2*np.pi*5.1*t))
        ph=np.cumsum(f0)/SR; src=2*(ph%1)-1; src=bp(src,None,2500,1)+.03*r.standard_normal(n)
        env=np.zeros(n); fric=np.zeros(n); seq=r.integers(0,8,ns); y=np.zeros(n); wsum=np.zeros(n)
        for k in range(ns):
            u=(t-ed[k])/(ed[k+1]-ed[k]); inn=(u>=0)&(u<1)
            env[inn]=(.16+.84*np.sin(np.pi*u[inn]**.75)**.7)*r.uniform(.85,1)
            if r.random()<.5: fric[inn]=np.exp(-((u[inn]-.06)/.07)**2)
            w=1/(1+np.exp(-(t-ed[k])/.012))/(1+np.exp((t-ed[k+1])/.012)) # crossfaded vowels
            v=np.zeros(n)
            for fc,bw,g in zip(F[seq[k]],(90,120,170),(1,.6,.35)):
                p=np.exp(-np.pi*bw/SR); v+=g*lfilter([1-p],[1,-2*p*np.cos(2*np.pi*fc/SR),p*p],src)
            y+=w*v/np.sqrt((v**2).mean())
        y=y*env+1.0*fric*bp(r.standard_normal(n),3500,8500)
        y=bp(y,90,10000); y=bp(np.tanh(y/2.2),80,None); y=fade(y,.012,.03)
        speech[i0:i0+n]=y/np.sqrt((kw(y)**2).mean())
    music=np.zeros(N); ch=[(57,64,69,72),(53,60,69,72),(55,62,67,71),(52,59,67,71)]
    hz=lambda m:440*2**((m-69)/12)
    for k in range(8):                              # 1.5 s chords, 80 bpm
        w=np.clip((T-k*1.5)/.12+.5,0,1)*np.clip(((k+1)*1.5-T)/.12+.5,0,1); w=np.sin(w*np.pi/2)
        for m in ch[k%4]:
            for dt in(-.0025,.0025):
                for h in range(1,6): music+=w*.2/h**1.5*np.sin(2*np.pi*hz(m)*(1+dt)*h*T+k+h+m)
        for q in range(4):
            i=int((k*1.5+q*.375)*SR); tt=T[:N-i]; f=hz(ch[k%4][[0,2,1,3][q]]+12)
            music[i:]+=.28*np.sin(2*np.pi*f*tt+.8*np.exp(-tt/.1)*np.sin(4*np.pi*f*tt))*np.exp(-tt/.22)*np.minimum(1,tt/.006)
    music=bp(music,70,None)
    lev=np.sqrt(uniform_filter1d(kw(music)**2,SR)); music/=lev
    duck=np.zeros(N)
    for a,b in sp_t:
        up=np.clip((T-(a-.30))/.28,0,1); dn=np.clip((b+.5-T)/.45,0,1)
        s=lambda z:z*z*(3-2*z); duck=np.maximum(duck,s(up)*s(dn))
    music*=10**(-12*duck/20); music=fade(music,.05,.5)
    fx=np.zeros(N)
    for k,(a,s) in enumerate(ev):
        i=round(a*SR); n=int(.68*SR); h=hit(92,.11,n,np.random.default_rng(700+k//2)); h=fade(h,.0004,.2)
        fx[i:i+n]+=s*norm(h)
    fx=bp(fx,35,None,1)
    st=np.stack([speech*10**(-15.0/20),music*10**(-25.5/20),fx*.70],1)
    def master(g):
        s=st*g; m=s.sum(1); c=10**(-1.8/20)
        os=np.abs(resample_poly(m,4,1)).reshape(-1,4).max(1)
        gr=np.minimum(1,c/np.maximum(os,1e-9)); w=241
        gr=uniform_filter1d(minimum_filter1d(gr,2*w+1),w)  # look-ahead, one gain for all stems
        return s*gr[:,None],gr
    g=1
    for _ in range(12):
        o,gr=master(g); g*=10**((-16-lufs(o.sum(1)))/20)
    o,gr=master(g); save('mix.wav',o); print('limiter min gain dB',20*np.log10(gr.min()),'g',g)
