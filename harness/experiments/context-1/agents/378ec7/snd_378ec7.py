import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,lfilter
from scipy.io import wavfile
from scipy.ndimage import gaussian_filter1d
SR=48000
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def tp(x): return np.abs(resample_poly(x,8,1)).max()
def save(n,x): wavfile.write(n,SR,np.round(np.clip(x,-1,1)*32767).astype(np.int16))
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,0.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,0.99007225036621],x)
def lufs(x):
    y=kw(x)**2; c=np.r_[0,np.cumsum(y)]; s=np.arange(0,len(x)-19200+1,4800); p=(c[s+19200]-c[s])/19200
    L=lambda p:-0.691+10*np.log10(p+1e-20)
    p=p[L(p)>-70]; p=p[L(p)>L(p.mean())-10]; return L(p.mean())
def tail(n,ms):
    w=np.ones(n);k=int(ms*48);w[-k:]=.5+.5*np.cos(np.linspace(0,np.pi,k));return w

def impact():
    r=np.random.default_rng(11);n=int(1.4*SR);t=np.arange(n)/SR;f0,tau=146.46,.146
    x=np.zeros(n)
    for ra,a,d in [(1,1,1),(1.83,.42,.62),(2.71,.33,.5),(4.13,.25,.36),(5.87,.18,.26),(8.21,.12,.18),(11.6,.08,.12)]:
        x+=a*np.sin(2*np.pi*f0*ra*t)*np.exp(-t/(tau*d))
    x+=1.5*bp(r.standard_normal(n),1200,9000)*np.exp(-t/.005)
    x+=.8*bp(r.standard_normal(n),250,1800)*np.exp(-t/.022)
    x*=1-np.exp(-t/.0004)
    x=hp(x,25,1)*tail(n,120); x[0]=0
    save('impact.wav',x*10**(-1.5/20)/tp(x))

def footsteps(N=6):
    r=np.random.default_rng(23);S=SR//2;out=[]
    t=np.arange(S)/SR
    def hit(t0,tau,lo,hi):
        u=t-t0;e=np.where(u>0,(1-np.exp(-np.maximum(u,0)/.0008))*np.exp(-np.maximum(u,0)/tau),0)
        return bp(r.standard_normal(S),lo,hi)*e
    for i in range(N):
        t0=.008;dt=r.uniform(.085,.115);j=lambda s:r.uniform(1-s,1+s)
        x=1.5*hit(t0,.020*j(.15),160*j(.1),900*j(.1))+.55*hit(t0,.010,1200,6500)
        x+=.8*hit(t0+dt,.022*j(.15),220*j(.1),1100*j(.1))+.4*hit(t0+dt,.016,1500,7000)
        u=np.maximum(t-t0,0);x+=.7*j(.15)*np.sin(2*np.pi*92*j(.12)*u)*np.exp(-u/.028)*(1-np.exp(-u/.001))*(t>t0)
        g=np.zeros(S)   # gravel grains under the roll of the foot
        for _ in range(70):
            a=t0+r.beta(1.4,2.6)*.24;m=int(.012*SR);k=int(a*SR);v=np.arange(m)/SR
            f=r.uniform(1400,5200);g[k:k+m]+=r.lognormal(0,.5)*np.sin(2*np.pi*f*v+0)*np.exp(-v/r.uniform(.001,.0028))
        x+=.16*g*np.clip((t-t0)/.004,0,1)
        x=hp(x,45)
        x*=np.where(t<.34,1,np.where(t<.45,.5+.5*np.cos(np.pi*(t-.34)/.11),0)); x*=np.clip((t-.004)/.003,0,1)
        # match loudness, keep small human variation
        x*=10**(r.uniform(-.8,.8)/20)/np.sqrt(np.mean(kw(x)**2)); out.append(x)
    pk=max(tp(x) for x in out)
    print('foot crest peaks',[round(20*np.log10(tp(x)/pk),2) for x in out])
    save('footsteps.wav',np.concatenate(out)*10**(-1.5/20)/pk)

