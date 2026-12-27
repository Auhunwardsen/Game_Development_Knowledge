#!/usr/bin/env python3
"""Practice concepts by running them. Each drill makes fresh random cases and compares doing it the concept's way with
doing it the common wrong way. A drill passes only if the concept holds in every case AND the wrong way really fails in
some, so an empty test cannot pass. These are small simulations: they check the mechanism, not a finished game.
Usage: drill.py [--round N] [--trials N] [--write]"""
import argparse,datetime,json,math,pathlib
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1];DR=ROOT/'training/suite/drills.json';CO=ROOT/'training/suite/concepts.json'
D={}
def drill(suffix):
    def w(f):D[suffix]=f;return f
    return w
# every drill returns (concept way is right, common wrong way is right)
@drill('procedural-generation/seeded-generation')
def _(r):
    s=int(r.integers(1e9));extra=int(r.integers(1,9))
    own=lambda e:(np.random.default_rng([s,1]).random(5+e),np.random.default_rng([s,2]).random(5))[1]
    def one(e):g=np.random.default_rng(s);g.random(5+e);return g.random(5)
    return np.array_equal(own(0),own(extra)),np.array_equal(one(0),one(extra))
def solvable(par,lock,key):
    have=set();seen={0};ch=True
    while ch:
        ch=False
        for i in seen:
            for k,rm in key.items():
                if rm==i and k not in have:have.add(k);ch=True
        for i in range(1,len(par)):
            if i not in seen and par[i] in seen and (i not in lock or lock[i] in have):seen.add(i);ch=True;break
    return len(seen)==len(par)
@drill('procedural-generation/dungeon-topology')
def _(r):
    n=int(r.integers(8,20));par=[0]+[int(r.integers(0,i)) for i in range(1,n)];doors=sorted(r.choice(np.arange(2,n),3,False).tolist());lock={d:k for k,d in enumerate(doors)}
    def reach(k): # rooms open when doors k and later are shut
        s={0}
        for i in range(1,n):
            if par[i] in s and lock.get(i,-1)<k:s.add(i)
        return sorted(s)
    good={k:int(r.choice(reach(k))) for k in range(3)};bad={k:int(r.integers(n)) for k in range(3)}
    return solvable(par,lock,good),solvable(par,lock,bad)
@drill('procedural-generation/placement-rules')
def _(r):
    P=[]
    for q in r.random((600,2))*100:
        if all(np.hypot(*(q-p))>=6 for p in P):P.append(q)
    Q=r.random((len(P),2))*100;m=lambda A:min(np.hypot(*(a-b)) for i,a in enumerate(A) for b in A[:i])
    return m(np.array(P))>=6,m(Q)>=6
@drill('game-mechanics/state-machines')
def _(r):
    T={'idle':{'run','jump','attack'},'run':{'idle','jump'},'jump':{'fall'},'fall':{'idle'},'attack':{'idle'}};S=list(T);a=b='idle';oka=okb=True
    for x in r.choice(S,60):
        if x in T[a]:a=x
        else:oka&=a in S
        if x!=b and x not in T[b]:okb=False
        b=x
    return oka,okb
@drill('gameplay-progression-inventory/inventories')
def _(r):
    def go(safe):
        q=np.random.default_rng(k);A={'g':20};B={};cap=15
        for _ in range(40):
            n=int(q.integers(1,9));s,d=(A,B) if q.random()<.6 else (B,A);room=cap-sum(d.values()) if d is B else 99
            if safe:
                if s.get('g',0)>=n and room>=n:s['g']-=n;d['g']=d.get('g',0)+n
            else:
                s['g']=max(0,s.get('g',0)-n)
                if room>=n:d['g']=d.get('g',0)+n
        return A.get('g',0)+B.get('g',0)==20
    k=int(r.integers(1e9));return go(True),go(False)
@drill('online-persistence/transactional-inventory')
def _(r):
    req=[(i,int(r.integers(1,50))) for i in range(30)];net=[x for x in req for _ in range(1+int(r.random()<.3))];want=sum(v for _,v in req);seen=set();a=b=0
    for i,v in net:
        b+=v
        if i not in seen:seen.add(i);a+=v
    return a==want,b==want
@drill('online-safety-and-fairness/rate-limits')
def _(r):
    rate,burst=float(r.uniform(2,8)),int(r.integers(3,8))
    def bucket(ts):
        k,l,n=burst,0.,0
        for t in ts:
            k=min(burst,k+(t-l)*rate);l=t
            if k>=1:k-=1;n+=1
        return n
    flood=np.arange(0,20,.01);honest=np.sort(np.r_[np.linspace(5,5.05,burst),np.linspace(10,10.05,burst)])
    gap=1/rate;n=0;l=-9
    for t in honest:
        if t-l>=gap:n+=1;l=t
    return bucket(flood)<=20*rate+burst+1 and bucket(honest)==len(honest),n==len(honest)
@drill('online-safety-and-fairness/server-validation')
def _(r):
    v=6.;t=np.cumsum(r.uniform(.03,.07,80));x=np.cumsum(np.r_[0,np.diff(t)]*v*r.uniform(.5,1,80));c=x.copy();j=int(r.integers(5,75));c[j:]+=r.uniform(3,20)
    chk=lambda p:bool(np.all(np.diff(p)<=v*np.diff(t)*1.1+.05));flat=lambda p:bool(np.all(np.diff(p)<=v*.05));return chk(x) and not chk(c),flat(x) and not flat(c) # wrong way ignores real packet timing
@drill('world-simulation-persistence/state-migration')
def _(r):
    up={1:lambda s:{**s,'v':2,'hp':s['health']},2:lambda s:{**s,'v':3,'pos':[s['x'],s['y'],0]},3:lambda s:{**s,'v':4,'hp':s['hp']*10}}
    v=int(r.integers(1,4));s={'v':1,'health':int(r.integers(1,100)),'x':1.,'y':2.};w=s['health']
    while s['v']<v:s=up[s['v']](s)
    a=dict(s)
    while a['v']<4:a=up[a['v']](a)
    b={**s,'v':4,'hp':s.get('hp',s['health'])} # jump to the newest version in one go
    f=lambda q:q.get('hp')==w*10 and 'pos' in q;return f(a),f(b)
@drill('player-control/camera-input')
def _(r):
    k=float(r.uniform(4,15));T=.5;e=lambda n:1-math.exp(-k*T/n);l=lambda n:min(1,.15)
    def go(f,n):
        x=0.
        for _ in range(n):x+=(1-x)*f(n)
        return x
    return abs(go(e,15)-go(e,72))<1e-9,abs(go(l,15)-go(l,72))<.02
@drill('vfx-particles/trails')
def _(r):
    t=np.linspace(0,1,2001);x=np.cumsum(r.uniform(1,8)*(1+30*np.exp(-((t-r.uniform(.3,.7))/.05)**2)))/2000;d=.25;a=[x[0]]
    for q in x:
        if q-a[-1]>=d:a.append(q)
    b=x[::66];return np.diff(a).max()<d*1.6,np.diff(b).max()<d*1.6
@drill('multiplayer-networking/interpolation')
def _(r):
    # 10% loss and uneven delay. The delay is sized from measured gaps: a fixed 0.3 s failed about 1 case in 1,000.
    ts=np.arange(0,4,.05);keep=r.random(len(ts))>.1;keep[[0,-1]]=1;ts=ts[keep];f=lambda t:3*np.sin(1.7*t);arr=ts+r.uniform(.03,.08,len(ts));D=float((np.maximum.accumulate(arr)[1:]-ts[:-1]).max())+.001;q=np.arange(D+.1,3.5,1/60)
    past=np.array([np.interp(t-D,ts[arr<=t],f(ts[arr<=t])) for t in q]);last=np.array([f(ts[arr<=t][-1]) for t in q])
    return np.abs(past-f(q-D)).max()<.2 and np.abs(np.diff(past)).max()<.12,np.abs(np.diff(last)).max()<.12
@drill('multiplayer-networking/prediction')
def _(r):
    n,lag=120,int(r.integers(4,15));u=r.choice([-1,0,1],n);push=np.zeros(n);push[int(r.integers(20,80))]=2.;S=np.cumsum(u*.1+push);c=n_=0.;eb=[]
    for i in range(n):
        c+=u[i]*.1;j=i-lag
        if j>=0:c=S[j]+(u[j+1:i+1]*.1).sum() # accept old server state, replay newer inputs
        n_=S[j] if j>=0 else 0.;eb.append(abs(n_-S[i]))
    return abs(c-S[-1])<1e-9,max(eb[90:])<.05
@drill('session-lifecycle/peer-coordination')
def _(r):
    ids=r.choice(10000,6,False);o=[r.permutation(ids) for _ in range(6)];return len({int(min(x)) for x in o})==1,len({int(x[0]) for x in o})==1
@drill('session-lifecycle/matchmaking')
def _(r):
    n=60;sk=r.normal(0,1,n);at=np.sort(r.uniform(0,60,n))
    def go(tol):
        w=[];gaps=[];t=0
        while t<200:
            t+=1;w+=[i for i in range(n) if t-1<at[i]<=t]
            for i in list(w):
                if i not in w:continue
                c=[j for j in w if j!=i and abs(sk[i]-sk[j])<=max(tol(t-at[i]),tol(t-at[j]))]
                if c:j=min(c,key=lambda j:abs(sk[i]-sk[j]));w.remove(i);w.remove(j);gaps.append(abs(sk[i]-sk[j]))
        return len(w),np.mean(gaps)
    a=go(lambda s:.1+.05*s);b=go(lambda s:.1);c=go(lambda s:9);return a[0]==0 and a[1]<c[1],b[0]==0
@drill('sound-design-spatial-audio/voice-priority')
def _(r):
    imp=r.integers(0,4,60);loud=r.random(60);k=sorted(range(60),key=lambda i:(imp[i],loud[i]))[-16:];b=range(16);top=[i for i in range(60) if imp[i]==3][:16];f=lambda s:sum(imp[i]==3 for i in s)==min(16,(imp==3).sum())
    return f(k),f(b)
@drill('audio-modeling/edit-and-restore')
def _(r):
    t=np.arange(9600)/48000;x=np.sin(2*np.pi*r.uniform(100,900)*t+r.uniform(0,6));i=int(r.integers(3000,6000));f=np.ones(i);f[-96:]=np.linspace(1,0,96);step=np.abs(np.diff(x)).max()
    return abs((x[:i]*f)[-1])<=step*1.05,abs(x[i-1])<=step*1.05
@drill('materials-shaders/color-space')
def _(r):
    lin=lambda c:np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4);enc=lambda c:np.where(c<=.0031308,c*12.92,1.055*c**(1/2.4)-.055)
    p=np.r_[r.uniform(0,.15,8),r.uniform(.8,1,8)];true=lin(p).mean();return abs(float(lin(enc(lin(p).mean())))-true)<1e-6,abs(float(lin(p.mean()))-true)<.03
@drill('rendering-pipeline/rasterization')
def _(r):
    def eff(s): # share of shaded pixels that are really covered, with 2x2 pixel blocks
        c=q=0
        for _ in range(60):
            a=r.random()*6.28;o=r.random(2)*8+40;T=np.array([o+s*np.array([math.cos(a+k*2.094),math.sin(a+k*2.094)]) for k in range(3)]);y,x=np.mgrid[0:84,0:84]+.5
            e=[(T[(k+1)%3][0]-T[k][0])*(y-T[k][1])-(T[(k+1)%3][1]-T[k][1])*(x-T[k][0])>=0 for k in range(3)];m=e[0]&e[1]&e[2];c+=m.sum();q+=4*m.reshape(42,2,42,2).any((1,3)).sum()
        return c/max(q,1)
    return eff(20)>.75,eff(1)>.75
@drill('npc-ai-navigation/utility-ai')
def _(r):
    n=600;s=np.stack([.5+.02*np.sin(np.arange(n)/200+p) for p in r.random(3)*6])+r.normal(0,.03,(3,n))
    def flips(b):
        c=0;f=0
        for i in range(n):
            q=s[:,i].copy();q[c]+=b;k=int(q.argmax());f+=k!=c;c=k
        return f
    return flips(.15)<=12,flips(0)<=12
@drill('npc-ai-navigation/perception')
def _(r):
    a=r.uniform(-math.pi,math.pi,300);d=r.uniform(0,40,300);wall=r.random(300)<.3;true=(abs(a)<1)&(d<20)&~wall;see=(np.cos(a)>math.cos(1))&(d<20)&~wall;return np.array_equal(see,true),np.array_equal(d<20,true)
@drill('skeletal-rigging/fk-and-ik')
def _(r):
    a,b=r.uniform(.25,.4,2);d=r.uniform(abs(a-b)+.02,a+b-.02);t=r.uniform(-3,3);T=d*np.array([math.cos(t),math.sin(t)])
    s=lambda T:(lambda D:(math.atan2(T[1],T[0])-math.acos(np.clip((a*a+D*D-b*b)/(2*a*D),-1,1)),math.pi-math.acos(np.clip((a*a+b*b-D*D)/(2*a*b),-1,1))))(np.hypot(*T))
    f=lambda q,o:o+np.array([a*math.cos(q[0])+b*math.cos(q[0]+q[1]),a*math.sin(q[0])+b*math.sin(q[0]+q[1])])
    q=s(T);move=r.uniform(-.02,.02,2)+np.array([.05,0]);T2=T-move;ik=np.hypot(*T2)<a+b and np.hypot(*T2)>abs(a-b)
    return np.hypot(*(f(q,0)-T))<1e-6 and (not ik or np.hypot(*(f(s(T2),move)-T))<1e-6),np.hypot(*(f(q,move)-T))<.01
@drill('motion-systems/contact-detection')
def _(r):
    n=600;ph=(np.arange(n)/60*1.0)%1;true=ph<.6;h=np.where(true,0,.12*np.sin((ph-.6)/.4*np.pi))+r.normal(0,.012,n);raw=h<.02;out=[];c=raw[0];k=0
    for v in raw:
        k=k+1 if v!=c else 0
        if k>=4:c=v;k=0
        out.append(c)
    f=lambda x:np.abs(np.diff(np.asarray(x,int))).sum();return f(out)<=22,f(raw)<=22
@drill('game-dev/rigging-and-animation/locomotion-and-traversal')
def _(r):
    v=r.uniform(1,4);stride=1.4;slide=lambda rate:abs(v-stride*rate)*.4;return slide(v/stride)<.01,slide(1.)<.01
@drill('cinematic-stunts/multi-phase-transitions')
def _(r):
    t=np.arange(0,1,1/60);p,w=r.uniform(0,6,2);f=lambda s:np.sin(2*np.pi*s+p);i=40;v=np.diff(f(t))[i]*60;c=np.linspace(0,1,601);g=np.sin(2*np.pi*c+w);gv=np.gradient(g,c);j=int(np.argmin((g-f(t[i]))**2+(.15*(gv-v))**2));k=int(np.argmin((g-f(t[i]))**2+(gv*v>0)*9))
    return abs(gv[j]-v)<.6 and abs(g[j]-f(t[i]))<.1,abs(gv[k]-v)<.6
@drill('everyday-human-motion/reach')
def _(r):
    t=np.linspace(0,1,201);d=r.uniform(.2,.8);x=d*(10*t**3-15*t**4+6*t**5);v=np.gradient(x,t);L=d*t;return abs(t[v.argmax()]-.5)<.02 and v[0]<.02,np.gradient(L,t)[0]<.02
