import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly,lfilter
from scipy.io import wavfile
from scipy.ndimage import minimum_filter1d,uniform_filter1d
SR=48000
def bp(x,lo,hi,o=2): return sosfilt(butter(o,[lo,hi],'band',fs=SR,output='sos'),x)
def hp(x,f,o=2): return sosfilt(butter(o,f,'high',fs=SR,output='sos'),x)
def lp(x,f,o=2): return sosfilt(butter(o,f,'low',fs=SR,output='sos'),x)
def tp(x): return np.abs(resample_poly(x,8,1)).max()
db=lambda v:20*np.log10(max(v,1e-12))
def save(n,x):
    r=np.random.default_rng(1); q=np.round(x*32767).astype(np.int16); wavfile.write(n,SR,q)
def kweight(x):
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    return lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y)
def lufs(x):
    y=kweight(x)**2; n=19200;h=4800
    p=np.array([y[i:i+n].mean() for i in range(0,len(y)-n+1,h)])+1e-15
    l=lambda v:-.691+10*np.log10(v)
    g=p[l(p)>-70]; 
    if not len(g): return -99
    g=g[l(g)>l(g.mean())-10]; return l(g.mean())
def fade(x,a,b):
    a=int(a*SR);b=int(b*SR);x=x.copy()
    if a:x[:a]*=np.sin(np.linspace(0,np.pi/2,a))**2
    if b:x[-b:]*=np.cos(np.linspace(0,np.pi/2,b))**2
    return x
def impact():
    P,D=146.46,.146; n=int(1.4*SR); t=np.arange(n)/SR; r=np.random.default_rng(11)
    # fast settling pitch glide only in the first few ms, then exact pitch
    ph=2*np.pi*P*(t+.35*.006*(1-np.exp(-t/.006)))
    body=np.sin(ph)*np.exp(-t/D)
    for m,a,d in[(2,.34,.6),(3.01,.26,.45),(4.17,.32,.36),(5.43,.28,.28),(7.9,.2,.18),(11.3,.13,.12)]:
        body+=a*np.sin(m*ph+r.uniform(0,1))*np.exp(-t/(D*d))
    w=r.standard_normal(n)
    crack=bp(w,900,5000)*np.exp(-t/.011); crack/=np.abs(crack).max()
    click=hp(r.standard_normal(n),3000)*np.exp(-t/.0022); click/=np.abs(click).max()
    tail=bp(r.standard_normal(n),180,2200)*np.exp(-t/(D*.9))*(1-np.exp(-t/.012)); tail/=np.abs(tail).max()
    x=body*.75+crack*.78+click*.6+tail*.07
    x=np.tanh(1.25*x); x=hp(x,30); x=fade(x,.0003,.12)
    x*=10**(-1.2/20)/tp(x); save('impact.wav',x); return x
def step(k):
    r=np.random.default_rng(500+k*37); n=SR//2; t=np.arange(n)/SR; x=np.zeros(n)
    t0=.004; gap=[.085,.13,.06,.105,.15,.073][k]; f0=[92,118,81,132,104,146][k]*r.uniform(.98,1.02)
    toe=[.5,.8,.62,.4,.7,.9][k]
    for s,a,d in((t0,1,.018),(t0+gap,toe,.024)):
        u=np.clip(t-s,0,None); on=t>=s
        x+=a*.42*np.sin(2*np.pi*f0*u*(1+.25*np.exp(-u/.015)))*np.exp(-u/d)*on*(1-np.exp(-u/.001))
        # a short scuffed contact
        x+=a*.5*bp(r.standard_normal(n),350,2600)*np.exp(-u/(d*.75))*on
        for _ in range(int(r.integers(34,48)*(a+.3))):   # gravel grains
            g=s+r.exponential(.028); L=int(r.uniform(.002,.008)*SR); i=int(g*SR)
            if i+L>=n-4000: continue
            v=np.arange(L)/SR; f=np.exp(r.uniform(np.log(900),np.log(6500)))
            x[i:i+L]+=a*r.lognormal(-1.75,.55)*np.exp(-(g-s)/.05)*np.sin(2*np.pi*f*v+r.uniform(0,6))*np.exp(-v/(L/SR/4))*np.minimum(1,v/.0002)
    x=hp(x,45); x=np.tanh(1.1*x); x-=x.mean(); return fade(x,.001,.12)
