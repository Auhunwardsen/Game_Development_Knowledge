import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,lfilter,resample_poly
from scipy.io import wavfile
SR=48000
def filt(x,lo=None,hi=None,o=2):
    if lo: x=sosfilt(butter(o,lo,'high',fs=SR,output='sos'),x)
    if hi: x=sosfilt(butter(o,hi,'low',fs=SR,output='sos'),x)
    return x
def tp(x): return 20*np.log10(np.abs(resample_poly(x,8,1)).max()+1e-12)
def save(n,x):
    r=np.random.default_rng(99); d=(r.random(x.shape)-r.random(x.shape))*(np.abs(x)>1e-4)
    wavfile.write(n,SR,np.clip(np.round(x*32767+d*.5),-32768,32767).astype(np.int16))
def lufs(x):
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    y=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y)
    p=np.array([np.mean(y[i:i+19200]**2) for i in range(0,len(y)-19199,4800)]);l=-.691+10*np.log10(p+1e-15)
    k=l>-70; g=-.691+10*np.log10(p[k].mean())-10; k&=l>g
    return -.691+10*np.log10(p[k].mean())
def rel(n,s): # raised-cosine fade out
    w=np.ones(n);m=int(s*SR);w[-m:]=.5+.5*np.cos(np.linspace(0,np.pi,m));return w
