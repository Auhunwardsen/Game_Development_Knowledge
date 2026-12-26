import numpy as np
from scipy.signal import butter, sosfilt, sosfiltfilt, lfilter, resample_poly
from scipy.ndimage import minimum_filter1d, uniform_filter1d
from scipy.io import wavfile
SR=48000
def bp(x,lo,hi,o=2):
    if lo is None: s=butter(o,hi,'low',fs=SR,output='sos')
    elif hi is None: s=butter(o,lo,'high',fs=SR,output='sos')
    else: s=butter(o,[lo,hi],'band',fs=SR,output='sos')
    return sosfilt(s,x)
def tp(x): return 20*np.log10(np.abs(resample_poly(x,8,1)).max()+1e-12)
def pcm(x): return np.round(np.clip(x,-1,1)*32767).astype(np.int16)
def fadeout(x,s):
    n=int(s*SR); x=x.copy(); x[-n:]*=.5+.5*np.cos(np.linspace(0,np.pi,n)); return x
def nm(x): return x/np.abs(x).max()
# ---------- impact
def impact():
    f0,d=79.464,.082; n=int(1.4*SR); t=np.arange(n)/SR; r=np.random.default_rng(4)
    on=np.clip(t/.0015,0,1)
    ph=2*np.pi*f0*t
    body=np.sin(ph+.6)*np.exp(-t/d)
    for k,a,dd in[(2.76,.20,.045),(5.4,.17,.034),(8.93,.13,.024),(13.3,.09,.018)]:
        body+=a*np.sin(2*np.pi*f0*k*t+k)*np.exp(-t/dd)
    punch=nm(bp(r.normal(size=n)*np.exp(-t/.017),450,3600))*.85
    click=nm(bp(r.normal(size=n)*np.exp(-t/.003),2200,11000))*1.0
    tail=nm(bp(r.normal(size=n),180,1800))*np.exp(-t/.16)*(1-np.exp(-t/.02))*.035
    x=(body*.62+punch+click)*on+tail
    x=np.tanh(x*1.0)
    x=bp(x,25,None); x=fadeout(x,.25); x-=x.mean()*np.hanning(n)*2
    x*=10**(-1.2/20)/10**(tp(x)/20); wavfile.write('impact.wav',SR,pcm(x))
# ---------- footsteps: boots on packed gravel
def steps(k=6,base=3900,write=True):
    m=SR//2; t=np.arange(m)/SR; out=[]
    for i in range(k):
        r=np.random.default_rng(base+i*17); x=np.zeros(m)
        gap=[.095,.150,.066,.122,.178,.080][i]; toe=[.55,.80,.95,.38,.62,.34][i]
        def hit(t0,a,f,dec):
            u=t-t0; e=np.where(u>=0,np.exp(-np.maximum(u,0)/dec)*np.clip(u/.0015,0,1),0)
            v=a*np.sin(2*np.pi*f*np.maximum(u,0)+r.uniform(0,.8))*e*.55
            nz=nm(bp(r.normal(size=m),250*r.uniform(.8,1.25),2600*r.uniform(.8,1.25)))
            return v+a*nz*e*1.1
        x+=hit(.008,1,r.uniform(88,125),[.020,.014,.024,.030,.017,.036][i])
        x+=hit(.008+gap,toe,r.uniform(130,180),r.uniform(.020,.034))
        # scuff: sole sliding on the grit, different place and size per take
        c,w,g=[(.05,.02,.0),(.075,.022,.42),(.03,.012,.30),(.22,.045,.30),(.10,.03,.25),(.17,.03,.42)][i]
        x+=g*nm(bp(r.normal(size=m),700,4200)*np.exp(-((t-c)/w)**2/2))
        # individual stone grains
        for c0,a,w,g in[(.010,1,.030,45),(.008+gap,toe*1.1,.045,60)]:
            for _ in range(g+int(r.integers(-8,9))):
                s=int((c0+r.exponential(w))*SR); L=int(r.uniform(.003,.010)*SR)
                if s+L>int(.40*SR): continue
                q=np.arange(L)/SR; f=np.exp(r.uniform(np.log(1100),np.log(7500)))
                x[s:s+L]+=a*r.uniform(.05,.32)*np.exp(-(s/SR-c0)/.09)*np.sin(2*np.pi*f*q+r.uniform(0,6))*np.exp(-q*6000/L*48/6)*np.clip(q/.0003,0,1)
        x=np.tanh(1.1*x); x=bp(x,45,None); x=x*np.clip((.46-t)/.12,0,1)**2
        x[:int(.004*SR)]*=np.linspace(0,1,int(.004*SR))
        lvl=np.sqrt(np.mean(x**2)); out.append(x/lvl*10**([0,-.8,.4,-.4,.6,-.6][i]/20))
    pk=max(10**(tp(x)/20) for x in out)
    out=[x*10**(-2/20)/pk for x in out]
    out=[x-x.mean()*np.where(t<.45,1,0)*np.sin(np.pi*np.clip(t/.45,0,1))**2/np.mean(np.where(t<.45,np.sin(np.pi*np.clip(t/.45,0,1))**2,0)) for x in out]
    if not write: return out
    wavfile.write('footsteps.wav',SR,pcm(np.concatenate(out)))