def xc(a,b):
    N=len(a)*2; c=np.fft.irfft(np.fft.rfft(a,N)*np.conj(np.fft.rfft(b,N))); return np.abs(c).max()/np.sqrt((a**2).sum()*(b**2).sum())
def footsteps():
    s=[step(k) for k in range(6)]
    lv=[0,-.7,.3,-.4,.5,-.2]
    s=[x/np.sqrt((kweight(x)**2).mean())*10**(l/20) for x,l in zip(s,lv)]
    y=np.concatenate(s); y*=10**(-2/20)/tp(y)
    save('footsteps.wav',y); return y
def mix():
    n=12*SR; t=np.arange(n)/SR; r=np.random.default_rng(77)
    SP=[(1.202,4.202),(6.202,9.202)]; EV=[(4.902,1.),(5.602,.25),(10.002,1.),(10.702,.25)]
    vow=[(730,1090,2440),(530,1840,2480),(300,2200,2950),(570,840,2410),(440,1020,2240),(660,1720,2410)]
    sp=np.zeros(n)
    for a,b in SP:
        i0,i1=int(a*SR),int(b*SR); m=i1-i0; N=16
        ed=np.cumsum(np.r_[0,r.uniform(.8,1.2,N)]); ed=ed/ed[-1]*m
        tt=np.arange(m)/SR; f0=128*(1-.05*tt)*(1+.05*np.sin(2*np.pi*.8*tt+1)+.012*np.sin(2*np.pi*5.1*tt))
        ph=np.cumsum(f0)/SR; src=2*(ph%1)-1; src=lp(src,3500,1)+.03*r.standard_normal(m)
        line=np.zeros(m)
        for k in range(N):
            e0,e1=int(ed[k]),int(ed[k+1]); L=e1-e0; seg=np.zeros(L); s0=src[e0:e1]
            for f,g,bw in zip(vow[r.integers(6)],(1,.6,.35),(90,130,190)): seg+=g*bp(s0,f-bw,f+bw,1)
            u=np.arange(L)/L; env=.12+.88*np.minimum(1,u/.16)*np.minimum(1,(1-u)/.28)
            seg=seg*env/np.sqrt((seg**2).mean())
            if k%3==1:
                c=min(L,int(.07*SR)); seg[:c]+=.55*hp(r.standard_normal(c),3500)*np.hanning(c)
            line[e0:e1]+=seg*r.uniform(.88,1.1)
        sp[i0:i1]=fade(hp(line,90),.012,.03)
    mu=np.zeros(n); beat=.5   # 120 bpm, Am F C G
    ch=[(57,60,64),(53,57,60),(48,55,64),(55,59,62)]
    hz=lambda m:440*2**((m-69)/12)
    for j in range(6):
        i0=j*2*SR; c=ch[j%4]
        for q in c:
            a=max(0,i0-2400); b=min(n,i0+2*SR+2400); u=np.arange(b-a)/SR
            e=np.minimum(1,u/.1)*np.minimum(1,u[::-1]/.1)
            for h,g in((1,.5),(2,.25),(3,.12),(4,.05)):
                mu[a:b]+=e*g*(np.sin(2*np.pi*hz(q)*h*1.0015*u)+np.sin(2*np.pi*hz(q)*h*.9985*u+1))*.5
        for q in range(8):
            i=i0+int(q*.25*SR); L=min(n-i,int(.6*SR)); u=np.arange(L)/SR; f=hz(c[(q*2)%3]+12)
            mu[i:i+L]+=.45*(np.sin(2*np.pi*f*u)+.3*np.sin(4*np.pi*f*u))*np.exp(-u/.13)*np.minimum(1,u/.004)
    mu=fade(hp(mu,60),.05,.25)
    fx=np.zeros(n); L=int(.6*SR);u=np.arange(L)/SR
    hit=.8*np.sin(2*np.pi*95*(u+.012*(1-np.exp(-u/.02))))*np.exp(-u/.1)+.55*bp(r.standard_normal(L),300,3500)*np.exp(-u/.05)+.3*hp(r.standard_normal(L),2500)*np.exp(-u/.006)
    hit=fade(hit,.0005,.15); hit/=np.abs(hit).max()
    for s,g in EV: i=round(s*SR); fx[i:i+L]+=g*hit
    # ducking: 12 dB, in place before the first word, back soon after the last
    gd=np.zeros(n)
    for a,b in SP: gd=np.maximum(gd,np.interp(t,[a-.2,a-.02,b+.08,b+.5],[0,1,1,0]))
    gd=gd*gd*(3-2*gd); mu*=10**(-12*gd/20)
    sp*=10**((-15.5-lufs(sp))/20); full=[(t<1),(t>9.75)]
    ref=mu[t<1]; mu*=10**((-25-lufs(ref))/20); fx*=10**(-1/20)
    S=np.stack([sp,mu,fx],1); g=1.
    ceil=10**(-1.6/20)
    for _ in range(15):
        X=S*g; m=X.sum(1); pk=np.abs(resample_poly(m,4,1)).reshape(-1,4).max(1)
        need=np.minimum(1,ceil/np.maximum(pk,1e-9)); w=int(.005*SR)|1
        G=uniform_filter1d(minimum_filter1d(need,2*w+1),w); Y=X*G[:,None]
        g*=10**((-16-lufs(Y.sum(1)))/20)
    print('mix lufs',lufs(Y.sum(1)),'tp',db(tp(Y.sum(1))),'maxGR',db(G.min()),'GR speech',db(G[(t>1.2)&(t<4.2)].min()))
    save('mix.wav',Y); 
    q=wavfile.read('mix.wav')[1]/32768; m=q.sum(1); R=lambda x,a,b:db(np.sqrt((x[int(a*SR):int(b*SR)]**2).mean()))
    print('q lufs',lufs(m),'tp',db(tp(m)),'chan peaks',[db(abs(q[:,i]).max()) for i in range(3)])
    for a,b in SP: print('speech',R(q[:,0],a,b),'music in',R(q[:,1],a,b),'outside sp',np.abs(q[int((b+.01)*SR):int((b+.6)*SR),0]).max())
    print('music free',R(q[:,1],.2,.9),R(q[:,1],5,5.9),R(q[:,1],10,11.5))
    for s,_ in EV: print('ev fx',R(q[:,2],s,s+.2),'mix',R(m,s,s+.2),'mixpk',db(abs(m[int(s*SR):int((s+.2)*SR)]).max()),'before',R(m,s-.1,s))