@drill('soft-simulation/ropes')
def _(r):
    n=20;load=float(r.uniform(5,30));w=np.ones(n+1);w[0]=0;w[-1]=1/load
    def go(sub,it):
        x=np.stack([np.arange(n+1)*.1,np.zeros(n+1)],1);v=np.zeros_like(x);h=1/60/sub
        for _ in range(90*sub):
            v[1:,1]-=9.81*h;p=x+v*h;p[0]=0
            for _ in range(it):
                for i in range(n):
                    d=p[i+1]-p[i];l=math.sqrt(d@d)+1e-9;c=(l-.1)/l/(w[i]+w[i+1])*d;p[i]+=w[i]*c;p[i+1]-=w[i+1]*c
            v=(p-x)/h;x=p
        return np.abs(np.sqrt((np.diff(x,axis=0)**2).sum(1))/.1-1).max() # worst segment, so errors cannot cancel
    a,b=go(16,1),go(1,16);return a<.01,b<.01
@drill('level-design-puzzles/traversal')
def _(r):
    v0,g,run=r.uniform(4,7),r.uniform(12,25),r.uniform(3,8);t=0;x=y=0.;vy=v0
    while y>=0:x+=run/240;vy-=g/240;y+=vy/240
    safe=.9*run*2*v0/g;guess=3.;return safe<=x and safe>.7*x,.7*x<guess<=x
@drill('vehicles/boats')
def _(r):
    def go(pts):
        a=float(tilt);w=0.;h=0.;vh=0.
        for _ in range(1200):
            F=T=0
            for q in pts:
                dep=np.clip(.25-(h+q*math.sin(a)),0,1);f=dep*40/len(pts);F+=f;T+=f*q*math.cos(a)
            vh+=(F-10-2*vh)/120;h+=vh/120;w+=(T-2*w)/120;a+=w/120
        return abs(a)
    tilt=r.uniform(.15,.5)*r.choice([-1,1]);return go([-1,-.5,.5,1])<.03,go([0.])<.03
@drill('single-player-narrative/quest-graphs')
def _(r):
    q={'a':[],'b':[],'c':['a','b'],'d':['a'],'e':['c','d']};st=set();step=0;order=['a','b','c','d','e']
    while len(st)<5:
        o=[k for k in q if k not in st and all(x in st for x in q[k])]
        if not o:break
        k=str(r.choice(o));st.add(k);step+=k==order[step] if step<5 else 0
    return len(st)==5,step==5
@drill('gameplay-progression-inventory/game-economy')
def _(r):
    inc=r.uniform(5,20,50);m=n=np.zeros(50)
    for _ in range(400):m=m+inc-m*.05;n=n+inc
    return m.max()<=inc.max()/.05,n.max()<=inc.max()/.05
@drill('online-persistence/conflict-resolution')
def _(r):
    A,B,C=[frozenset(r.integers(0,40,12).tolist()) for _ in range(3)];return (A|B)|C==C|(B|A) and A<=A|B and B<=A|B,A<=B
@drill('video-modeling/multi-view-geometry')
def _(r):
    P=np.array([*r.uniform(-1,1,2),r.uniform(4,12)]);f=1000
    def dep(C):
        a=(P[:2]/P[2]*f+r.normal(0,.3,2))/f;Q=P-C;b=(Q[:2]/Q[2]*f+r.normal(0,.3,2))/f;A=np.array([[a[0]-b[0]],[a[1]-b[1]]]);k=-np.array([-C[0],-C[1]]);
        return float((A.T@k/(A.T@A)).item())
    return abs(dep(np.array([1.,0,0]))/P[2]-1)<.05,abs(dep(np.array([.0001,0,0]))/P[2]-1)<.05
@drill('image-referenced-modeling/camera-matching')
def _(r):
    f=r.uniform(600,2500);a,b=r.uniform(.3,1.2),r.uniform(-.5,.5);R=np.array([[1,0,0],[0,math.cos(b),-math.sin(b)],[0,math.sin(b),math.cos(b)]])@np.array([[math.cos(a),0,math.sin(a)],[0,1,0],[-math.sin(a),0,math.cos(a)]]);v=[f*R[:2,i]/R[2,i] for i in (0,2)]
    return abs(math.sqrt(-(v[0]@v[1]))/f-1)<1e-6,abs(1200/f-1)<.05
@drill('image-referenced-modeling/silhouette-reconstruction')
def _(r):
    y,x=np.mgrid[-1:1:81j,-1:1:81j];s=x**2+y**2<.8;c=r.uniform(-.1,.1);n=s&~((abs(x-c)<.15)&(y>0));H=np.ones_like(s)
    for t in np.linspace(0,np.pi,60,False):
        u=np.round((x*np.cos(t)+y*np.sin(t))*40).astype(int)+60;b=np.zeros(121,bool);b[u[n]]=1;H&=b[u]
    return bool((H|~n).all()) and H.sum()>n.sum()*1.05,H.sum()<=n.sum()*1.02 # hull holds the shape, and hides the hollow
@drill('vehicles/arcade-tuning')
def _(r):
    w=r.uniform(1.4,1.8);mu=r.uniform(1.,1.4);f=lambda h:w/2/h>mu;return f(.4),f(r.uniform(.75,1.1))
@drill('motion-systems/cloth-and-hair-secondary-motion')
def _(r):
    k=r.uniform(200,2000);w=math.sqrt(k);z=.7;h=1/20
    def ok(imp):
        x,v=1.,0.
        for _ in range(60):
            if imp:v=(v-h*k*x)/(1+2*z*w*h+h*h*k);x+=h*v
            else:x,v=x+h*v,v+h*(-k*x-2*z*w*v)
            if abs(x)>1e6:return False
        return abs(x)<.05
    return ok(True),ok(False)
@drill('original-adaptive-music/beat-transitions')
def _(r):
    bar=240/r.uniform(70,170);t=r.uniform(0,100);n=math.ceil(t/bar)*bar;off=lambda x:min(x%bar,bar-x%bar);return off(n)<1e-6 and n-t<=bar,off(t)<.02
@drill('rendering-pipeline/shadows')
def _(r):
    n,f=.1,float(r.uniform(200,800));k=4;s=[.7*n*(f/n)**(i/k)+.3*(n+(f-n)*i/k) for i in range(k+1)];return (s[1])/2048<.05,f/2048<.05
@drill('gameplay-progression-inventory/items')
def _(r):
    T={'dur':100};A=dict(T,id=1);B=dict(T,id=2);A['dur']-=5;s=T;p,q=s,s;p['dur']-=5;return B['dur']==100,q['dur']==100
@drill('npc-ai-navigation/group-behavior')
def _(r):
    P=r.random((5,2))*10;T=r.random((5,2))*10;C=np.hypot(*(P[:,None]-T[None]).transpose(2,0,1));near=C.argmin(1);left=set(range(5));own=[]
    for i in range(5):j=min(left,key=lambda j:C[i,j]);left.remove(j);own.append(j)
    return len(set(own))==5,len(set(near.tolist()))==5
# --- skills added in batch 0005 ---
@drill('movement-controllers/input-buffering-and-coyote-time')
def _(r):
    e=r.uniform(-.09,.09,20) # human timing error around landing or leaving a ledge
    return bool((abs(e)<=.1).all()),bool((abs(e)<=1/60).all())
@drill('multiplayer-networking/lag-compensation-rewind')
def _(r):
    v,lat=r.uniform(3,7)*r.choice([-1,1]),r.uniform(.08,.2);T=np.arange(0,3,1/60);X=v*T;t=r.uniform(1,2);aim=v*(t-lat);back=np.interp(t-lat+r.normal(0,.004),T,X);return abs(back-aim)<.3,abs(v*t-aim)<.3
@drill('multiplayer-networking/clock-synchronization')
def _(r):
    off=r.uniform(-5,5);u=.03+r.exponential(.03,100);d=.03+r.exponential(.03,100)*r.uniform(1,3);e=off+(u-d)/2;b=int((u+d).argmin());return abs(e[b]-off)<.02,abs(e[0]-off)<.02
@drill('multiplayer-networking/replication/quantized-state')
def _(r):
    R=512.;x=r.uniform(-R,R,500);q=lambda b:np.round((x+R)/(2*R)*(2**b-1))/(2**b-1)*2*R-R;return np.abs(q(17)-x).max()<.005,np.abs(q(10)-x).max()<.005
@drill('multiplayer-networking/deterministic-simulation')
def _(r):
    f=r.normal(0,1,300)*10.**r.integers(-3,5,300);p=r.permutation(300);i=np.round(f*65536).astype(np.int64);s=lambda a:float(np.cumsum(a.astype(np.float32))[-1]);return int(i.sum())==int(i[p].sum()),s(f)==s(f[p])
