import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,lfilter,fftconvolve
from scipy.ndimage import minimum_filter1d,uniform_filter1d
from scipy.io import wavfile
SR=48000
def bp(x,lo,hi,o=2):
    if lo is None: s=butter(o,hi,'low',fs=SR,output='sos')
    elif hi is None: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    return sosfilt(s,x,axis=-1)
def save(n,x):
    r=np.random.default_rng(5); d=(r.random(x.shape)-r.random(x.shape))*(np.abs(x)>1e-4)
    wavfile.write(n,SR,np.clip(np.round(x*32767+d*.5),-32767,32767).astype(np.int16))
def tp(x): return np.abs(resample_poly(x,4,1)).max()
def unit(x): return x/np.sqrt(np.mean(x**2))
def kw(x):
    x=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],x)
def lufs(x):
    y=kw(x)**2;n=19200;h=4800
    p=np.array([y[i:i+n].mean() for i in range(0,len(y)-n+1,h)])+1e-12
    L=-.691+10*np.log10(p);g=L>-70
    r=-.691+10*np.log10(p[g].mean())-10
    return -.691+10*np.log10(p[g&(L>r)].mean())

def impact():
    f,d=79.895,.179; n=int(1.4*SR); t=np.arange(n)/SR; r=np.random.default_rng(11)
    ph=2*np.pi*(f*t+f*.7*.010*(1-np.exp(-t/.010)))
    body=np.sin(ph)*np.exp(-t/d)
    for m,a,k in [(2.01,.30,.6),(3.03,.26,.45),(5.12,.30,.40),(7.9,.24,.32),(11.3,.16,.25)]:
        body+=a*np.sin(m*ph+m)*np.exp(-t/(d*k))
    w=lambda:r.standard_normal(n)
    punch=unit(bp(w(),350,3200))*.62*np.exp(-t/.030)
    tail=unit(bp(w(),180,1500,1))*.045*np.exp(-t/d)*(1-np.exp(-t/.02))
    click=unit(bp(w(),2200,9500))*.55*np.exp(-t/.0035)
    x=np.tanh(1.15*(body*.8+punch+tail+click))
    x=bp(x,25,None)
    x*=np.minimum(1,t/.0006); 
    k=int(.12*SR); x[-k:]*=np.cos(np.linspace(0,np.pi/2,k))**2
    x-=x.mean()*np.exp(-t/.3)/np.exp(-t/.3).mean(); x[0]=x[-1]=0
    save('impact.wav',x*10**(-1.5/20)/tp(x))

def step(r):
    # gravel: heel press, roll, toe push; each layer made of many stone grains
    n=SR//2;t=np.arange(n)/SR;x=np.zeros(n);h=.006
    toe=h+r.uniform(.06,.17); ta=r.uniform(.4,1.35);fc=r.uniform(.8,1.25)
    def grains(c,s,num,amp,skew):
        for _ in range(num):
            p=c+(r.exponential(s) if skew else abs(r.normal(0,s)));i=int(p*SR)
            if i>=n-3000: continue
            f=np.exp(r.uniform(np.log(700),np.log(6500)))*fc;q=r.uniform(.0012,.006)
            m=int(q*7*SR);u=np.arange(m)/SR
            g=np.sin(2*np.pi*f*u*(1+r.uniform(-.05,.05))+r.uniform(0,6.28))+.5*r.standard_normal(m)
            x[i:i+m]+=amp*r.lognormal(0,.6)*(1500/f)**.35*g*np.exp(-u/q)*np.minimum(1,u/.0002)
    grains(h,r.uniform(.008,.034),int(r.integers(26,40)),.30,True)
    grains(h+.03,.05,int(r.integers(12,24)),.09,True)
    grains(toe,r.uniform(.014,.03),int(r.integers(22,38)),.27*ta,True)
    for c,a in((h,1),(toe,.55*ta)):
        u=np.clip(t-c,0,None);fr=r.uniform(85,135)
        x+=a*.75*np.sin(2*np.pi*fr*u)*np.exp(-u/r.uniform(.018,.03))*(1-np.exp(-u/.001))
    scr=unit(bp(r.standard_normal(n),900,r.uniform(3500,6000)))
    x+=scr*r.uniform(.03,.06)*np.exp(-((t-(h+toe)/2-.02)/.045)**2)*(t>h)
    x=np.tanh(bp(x,55,None)*.9)
    e=np.ones(n);a,b=int(.30*SR),int(.44*SR);e[a:b]=np.cos(np.linspace(0,np.pi/2,b-a))**2;e[b:]=0
    x*=e*np.minimum(1,t/.002)
    x-=e*x.sum()/e.sum()*np.minimum(1,t/.002); x[0]=0
    return x