def mix():
    r=np.random.default_rng(5);n=12*SR;t=np.arange(n)/SR
    seg=[(1.202,4.202),(6.202,9.202)];ev=[(4.902,1.),(5.602,.25),(10.002,1.),(10.702,.25)]
    sp=np.zeros(n)
    V=[(730,1090,2440),(530,1840,2480),(300,2200,2950),(570,900,2410),(440,1020,2240),(640,1190,2390)]
    for a,b in seg:
        i,j=round(a*SR),round(b*SR);m=j-i;u=np.arange(m)/SR
        # phrase of ~4.4 syllables/s filling the interval
        k=13;ed=np.linspace(0,b-a,k+1);ed[1:-1]+=r.uniform(-.03,.03,k-1)
        f0=128*(1+.12*np.sin(2*np.pi*.45*u+1)-.05*u)*(1+.012*gaussian_filter1d(r.standard_normal(m),900)*40)
        ph=np.cumsum(f0)/SR;src=2*(ph%1)-1;src=lp(src,3000,1)+.03*r.standard_normal(m)
        y=np.zeros(m)
        for q in range(k):
            s,e=ed[q],ed[q+1];F=V[r.integers(6)]
            env=np.clip((u-s)/.025,0,1)*np.clip((e-u)/.06,0,1);env=env*env*(3-2*env)
            v=sum(g*bp(src,f*.88,f*1.12,1) for f,g in zip(F,(1,.75,.55)))+.25*lp(src,400,1)
            v/=np.sqrt(np.mean(v**2));y+=v*env*r.uniform(.85,1.1)
            if q%2==0: # consonant noise at syllable start
                c=np.clip((u-s)/.005,0,1)*np.exp(-np.maximum(u-s,0)/.03)*(u>=s);y+=.35*bp(r.standard_normal(m),2800,7500)*c*2
        y=hp(y,85);y=np.tanh(y/1.6)*1.6
        y*=np.clip(u/.005,0,1)*np.clip((u[-1]-u)/.03,0,1);sp[i:j]=y
    sp/=np.sqrt(np.mean(sp[sp!=0]**2))
    mu=np.zeros(n);ch=[(110,220,261.63,329.63),(87.31,220,261.63,349.23),(130.81,196,261.63,329.63),(98,196,246.94,293.66)]
    for q in range(8):
        s=q*1.5;w=np.clip((t-s+.15)/.3,0,1)*np.clip((s+1.65-t)/.3,0,1);w=np.sin(w*np.pi/2)
        for f in ch[q%4]:
            for h in range(1,7):
                for det in (-.0015,.0015): mu+=w*np.sin(2*np.pi*f*h*(1+det)*t+r.uniform(0,6.28))/h**1.5
        for b in range(4):
            a=s+b*.375;u=np.maximum(t-a,0);f=2*ch[q%4][1+b%3]
            mu+=1.1*(t>=a)*(1-np.exp(-u/.004))*np.exp(-u/.16)*(np.sin(2*np.pi*f*u)+.3*np.sin(4*np.pi*f*u))
    mu/=np.sqrt(gaussian_filter1d(mu**2,.35*SR,mode='nearest'))
    mu*=np.clip(t/.02,0,1)*np.clip((12-1/SR-t)/.03,0,1)
    D=np.zeros(n)
    sm=lambda z:(lambda c:c*c*(3-2*c))(np.clip(z,0,1))
    for a,b in seg: D=np.maximum(D,sm((t-(a-.15))/.14)*(1-sm((t-b-.05)/.4)))
    duck=10**(-12*D/20)
    fx=np.zeros(n)
    for a,s in ev:
        i=round(a*SR);m=int(.6*SR);u=np.arange(m)/SR
        y=np.sin(2*np.pi*(70*u+45*.03*(1-np.exp(-u/.03))))*np.exp(-u/.11)+.5*np.sin(2*np.pi*410*u)*np.exp(-u/.05)
        y+=1.1*bp(r.standard_normal(m),700,6000)*np.exp(-u/.03)+.8*bp(r.standard_normal(m),2000,9000)*np.exp(-u/.006)
        y*=(1-np.exp(-u/.0005))*tail(m,150);y=np.tanh(y*1.1);y/=np.abs(y).max();fx[i:i+m]+=s*y
    c=np.array([.17*sp,.045*mu*duck,.53*fx])
    for _ in range(6): c*=10**((-16-lufs(c.sum(0)))/20)
    print('mix peak dBTP',20*np.log10(tp(c.sum(0))),'chan peaks',np.abs(c).max(1))
    save('mix.wav',c.T)
impact();footsteps();mix()
R=lambda f:wavfile.read(f)[1]/32767
x=R('impact.wav');X=np.abs(np.fft.rfft(x,2**19));print('impact',len(x)/SR,'f',X.argmax()*SR/2**19,'tp',20*np.log10(tp(x)),'dc',x.mean(),'peak at',abs(x).argmax()/SR,'end',abs(x[-100:]).max())
e=np.sqrt(sosfiltfilt(butter(2,20,fs=SR,output='sos'),x**2).clip(1e-15));a,b=int(.2*SR),int(.7*SR);print(' tau',-1/np.polyfit(np.arange(a,b)/SR,np.log(e[a:b]),1)[0])
x=R('footsteps.wav');print('foot',len(x)/SR);s=x.reshape(6,-1)
for y in s:
    P=np.abs(np.fft.rfft(y))**2;f=np.fft.rfftfreq(len(y),1/SR);print(' rms %.2f pk %.2f centroid %.0f onset %.4f'%(20*np.log10(y.std()),20*np.log10(abs(y).max()),(f*P).sum()/P.sum(),np.argmax(abs(y)>.05)/SR))
print(' maxcorr',max(abs(np.fft.irfft(np.fft.rfft(s[i],48000)*np.conj(np.fft.rfft(s[j],48000)))).max()/np.linalg.norm(s[i])/np.linalg.norm(s[j]) for i in range(6) for j in range(i)))
x=R('mix.wav').T;m=x.sum(0);print('mix',x.shape,'LUFS',lufs(m),'tp',20*np.log10(tp(m)))
db=lambda c,a,b:round(20*np.log10(np.sqrt(np.mean(x[c][int(a*SR):int(b*SR)]**2))+1e-9),1)
print(' speech',db(0,1.3,4.1),db(0,6.3,9.1),'music sp',db(1,1.3,4.1),db(1,6.3,9.1),'music open',db(1,0.1,1),db(1,4.7,6),db(1,9.8,11.9))
print(' fx',[(db(2,a,a+.1),db(1,a,a+.1)) for a in(4.902,5.602,10.002,10.702)])
x.tofile('/dev/null')