if __name__=='__main__':
    # ---- impact
    r=np.random.default_rng(11);n=int(1.4*SR);t=np.arange(n)/SR;f0,tau=79.895,.179
    x=np.sin(2*np.pi*f0*t)*np.exp(-t/tau)
    for k,a,d in[(1.59,.30,.55),(2.27,.24,.42),(3.41,.17,.30),(5.13,.13,.2),(8.7,.09,.13),(14.3,.07,.09),(23.9,.05,.06)]:
        x+=a*np.sin(2*np.pi*f0*k*t+r.uniform(0,.6))*np.exp(-t/(tau*d))*(1-np.exp(-t/.0004))
    w=r.standard_normal(n)
    x+=1.3*filt(w,900,9000)*np.exp(-t/.0045)*(1-np.exp(-t/.0002))
    x+=.30*filt(r.standard_normal(n),180,1800)*np.exp(-t/.038)*(1-np.exp(-t/.001))
    for _ in range(26): # debris
        s=.03+r.exponential(.09)
        if s<.6:
            u=np.maximum(t-s,0);x+=.05*np.exp(-s/.15)*r.uniform(.4,1)*np.sin(2*np.pi*r.uniform(1200,5200)*u)*np.exp(-u/.005)*(t>=s)
    x=sosfilt(butter(1,18,'high',fs=SR,output='sos'),x)*rel(n,.12);x[:12]*=np.linspace(0,1,12)
    x*=10**((-1.3-tp(x))/20);save('impact.wav',x)
    # ---- footsteps: gravelly packed dirt
    r=np.random.default_rng(23);S=SR//2;t=np.arange(S)/SR;out=[]
    for i in range(6):
        y=np.zeros(S);gap=r.uniform(.085,.125);p=r.uniform(.93,1.07)
        for j,(s,a,f)in enumerate([(.004,1,98*p),(gap,r.uniform(.42,.62),138*p)]):
            u=np.maximum(t-s,0);on=t>=s
            y+=on*a*(.55*np.sin(2*np.pi*f*u)*np.exp(-u/.028)+.25*np.sin(2*np.pi*f*2.3*u+.3)*np.exp(-u/.014))
            y+=on*a*.75*filt(r.standard_normal(S),250,2600)*np.exp(-u/.020)*(1-np.exp(-u/.0008))
            y+=on*a*.35*filt(r.standard_normal(S),2200,9000)*np.exp(-u/.032)*(1-np.exp(-u/.0015))
            for _ in range(38):
                g=s+r.gamma(1.3,.028)
                if g<.33:
                    v=np.maximum(t-g,0);y+=(t>=g)*a*.16*r.lognormal(-.4,.6)*np.sin(2*np.pi*r.uniform(1100,6500)*v)*np.exp(-v/r.uniform(.0012,.004))
        y=filt(y,45)*np.where(t<.3,1,np.exp(-(t-.3)/.025))*rel(S,.08);y[:48]*=np.linspace(0,1,48)
        y*=10**(r.uniform(-1,1)/20)/np.sqrt(np.mean(y**2));out.append(y)
    y=np.concatenate(out);
    y=np.tanh(y/np.abs(y).max()*1.3)
    y*=10**((-2-tp(y))/20);save('footsteps.wav',y)
    # ---- mix
    r=np.random.default_rng(5);N=12*SR;T=np.arange(N)/SR
    SP=[(1.333,4.333),(6.333,9.333)];EV=[(5.033,1.),(5.733,.25),(10.133,1.),(10.833,.25)]
    V=[(730,1090,2440),(530,1840,2480),(300,2250,2950),(570,900,2410),(400,1000,2300),(660,1700,2400)]
    sp=np.zeros(N)
    for a,b in SP:
        m=round((b-a)*SR);t=np.arange(m)/SR
        f=122*(1.12-.2*t/(b-a)+.07*np.sin(2*np.pi*1.1*t+1)+.03*np.sin(2*np.pi*2.7*t));ph=np.cumsum(f)/SR
        src=np.zeros(m)
        for h in range(1,45): src+=np.sin(2*np.pi*h*ph+h*h*.35)/h**1.15
        src+=.12*r.standard_normal(m)
        k=14;d=r.uniform(.8,1.2,k);e=np.concatenate([[0],np.cumsum(d)/d.sum()])*(b-a);o=np.zeros(m)
        pv=-1
        for i in range(k):
            v=r.integers(6)
            while v==pv:v=r.integers(6)
            pv=v
            z=np.zeros(m)
            for F,B,A in zip(V[v]+(3500,),(80,100,140,220),(1,.75,.45,.22)):
                q=np.exp(-np.pi*B/SR);th=2*np.pi*F/SR
                z+=A*lfilter([(1-q)*2],[1,-2*q*np.cos(th),q*q],src)*np.sqrt(F/500)
            L=e[i+1]-e[i];u=(t-e[i])/L
            env=np.clip((u+.05)/.25,0,1)*np.clip((1.08-u)/.3,0,1);env=env*env*(3-2*env)
            z*=env/np.sqrt(np.mean((z*env)[env>.5]**2));o+=z*r.uniform(.85,1.1)
            c=e[i]+.02;o+=.35*filt(r.standard_normal(m),2800,7500)*np.exp(-((t-c)/.02)**2)
        g=np.minimum(np.clip(t/.012,0,1),np.clip((b-a-t)/.02,0,1))
        i=round(a*SR);sp[i:i+m]=np.tanh(o*g*.55)
    sp=sosfiltfilt(butter(2,85,'high',fs=SR,output='sos'),sp)
    keep=np.zeros(N)
    for a,b in SP: keep[round(a*SR):round(b*SR)]=1
    sp*=keep
    ch=[(110,220,261.63,329.63),(87.31,174.61,220,261.63),(130.81,196,261.63,329.63),(98,196,246.94,293.66)]
    mu=np.zeros(N)
    for i in range(9):
        c=ch[i%4];s=i*1.5;u=(T-s+.1)/1.7;env=np.sin(np.pi*np.clip(np.minimum(u*1.7/.2,(1-u)*1.7/.2),0,1)/2)
        for q,f in enumerate(c):
            for h in range(1,7):
                for dt in(-.7,.6): mu+=env*(.8 if q==0 else .5)*np.sin(2*np.pi*(f*h+dt*h*.4)*T+r.uniform(0,6.28))/h**1.7
        for j in range(6): # soft plucks
            s2=s+j*.25;v=np.maximum(T-s2,0);f=c[1+j%3]*2
            mu+=(T>=s2)*.5*(np.sin(2*np.pi*f*v)+.3*np.sin(4*np.pi*f*v))*np.exp(-v/.12)*(1-np.exp(-v/.004))
    mu=filt(mu,45,3500)
    lev=np.sqrt(np.convolve(mu**2,np.ones(SR//2)/(SR//2),'same'));mu/=np.maximum(lev,lev.max()*.3)**.8
    P=N//48;tc=np.arange(P)/1000;gdb=np.zeros(P) # duck in dB with lookahead ramps
    ss=lambda x:np.clip(x,0,1)**2*(3-2*np.clip(x,0,1))
    def duck(a,b,D,at,re): return -D*np.minimum(ss((tc-(a-at))/at),1-ss((tc-b)/re))
    for a,b in SP: gdb=np.minimum(gdb,duck(a,b,12,.15,.45))
    for a,s in EV: gdb=np.minimum(gdb,duck(a,a+.12,5 if s==1 else 3,.03,.3))
    mu*=10**(np.interp(T,tc,gdb)/20)*np.clip(T/.05,0,1)*rel(N,.25)
    fx=np.zeros(N)
    for i,(a,s) in enumerate(EV):
        m=int(.65*SR);t=np.arange(m)/SR;p=[1,1.05,.95,1.02][i]
        z=.75*np.sin(2*np.pi*92*p*t)*np.exp(-t/.09)+.35*np.sin(2*np.pi*231*p*t)*np.exp(-t/.05)
        z+=.7*filt(r.standard_normal(m),700,7500)*np.exp(-t/.03)*(1-np.exp(-t/.0003))+.2*filt(r.standard_normal(m),300,4000)*np.exp(-t/.11)
        z*=rel(m,.15);z[:8]*=np.linspace(0,1,8);z=np.tanh(1.3*z/np.abs(z).max());z*=s/np.abs(z).max()
        j=round(a*SR);fx[j:j+m]+=z
    sp*=10**((-14.7-lufs(sp))/20);sf=int(.8*SR);mu*=10**((-24.3-lufs(mu[:sf]))/20);fx*=.74
    M=np.stack([sp,mu,fx],1)
    for _ in range(3): M*=10**((-16-lufs(M.sum(1)))/20)
    save('mix.wav',M)