def feats(x):
    fr=np.abs(np.array([np.fft.rfft(x[i:i+1024]*np.hanning(1024)) for i in range(0,14400,512)]))
    ed=np.geomspace(100,12000,25)/46.875
    sp=np.array([[f[int(a):max(int(a)+1,int(b))].mean() for a,b in zip(ed,ed[1:])] for f in fr])
    return dict(env=sp.sum(1),mel=sp.ravel(),spec=sp.sum(0),wav=x)
from functools import lru_cache
_c={}
def cf(x):
    k=x.tobytes()
    if k not in _c:_c[k]=feats(x)
    return _c[k]
def sim(a,b):
    A,B=cf(a),cf(b);o={k:np.corrcoef(A[k],B[k])[0,1] for k in('env','mel','spec')}
    c=fftconvolve(a,b[::-1]);o['wav']=np.abs(c).max()/np.sqrt((a**2).sum()*(b**2).sum());return o
def footsteps():
    r=np.random.default_rng(77);out=[]
    pool=[step(r) for _ in range(110)]
    pool=[p*10**(-20/20)/10**((lufs(np.tile(p,3))+0)/20) for p in pool]
    pool=[p for p in pool if tp(p)<.84*10**(3/20)]
    S=np.array([[max(s['env']*.95,s['mel'],s['wav']*1.2) if j<i else 0 for j,b in enumerate(pool) for s in[sim(a,b)]] for i,a in enumerate(pool)])
    S=S+S.T;best=None
    for s in range(len(pool)):
        c=[s]
        while len(c)<6: m=S[:,c].max(1);m[c]=9;c.append(int(m.argmin()))
        v=S[np.ix_(c,c)].max()
        if best is None or v<best[0]: best=(v,c)
    out=[pool[i] for i in best[1]]
    for k in('env','mel','spec','wav'):print('step max sim',k,round(max(sim(out[i],out[j])[k] for i in range(6) for j in range(i)),3))
    x=np.concatenate(out);x*=.80/tp(x);save('footsteps.wav',x)

def mix():
    SP=[(1.333,4.333),(6.333,9.333)];EV=[(5.033,1.),(5.733,.25),(10.133,1.),(10.833,.25)]
    n=12*SR;t=np.arange(n)/SR;r=np.random.default_rng(3)
    speech=np.zeros(n)
    V=[(730,1090,2440),(270,2290,3010),(570,840,2410),(530,1840,2480),(300,870,2240),(660,1720,2410)]
    for a,b in SP:
        m=int(round((b-a)*SR));u=np.arange(m)/SR
        ns=13;cuts=np.linspace(0,b-a,ns+1);cuts[1:-1]+=r.uniform(-.03,.03,ns-1)
        f0=128*(1-.05*u)*(1+.07*np.sin(2*np.pi*.7*u+1)+.03*np.sin(2*np.pi*2.3*u))
        ph=np.cumsum(f0)/SR%1;src=np.where(ph<.6,np.sin(np.pi*ph/.6)**2,0);src=np.diff(src,prepend=0)*60
        src+=.02*r.standard_normal(m);y=np.zeros(m)
        for k in range(ns):
            c0,c1=cuts[k],cuts[k+1];w=np.clip((u-c0)/.035,0,1)*np.clip((c1-u)/.055,0,1);w=np.sin(w*np.pi/2)**2
            v=V[(k*5+int(a))%6 if k%2 else r.integers(6)];z=0
            for F,g,bw in zip(v,(1,.6,.3),(90,120,170)):
                R=np.exp(-np.pi*bw/SR);z=z+g*lfilter([1-R],[1,-2*R*np.cos(2*np.pi*F/SR),R*R],src)
            i=(u>=c0)&(u<c1);z=z/np.sqrt(np.mean(z[i]**2))
            y+=z*w*r.uniform(.85,1.1)
            if k%3==1: # consonant
                y+=unit(bp(r.standard_normal(m),3000,8000))*.22*np.exp(-((u-c0-.025)/.016)**2)
        i=int(round(a*SR));speech[i:i+m]=y*np.minimum(1,np.minimum(u,u[::-1])/.01)
    speech=bp(speech,90,None)
    for j,(a,b) in enumerate(SP): pass
    gate=np.zeros(n)
    for a,b in SP: gate[int(a*SR):int(b*SR)+240]=1
    speech*=gate;speech/=np.sqrt(np.mean(speech[gate>0]**2))
    mu=np.zeros(n);ch=[(110,220,261.63,329.63),(87.31,174.61,220,261.63),(130.81,196,261.63,329.63),(98,196,246.94,293.66)]
    for b in range(6):
        c=ch[b%4];u=t-b*2
        w=np.clip((u+.1)/.2,0,1)*np.clip((2.1-u)/.2,0,1)
        for f in c:
            for dt in(-.6,.6):
                for h in(1,2,3,4):mu+=w*.16/h**1.5*np.sin(2*np.pi*(f*h+dt)*t+f+h+dt)
        for s in range(8):
            f=c[1+(s*2)%3]*2;v=np.clip(u-s*.25,0,None)
            mu+=.22*np.exp(-v/.16)*(1-np.exp(-v/.004))*(np.sin(2*np.pi*f*v)+.3*np.sin(4*np.pi*f*v))*(v>0)
    mu=bp(unit(mu),60,None)*np.clip(t/.03,0,1)*np.clip((12-t)/.08,0,1)
    db=np.zeros(n)
    for a,b in SP:
        k=np.clip(np.minimum((t-(a-.18))/.16,(b+.38-t)/.36),0,1);db=np.minimum(db,-13*np.sin(k*np.pi/2)**2)
    music=mu*.8*10**(db/20)
    fx=np.zeros(n)
    for a,s in EV:
        i=int(round(a*SR));m=int(.55*SR);u=np.arange(m)/SR
        z=np.sin(2*np.pi*(75*u+1.2*(1-np.exp(-u/.02))))*np.exp(-u/.11)+.4*np.sin(2*np.pi*310*u)*np.exp(-u/.05)
        z+=unit(bp(r.standard_normal(m),500,5000))*.38*np.exp(-u/.045)+unit(bp(r.standard_normal(m),2500,9000))*.3*np.exp(-u/.005)
        z=np.tanh(z)*np.minimum(1,u/.0008)*np.clip((.55-u)/.1,0,1);fx[i:i+m]+=s*z/np.abs(z).max()
    st=np.stack([speech*.165,music*.052,fx*.80],1)
    g=1.;C=10**(-1.6/20)
    for _ in range(25):
        y=st*g;s=y.sum(1)
        pk=np.abs(resample_poly(s,4,1)).reshape(-1,4).max(1);pk=np.maximum(pk,np.maximum(np.roll(pk,1),np.roll(pk,-1)))
        need=np.minimum(1,C/np.maximum(pk,1e-9))
        W=289;gr=uniform_filter1d(minimum_filter1d(need,2*W+1),2*W+1)
        o=y*gr[:,None];L=lufs(o.sum(1));g*=10**((-16-L)/20)
    print('mix',L,'tp dB',20*np.log10(tp(o.sum(1))),'max GR dB',20*np.log10(gr.min()))
    s=o.sum(1);R=lambda x,a,b:20*np.log10(np.sqrt(np.mean(x[int(a*SR):int(b*SR)]**2))+1e-9)
    for a,_ in EV:print('ev',a,'fx',R(o[:,2],a,a+.12),'mix',R(s,a,a+.12),'music',R(o[:,1],a,a+.12),'GR',20*np.log10(gr[int(a*SR):int((a+.1)*SR)].min()))
    for a,b in SP:print('speech',R(o[:,0],a,b),'music',R(o[:,1],a,b))
    print('music free',R(o[:,1],4.8,6.1),R(o[:,1],.1,1.1),R(o[:,1],9.8,11.8))
    print('GR p1 dB',20*np.log10(np.percentile(gr,[1,5,20])))
    save('mix.wav',o)