# ---------- mix
def lufs(x):
    y=lfilter([1.53512485958697,-2.69169618940638,1.19839281085285],[1,-1.69065929318241,.73248077421585],x)
    y=lfilter([1,-2,1],[1,-1.99004745483398,.99007225036621],y)
    b,h=int(.4*SR),int(.1*SR); c=np.concatenate([[0],np.cumsum(y*y)])
    z=np.array([(c[i+b]-c[i])/b for i in range(0,len(x)-b+1,h)]); L=lambda v:-.691+10*np.log10(v+1e-15)
    z=z[L(z)>-70]; return L(z[L(z)>L(z.mean())-10].mean())
def voice(dur,seed):
    r=np.random.default_rng(seed); n=int(round(dur*SR)); t=np.arange(n)/SR
    f0=118*(1+.10*np.sin(2*np.pi*.45*t+seed)+.05*np.sin(2*np.pi*1.7*t))*(1.08-.16*t/dur)
    ph=np.cumsum(f0)/SR; src=np.zeros(n)
    for h in range(1,45): src+=np.sin(2*np.pi*h*ph)/h**1.1*(h*f0<6500)
    src+=r.normal(size=n)*.05
    V=[(730,1090,2440),(530,1840,2480),(390,1990,2550),(570,840,2410),(440,1020,2240),(660,1720,2410)]
    y=np.zeros(n); ns=int(round(dur*4.3)); ed=np.linspace(0,n,ns+1); ed[1:-1]+=r.uniform(-.03,.03,ns-1)*SR; ed=ed.astype(int); last=-1
    for i in range(ns):
        a,b=ed[i],ed[i+1]; v=int(r.integers(6)); v=(v+1)%6 if v==last else v; last=v
        A=max(0,a-1500);B=min(n,b+1500); s=np.zeros(B-A)
        for f,g,bw in zip(V[v],(1,.6,.35),(90,120,180)):
            R=np.exp(-np.pi*bw/SR); s+=g*lfilter([1-R],[1,-2*R*np.cos(2*np.pi*f/SR),R*R],src[A:B])*f/500
        u=(np.arange(A,B)-a)/(b-a)
        e=np.interp(u,[-.12,.0,.22,.68,1,1.12],[0,.22,1,.85,.22,0])
        s=s/np.sqrt(np.mean(s**2))*e*r.uniform(.88,1.12); y[A:B]+=s
        if i%2==0:
            L=min(int(.055*SR),n-a); c=bp(r.normal(size=L),2500,7500)*np.hanning(L); y[a:a+L]+=c*.55
    e=np.clip(t/.012,0,1)*np.clip((dur-t)/.03,0,1)
    y=bp(y,90,None)*e; return y/np.sqrt(np.mean(y**2))
