s=open('audio.py').read()
def rp(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a)); s=s.replace(a,b)
rp("(5.13,.20,.42),(7.4,.16,.33),(11.2,.12,.25),(16.7,.08,.18)","(5.13,.30,.5),(7.4,.26,.42),(11.2,.20,.32),(16.7,.13,.24)")
rp("x=body+1.0*click+.75*crack","x=body+1.9*click+1.5*crack")
rp("y=np.tanh(y/2.2); y=fade","y=bp(np.tanh(y/2.2),80,None); y=fade")
rp("fx*.80","fx*.70")
a=s.index("    par=[("); b=s.index("    lv=[0,")
s=s[:a]+'''    def take(r):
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
        e=np.sqrt(uniform_filter1d(y**2,480))[::48]; m=np.sqrt(uniform_filter1d(np.abs(np.fft.rfft(y))**2,50))[::25][:400]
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
'''+s[b:]
open('audio.py','w').write(s)
s=open('images.py').read()
rp("m=dn(bare.astype(float))","m=ss(.2,.8,dn(bare.astype(float)))")
rp("((th/(2*np.pi)*4+.5)%1)","((th/(2*np.pi)*4)%1)")
rp("((R<D)&(R>D-4),hot,1)","((R<D-1.5)&(R>D-5),hot,1)"); rp("(R>D-6.4),dk","(R>D-7),dk")
rp("arcin=(R<Q)&(R>Q-7)","arcin=(R<Q-1.5)&(R>Q-8)")
rp("R=.70*(1-np.exp(-(k)/4.2))**.9+.09*t; cy=.03-.07*t","R=.80*(1-np.exp(-(k)/4.0))**.9+.22*t; cy=.03-.06*t")
rp("smp(v1,q,7,(3-ro*3,5,9)); b=smp(v2,q,10,(7-ro*4,2,ro*2)); d=smp(v3,q,20,(1-ro*5,4,ro*3))",
   "smp(v1,q,13,(3-ro*3,5,9)); b=smp(v2,q,17,(7-ro*4,2,ro*2)); d=smp(v3,q,24,(1-ro*5,4,ro*3))")
rp(".035*d\n",".05*d\n")
rp("er*(.25+.38*(.5+.33*b+.2*d))","er*(.12+.42*(.5+.30*b+.28*d+.2*a))")
rp("T=np.clip(T,0,1.6)","T=np.clip(T+.05*d*np.exp(-k/16.),0,1.6)")
rp("em=np.stack([ss(.18,.62,T)*1.05+.0,ss(.34,1.0,T)*.88,ss(.72,1.5,T)*.72],-1)*(.9+.5*T[...,None])",
   "em=np.stack([ss(.16,.60,T)*.98,ss(.24,1.15,T)*.86+.05*ss(.16,.4,T),ss(.55,1.6,T)*.80+.02*ss(.2,.5,T)],-1)")
rp("sm=(np.array([.20,.185,.175])+np.array([.36,.345,.33])*L[...,None])","sm=(np.array([.15,.138,.13])+np.array([.36,.345,.33])*L[...,None])*(.72+.28*ss(.3,.8,t))")
open('images.py','w').write(s)