@drill('runtime-systems/fixed-step-accumulator')
def _(r):
    def go(dts,fix):
        x,v,a=1.,0.,0.
        for d in dts:
            a+=d
            for h in ([1/60]*int((a+1e-9)*60) if fix else [d]):v-=40*x*h;x+=v*h;a-=h
        return x
    n=int(r.integers(2,6))*60;A=np.full(n*2,1/120);B=np.full(n//2,1/30);return abs(go(A,1)-go(B,1))<1e-6,abs(go(A,0)-go(B,0))<.01
@drill('physics-destruction/spatial-hash-broadphase')
def _(r):
    n=300;P=r.random((n,2))*60;d=1.;g={}
    for i,q in enumerate(P):g.setdefault((int(q[0]//d),int(q[1]//d)),[]).append(i)
    pr=set();c=0
    for i,q in enumerate(P):
        for a in (-1,0,1):
            for b in (-1,0,1):
                for j in g.get((int(q[0]//d)+a,int(q[1]//d)+b),[]):
                    if j>i:
                        c+=1
                        if np.hypot(*(q-P[j]))<d:pr.add((i,j))
    M=np.hypot(*(P[:,None]-P[None]).transpose(2,0,1))<d;true={(i,j) for i,j in zip(*np.nonzero(M)) if j>i};same={(i,j) for k in g.values() for i in k for j in k if j>i and M[i,j]}
    return pr==true and c<n*(n-1)/2/20,same==true
@drill('world-partition/floating-origin')
def _(r):
    b=r.uniform(2e5,9e5);d=r.uniform(.001,.003,200);w=np.float32(b);l=np.float32(0)
    for q in d:w=np.float32(w+np.float32(q));l=np.float32(l+np.float32(q))
    return abs(float(l)-d.sum())<1e-3,abs(float(w)-float(np.float32(b))-d.sum())<1e-3
@drill('skeletal-rigging/quaternion-shortest-path')
def _(r):
    a=r.normal(size=4);a/=np.linalg.norm(a);b=a+r.normal(size=4)*.3;b/=np.linalg.norm(b);b*=r.choice([-1,1])
    def mx(b):
        P=[a*(1-t)+b*t for t in np.linspace(0,1,50)];P=[p/np.linalg.norm(p) for p in P];return sum(2*math.acos(min(1,abs(float(p@q)))) for p,q in zip(P,P[1:]))
    need=2*math.acos(min(1,abs(float(a@b))));return mx(b if a@b>0 else -b)<need*1.01+1e-6,mx(b)<need*1.01+1e-6
@drill('motion-systems/blending/inertialization')
def _(r):
    p,w=r.uniform(0,6,2);t=np.arange(0,1,1/120);A=lambda s:np.sin(2*np.pi*s+p);B=lambda s:np.sin(2*np.pi*s+w)*1.2;c=60;y=lambda s:(1+s)*0+1;off=A(t[c])-B(t[c]);dv=(A(t[c])-A(t[c-1])-(B(t[c])-B(t[c-1])))*120;k=20.;s=t[c:]-t[c]
    good=np.r_[A(t[:c]),B(t[c:])+(off+(dv+k*off)*s)*np.exp(-k*s)];bad=np.r_[A(t[:c]),B(t[c:])];lim=.35;return np.abs(np.diff(good)).max()<lim and abs(good[-1]-B(t[-1]))<.01,np.abs(np.diff(bad)).max()<lim*.4
@drill('camera-controls/constant-speed-splines')
def _(r):
    P=np.cumsum(r.uniform(.3,3,(4,2)),0);u=np.linspace(0,1,4001)[:,None];C=(1-u)**3*P[0]+3*(1-u)**2*u*P[1]+3*(1-u)*u*u*P[2]+u**3*P[3];L=np.r_[0,np.cumsum(np.hypot(*np.diff(C,axis=0).T))];i=np.searchsorted(L,np.linspace(0,L[-1]*.9999,60));sp=lambda X:(lambda d:d.max()/d.min())(np.hypot(*np.diff(X,axis=0).T));return sp(C[i])<1.1,sp(C[::67])<1.1
@drill('gameplay-progression-inventory/rewards/shuffle-bag')
def _(r):
    n=10;b=np.concatenate([r.permutation(n)==0 for _ in range(40)]);q=r.random(400)<1/n;g=lambda x:np.diff(np.r_[-1,np.nonzero(x)[0]]).max();return g(b)<=2*n-1 and b.mean()==1/n,g(q)<=2*n-1
@drill('rendering-pipeline/reversed-depth')
def _(r):
    n=.1;z=np.sort(r.uniform(2000,9000,400));z2=z*(1+2e-5);f=10000.;std=lambda z:np.float32((f/(f-n))*(1-n/z));rev=lambda z:np.float32(n/z);return bool((rev(z)>rev(z2)).all()),bool((std(z)<std(z2)).all())
@drill('rendering-pipeline/dithering')
def _(r):
    a=r.uniform(.05,.8);x=np.repeat(np.linspace(a,a+.012,64),256);q=lambda y:np.round(y*255)/255;e=lambda y:np.abs(y.reshape(64,256).mean(1)-x.reshape(64,256).mean(1)).max();return e(q(x+(r.random(x.size)-.5)/255))<.0006,e(q(x))<.0006
@drill('audio-modeling/mixing/equal-power-crossfade')
def _(r):
    n=48000;a,b=r.normal(size=(2,n));t=np.linspace(0,1,n);p=lambda y:(y[n//2-3000:n//2+3000]**2).mean();return abs(p(a*np.cos(t*np.pi/2)+b*np.sin(t*np.pi/2))-1)<.12,abs(p(a*(1-t)+b*t)-1)<.12
@drill('player-control/camera-input/radial-dead-zone')
def _(r):
    a=r.uniform(-3.1,3.1);m=r.uniform(.3,1);v=m*np.array([math.cos(a),math.sin(a)]);d=.2;R=v/m*(m-d)/(1-d);A=np.where(abs(v)>d,v,0);g=lambda q:abs((math.atan2(q[1],q[0])-a+math.pi)%(2*math.pi)-math.pi)<.01;return g(R),g(A)
@drill('navigation-meshes/path-search-heuristics')
def _(r):
    import heapq
    n=24;G=r.random((n,n))<.28;G[0,0]=G[-1,-1]=0;C=r.integers(1,6,(n,n))
    def go(k):
        g={(0,0):0};q=[(0,0,(0,0))];done=set()
        while q:
            _,c,p=heapq.heappop(q)
            if p in done:continue
            done.add(p)
            if p==(n-1,n-1):return c
            for a,b in ((0,1),(1,0),(0,-1),(-1,0)):
                s=(p[0]+a,p[1]+b)
                if 0<=s[0]<n and 0<=s[1]<n and not G[s] and c+C[s]<g.get(s,1e9):g[s]=c+C[s];heapq.heappush(q,(g[s]+k*(2*n-2-s[0]-s[1]),int(g[s]),s))
        return None
    b=go(0);return go(1)==b,go(6)==b
@drill('session-lifecycle/matchmaking/skill-rating')
def _(r):
    n=24;s=r.normal(0,300,n);R=np.zeros(n);W=np.zeros(n);act=r.uniform(.2,1,n);act/=act.sum()
    for k in range(6000):
        i,j=r.choice(n,2,False,p=act);w=r.random()<1/(1+10**((s[j]-s[i])/400));e=1/(1+10**((R[j]-R[i])/400));K=32 if k<3000 else 10;R[i]+=K*(w-e);R[j]-=K*(w-e);W[i if w else j]+=1
    rk=lambda x:np.argsort(np.argsort(x));c=lambda x:np.corrcoef(rk(x),rk(s))[0,1];return c(R)>.85,c(W)>.85
# --- batch 0006: drafts turned into drills ---
@drill('direct-3d-modeling/scale-and-pivots')
def _(r):
    w=r.uniform(.7,1.2);a=r.uniform(.3,1.6);edge=np.array([0.,0]);R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]);turn=lambda p,c:R@(p-c)+c;return np.hypot(*(turn(edge,np.array([0.,0]))-edge))<1e-9,np.hypot(*(turn(edge,np.array([w/2,0]))-edge))<.01
@drill('video-modeling/temporal-consistency')
def _(r):
    n=240;t=np.arange(n);c=int(r.integers(80,160));x=np.exp(-((t-c)/6.)**2)+r.normal(0,.03,n);k=np.exp(-.5*(np.arange(-8,9)/3.)**2);k/=k.sum();both=np.convolve(x,k,'same');y=np.zeros(n);q=0.
    for i in t:q+=.2*(x[i]-q);y[i]=q # one-way smoothing arrives late
    return abs(int(both.argmax())-c)<=1,abs(int(y.argmax())-c)<=1
@drill('materials-shaders/transparency')
def _(r):
    n=4;z=r.permutation(n);c=r.random((n,3));al=r.uniform(.3,.7,n);bg=r.random(3)
    def comp(o):
        x=bg.copy()
        for i in o:x=c[i]*al[i]+x*(1-al[i])
        return x
    true=np.zeros(3);T=1.
    for i in np.argsort(z):true+=T*al[i]*c[i];T*=1-al[i] # what light really does, worked out front to back
    true=true+T*bg;m=list(np.argsort(-z));return np.allclose(comp(m),true),np.allclose(comp(range(n)),true,atol=.01)
@drill('original-adaptive-music/looping')
def _(r):
    n=24000;t=np.arange(2*n)/48000;x=np.zeros(2*n);on=int(r.uniform(.6,.9)*n);x[on:]=np.sin(2*np.pi*r.uniform(200,600)*t[:2*n-on])*np.exp(-t[:2*n-on]*r.uniform(5,9));real=x[:n]+x[n:] # steady state of the endless loop
    cut=x[:n];e=lambda y:np.abs(y-real).max();folded=x.copy();folded[:n]+=folded[n:];return e(folded[:n])<1e-9,e(cut)<.02
@drill('runtime-systems/scene-graphs')
def _(r):
    a=r.uniform(.3,1.2);s=np.diag([r.uniform(1.5,3),1.]);R=np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]);sq=lambda M:abs(M[:,0]@M[:,1])/(np.linalg.norm(M[:,0])*np.linalg.norm(M[:,1]))<1e-6;return sq(R@(np.eye(2)*2)),sq(s@R) # uneven parent scale shears a rotated child
@drill('data-architecture/configuration')
def _(r):
    L=[{k:int(r.integers(100)) for k in 'abcdef' if r.random()<p} for p in (1,.4,.4,.3)];want={k:next(l[k] for l in reversed(L) if k in l) for k in 'abcdef'};a={}
    for l in L:a.update(l)
    b={}
    for i in r.permutation(4):b.update(L[i])
    return a==want,b==want
@drill('data-architecture/asset-dependency-graphs')
def _(r):
    n=30;D={i:[int(j) for j in r.choice(i,min(i,int(r.integers(0,3))),False)] if i else [] for i in range(n)};root=n-1;need=set();st=[root]
    while st:
        i=st.pop()
        if i not in need:need.add(i);st+=D[i]
    ok=lambda s:all(set(D[i])<=s for i in s) and root in s;return ok(need) and len(need)<=n,ok({root,*D[root]}) # direct uses only misses what those use
@drill('engine-interoperability/coordinate-systems')
def _(r):
    p=r.normal(size=(3,3));conv=lambda q:np.stack([q[:,0],q[:,2],-q[:,1]],1);det=lambda q:np.linalg.det(q);swap=lambda q:np.stack([q[:,0],q[:,2],q[:,1]],1);return abs(det(conv(p))-det(p))<1e-9,abs(det(swap(p))-det(p))<1e-9 # swapping two axes alone mirrors the model
@drill('performance-streaming-lod/streaming')
def _(r):
    cell=32.;load=r.uniform(.8,2.);n=1800;v=np.clip(r.uniform(5,20)+np.cumsum(r.normal(0,.35,n)),3,60);x=np.cumsum(v)/60
    def gaps(reach): # one request per cell; a gap is standing in a cell that has not finished loading
        ask={k:0. for k in range(3)};g=0
        for i in range(n):
            for k in range(int((x[i]+reach(v[i]))//cell)+1):ask.setdefault(k,i/60)
            g+=i/60<ask.get(int(x[i]//cell),1e9)+(load if int(x[i]//cell)>2 else 0)
        return g
    return gaps(lambda v:(v+8)*load*1.25)==0,gaps(lambda v:20.)==0
@drill('simulation-intelligence/crowds')
def _(r):
    n=int(r.integers(80,300));cost=r.uniform(.05,.15,n);per=8;k=math.ceil(n/per);sl=[cost[i::k].sum() for i in range(k)];return max(sl)<2. and k/60<1.,cost.sum()<2.
@drill('soft-simulation/fluids')
def _(r):
    n=64;h=np.ones(n)+.5*np.exp(-((np.arange(n)-r.uniform(15,45))/4)**2);V=h.sum();a=h.copy();u=np.zeros(n+1);b=h.copy();v=np.zeros(n)
    for _ in range(600):
        u[1:-1]-=.2*(a[1:]-a[:-1]);u*=.995;a-=.2*np.diff(u) # flow between columns: what leaves one enters the next
        l=np.r_[b[1:],1.]+np.r_[1.,b[:-1]]-2*b;v+=.1*l;v*=.995;b+=v
    return abs(a.sum()-V)<1e-6,abs(b.sum()-V)<.5
@drill('game-mechanics/resource-loops')
def _(r):
    q=r.uniform(-5,5,200);led=np.cumsum(q);i=int(r.integers(20,180));leak=q.copy();leak[i]+=r.uniform(1,4);find=lambda a:np.nonzero(np.abs(np.diff(np.r_[0,a])-q)>1e-6)[0].tolist();return find(np.cumsum(leak))==[i],abs(np.cumsum(leak)[-1]-led[-1])<1e-6
@drill('data-engineering/split-isolation')
def _(r):
    g=np.repeat(np.arange(160),6);C=r.normal(size=(160,6));y=r.integers(0,2,160)[g];X=C[g]+r.normal(0,.15,(960,6)) # 40 held-out groups: with 10, lucky guessing passed 85% about once in 100
    def acc(tr):
        A,B=X[tr],X[~tr];return (y[tr][((B[:,None]-A[None])**2).sum(2).argmin(1)]==y[~tr]).mean()
    grp=np.isin(g,r.choice(160,120,False));rnd=r.random(960)<.75;return acc(grp)<.85,acc(rnd)<.85 # labels are pure chance, so a high score can only be a leak
@drill('data-engineering/deduplication')
def _(r):
    X=r.random((60,16));d=int(r.integers(60));Y=np.r_[X,X[[d]]+r.normal(0,.004,(1,16))];near=[(i,j) for i in range(61) for j in range(i) if np.abs(Y[i]-Y[j]).max()<.03];ex=[(i,j) for i in range(61) for j in range(i) if np.array_equal(Y[i],Y[j])];return near==[(60,d)],ex==[(60,d)]
@drill('training-and-evaluation/calibration')
def _(r):
    n=6000;z=r.normal(0,1.5,n);y=r.random(n)<1/(1+np.exp(-z));o=z*r.uniform(2.2,3.5);v=slice(0,n//2);w=slice(n//2,n);p=lambda T,s:1/(1+np.exp(-o[s]/T));nll=lambda T:-np.log(np.where(y[v],p(T,v),1-p(T,v))+1e-12).mean();T=min(np.linspace(1,5,81),key=nll)
    def ece(q):
        b=np.minimum((q*10).astype(int),9);return sum((b==k).mean()*abs(q[b==k].mean()-y[w][b==k].mean()) for k in range(10) if (b==k).any())
    return ece(p(T,w))<.05,ece(p(1,w))<.05
@drill('quality-assurance/visual-regression')
def _(r):
    a=r.random((40,40));noise=a+r.normal(0,.004,a.shape);bug=noise.copy();x=int(r.integers(0,30));bug[x:x+8,x:x+8]+=.3;same=lambda p,q:(np.abs(p-q)>.05).mean()<.002;return same(a,noise) and not same(a,bug),np.array_equal(a,noise) and not np.array_equal(a,bug)
# --- skills added in batch 0006 ---
@drill('task-dependencies/critical-path-scheduling')
def _(r):
    n=14;d=r.integers(1,9,n);D={i:[j for j in range(i) if r.random()<.25] for i in range(n)};e=[0]*n
    for i in range(n):e[i]=max([e[j] for j in D[i]],default=0)+int(d[i])
    # simulate everyone starting as soon as blockers finish
    done={};t=0
    while len(done)<n:
        for i in range(n):
            if i not in done and all(j in done and done[j]<=t for j in D[i]):done[i]=t+int(d[i])
        t+=1
    real=max(done.values());return max(e)==real,int(d.max())==real # guessing from the longest single task
@drill('direct-3d-modeling/triangulation-independent-normals')
def _(r):
    h=r.uniform(.5,2);V=np.array([[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,-h],[1,0,-h]],float) # top quad and front quad share the corner
    def nrm(T,ang):
        s=np.zeros(3)
        for t in T:
            if 0 not in t:continue
            k=t.index(0);a,b,c=V[t[k]],V[t[(k+1)%3]],V[t[(k+2)%3]];u,w=b-a,c-a;N=np.cross(u,w);N/=np.linalg.norm(N);s+=N*(math.acos(np.clip(u@w/np.linalg.norm(u)/np.linalg.norm(w),-1,1)) if ang else 1)
        return s/np.linalg.norm(s)
    F=[(0,5,1),(0,4,5)];A=[(0,1,2),(0,2,3)]+F;B=[(0,1,3),(1,2,3)]+F;return np.allclose(nrm(A,1),nrm(B,1),atol=1e-6),np.allclose(nrm(A,0),nrm(B,0),atol=1e-3)
@drill('skin-weights/twist-volume-preservation')
def _(r):
    a=r.uniform(1.8,3.0);p=np.array([math.cos(q:=r.uniform(0,6.28)),math.sin(q)]);R=lambda t:np.array([[math.cos(t),-math.sin(t)],[math.sin(t),math.cos(t)]]);lin=(R(0)+R(a))@p/2;return abs(np.linalg.norm(R(a/2)@p)-1)<1e-9,np.linalg.norm(lin)>.9
@drill('terrain-variation/seamless-chunk-borders')
def _(r):
    s=int(r.integers(1e9))
    def lat(x,y):return np.random.default_rng([s,x+10**6,y+10**6]).random()
    def h(x,y):
        i,j=math.floor(x),math.floor(y);u,v=x-i,y-j;u=u*u*(3-2*u);v=v*v*(3-2*v);return (lat(i,j)*(1-u)+lat(i+1,j)*u)*(1-v)+(lat(i,j+1)*(1-u)+lat(i+1,j+1)*u)*v
    c=int(r.integers(-50,50));Y=r.uniform(0,8,6);good=max(abs(h(c*8+8,y)-h((c+1)*8+0,y)) for y in Y) # both chunks ask for world positions
    L=[np.random.default_rng([s,c+k+100]).random((9,9)) for k in (0,1)];bad=np.abs(L[0][-1]-L[1][0]).max();return good<1e-12,bad<.02
@drill('transparency/premultiplied-alpha')
def _(r):
    c=r.uniform(.5,1,3);hid=r.uniform(0,.2,3);al=np.array([1,1,0,0.]);rgb=np.stack([c,c,hid,hid]);bg=r.random(3);true=(rgb*al[:,None]+bg*(1-al[:,None])).mean(0);A=al.mean();pre=(rgb*al[:,None]).mean(0)+bg*(1-A);st=rgb.mean(0)*A+bg*(1-A);return np.allclose(pre,true),np.allclose(st,true,atol=.02)
@drill('synthesis/band-limited-oscillators')
def _(r):
    n=8192;sr=48000.;
    while True: # skip pitches whose folded tones land exactly on real harmonics, where no aliasing can be measured
        f=round(r.uniform(2500,5000)/sr*n)*sr/n
        if .1<(sr/f)%1<.9:break
    ph=(np.arange(n)*f/sr)%1;d=f/sr;saw=2*ph-1;b=np.where(ph<d,2*ph/d-(ph/d)**2-1,np.where(ph>1-d,((ph-1)/d)**2+2*(ph-1)/d+1,0));fr=np.fft.rfftfreq(n,1/sr);harm=np.abs(fr/f-np.round(fr/f))<1e-6
    al=lambda x:10*math.log10((np.abs(np.fft.rfft(x))[(~harm)&(fr<f*.95)]**2).sum()/(np.abs(np.fft.rfft(x))[harm]**2).sum()+1e-20);return al(saw-b)<al(saw)-15,al(saw)<-60
@drill('movement-controllers/diagonal-speed')
def _(r):
    v=r.uniform(3,8);m=lambda f:max(np.hypot(*(f(np.array(q,float))*v)) for q in ((1,0),(0,1),(1,1),(-1,1),(.5,.2)));lim=lambda q:q/max(1.,np.hypot(*q));return m(lim)<=v+1e-9 and abs(np.hypot(*(lim(np.array([.5,0]))*v))-v/2)<1e-9,m(lambda q:q)<=v+1e-9
@drill('localization/plural-rules')
def _(r):
    n=int(r.integers(0,400));form=lambda n:0 if n%10==1 and n%100!=11 else 1 if 2<=n%10<=4 and not 12<=n%100<=14 else 2 # Russian: one, few, many
    want=2 if 11<=n%100<=14 else {1:0,2:1,3:1,4:1}.get(n%10,2);return form(n)==want,(0 if n==1 else 2)==want
@drill('navigation-meshes/path-string-pulling')
def _(r):
    n=20;G=np.zeros((n,n),bool)
    for x in (4,9,14):G[x:x+2]=1;g=int(r.integers(1,n-3));G[x:x+2,g:g+2]=0 # three walls, one doorway each
    from collections import deque
    pr={(0,0):None};q=deque([(0,0)])
    while q:
        p=q.popleft()
        for a,b in ((0,1),(1,0),(0,-1),(-1,0)):
            s=(p[0]+a,p[1]+b)
            if 0<=s[0]<n and 0<=s[1]<n and not G[s] and s not in pr:pr[s]=p;q.append(s)
    if (n-1,n-1) not in pr:return True,False
    P=[(n-1,n-1)]
    while pr[P[-1]]:P.append(pr[P[-1]])
    P=P[::-1]
    def clear(a,b):
        k=int(max(abs(a[0]-b[0]),abs(a[1]-b[1]))*12)+1;t=np.linspace(0,1,k+1);x=np.floor(a[0]+(b[0]-a[0])*t+.5).astype(int);y=np.floor(a[1]+(b[1]-a[1])*t+.5).astype(int);return not G[x,y].any()
    S=[P[0]];i=0
    while i<len(P)-1:
        j=len(P)-1
        while j>i+1 and not clear(P[i],P[j]):j-=1
        S.append(P[j]);i=j
    L=lambda Q:sum(math.hypot(a[0]-b[0],a[1]-b[1]) for a,b in zip(Q,Q[1:]));every=P[::8]+[P[-1]];return all(clear(a,b) for a,b in zip(S,S[1:])) and L(S)<=L(P)+1e-9,all(clear(a,b) for a,b in zip(every,every[1:]))
@drill('rigid-bodies/rotation-integration')
def _(r):
    I=np.array([1.,2.,3.])*r.uniform(.5,1.5);w0=np.array([.05,r.uniform(3,6),.05]);h=1/240
    mul=lambda a,b:np.r_[a[0]*b[0]-a[1:]@b[1:],a[0]*b[1:]+b[0]*a[1:]+np.cross(a[1:],b[1:])]
    def rot(q):w,x,y,z=q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    q=np.array([1.,0,0,0]);L=I*w0;p=q.copy();mx=0.
    for _ in range(1200):
        R=rot(q);w=R@((R.T@L)/I);q=q+.5*h*mul(np.r_[0,w],q);q/=np.linalg.norm(q) # keep angular momentum, derive the turn rate
        p=p+.5*h*mul(np.r_[0,w0],p) # keep turn rate fixed, never renormalize
    R=rot(q);drift=np.linalg.norm(R@(I*(R.T@(R@((R.T@L)/I))))-L);R=rot(p/np.linalg.norm(p));return drift<1e-6 and abs(np.linalg.norm(q)-1)<1e-9,np.linalg.norm(R@(I*(R.T@w0))-L)<.05 and abs(np.linalg.norm(p)-1)<1e-3
@drill('relevancy/update-priority-under-saturation')
def _(r):
    n=40;b=r.choice([1.,3.],n,p=[.8,.2]);cap=6;last=np.zeros(n);wait=np.zeros(n);sent=np.zeros(n)
    for t in range(1,400):
        s=np.argsort(-(b*(t-last)+r.random(n)*1e-3))[:cap];wait=np.maximum(wait,t-last);last[s]=t;sent[s]+=1
    fixed=np.argsort(-b,kind='stable')[:cap];return wait.max()<=40 and (b.min()==b.max() or sent[b==3].mean()>1.8*sent[b==1].mean()),len(fixed)==n
@drill('reduced-motion/photosensitive-flash-limits')
def _(r):
    fps=60;f=r.uniform(4,12);t=np.arange(180)/fps;area=r.uniform(.3,1);L=np.where((t*f)%1<.5,.9,.1)
    def flashes(L,area): # opposing changes of 10% or more, counted in any one second
        if area<.2:return 0
        e=[];ref=L[0];d=0
        for i,x in enumerate(L):
            if abs(x-ref)>=.1:
                k=1 if x>ref else -1
                if k!=d:e.append(i);d=k
                ref=x
            elif (x-ref)*d>0:ref=x
        return max([sum(1 for q in e if a<=q<a+fps)/2 for a in e],default=0)
    y=L.copy();hold=0;c=L[0]
    for i,x in enumerate(L): # limiter: hold each level for at least 0.2 s
        if x!=c and i-hold>=12:c=x;hold=i
        y[i]=c
    return flashes(y,area)<=3 and flashes(L,area)>3,flashes(L,area)<=3
@drill('save-formats/corruption-detection')
def _(r):
    import zlib
    d=r.bytes(400);c=zlib.crc32(d);b=bytearray(d);i=int(r.integers(400));b[i]^=1<<int(r.integers(8));b=bytes(b);return zlib.crc32(b)!=c and zlib.crc32(d)==c,len(b)!=len(d)
@drill('lod/lod-switch-hysteresis')
def _(r):
    d=r.uniform(18,22)+.6*np.sin(np.arange(900)/60*r.uniform(1,3))+r.normal(0,.15,900);e=float(d.mean())
    def sw(m):
        l=0;n=0
        for x in d:
            k=1 if x>e+(m if l==0 else -m) else 0;n+=k!=l;l=k
        return n
    return sw(1.6)<=2,sw(0)<=2
@drill('build-systems/content-hash-rebuilds')
def _(r):
    import hashlib
    n=30;src=[r.bytes(20) for _ in range(n)];H=[hashlib.sha256(s).digest() for s in src];ch=set(r.choice(n,3,False).tolist());touched=set(r.choice(n,10,False).tolist());new=[r.bytes(20) if i in ch else s for i,s in enumerate(src)];return {i for i in range(n) if hashlib.sha256(new[i]).digest()!=H[i]}==ch,(touched|ch)==ch # a fresh checkout or copy changes dates, not content
@drill('rollback/staged-rollout-buckets')
def _(r):
    import hashlib
    ids=r.integers(0,10**9,800);s=int(r.integers(1e6));b=np.array([int.from_bytes(hashlib.sha256(f'{s}:{i}'.encode()).digest()[:4],'big')%100 for i in ids]);a,c=b<5,b<25;x,y=r.random(800)<.05,r.random(800)<.25;return bool((~a|c).all()) and .15<c.mean()<.35,bool((~x|y).all())
# ---- added 2026-12-25 evening ----
@drill('gameplay-progression-inventory/crafting')
def _(r):
    # recipes turn a bundle of items into one item; free value exists if any chain of buy, craft and sell makes money
    n=10;R=[(list(map(int,r.choice(i,2,False))),i,int(r.integers(1,4))) for i in range(2,n) for _ in range(2)]
    def gains(price):
        cost=np.array(price,float)
        for _ in range(n):
            for ins,o,k in R:cost[o]=min(cost[o],k*cost[ins].sum())
        return bool((np.array(price)*.5>cost+1e-9).any()) # shops buy back at half price
    base=[5.,8.]+[1e9]*(n-2)
    for i in range(2,n):base[i]=min(k*sum(base[j] for j in ins) for ins,o,k in R if o==i)
    p=[5.,8.]+[x*r.uniform(1.,1.6) for x in base[2:]] # price set from the full cost in raw materials; pricing step by step from marked-up parts failed 72 of 100
    q=[5.,8.]+[float(x) for x in r.uniform(10,400,n-2)] # price typed in by feel
    return not gains(p),not gains(q)
@drill('gameplay-progression-inventory/rewards')
def _(r):
    w=r.dirichlet(np.ones(5)*2)*100;luck=np.array([1,1,1,r.uniform(1.5,3),r.uniform(2,4)]);real=w*luck;real/=real.sum();d=np.bincount(r.choice(5,10000,p=real),minlength=5)/10000;se=np.sqrt(real*(1-real)/10000)
    return bool((abs(d-real)<=4.5*se+1e-4).all()),bool((abs(d-w/100)<=4.5*se+1e-4).all()) # shown odds: from the final table, or from the table before the luck bonus
@drill('gameplay-progression-inventory/progression')
def _(r):
    g=r.uniform(1.12,1.3);b=r.uniform(20,60);L=np.arange(1,41);need=100*g**L;t1=need/(b*g**L*r.uniform(.8,1.2,40));t2=need/(b+r.uniform(5,15)*L);ok=lambda t:bool((t[1:]/t[:-1]<=2).all() and t[-1]<=4*t[0]);return ok(t1),ok(t2)
@drill('simulation-intelligence/scheduling')
def _(r):
    P=int(r.integers(3,7));day=[(h,int(r.integers(P)),int(r.integers(P))) for h in range(0,24,4)];home=P;shut=r.random((24,P))<.3
    def place(h,safe):
        s=day[h//4]
        for q in (s[1:] if safe else s[1:2]):
            if not shut[h,q]:return q
        return home if safe else s[1]
    ok=lambda safe:all(place(h,safe)==home or not shut[h,place(h,safe)] for h in range(24));return ok(True),ok(False)
@drill('session-lifecycle/reconnect')
def _(r):
    hold=60;seats={f'p{i}':dict(items=int(r.integers(1,50)),left=None) for i in range(4)};want={k:v['items'] for k,v in seats.items()};away={k:float(r.uniform(1,55)) for k in list(seats)[:2]};joiner=float(r.uniform(5,50))
    def back(keep):
        S={k:dict(v) for k,v in seats.items()}
        for k in away:
            if not keep:del S[k]
        if len(S)<4 and joiner<max(away.values()):S['new']=dict(items=0)
        return all(k in S and S[k]['items']==want[k] and len(S)<=4 for k in away)
    return back(True) and max(away.values())<hold,back(False)
@drill('online-persistence/cloud-saves')
def _(r):
    base=3;a=base+int(r.integers(1,5));b=base+int(r.integers(1,5));skew=r.uniform(-7200,7200);ta,tb=r.uniform(0,3600,2);hours={'a':a*1.5,'b':b*1.5}
    ask=a>base and b>base # both moved on from the last shared version, so the player chooses
    kept=max(hours,key=hours.get) if ask else 'a';newest='a' if ta+skew>tb else 'b';return hours[kept]==max(hours.values()),hours[newest]==max(hours.values())
@drill('online-persistence/data-migration')
def _(r):
    rows=[{'gold':int(x)} for x in r.integers(0,999,6)];old=lambda q:q['gold'];new=lambda q:q.get('coins',q.get('gold'))
    def works(D):
        try:return all(old(q)==new(q) for q in D)
        except KeyError:return False
    step=[dict(q) for q in rows];ok=works(step)
    for i in r.permutation(6):step[i]['coins']=step[i]['gold'];ok&=works(step) # add, then copy; the old field goes only after old servers are gone
    ren=[dict(q) for q in rows];bad=True
    for i in r.permutation(6):ren[i]['coins']=ren[i].pop('gold');bad&=works(ren)
    return ok,bad
@drill('data-architecture/schema-versions')
def _(r):
    v1={1:'hp',2:'mana'};old={1:int(r.integers(1,100)),2:int(r.integers(1,100))};good={1:'hp',2:'mana',3:'armor'};bad={1:'hp',2:'armor'};default=dict(hp=100,mana=0,armor=0)
    load=lambda S,rec:{**{n:default[n] for n in S.values()},**{S[k]:x for k,x in rec.items() if k in S}};a=load(good,old);b=load(bad,old);return a=={'hp':old[1],'mana':old[2],'armor':0},b['armor']==0
@drill('data-architecture/serialization')
def _(r):
    import struct,zlib
    names=[r.bytes(int(r.integers(1,12))) for _ in range(6)];body=struct.pack('<HH',2,len(names))+b''.join(struct.pack('<H',len(n))+n for n in names);f=body+struct.pack('<I',zlib.crc32(body));b=bytearray(f)
    for i in r.integers(0,len(f),3):b[i]^=int(r.integers(1,256))
    b=bytes(b)[:int(r.integers(4,len(f)+1))]
    def read(x,safe):
        if safe and (len(x)<8 or struct.unpack('<I',x[-4:])[0]!=zlib.crc32(x[:-4]) or struct.unpack('<H',x[:2])[0]>2):return None
        n=struct.unpack_from('<H',x,2)[0];p=4;o=[]
        for _ in range(n):k=struct.unpack_from('<H',x,p)[0];o.append(x[p+2:p+2+k]);p+=2+k
        return o
    def fine(safe):
        try:q=read(b,safe)
        except struct.error:return False
        return q is None or q==names
    return fine(True) and read(f,True)==names,fine(False)
@drill('editor-tooling/batch-operations')
def _(r):
    n=20;A=r.integers(0,99,n).tolist();boom=int(r.integers(1,n))
    def go(copy):
        W=A[:];O=W[:] if copy else W
        try:
            for i in range(n):
                if i==boom:raise RuntimeError
                O[i]+=1000
            W[:]=O
        except RuntimeError:pass
        return W==A
    return go(True),go(False)
@drill('live-operations/content-scheduling')
def _(r):
    start=int(r.integers(0,10**6))*3600;end=start+int(r.integers(24,96))*3600;zones=r.integers(-11,13,8)*3600;now=int(r.integers(start-43200,end+43200));t=[start<=now<end for _ in zones];local=[start<=now+z<end for z in zones];return len(set(t))==1 and t[0]==(start<=now<end),all(x==(start<=now<end) for x in local)
@drill('runtime-systems/job-systems')
def _(r):
    x=(r.normal(size=4096)*10.**r.uniform(-6,6,4096)).astype(np.float32);parts=np.array_split(x,16);s=[q.sum(dtype=np.float32) for q in parts]
    def add(o):
        t=np.float32(0)
        for i in o:t=np.float32(t+s[i])
        return t
    one=add(range(16));return all(add(range(16))==one for _ in range(4)),all(add(r.permutation(16))==one for _ in range(4)) # join in a fixed order, or in the order jobs happen to finish
@drill('performance-streaming-lod/memory-budgets')
def _(r):
    use=r.gamma(4,60,30);limit=float(use.max()/r.uniform(.6,.84));cap_avg=float(use.mean()*1.2);later=use*r.uniform(.95,1.05,30);return bool(later.max()<.9*limit),bool(later.max()<cap_avg) # memory sized from the worst scene plus headroom, or from the average scene
@drill('online-persistence/account-state')
def _(r):
    def go(check):
        rec=dict(v=0,gold=0,xp=0);dev=[dict(rec),dict(rec)];want=dict(gold=0,xp=0)
        for _ in range(12):
            i=int(r.integers(2));k=('gold','xp')[i];
            if check and dev[i]['v']!=rec['v']:dev[i]=dict(rec) # refused: read again, then apply the change
            dev[i][k]+=5;want[k]+=5
            dev[i]['v']=rec['v']+1;rec=dict(dev[i])
        return all(rec[k]==want[k] for k in want)
    return go(True),go(False)
@drill('locomotion-and-traversal/stairs-and-slopes')
def _(r):
    leg=r.uniform(.8,1.);h=r.uniform(.12,.35,2)*np.array([0,1]);x=r.uniform(-.25,.25,2);need=lambda p:np.hypot(x,p-h);low=min(h[i]+np.sqrt(leg**2-x[i]**2) for i in (0,1))-.01;return bool((need(low)<=leg).all()),bool((need(h.mean()+leg*.985)<=leg).all()) # hips set from the lower foot, or from the average of both
@drill('story-production/dynamic-events')
def _(r):
    E=8;last=np.full(E,-1e9);t=0.;ok=True;ls=np.full(E,-1e9);bad=True
    for _ in range(30):
        t+=float(r.uniform(9,16));free=np.flatnonzero(t-last>=60)
        if len(free):i=int(r.choice(free));ok&=t-last[i]>=60;last[i]=t
        j=int(r.integers(E));bad&=t-ls[j]>=60;ls[j]=t
    return bool(ok),bool(bad)
@drill('voice-dialogue/voice-playback')
def _(r):
    T=np.sort(r.uniform(0,20,8));d=r.uniform(1,4,8);end=0.;Q=[]
    for a,x in zip(T,d):s=max(a,end);Q.append((s,s+x));end=s+x
    clash=lambda q:any(b>c for (_,b),(c,_) in zip(q,q[1:]));return not clash(Q),not clash([(a,a+x) for a,x in zip(T,d)])
@drill('world-simulation-persistence/day-night')
def _(r):
    server=float(r.uniform(5e3,9e4));day=1200.;late=float(r.uniform(10,600));fps=r.uniform(25,144,2);hour=lambda t:t%day/day*24;a=[hour(server+late)]*2
    b=[]
    for i,f in enumerate(fps):n=int((late if i==0 else late-float(r.uniform(1,9)))*f);b.append(hour(server*(i==0)+n*round(1/f,3))) # each client counts its own frames from when it joined
    gap=lambda x:min(abs(x[0]-x[1]),24-abs(x[0]-x[1]));return gap(a)<.05,gap(b)<.05
@drill('world-simulation-persistence/ecosystem-abstraction')
def _(r):
    n0=int(r.integers(20,60));D=[int(x) for x in r.integers(0,5,8)]
    def total(move):
        far=n0;dead=0
        for d in D: # the region loads eight animals, some die, then it unloads
            k=min(far,8);far-=k if move else 0;d=min(d,k);dead+=d;far+=k-d if move else 0
        return far+dead==n0
    return total(True),total(False) or sum(D)==0
@drill('world-simulation-persistence/persistent-objects')
def _(r):
    lvl={i:int(x) for i,x in enumerate(r.integers(0,99,30))};mv={int(i):int(x) for i,x in zip(r.choice(30,4,False),r.integers(100,200,4))};now={**lvl,**mv};diff={k:v for k,v in now.items() if lvl[k]!=v};patch=dict(lvl);patch[int(r.choice([i for i in range(30) if i not in mv]))]=-5;patch[99]=7 # an update fixes one object and adds another
    want={**patch,**mv};return {**patch,**diff}==want,now=={**want}
@drill('environments-architecture-terrain/biomes')
def _(r):
    h=r.random((24,24))
    for _ in range(3):h=(h+np.roll(h,1,0)+np.roll(h,1,1)+np.roll(h,-1,0)+np.roll(h,-1,1))/5
    gy,gx=np.gradient(h);sl=np.hypot(gx,gy);sea,steep=np.quantile(h,.3),np.quantile(sl,.8);good=(h>sea)&(sl<steep)&(r.random(h.shape)<.4);bad=r.random(h.shape)<.2;f=lambda t:bool(t.any() and not (t&((h<=sea)|(sl>=steep))).any());return f(good),f(bad)
@drill('runtime-systems/game-loop')
def _(r):
    v=r.uniform(2,9);h=1/60;f=r.uniform(75,165);t=np.arange(1,90)/f+r.uniform(0,h);k=np.floor(t/h);latest=v*k*h;blend=v*((k-1)*h+(t-k*h));wob=lambda x:np.std(np.diff(x))/np.mean(np.diff(x));return bool(wob(blend)<.01),bool(wob(latest)<.01)
@drill('expressive-emotes/gaze')
def _(r):
    e=np.array([[-.032,0,0],[.032,0,0]]);t=np.array([r.uniform(-.3,.3),r.uniform(-.2,.2),r.uniform(.3,1.5)])
    def miss(D):
        w=[]
        for p,d in zip(e,D):d=d/np.linalg.norm(d);w.append(np.linalg.norm(np.cross(t-p,d)))
        return max(w)
    return miss(t-e)<.005,miss(np.tile(t,(2,1)))<.005 # each eye aims itself, or both copy the head's direction
@drill('game-modes/racing')
def _(r):
    skill=r.uniform(.93,.97)
    def race(help_):
        x=np.zeros(2);v=np.array([1.,skill])
        for _ in range(300):b=np.array([0.,help_*(x[1]<x[0])]);x+=v*(1+b)*(1+r.normal(0,.05,2))
        return x[0]>x[1]
    w=lambda c:np.mean([race(c) for _ in range(15)])>.6;return bool(w(.015)),bool(w(.15)) # the better driver should win most races
@drill('lighting-camera-cinematics/cinematic-cuts')
def _(r):
    d=r.uniform(0,6.28);m=np.array([np.cos(d),np.sin(d)]);side=np.array([-m[1],m[0]])
    def shot(s):c=side*s*r.uniform(3,8)+m*r.uniform(-2,2);look=-c/np.linalg.norm(c);right=np.array([look[1],-look[0]]);return np.sign(m@right)
    return shot(1)==shot(1),shot(1)==shot(float(r.choice([-1,1]))) # both cameras on one side of the line of action, or anywhere
@drill('vehicles/vehicle-entry-exit')
def _(r):
    t=r.uniform(0,.1,2);lag=r.uniform(.02,.15,2);seat=None;got=[]
    for i in np.argsort(t+lag):
        if seat is None:seat=int(i);got.append(int(i))
    local=[int(i) for i in range(2) if not any(j!=i and t[j]+lag[j]+lag[i]<t[i] for j in range(2))];return len(got)==1,len(local)==1 # the server gives the seat, or each player takes it if it looks empty
@drill('data-engineering/dataset-normalization')
def _(r):
    x=dict(unit=str(r.choice(['cm','m'])),v=r.normal(0,100,8).round(3))
    def good(q):return q if q['unit']=='m' else dict(unit='m',v=q['v']/100)
    def bad(q):return dict(unit=q['unit'],v=q['v']/100)
    s=lambda f:bool(np.array_equal(f(f(x))['v'],f(x)['v']));return s(good),s(bad)
@drill('training-and-evaluation/post-tuning')
def _(r):
    def loss(pick): # share of the possible gain thrown away, over five training runs; a single noisy run failed in 1 of 10,000 cases
        o=[]
        for _ in range(5):
            true=1/np.arange(1,40)**.5+np.linspace(0,r.uniform(.25,.6),39)+r.normal(0,.02,39);val=true+r.normal(0,.005,39);i=pick(val);o.append((true[i]-true.min())/max(true[-1]-true.min(),1e-9))
        return np.mean(o)
    return bool(loss(np.argmin)<.2),bool(loss(lambda v:-1)<.2)
@drill('story-production/localization')
def _(r):
    W={'en':('{who} gives {n} coins to {to}',('who','n','to')),'de':('{who} gibt {to} {n} Münzen',('who','to','n')),'ja':('{who}は{to}に{n}枚渡す',('who','to','n'))};v=dict(who='Mira',n=str(int(r.integers(2,99))),to='Tarn');l=str(r.choice(list(W)));s=W[l][0].format(**v);p=[s.index(v[k]) for k in W[l][1]];pieces=v['who']+' '+dict(en='gives',de='gibt',ja='渡す')[l]+' '+v['n']+' '+v['to'];return p==sorted(p),[pieces.index(v[k]) for k in W[l][1]]==sorted(pieces.index(v[k]) for k in W[l][1]) # named places in a whole sentence, or pieces joined in English order
@drill('skeletal-rigging/retargeting/stride-scaled-by-hip-height')
def _(r):
    a,b=r.uniform(.7,1.1),r.uniform(.4,1.3);th=np.radians(r.uniform(18,28));t=np.linspace(0,1,30);ang=th-2*th*t;src=-a*np.tan(ang);foot=lambda move:move+b*np.tan(ang);sl=lambda x:float(np.ptp(x))/b;return sl(foot(-b/a*0+(src-src[0])*b/a))<.01,sl(foot(src-src[0]))<.01 # planted foot while the hips travel
@drill('normal-basis/slope-space-detail-blending')
def _(r):
    s1,s2=r.uniform(-1.2,1.2,(2,2));N=lambda s:np.r_[-s,1]/np.sqrt(1+s@s);a,b=N(s1),N(s2);true=N(s1+s2);d=lambda n:-n[:2]/n[2];good=N(d(a)+d(b));bad=(a+b)/np.linalg.norm(a+b);g=lambda n:np.degrees(np.arccos(np.clip(n@true,-1,1)));return bool(g(good)<.5),bool(g(bad)<5) # the true surface is the sum of both height maps
@drill('sound-design-spatial-audio/audible-playback-clock')
def _(r):
    chunk=int(r.choice([512,1024,2048]))/48000;out=r.uniform(.01,.08);T=np.sort(r.uniform(1,20,40));mix=np.floor(T/chunk)*chunk;real=T-out;good=mix+(T-mix)-out;e=lambda x:float(abs(x-real).max());return e(good)<.005,e(mix)<.005 # position plus time since the last mix minus output delay, or the raw position
@drill('behavior-trees/guards-rechecked-while-running')
def _(r):
    n=30;drop=int(r.integers(3,20));cond=np.arange(n)<drop
    def go(each):
        run=False
        for t in range(n):
            if not run:run=bool(cond[t])
            elif each and not cond[t]:run=False
            if run and not cond[t]:return False # still attacking a target that is gone
        return True
    return go(True),go(False)
@drill('multiplayer-networking/prediction/predicted-spawn-matching')
def _(r):
    n=int(r.integers(3,8));tick=np.sort(r.choice(200,n,False));lost=r.random(n)<.25;mine={(int(t),0):i for i,t in enumerate(tick)}
    def world(match):
        W=dict(mine) if match else {('local',i):i for i in range(n)}
        for i,t in enumerate(tick):
            if not lost[i]:W[(int(t),0)]=i # the server's copy arrives with its tick and owner
        if match:W={k:v for k,v in W.items() if not lost[v]} # never confirmed: timed out
        return len(W)==int((~lost).sum())
    return world(True),world(False)
@drill('live-operations/error-budget')
def _(r):
    slo=.995;N=10000;bad=0;frozen=False;b2=0
    for d in range(28):
        ship=r.random()<.4;hurt=ship and r.random()<.3;f=int(r.integers(5,12))
        if not frozen:bad+=f+(int(r.integers(150,400)) if hurt else 0)
        else:bad+=f
        b2+=f+(int(r.integers(150,400)) if hurt else 0);frozen=bad+400+12*(27-d)>(1-slo)*N*28 # stop while one more bad release still fits; stopping at 70% spent overran in 2 of 300 months
    return bad<=(1-slo)*N*28,b2<=(1-slo)*N*28
@drill('performance-streaming-lod/memory-budgets/texture-memory-arithmetic')
def _(r):
    s=int(r.choice([512,1024,2048,4096]));bpp=float(r.choice([4,8]));true=sum(max(4,s>>k)**2 for k in range(int(math.log2(s))+1))*bpp/8;disk=s*s*3*r.uniform(.1,.6);est=s*s*bpp/8*4/3;return abs(est/true-1)<.01,abs(disk/true-1)<.2 # size on the GPU, or the size of the PNG on disk
@drill('physics-destruction/stability/state-hash-regression')
def _(r):
    import hashlib
    def sim(g,k):
        x=np.random.default_rng(k).uniform(1,5,(20,3));v=np.zeros_like(x)
        for _ in range(120):v[:,1]-=g/60;x+=v/60;h=x[:,1]<0;x[h,1]*=-1;v[h]*=-.8
        return x
    k=int(r.integers(1e9));a=sim(9.81,k);b=sim(9.81*(1+1e-7),k);H=lambda x:hashlib.sha256(x.tobytes()).hexdigest();same=H(a)==H(sim(9.81,k));return same and H(a)!=H(b),not bool(np.allclose(a,b,atol=.01)) # find a tiny change in results: hash of the full state, or comparing by eye
@drill('simulation-intelligence/crowds/simulation-detail-tiers')
def _(r):
    n=400;p=r.uniform(-150,150,(n,2));c=np.zeros(2);near=set();cap=60;flips=0;prev=None;b=0;over=False
    for t in range(40):
        c=c+r.normal(0,2,2);d=np.hypot(*(p-c).T);o=np.argsort(d-np.array([6. if i in near else 0. for i in range(n)]));new=set(o[:cap].tolist());flips+=len(new^near) if t else 0;near=new;cut=set(np.flatnonzero(d<70).tolist());over|=len(cut)>cap;b+=len(cut^prev) if prev is not None else 0;prev=cut
    return len(near)<=cap and flips<b,not over # a fixed number of full characters, nearest first, with a margin; or a fixed distance
@drill('job-systems/deferred-scene-changes')
def _(r):
    def go(defer):
        L=list(range(30));Q=[];seen=[];i=0;kill=set(r.choice(30,8,False).tolist())
        while i<len(L):
            x=L[i];seen.append(x)
            if x in kill:Q.append(x) if defer else L.remove(x)
            i+=1
        for x in Q:L.remove(x)
        return seen==list(range(30)) and not kill&set(L)
    return go(True),go(False)
@drill('lighting-camera-cinematics/camera-controls')
def _(r):
    s=r.uniform(4,12);T=float(r.integers(2,8))/10
    def left(fps,safe): # part of the way still to go after the target jumps; behind a steadily moving target the lag still differs by up to 15%
        c=0.
        for _ in range(int(round(T*fps))):c+=(1-c)*(1-math.exp(-s/fps) if safe else s/60) # a blend tuned by eye at 60 fps
        return 1-c
    g=lambda safe:abs(left(30,safe)-left(120,safe));return g(True)<.01,g(False)<.01
@drill('motion-systems/motion-capture-cleanup')
def _(r):
    n,f=240,120;t=np.arange(n)/f;T=r.uniform(.5,.7);z=np.stack([.18*np.abs(np.sin(np.pi*(t/T+o))) for o in (0,.5)],1);x=np.tile([-.1,.1],(n,1));true=np.stack([x,z],2);m=true+r.normal(0,.0004,true.shape)
    low=np.flatnonzero((z>.05).all(1));i=int(r.choice(low[(low>20)&(low<n-60)]));m[i:i+30]=m[i:i+30,::-1].copy();q=[k for k in range(15,n-15) if (k<i-12 or k>i+42) and z[k-3:k+8].min()>.03];j=int(r.choice(q));gap=np.arange(j,j+4);m[gap]=np.nan # two markers change names for 30 frames, and a short dropout away from the landings; a gap over a landing cannot be filled by a smooth curve (peak speed off by up to 27%)
    def fill(y):
        y=y.copy()
        for a in range(2):
            for b in range(2):k=np.isfinite(y[:,a,b]);near=k&(np.abs(np.arange(n)-gap.mean())<8);y[~k,a,b]=np.polyval(np.polyfit(np.arange(n)[near]-gap[0],y[near,a,b],3),np.arange(n)[~k]-gap[0])
        return y
    def names(y):
        y=y.copy();p=y[0]
        for a in range(1,n):
            if np.isnan(y[a]).any():continue
            if np.linalg.norm(y[a]-p,axis=1).sum()>np.linalg.norm(y[a,::-1]-p,axis=1).sum():y[a]=y[a,::-1].copy()
            p=y[a]
        return y
    def smooth(y,w):e=np.pad(y,((w,w),(0,0),(0,0)),'edge');K=np.hanning(2*w+3)[1:-1];K/=K.sum();return sum(k*e[i:i+n] for i,k in enumerate(K))
    peak=lambda y:float(np.abs(np.diff(y[5:-5,:,1],axis=0)).max()*f);good=smooth(fill(names(m)),1);bad=names(smooth(fill(m),12));fit=lambda y:bool(abs(peak(y)/peak(true)-1)<.15 and np.abs(y-true)[5:-5].max()<.02);return fit(good),fit(bad) # names, gaps, light smoothing; or strong smoothing first
@drill('locomotion-and-traversal/terrain-adaptation')
def _(r):
    g=np.tan(np.radians(r.uniform(-20,20,2)));A,W=r.uniform(.002,.004),r.uniform(.05,.1);ph=r.uniform(0,6.28,2);H=lambda x,y:g[0]*x+g[1]*y+A*np.sin(6.283*x/W+ph[0])*np.sin(6.283*y/W+ph[1]);foot=lambda n,m:np.stack(np.meshgrid(np.linspace(-.125,.125,n),np.linspace(-.045,.045,m)),-1).reshape(-1,2)
    def fit(p):s=np.linalg.lstsq(np.c_[p,np.ones(len(p))],H(*p.T),rcond=None)[0];return np.r_[-s[:2],1]/np.linalg.norm(np.r_[-s[:2],1])
    true=np.r_[-g,1]/np.linalg.norm(np.r_[-g,1]);e=1e-4;one=np.array([-(H(e,0)-H(-e,0))/2/e,-(H(0,e)-H(0,-e))/2/e,1]);one/=np.linalg.norm(one);ang=lambda n:np.degrees(np.arccos(np.clip(n@true,-1,1)));return bool(ang(fit(foot(5,3)))<5),bool(ang(one)<5) # a plane through 15 rays under the sole, or the surface normal of one ray at the ankle; bumps up to 4 mm, at 5 mm 1 case in 500 went over 5 degrees
@drill('environments-architecture-terrain/foliage')
def _(r):
    S,C,far=200,16,80;p=r.uniform(0,S,(6000,2));cam=r.uniform(30,S-30,2);a=r.uniform(0,6.28);half=np.radians(35);L=np.array([[np.cos(a+s*half),np.sin(a+s*half)] for s in (-1,1)])
    def seen(q,rad):d=q-cam;l=np.hypot(*d.T);return (l<far+rad)&(d[:,0]*L[0,1]-d[:,1]*L[0,0]<rad)&(d[:,1]*L[1,0]-d[:,0]*L[1,1]<rad)
    need=int(seen(p,0).sum());cell=(p//C).astype(int);k=cell[:,0]*100+cell[:,1];ids=np.unique(k);mid=np.c_[ids//100,ids%100]*C+C/2;v=seen(mid,C*.71);drawn=int(np.isin(k,ids[v]).sum());ok=lambda calls,n:calls<=60 and n<=max(3*need,.1*len(p))
    return ok(int(v.sum()),drawn),ok(1,len(p)) or ok(need,need) # one instanced mesh per 16 m cell (20 m drew too many in 5 of 6,000 cases); or one for the whole field, or one node per plant. Drawn plants stay under 3 times the visible ones, or a tenth of the field when hardly any are in view
@drill('quality-assurance/performance-regression')
def _(r):
    n=1800;slow=r.choice(n,int(n*r.uniform(.05,.07)),False);cost=r.uniform(22,30,len(slow));worse=bool(r.random()<.5);k=r.uniform(1.25,1.5)
    def runs(f):
        o=[]
        for _ in range(3):x=r.normal(12,.5,n);x[slow]=cost*f+r.normal(0,.7,len(slow));o.append(x)
        return o
    A,B=runs(1),runs(k if worse else 1);tail=lambda R:np.median([np.sort(x)[-n//20:].mean() for x in R]);mean=lambda R:np.median([x.mean() for x in R]);flag=lambda f:bool(f(B)/f(A)>1.1);return flag(tail)==worse,flag(mean)==worse # the slowest 5% of the frames, or the average
@drill('character-and-creature-geometry/clothing')
def _(r):
    n=120;y=np.linspace(-.4,.4,n);a=np.radians(r.uniform(40,90));R=r.uniform(.03,.07);gap=r.uniform(.004,.008);zone=max(1.3*R*a,.02)*r.uniform(1,2);w=np.clip(.5+y/zone,0,1);wide=np.clip(.5+y/(zone*r.uniform(2,4)),0,1);M=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]])
    def bend(x,w):p=np.c_[x,y];return p*(1-w)[:,None]+(p@M.T)*w[:,None]
    def out(w2):
        o=0
        for s in (-1,1):
            b,c=bend(np.full(n,s*R),w),bend(np.full(n,s*(R+gap)),w2);t=np.gradient(b,axis=0);nrm=np.c_[t[:,1],-t[:,0]]*s;nrm/=np.linalg.norm(nrm,axis=1,keepdims=True)+1e-12;o=max(o,float(-((c-b)*nrm).sum(1).min()))
        return o
    return out(w)<1e-4,out(wide)<1e-4 # cloth with the skin's own weights, or with its own softer ones
@drill('cinematic-stunts/balance')
def _(r):
    L=r.uniform(.8,1.1);w=np.sqrt(9.81/L);foot=np.array([-.1,.18])
    while True:
        x,v=r.uniform(-.05,.05),r.uniform(-.8,.8);c=x+v/w
        if min(abs(c-foot))>.02:break # states within 2 cm of the edge are not drawn
    q,u,dt=np.arcsin(x/L),v/L,1/500 # a real swinging body, not the straight-line model the rule comes from: push point follows the body within the foot
    for _ in range(1000):p=np.clip(L*np.sin(q)+1.5*L*u*np.cos(q)/w,*foot);u+=dt*(9.81*np.sin(q)-9.81*p*np.cos(q)/L)/L;q+=u*dt
    fell=abs(q)>.6 or not np.isfinite(q);return bool((foot[0]<=c<=foot[1])!=fell),bool((foot[0]<=x<=foot[1])!=fell)
@drill('expressive-emotes/secondary-motion')
def _(r):
    w=r.uniform(8,16);T=2.5;fps=float(r.choice([30,60,120]));v=r.uniform(.5,1.5)
    def go(z):
        x,q=0.,v;o=[];c,s=2*z*w,w*w
        for _ in range(int(T*fps)):
            for _ in range(int(240/fps)):q+=(-c*q-s*x)/240;x+=q/240
            o.append(x)
        o=np.abs(o);k=np.flatnonzero(o>.05*o.max());return (k[-1]+1)/fps
    return go(r.uniform(.45,.7))<1,go(r.uniform(.03,.08))<1 # a spring with 45 to 70% of critical damping, or one that barely loses energy
@drill('rendering-pipeline/anti-aliasing')
def _(r):
    n=160;v=r.uniform(.3,4);edge=lambda t:np.clip(10.5-abs((np.arange(n)-v*t)%40-10),0,1)
    def run(motion):
        h=edge(0);x=np.arange(n)
        for t in range(1,30):h=.9*(np.interp((x-v)%n,np.arange(n+1),np.r_[h,h[0]]) if motion else h)+.1*edge(t)
        return float(np.abs(h-edge(29)).mean())
    return run(True)<.08,run(False)<.08 # history read at the moved position between pixels, or at the same pixel
@drill('lighting-camera-cinematics/exposure')
def _(r):
    L=np.exp(r.normal(np.log(r.uniform(.05,5)),.8,4000));sun=r.random(4000)<.01;L[sun]*=5000;key=.18;e=lambda m:key/m;mid=float(np.median(L)*1);lg=e(np.exp(np.log(L).mean()));ar=e(L.mean());ok=lambda x:.09<=x*mid<=.36;return ok(lg),ok(ar) # exposure from the average of the logarithm, or of the light itself, with 1% of pixels on the sun
@drill('audio-modeling/signal-processing')
def _(r):
    n=4096;f=np.fft.rfftfreq(n,1/48000);x=r.normal(0,.12,n)+.5*np.sin(2*np.pi*r.uniform(200,400)*np.arange(n)/48000);X=np.fft.rfft(x);bump=lambda c,g:10**(g/20*np.exp(-(np.log2(np.maximum(f,1)/c)/.5)**2));want=float(r.uniform(6,9));cut=np.fft.irfft(X*bump(300,-want));boost=np.fft.irfft(X*bump(3000,want)*bump(9000,want));return float(np.abs(cut).max())<=float(np.abs(x).max())*1.1,float(np.abs(boost).max())<=float(np.abs(x).max())*1.1 # a clearer sound by cutting the low mud, or by boosting the highs: the boost needs headroom
@drill('original-adaptive-music/adaptive-score-testing')
def _(r):
    bar=2.;S=['calm','tense','fight'];bug=[(a,b) for a in S for b in S if a!=b][int(r.integers(6))];late=r.uniform(1.6,1.9)
    def finds(times):
        cur='calm'
        for t,n in times:
            if n!=cur:
                if (cur,n)==bug and t%bar>late:return True
                cur=n
        return False
    T=np.sort(r.uniform(0,20000,12000));return finds([(t,S[int(r.integers(3))]) for t in T]),finds([(10*k,S[k%3]) for k in range(12)]) # a fault that shows only for one pair of states late in the bar: random times and pairs, or a short fixed walk through the states
@drill('vehicles/ground-handling')
def _(r):
    m,k,I=r.uniform(250,400),r.uniform(6e4,9e4),r.uniform(.8,1.2);v=r.uniform(3,8);R=.33
    def go(hz):
        w=v/R*.7;dt=1/hz;last=0;flip=0
        for _ in range(int(.5*hz)):s=(v-w*R)/v;F=np.clip(k*s,-1.1*m*9.81,1.1*m*9.81);w+=F*R/I*dt;d=v-w*R;flip+=d*last<0 and abs(d)>1e-6;last=d
        return abs(v-w*R)<.05*v and flip<=2
    return go(1.2*k*R*R/(I*v)),go(60) # steps a second above stiffness x radius squared / (wheel inertia x speed), or one step per 60 Hz frame
@drill('multiplayer-networking/snapshots')
def _(r):
    dt=.05;n=60;x=lambda t:np.sin(1.3*t)*4;T=np.arange(n)*dt;late=T+.08+r.uniform(0,.045,n);delay=.2;P=np.arange(1,2.6,1/60);err=[]
    for stamp in (True,False):
        e=[]
        for t in P:
            k=late<=t+.0;S=(T if stamp else late-.08)[k];X=x(T[k]);q=t-delay;o=np.argsort(S);e.append(abs(np.interp(q,S[o],X[o])-x(q)))
        err.append(max(e))
    return err[0]<.02,err[1]<.02 # states placed at the server time written in them, or at the time they arrived
# ---- batch 0014 ----
@drill('game-modes/competitive-objectives')
def _(r):
    fair=r.random(8)<.5;p=np.where(fair,.5,.6);judge=lambda n:np.array_equal(r.binomial(n,p)/n<=.55,fair)
    return judge(3000),judge(50)
@drill('data-engineering/annotation')
def _(r):
    n=600;q=r.uniform(.9,.96) # nine in ten clips show the same thing
    def pair(careful,share):
        true=r.random(n)<share;f=(lambda:np.where(r.random(n)<.02,~true,true)) if careful else (lambda:r.random(n)<q);return f(),f()
    def kappa(p):a,b=p;po=(a==b).mean();pe=a.mean()*b.mean()+(1-a.mean())*(1-b.mean());return (po-pe)/(1-pe)
    m=r.uniform(.4,.7);return kappa(pair(True,m))>=.6 and kappa(pair(False,m))<.6,(lambda c,g:(c[0]==c[1]).mean()>=.8 and (g[0]==g[1]).mean()<.8)(pair(True,q),pair(False,q))
@drill('capture-workflow/scanning')
def _(r):
    size=r.uniform(.3,1.5);e=.0007 # each end of the marker is read with about 0.7 mm of error
    def scan(marker):read=marker+r.normal(0,e,2)@[1,-1];return abs(size*marker/read/size-1)<.01
    return all(scan(.5) for _ in range(3)),all(scan(.05) for _ in range(3))
@drill('capture-workflow/photogrammetry')
def _(r):
    w=1.;P=r.uniform(3,17,400)
    def views(o):
        c=np.arange(0,20,w*(1-o));c=c+r.normal(0,.03*w,len(c));return min(int((abs(c-p)<=w/2).sum()) for p in P) # photos that see each point
    return views(.7)>=2,views(.4)>=2
@drill('training-and-evaluation/fine-tuning')
def _(r):
    f=lambda x:np.where(x<.8,x,.8-3*(x-.8));B=lambda x:np.stack([np.ones_like(x)]+[np.maximum(0,x-k) for k in np.arange(0,1,.1)],1)
    def go(rare):x=np.r_[r.uniform(0,.8,380),r.uniform(.8,1,20 if rare else 0)];A=B(x);W=np.linalg.solve(A.T@A+1e-3*np.eye(A.shape[1]),A.T@(f(x)+r.normal(0,.02,len(x))));t=r.uniform(.8,1,200);return np.sqrt(((B(t)@W-f(t))**2).mean())<.06
    return go(True),go(False)
@drill('training-and-evaluation/pre-training')
def _(r):
    d=30;w=r.normal(0,1,d);near=w+r.normal(0,.3,d) # weights learned earlier on a related task
    def gain(n):
        o=[]
        for _ in range(12):X=r.normal(0,1,(n,d));y=X@w+r.normal(0,.5,n);s=lambda p:np.linalg.norm(p+np.linalg.solve(X.T@X+1*np.eye(d),X.T@(y-X@p))-w);o.append((s(near),s(np.zeros(d))))
        a,b=np.mean(o,0);return 1-a/b
    few,many=gain(15),gain(3000);return few>.3 and many<.05,many>.05
@drill('locomotion-and-traversal/crawl')
def _(r):
    hw,L=r.uniform(.14,.2),r.uniform(.45,.65);com=np.array([r.normal(0,.01),r.uniform(-.06,.06)]) # hands at +L/2, knees at -L/2
    def off(a,b):u=(b-a)/np.linalg.norm(b-a);q=com-a;return abs(q[0]*u[1]-q[1]*u[0])
    h=lambda s,f:np.array([s*hw,f*L/2]);return off(h(-1,1),h(1,-1))<.08,off(h(-1,1),h(-1,-1))<.08
@drill('cinematic-stunts/staged-fall')
def _(r):
    m=r.dirichlet(np.full(5,30.));t=np.arange(0,1,1/600);w=.06;pulse=lambda s:np.where((t>=s)&(t<s+w),np.sin(np.pi*(t-s)/w),0)*np.pi/2/w # feet, knees, hip, side, shoulder: each stops in 60 ms
    peak=lambda s:sum(k*pulse(a) for k,a in zip(m,s)).max()/(np.pi/2/w);return peak(.1+np.cumsum(r.uniform(.04,.09,5)))<.5,peak(.1+r.uniform(0,1/30,5))<.5
@drill('testing-release-and-operations/live-operations')
def _(r):
    n=3*1440;t=np.arange(n);norm=1000*(1+.6*np.sin(2*np.pi*t/1440+r.uniform(0,6)));x=norm*np.exp(r.normal(0,.05,n));T=int(r.integers(1440,n-60));y=x.copy();y[T:]*=.5;m=lambda a:np.convolve(a,np.ones(5)/5)[:n]
    def ok(limit):a=m(y)<limit;a[:5]=False;return not a[:T].any() and a[T:T+10].any()
    return ok(m(norm)*.7),ok(np.full(n,norm.mean()*.7))
@drill('agent-harness-learning/repeats-from-a-power-rule')
def _(r):
    sd=r.uniform(.005,.02);d=sd*r.uniform(.4,.9);n=math.ceil(2*(1.96+.84)**2*(sd/d)**2);k=400
    def found(n):a=r.normal(0,sd,(k,n)).mean(1);b=r.normal(d,sd,(k,n)).mean(1);return ((b-a)>1.96*sd*math.sqrt(2/n)).mean()
    return found(n)>.7,found(3)>.7
@drill('competitive-objectives/cyclic-counter-window')
def _(r):
    a=r.uniform(.54,.66,3);b=np.r_[r.uniform(.505,.52),r.uniform(.7,.85,2)]
    def mix(p): # long-run share of each choice when players keep moving toward what wins
        M=np.zeros((3,3));M[0,1],M[1,2],M[2,0]=p-.5;M-=M.T;x=np.full(3,1/3);s=np.zeros(3)
        for i in range(20000):x=x*np.exp(.02*M@x);x/=x.sum();s+=x
        return s/s.sum()
    return mix(a).min()>.09,mix(b).min()>.09
@drill('soft-simulation/physics-animation-blending')
def _(r):
    dt=1/60;w=2*math.pi*r.uniform(1.5,3);hit=r.uniform(.5,1.2)*r.choice([-1,1]) # shoulder knocked by up to 1.2 rad while the clip keeps moving it
    def go(z):
        t=np.arange(0,2,dt);clip=.3*np.sin(2*math.pi*.8*t+r.uniform(0,6));x=clip[0]+hit;v=0.;e=[]
        for i in range(1,len(t)):cv=(clip[i]-clip[i-1])/dt;v+=(-w*w*(x-clip[i])-2*z*w*(v-cv))*dt;x+=v*dt;e.append((x-clip[i])*np.sign(hit))
        e=np.array(e);return -e.min()<.1*abs(hit) and abs(e[int(.8/dt):]).max()<.08
    return go(1.),go(.2)
@drill('vehicles/fictional-aircraft-controls')
def _(r):
    v=r.uniform(50,120);roll=math.radians(r.uniform(60,120));goal=math.radians(r.uniform(40,170))*r.choice([-1,1]);cap=math.radians(60);dt=1/60
    def go(f):
        h=b=0.;H=[]
        for _ in range(int(40/dt)):want=f(goal-h);b+=np.clip(want-b,-roll*dt,roll*dt);h+=9.81*math.tan(b)/v*dt;H.append(goal-h)
        return max(abs(x) for x in H[-int(5/dt):])<math.radians(3) and -min(x*np.sign(goal) for x in H)<math.radians(5)
    return go(lambda e:np.clip(e*v/(9.81*4),-cap,cap)),go(lambda e:cap*np.sign(e))
@drill('climb/networked-climbing-hand-contact-on-moving-platforms')
def _(r):
    A,w,ph=r.uniform(.5,3),r.uniform(.5,2),r.uniform(0,6);spin=r.uniform(-.6,.6);lag=.15;grip=r.uniform(-1,1,2)
    def plat(t):a=spin*t;return np.array([A*math.sin(w*t+ph),.3*t]),np.array([[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]])
    def err(local):
        e=0.
        for t in np.arange(0,6,.1):
            p,R=plat(t);q,Q=plat(t-lag);ledge=p+R@grip;hand=p+R@(np.round(grip*1000)/1000) if local else q+Q@grip;e=max(e,np.linalg.norm(hand-ledge))
        return e
    return err(True)<.01,err(False)<.01
@drill('motion-systems/root-motion')
def _(r):
    # a planted foot in the clip runs backward at clip speed; the body runs forward at wanted speed
    c=r.uniform(1.2,4.5);v=c*r.choice([r.uniform(.6,.9),r.uniform(1.12,1.5)]);T=.35;t=np.arange(0,T,1/60)
    slide=lambda rate:np.ptp(v*t-c*rate*t);return slide(np.round(v/c,3))<.01*v*T,slide(1.)<.01*v*T
@drill('materials-shaders/decals')
def _(r):
    R=r.uniform(.3,3);x=np.linspace(-.999,.999,400)*R;cos=np.sqrt(1-(x/R)**2);w=np.clip((cos-.35)/.3,0,1);stretch=1/cos # decal pushed straight down onto a pipe
    return stretch[w>0].max()<3 and w[cos>math.cos(math.radians(49))].min()>.99,stretch.max()<3
@drill('rendering-pipeline/gpu-compute')
def _(r):
    g=int(r.choice([4,8,16]));s=r.integers(200,2200,2)
    def full(n):m=np.zeros(s,bool);m[:n[0]*g,:n[1]*g]=True;return bool(m.all())
    return full((s+g-1)//g),full(s//g)
@drill('lighting-camera-cinematics/cutscene-transitions')
def _(r):
    a,b=r.uniform(-180,180,2);t=np.linspace(0,1,61);end=lambda y:abs(((y[-1]-b+180)%360)-180)<1e-6
    y=a+t*(((b-a+180)%360)-180);z=a+t*(b-a);return end(y) and np.ptp(y)<=180.001,end(z) and np.ptp(z)<=180.001
@drill('environments-architecture-terrain/terrain')
def _(r):
    k=int(r.choice([2,4]));n=8*k;h=np.cumsum(r.normal(0,.4,n+1));x=np.arange(n+1.);cx=x[::k];ch=h[::k];snap=np.interp(x,cx,ch);q=np.linspace(0,n,2000)
    gap=lambda e:np.abs(np.interp(q,x,e)-np.interp(q,cx,ch)).max();return gap(snap)<1e-9,gap(h)<1e-3
@drill('data-architecture/data-driven-design')
def _(r):
    n=int(r.integers(10,40));base=[dict(id=f'i{i}',price=int(r.integers(1,500)),needs=f'i{int(r.integers(n))}') for i in range(n)]
    def fault(k):
        d=[dict(x) for x in base];x=d[int(r.integers(1,n))]
        if k==0:x['price']=str(x['price'])
        if k==1:x['price']=-int(r.integers(1,99))
        if k==2:x['id']=d[0]['id']
        if k==3:x['needs']='missing'
        return d
    def full(d):
        ids=[x['id'] for x in d];return len(set(ids))==len(ids) and all(type(x['price']) is int and 0<x['price']<=1000 and x['needs'] in ids for x in d)
    types=lambda d:all(type(x['price']) is int and isinstance(x['id'],str) and isinstance(x['needs'],str) for x in d)
    F=[fault(k) for k in range(4)];ok=lambda f:f(base) and not any(f(d) for d in F);return ok(full),ok(types)
@drill('fictional-equipment/virtual-equipment-attachment')
def _(r):
    n=int(r.integers(8,16));u=np.arange(n+1)/n;a,b=r.uniform(-1,1,(2,3));L=np.linalg.norm(b-a);step=lambda e:np.linalg.norm(np.diff(a+np.outer(e,b-a),axis=0),axis=1).max()
    lim=1.5*L/n+1e-9;soft=lambda e:np.diff(e)[0]<.5/n and np.diff(e)[-1]<.5/n # starts and ends gently, and no frame moves too far
    s=u*u*(3-2*u);late=1-(1-u)**4;return step(s)<=lim and soft(s),step(late)<=lim and soft(late)
@drill('interactive-props/state-variants')
def _(r):
    w=r.uniform(.6,1.4);ang=math.radians(r.uniform(40,110));shut=np.array([[0,0],[w,0],[w,.05],[0,.05]]);R=np.array([[math.cos(ang),-math.sin(ang)],[math.sin(ang),math.cos(ang)]]);opened=shut@R.T;pos=r.uniform(-5,5,2)
    jump=lambda own:np.linalg.norm((opened[0]-(opened.mean(0) if own else 0)+pos)-(shut[0]-(shut.mean(0) if own else 0)+pos));return jump(False)<.001,jump(True)<.001
@drill('dialogue-authoring/most-specific-line-wins')
def _(r):
    F=list('abcdef');state={k:int(r.integers(3)) for k in F};L=[]
    for i in range(30):
        k=r.choice(F,int(r.integers(0,4)),False);L.append({q:(state[q] if r.random()<.75 else int(r.integers(3))) for q in k})
    k=r.choice(F,5,False);L.append({q:state[q] for q in k});L.append({});r.shuffle(L) # one line made for exactly this moment, one for any moment
    met=lambda l:all(state[q]==v for q,v in l.items());best=max(len(l) for l in L if met(l));f=lambda S:len(next(l for l in S if met(l)))==best
    return f(sorted(L,key=len,reverse=True)),f(L)
@drill('fictional-game-combat-animation/interruption')
def _(r):
    def go(one):
        q=np.random.default_rng(k);live=0
        for _ in range(40):
            live+=2;how=q.choice(['finished','cancelled','hit','removed'],p=[.6,.2,.15,.05])
            if one or how in ('finished','cancelled'):live-=2 # the common gap: only the exits someone thought of are cleaned
        return live==0
    k=int(r.integers(1e9));return go(True),go(False)
@drill('ux-testing/responsive-layouts')
def _(r):
    S=[(1280,720),(1280,800),(1920,1080),(2560,1080),(2560,1600),(3440,1440)];ew,eh=r.uniform(60,420),r.uniform(30,220);cx,cy=r.integers(0,2,2)
    def ok(f):
        for W,H in S:
            x,y,w,h=f(W,H);mx,my=.05*W,.05*H
            if not(x>=mx-1 and y>=my-1 and x+w<=W-mx+1 and y+h<=H-my+1):return False
            if abs((x+w-(W-mx)) if cx else x-mx)>2 or abs((y+h-(H-my)) if cy else y-my)>2:return False
        return True
    def anchored(W,H):k=H/1080;w,h=ew*k,eh*k;return (W*.95-w if cx else W*.05),(H*.95-h if cy else H*.05),w,h
    def fixed(W,H):return (1824-ew if cx else 96),(1026-eh if cy else 54),ew,eh
    return ok(anchored),ok(fixed)
@drill('video-modeling/tracking')
def _(r):
    # two real little pictures: the second is moved and partly covered by something new
    from numpy.lib.stride_tricks import sliding_window_view as win
    n=96;z=np.fft.fft2(r.normal(size=(2,n+16,n+16)));f=np.fft.fftfreq(n+16);z=np.real(np.fft.ifft2(z*np.exp(-(f[:,None]**2+f**2)*60)));z/=z.std((1,2),keepdims=True);d=r.integers(-4,5,2)
    A=z[0][8:8+n,8:8+n];B=z[0][8+d[0]:8+d[0]+n,8+d[1]:8+d[1]+n].copy();o=r.integers(10,40,2);B[o[0]:o[0]+44,o[1]:o[1]+44]=z[1][:44,:44];k=5;m=7
    def track(P,I,J):
        W=win(J,(2*k+1,2*k+1));out=[]
        for y,x in P:
            t=I[y-k:y+k+1,x-k:x+k+1];y0,x0=max(0,y-m-k),max(0,x-m-k);C=((W[y0:y+m-k+1,x0:x+m-k+1]-t)**2).sum((2,3));i,j=np.unravel_index(C.argmin(),C.shape);out.append((y0+i+k,x0+j+k))
        return out
    P=[(int(a),int(b)) for a,b in r.integers(k+m,n-k-m,(60,2))];Q=track(P,A,B);Q=[(min(max(a,k),n-k-1),min(max(b,k),n-k-1)) for a,b in Q];S=track(Q,B,A);P,Q,S=map(np.array,(P,Q,S));keep=np.hypot(*(S-P).T)<=1.5
    m2=lambda M,f:np.linalg.norm(f(M,axis=0)+d) if len(M) else 9;return m2((Q-P)[keep],np.median)<.3,m2((Q-P)[keep],np.mean)<.3
@drill('online-persistence/recovery')
def _(r):
    goal=r.uniform(1,24)*60;D=goal*r.uniform(.05,.3) # minutes of play that may be lost, minutes one backup takes
    def worst(I):
        s=np.arange(0,60*goal,I)+0.;done=s+D;c=r.uniform(5*goal,55*goal,3000);i=np.searchsorted(done,c)-1;return (c-s[i]).max()
    return worst(goal-D)<=goal,worst(goal)<=goal
@drill('tools-and-content-pipeline/asset-pipeline')
def _(r):
    import hashlib
    H=lambda x:hashlib.sha256(repr(x).encode()).hexdigest();n=8;dep=[sorted({int(v) for v in r.integers(0,i,min(i,2))}) if i>3 else [] for i in range(n)];src=[int(v) for v in r.integers(0,9,n)];mt=[0]*n;clock=1
    def build(i,out):return H((i,src[i],[out[j] for j in dep[i]]))
    a=[];b=[]
    for i in range(n):a.append(build(i,a));b.append(build(i,b))
    key=[H((src[i],[a[j] for j in dep[i]])) for i in range(n)];bt=[clock]*n
    for _ in range(12):
        clock+=1;i=int(r.integers(n));src[i]=int(r.integers(9));mt[i]=clock if r.random()<.6 else int(r.integers(0,clock)) # files unpacked or restored keep an old date
        for i in range(n):
            q=H((src[i],[a[j] for j in dep[i]]))
            if q!=key[i]:a[i]=build(i,a);key[i]=q
            if mt[i]>=bt[i] or any(bt[j]>bt[i] for j in dep[i]):b[i]=build(i,b);bt[i]=clock
    clean=[]
    for i in range(n):clean.append(build(i,clean))
    return a==clean,b==clean
@drill('simulation-intelligence/social-simulation')
def _(r):
    n=8;P=r.uniform(0,40,(n,2));ok=okb=True;R=np.zeros(n);G=np.zeros(n)
    for _ in range(20):
        at=r.uniform(0,40,2);v=float(r.choice([-1,1])*r.uniform(1,5));saw=np.hypot(*(P-at).T)<12;R0,G0=R.copy(),G.copy();R[saw]+=v;G+=v
        ok&=np.array_equal(R[~saw],R0[~saw]) and np.all(R[saw]!=R0[saw]);okb&=np.array_equal(G[~saw],G0[~saw])
    return ok,okb
@drill('fictional-game-combat-animation/windup-and-recovery')
def _(r):
    # published ranges in seconds: seeing .05-.20, choosing .03-.10, moving .025-.17, and .06-.10 from button to screen
    t=sum(r.uniform(a,b,400) for a,b in ((.05,.2),(.03,.1),(.025,.17),(.06,.1)));return (t<=.5).mean()>=.95,(t<=.34).mean()>=.95
@drill('world-simulation-persistence/state-on-demand')
def _(r):
    T=np.cumsum(r.uniform(50,400,4));looks=np.sort(r.uniform(0,1.5*T[-1],int(r.integers(2,9))));true=[int((T<=t).sum()) for t in looks]
    s=0;b=[]
    for t in looks:s=min(4,s+(t>=T[min(s,3)]));b.append(int(s)) # moves on one stage per visit
    return [int(np.searchsorted(T,t,'right')) for t in looks]==true,b==true
@drill('training-and-evaluation/time-limit-is-not-an-ending')
def _(r):
    g=r.uniform(.9,.97);T=int(r.integers(10,50));R=r.uniform(.5,2)
    def learn(boot):
        V=0.
        for k in range(12000):
            cut=k%T==T-1;V+=.02*(R+r.normal(0,.1*R)+(g*V if boot or not cut else 0)-V)
        return V
    f=lambda V:abs(V*(1-g)/R-1)<.1;return f(learn(True)),f(learn(False))
@drill('training-and-evaluation/fixed-share-per-parallel-game')
def _(r):
    p=r.uniform(.3,.7);S,L=int(r.integers(5,20)),int(r.integers(150,400));E=32;ep=np.where(r.random((E,60))<p,S,L);true=p*S+(1-p)*L # score = survival time
    end=np.cumsum(ep,1).ravel();first=ep.ravel()[np.argsort(end,kind='stable')[:64]].mean();fair=ep.mean();ok=lambda m:abs(m/true-1)<.2;return ok(fair),ok(first)
@drill('npc-ai-navigation/group-behavior/attack-tokens')
def _(r):
    n=int(r.integers(4,13));pool=2;dt=.1;hit=.8;ready=r.uniform(0,2,n);end=np.full(n,-1.);last=np.zeros(n);re2=ready.copy();end2=end.copy();most=most2=0;wait=0.
    for k in range(600):
        t=k*dt
        for i in np.argsort(last): # whoever has waited longest asks first
            if t>=ready[i] and end[i]<=t and (end>t).sum()<pool:end[i]=t+hit;wait=max(wait,t-last[i]);last[i]=t;ready[i]=t+hit+r.uniform(.5,1.5)
        for i in range(n):
            if t>=re2[i] and end2[i]<=t:end2[i]=t+hit;re2[i]=t+hit+r.uniform(.5,1.5)
        most=max(most,int((end>t).sum()));most2=max(most2,int((end2>t).sum()))
    return most<=pool and wait<12,most2<=pool
@drill('agent-harness-learning/same-call-same-result')
def _(r):
    # healthy: change something, run the same test again, read a different result. Stuck: one to three calls repeated with the same results.
    ok=[]
    for i in range(12):ok+=[(f'edit{int(r.integers(6))}',i),('test',i if r.random()<.9 else i-1)]
    p=int(r.integers(1,4));stuck=ok[:int(r.integers(2,12))]+[(f'try{k%p}',k%p) for k in range(12)]
    def alarm(L,key):return any(max(sum(key(a)==key(b) for a in L[max(0,i-20):i]) for b in L[max(0,i-20):i])>=3 for i in range(1,len(L)+1))
    f=lambda key:alarm(stuck,key) and not alarm(ok,key);return f(lambda c:c),f(lambda c:c[0])
@drill('gameplay-progression-inventory/trade-acceptance-resets')
def _(r):
    seed=int(r.integers(1e9))
    def go(reset):
        q=np.random.default_rng(seed);offer=[1,1];yes=[None,None];fair=True
        for _ in range(60):
            i=int(q.integers(2))
            if q.random()<.6:
                offer[i]=int(q.integers(0,9))
                if reset:yes=[None,None]
            else:yes[i]=tuple(offer) # what this player saw when agreeing
            if yes[0] is not None and yes[1] is not None:
                fair&=yes[0]==yes[1]==tuple(offer);yes=[None,None]
        return bool(fair)
    return go(True),go(False)
@drill('vehicles/damage-visuals')
def _(r):
    a=r.uniform(0,2*np.pi);c=r.uniform(-20,20,2);R=np.array([[np.cos(a),-np.sin(a)],[np.sin(a),np.cos(a)]]);half=np.array([2.2,.9]);ok=okb=True # forward, left
    def side(p):q=p/half;return ('front' if q[0]>0 else 'back') if abs(q[0])>=abs(q[1]) else ('left' if q[1]>0 else 'right')
    for z,p in dict(front=[2.2,.3],back=[-2.2,-.3],left=[.4,.9],right=[-.4,-.9]).items():
        w=c+R@np.array(p);ok&=side(R.T@(w-c))==z;okb&=side(w-c)==z # turn the hit point into the car's own space first
    return ok,okb
@drill('physics-and-vehicles')
def _(r):
    w=2*np.pi*r.uniform(.5,3);dt=1/60;x0=r.uniform(.2,1.5)
    def go(first):
        x,v,m=x0,0.,0.
        for _ in range(60*60):
            if first:v-=w*w*x*dt;x+=v*dt
            else:x,v=x+v*dt,v-w*w*x*dt
            m=max(m,abs(x))
            if m>1e6:break
        return m
    return go(True)<1.3*x0,go(False)<1.3*x0
@drill('data-architecture/save-formats')
def _(r):
    F=['hp','gold','level','x'];v={k:int(r.integers(1,1000)) for k in F};new=F.copy();new.insert(int(r.integers(0,4)),'stamina') # an update adds a field somewhere in the middle
    named=json.loads(json.dumps(v));a={k:named.get(k,100) for k in new};raw=[v[k] for k in F];b=dict(zip(new,raw+[100]));f=lambda s:all(s.get(k)==v[k] for k in F) and s['stamina']==100;return f(a),f(b)
@drill('multiplayer-and-online/online-persistence')
def _(r):
    import sqlite3
    G,H=(int(z) for z in r.integers(50,500,2));n=int(r.integers(1,40));stop=int(r.integers(1,2*20)) # the server dies after this many writes
    def go(whole):
        db=sqlite3.connect(':memory:',isolation_level=None);db.execute('create table p(id,gold)');db.execute('insert into p values(1,?),(2,?)',(G+1000,H));k=0
        for _ in range(20):
            if whole:db.execute('begin')
            for i,d in ((1,-n),(2,n)):
                if k==stop:
                    if whole:db.execute('rollback')
                    return db.execute('select sum(gold) from p').fetchone()[0]==G+H+1000
                db.execute('update p set gold=gold+? where id=?',(d,i));k+=1
            if whole:db.execute('commit')
        return True
    return go(True),go(False)
@drill('production-management/task-dependencies')
def _(r):
    n=int(r.integers(8,16));d=r.integers(1,8,n);need=[sorted({int(k) for k in r.integers(0,i,int(r.integers(1,3)))}) if i else [] for i in range(n)];chain=[]
    for i in range(n):chain.append(int(d[i])+max([chain[k] for k in need[i]],default=0))
    def days(P): # each free person takes the ready task with the longest work behind it
        kids=[[j for j in range(n) if i in need[j]] for i in range(n)];tail=[0]*n
        for i in reversed(range(n)):tail[i]=int(d[i])+max([tail[j] for j in kids[i]],default=0)
        end={};free=[0]*P
        while len(end)<n:
            i=max((i for i in range(n) if i not in end and all(k in end for k in need[i])),key=lambda i:tail[i]);p=int(np.argmin(free));s=max([free[p]]+[end[k] for k in need[i]]);end[i]=free[p]=s+int(d[i])
        return max(end.values())
    P=int(r.integers(3,7));real=days(P);best=days(n);say=max(max(chain),d.sum()/P);return best==max(chain) and real>=say-1e-9 and real<=say*2,abs(real-d.sum()/P)<=.1*real # a promise from hours divided by people
@drill('fictional-game-combat-animation/state-transitions')
def _(r):
    n=int(r.integers(4,9));jump={int(k):int(r.integers(0,n)) for k in r.choice(n,2,False)};jump={k:v for k,v in jump.items() if v!=k and v not in jump} or {0:n-1};go=[int(x) for x in r.integers(0,n,30)]
    def play(queue):
        log=[];st=[n];todo=[];busy=[False]
        def enter(s): # leaving, entering and finishing are three steps; some states send the character on at once
            log.append(('out',st[0]));st[0]=s;log.append(('in',s))
            if s in jump:ask(jump[s])
            log.append(('ready',s))
        def ask(s):
            if not queue:return enter(s)
            todo.append(s)
            if busy[0]:return
            busy[0]=True
            while todo:enter(todo.pop(0))
            busy[0]=False
        for s in go:ask(s)
        return all(log[i][0]=='out' and log[i+1][0]=='in' and log[i+2]==('ready',log[i+1][1]) for i in range(0,len(log),3))
    return play(True),play(False)
@drill('npc-ai-navigation/goals')
def _(r):
    n=int(r.integers(30,80));door=int(r.integers(5,n-15));threat=int(r.integers(3,n-10)) # goals in order: flee from a threat, reach the item (its way closes), patrol
    def go(fresh):
        cur=None;late=0;stuck=0
        for t in range(n):
            can=dict(flee=t>=threat and t<threat+6,item=t<door,patrol=True)
            if fresh or cur is None:cur=next(g for g in ('flee','item','patrol') if can[g])
            late=max(late,int(can['flee'] and cur!='flee'));stuck+=not can[cur]
        return late==0 and stuck==0
    return go(True),go(False)
@drill('quality-assurance/save-compatibility')
def _(r):
    V=int(r.integers(4,9));bad=int(r.integers(1,V)) # one of the upgrade steps forgets a field
    def load(v,broken):
        s=dict(v=v,gold=100,hp=int(r.integers(1,100)));want=s['hp']
        while s['v']<V:
            s=dict(s,v=s['v']+1)
            if broken and s['v']==bad+1:s['hp']=100
        return s['hp']==want
    seen=lambda S,b:all(load(v,b) for v in S for _ in range(3));every=range(1,V+1);last=[V] if r.random()<.5 else [V,V-1]
    return seen(every,False) and not seen(every,True),seen(last,False) and not seen(last,True)
@drill('live-operations/version-compatibility')
def _(r):
    a=int(r.integers(1,20));A=(a,a+int(r.integers(0,5)));b=int(r.integers(max(1,a-5),a+8));B=(b,b+int(r.integers(0,5)));truth=[v for v in range(A[0],A[1]+1) if B[0]<=v<=B[1]] # oldest and newest message version each side speaks
    lo,hi=max(A[0],B[0]),min(A[1],B[1]);pick=hi if lo<=hi else None;return pick==(max(truth) if truth else None),(A[1] if A[1]==B[1] else None)==(max(truth) if truth else None)
@drill('release-engineering/telemetry-privacy/whole-session-sampling')
def _(r):
    n=40000;p=r.uniform(.2,.8);start=np.ones(n,bool);done=r.random(n)<p;s=.1;keep=r.random(n)<s;ok=lambda q:abs(q-p)<.05
    a=done[keep].mean();e1,e2=r.random(n)<s,r.random(n)<s;b=(done&e1&e2).sum()/max(1,(start&e1).sum());return ok(a),ok(b) # the wrong way draws every event on its own and then follows players from step to step
@drill('environments-architecture-terrain/roads')
def _(r):
    import heapq
    n=28;k=np.fft.fftfreq(n);f=np.hypot(*np.meshgrid(k,k));f[0,0]=1;h=np.real(np.fft.ifft2(np.fft.fft2(r.normal(size=(n,n)))/f**2.2));h=(h-h.min())/np.ptp(h)*float(r.uniform(18,30));cell=10.;lim=.12;K=[(i,j) for i in range(-3,4) for j in range(-3,4) if math.gcd(i,j)==1] # meters, 12% grade
    def grade(a,b): # steepest step along the piece, not only between its ends
        d=max(abs(b[0]-a[0]),abs(b[1]-a[1]));P=[(a[0]+(b[0]-a[0])*t/d,a[1]+(b[1]-a[1])*t/d) for t in range(d+1)];z=[h[round(x),round(y)] for x,y in P];return max(abs(z[i+1]-z[i])/(cell*math.hypot(P[i+1][0]-P[i][0],P[i+1][1]-P[i][1])) for i in range(d))
    s=(0,0);g=(n-1,n-1);D={s:0};prev={};Q=[(0,s)]
    while Q:
        c,a=heapq.heappop(Q)
        if a==g:break
        if c>D[a]:continue
        for i,j in K:
            b=(a[0]+i,a[1]+j)
            if 0<=b[0]<n and 0<=b[1]<n:
                q=grade(a,b);w=c+math.hypot(i,j)*(1+4*q/lim) if q<=lim else np.inf
                if w<D.get(b,np.inf):D[b]=w;prev[b]=a;heapq.heappush(Q,(w,b))
    straight=max(grade((i,i),(i+1,i+1)) for i in range(n-1))
    if g not in D:return True,straight<=lim # no legal road here: the search says so instead of building a cliff
    b=g;worst=0
    while b!=s:worst=max(worst,grade(prev[b],b));b=prev[b]
    return worst<=lim,straight<=lim
@drill('original-adaptive-music/tempo-map')
def _(r):
    ppq=480;k=int(r.integers(2,6));at=np.r_[0,np.sort(r.choice(np.arange(4,60),k-1,False))]*ppq;bpm=r.uniform(70,170,k);tick=int(r.integers(at[-1],at[-1]+20*ppq));sec=60/bpm/ppq # ticks to seconds with tempo changes
    true=sum(sec[int(np.searchsorted(at,t,'right'))-1] for t in range(0,tick,8))*8;ends=np.r_[at[1:],tick];a=float(((ends-at)*sec).sum());b=tick*sec[-1];ok=lambda x:abs(x-true)<.02;return ok(a),ok(b)
@drill('hair-and-grooming/shuffled-strands-for-detail-levels')
def _(r):
    n=16000;root=r.random((n,2));o=np.lexsort((root[:,1],np.floor(root[:,0]*20)));sort=root[o];keep=float(r.uniform(.15,.5));m=int(n*keep);mix=sort[r.permutation(n)] # the file lists strands patch by patch; with 4,000 strands and 64 patches chance alone left a patch thin in 1 of 1,000 cases
    bald=lambda P:float((np.histogram2d(*P.T,8,[[0,1],[0,1]])[0]<.4*m/64).mean());return bald(mix[:m])<=.02,bald(sort[:m])<=.02
@drill('simulation-intelligence/enemy-game-difficulty')
def _(r):
    skill=float(r.uniform(-2.2,2.2));L=np.linspace(-3,3,25);u=r.random(400) # the chance that the player wins a round depends on the gap between player and enemy aim
    def go(adapt):
        i=12;d=0;won=0
        for t in range(400):
            w=u[t]<1/(1+math.exp(-(skill-L[i])));d+=1 if w else -1;won+=w if t>=100 else 0
            if adapt and abs(d)>=3:i=int(np.clip(i+np.sign(d),0,24));d=0
        return .4<=won/300<=.6
    return go(True),go(False)
@drill('game-modes/custom-modes')
def _(r):
    lim=dict(gravity=(1.,30.),speed=(.5,3.),lives=(1.,99.));s={k:float(r.uniform(*v)) for k,v in lim.items()};k=str(r.choice(list(lim)));bad=r.choice([np.nan,np.inf,-np.inf,-1.,1e9]);evil=dict(s,**{k:float(bad)})
    a=lambda q:set(q)==set(lim) and all(lo<=q[k]<=hi for k,(lo,hi) in lim.items());b=lambda q:not any(q[k]<lo or q[k]>hi for k,(lo,hi) in lim.items()) # "refuse if too small or too large" lets not-a-number through
    f=lambda c:c(s) and not c(evil);return f(a),f(b)
@drill('single-player-narrative/campaign-persistence')
def _(r):
    n=int(r.integers(8,30));names=[f'npc_{i}' for i in range(n)];facts={names[int(i)] for i in r.choice(n,int(r.integers(2,6)),False)};slots=[names.index(f) for f in facts] # facts by name, or by place in the level
    new=names.copy();new.insert(int(r.integers(0,n)),'npc_new')
    if r.random()<.5:new.remove(str(r.choice([x for x in names if x not in facts])))
    return {x for x in new if x in facts}==facts,{new[i] for i in slots if i<len(new)}==facts
@drill('performance-streaming-lod/cpu-profiling/probe-cost-correction')
def _(r):
    n=6;calls=r.integers(1,60,n)*np.where(np.arange(n)==0,4000,20);true=r.uniform(.5,3,n);true[0]=true[1:].max()*r.uniform(.3,.7);probe=2e-5 # milliseconds a probe adds to each call; the first function is tiny and called very often
    probe=true.max()*r.uniform(.5,2.5)/calls[0];seen=true+calls*probe;fixed=seen-calls*probe*r.uniform(.97,1.03);top=lambda x:int(np.argmax(x))==int(np.argmax(true));near=lambda x:true[int(np.argmax(x))]>=.9*true.max();return near(fixed),near(seen)
@drill('multiplayer-networking/prediction/error-radius')
def _(r):
    n=16000;H=r.uniform(.05,.25,n);a=r.uniform(2,12,n);e=.5*a*H*H*np.abs(r.normal(size=n));known=.5*a*H*H;k=np.quantile((e/known)[:8000],.9);one=np.quantile(e[:8000],.9);calm=known[8000:]<np.quantile(known,.3);wild=known[8000:]>np.quantile(known,.7);t=e[8000:]
    f=lambda R:all(.84<=(t[m]<=R[m]).mean()<=.96 for m in (calm,wild));return f(k*known[8000:]),f(np.full(8000,one))
def run(rnd,trials):
    out={};slow={'environments-architecture-terrain/roads':12,'original-adaptive-music/tempo-map':60,'soft-simulation/ropes':6,'vehicles/boats':25,'session-lifecycle/matchmaking':25,'rendering-pipeline/rasterization':25,'session-lifecycle/matchmaking/skill-rating':20,'physics-destruction/spatial-hash-broadphase':25,'rigid-bodies/rotation-integration':12,'data-engineering/split-isolation':60,'training-and-evaluation/calibration':60,'original-adaptive-music/adaptive-score-testing':40,'cinematic-stunts/balance':80,'competitive-objectives/cyclic-counter-window':40,'training-and-evaluation/pre-training':60}
    for i,(s,f) in enumerate(D.items()):
        n=min(trials,slow.get(s,trials));r=np.random.default_rng([rnd,i]);R=np.array([[bool(v) for v in f(r)] for _ in range(n)])
        out[s]={'cases':n,'with_concept':int(R[:,0].sum()),'without_concept':int(R[:,1].sum()),'pass':bool(R[:,0].all() and not R[:,1].all())}
    return out
def main():
    a=argparse.ArgumentParser();a.add_argument('--round',type=int);a.add_argument('--trials',type=int,default=200);a.add_argument('--write',action='store_true');a=a.parse_args()
    h=json.loads(DR.read_text()) if DR.exists() else {'rounds':[],'latest':{}};rnd=a.round or len(h['rounds'])+1;o=run(rnd,a.trials);c=json.loads(CO.read_text());ids={}
    for s in o:
        m=[k for k in c if k==s or k.endswith('/'+s)];
        if len(m)==1:ids[s]=m[0]
        else:print('NO SKILL',s,m)
    for s,v in o.items():print('PASS' if v['pass'] else 'FAIL',s,f"with {v['with_concept']}/{v['cases']}, without {v['without_concept']}/{v['cases']}")
    n=sum(v['pass'] for v in o.values());print(f"Round {rnd}: {n}/{len(o)} concepts pass, {sum(v['cases'] for v in o.values())} cases")
    if a.write:
        h['rounds'].append({'round':rnd,'date':str(datetime.date.today()),'concepts':len(o),'passed':n,'cases':sum(v['cases'] for v in o.values())});h['latest']={ids[s]:v for s,v in o.items()};DR.write_text(json.dumps(h,indent=1)+'\n')
    return n!=len(o)
if __name__=='__main__':raise SystemExit(main())