def mix():
    n=12*SR; t=np.arange(n)/SR; SP=[[1.369,4.369],[6.369,9.369]]; EV=[[5.069,1.],[5.769,.25],[10.169,1.],[10.869,.25]]
    sp=np.zeros(n)
    for i,(a,b) in enumerate(SP):
        v=voice(b-a,i+1); s=int(round(a*SR)); v*=10**((-16-lufs(v))/20); sp[s:s+len(v)]=v
    # music 120 bpm, chord per 2 s
    mu=np.zeros(n); CH=[(57,60,64,69),(53,57,60,65),(48,55,60,64),(55,59,62,67),(57,60,64,69),(53,57,60,65)]
    hz=lambda m:440*2**((m-69)/12)
    for c,ch in enumerate(CH):
        u=t-2*c; e=np.clip((u+.1)/.2,0,1)*np.clip((2.1-u)/.2,0,1)
        for m in ch:
            for det in(-.12,.12):
                for h,a in((1,1),(2,.35),(3,.15),(4,.07)): mu+=.10*a*e*np.sin(2*np.pi*hz(m)*h*(1+det/100)*t+m*h)
        mu+=.25*e*np.sin(2*np.pi*hz(ch[0]-12)*t)
        for k in range(8):
            w=u-k*.25; m=ch[[0,2,1,3,2,1,3,2][k]]+12; q=np.where(w>=0,np.exp(-np.maximum(w,0)/.16)*np.clip(w/.004,0,1),0)*(w<1.2)
            mu+=.22*q*(np.sin(2*np.pi*hz(m)*np.maximum(w,0))+.3*np.sin(4*np.pi*hz(m)*np.maximum(w,0)))
    mu*=np.clip(t/.05,0,1)*np.clip((12-t)/.15,0,1); mu*=10**((-26.5-lufs(mu))/20)
    db=np.zeros(n)
    for a,b in SP: db=np.minimum(db,np.interp(t,[a-.15,a-.01,b+.05,b+.5],[0,-11,-11,0]))
    db=uniform_filter1d(db,int(.04*SR)); mu*=10**(db/20)
    r=np.random.default_rng(9); m=int(.62*SR); u=np.arange(m)/SR
    h=.75*np.sin(2*np.pi*(70*u+2.2*(1-np.exp(-u/.03)))+.5)*np.exp(-u/.13)+.55*nm(bp(r.normal(size=m)*np.exp(-u/.05),300,4000))+.35*nm(bp(r.normal(size=m)*np.exp(-u/.004),2000,9000))
    h=nm(fadeout(h*np.clip(u/.001,0,1),.2)); fx=np.zeros(n)
    for a,s in EV: i=int(round(a*SR)); fx[i:i+m]+=h*s*.85
    st=np.stack([sp,mu,fx]); g=1.; C=10**(-1.6/20)
    for _ in range(12):
        x=st*g; pk=np.abs(x.sum(0)); need=np.minimum(1,C/np.maximum(pk,1e-9))
        W=int(.004*SR)|1; G=minimum_filter1d(need,2*W+1)
        q=np.empty(n); c=1.; al=np.exp(-1/(.09*SR))
        for i,v in enumerate(G): c=v if v<c else 1-(1-c)*al if 1-(1-c)*al<v else v; q[i]=c
        G=uniform_filter1d(q,W); y=x*G; L=lufs(y.sum(0)); g*=10**((-16-L)/20)
    print('mix',L,'TP',tp(y.sum(0)),'min gain dB',20*np.log10(G.min()),'speech minG',20*np.log10(G[(t>1.4)&(t<4.3)].min()))
    wavfile.write('mix.wav',SR,pcm(y.T))
if __name__=="__main__": impact();steps();mix()