if __name__=='__main__':
    impact();footsteps();mix()
    for f in('impact.wav','footsteps.wav'):
        x=wavfile.read(f)[1]/32768;print(f,len(x)/SR,'tp',20*np.log10(tp(x)),'dc',x.mean(),'lufs',lufs(x))
        if f[0]=='i':
            F=np.fft.rfftfreq(len(x),1/SR);P=np.abs(np.fft.rfft(x))**2
            Z=np.abs(np.fft.rfft(x*np.hanning(len(x)*2)[len(x):],2**19));print('pitch',Z.argmax()*SR/2**19,'centroid amp',(F*P**.5).sum()/(P**.5).sum(),'pow',(F*P).sum()/P.sum())
            for c in(300,500,1000,2000):print('share>',c,P[F>c].sum()/P.sum())
            a=x[:960];Q=np.abs(np.fft.rfft(a))**2;G=np.fft.rfftfreq(960,1/SR);print('attack centroid',(G*Q).sum()/Q.sum(),'peak ms',np.abs(x).argmax()/48)
            e=np.array([np.sqrt(np.mean(x[i:i+1200]**2)) for i in range(0,len(x)-1200,600)]);tt=np.arange(len(e))*.0125
            for lo,hi in((.05,.5),(.1,.9)):
                k=(tt>lo)&(tt<hi);print('tau',-1/np.polyfit(tt[k],np.log(e[k]),1)[0])
            y=bp(x,400,None,4);print('hp400 peak rel',20*np.log10(np.abs(y).max()/np.abs(x).max()),'end',np.abs(x[-480:]).max())
        else:
            for k in range(6):
                s=x[k*24000:(k+1)*24000];Q=np.abs(np.fft.rfft(s))**2;G=np.fft.rfftfreq(24000,1/SR);print(k,'rms',20*np.log10(s.std()),'peak',np.abs(s).max(),'on ms',(np.abs(s)>.1*np.abs(s).max()).argmax()/48,'cent',(G*Q).sum()/Q.sum(),'dc',s.mean())