if __name__=='__main__':
    x=impact(); n=len(x); f=np.fft.rfftfreq(n*8,1/SR); F=np.abs(np.fft.rfft(x,n*8))
    print('impact pitch',f[F.argmax()],'peak',db(abs(x).max()),'at ms',abs(x).argmax()/48,'dc',x.mean(),'lufs',lufs(x))
    ph=hp(x,500,4); print(' phone peak rel',db(abs(ph).max()/abs(x).max()),'energy rel',10*np.log10((ph**2).sum()/(x**2).sum()))
    A=np.fft.rfft(x*1.);A[(np.fft.rfftfreq(n,1/SR)>200)]=0
    from scipy.signal import hilbert
    e=np.abs(hilbert(np.fft.irfft(A,n))); i=slice(int(.05*SR),int(.5*SR)); print(' tau',-1/np.polyfit(np.arange(n)[i]/SR,np.log(e[i]),1)[0],'end',db(abs(x[-480:]).max()))
    ee=np.array([(x[k:k+480]**2).mean()for k in range(0,n-480,480)]);print(' dB@10ms',np.round(10*np.log10(ee[:60:4]+1e-12)))
    y=footsteps(); s=y.reshape(6,-1); C=np.array([[xc(a,b) for a in s] for b in s]);print(np.round(C,2))
    def cor(M):return np.corrcoef(M).round(2)
    env=np.array([np.sqrt((a[:14400].reshape(-1,480)**2).mean(1)) for a in s]);print('env corr\n',cor(env))
    fr=np.fft.rfftfreq(24000,1/SR)
    for a in s: F=abs(np.fft.rfft(a))**2; print(' centroid',(fr*F).sum()/F.sum(),'rms',db(a.std()),'pk',db(abs(a).max()),'on ms',(abs(a)>.1*abs(a).max()).argmax()/48,'edge',abs(a[0]),abs(a[-1]),'dc',a.mean())
    mix()
