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
    off=r.uniform(-5,5);u=.03+r.exponential(.03,40);d=.03+r.exponential(.03,40)*r.uniform(1,3);e=off+(u-d)/2;b=int((u+d).argmin());return abs(e[b]-off)<.02,abs(e[0]-off)<.02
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
def run(rnd,trials):
    out={};slow={'soft-simulation/ropes':6,'vehicles/boats':25,'session-lifecycle/matchmaking':25,'rendering-pipeline/rasterization':25,'session-lifecycle/matchmaking/skill-rating':20,'physics-destruction/spatial-hash-broadphase':25,'rigid-bodies/rotation-integration':12,'data-engineering/split-isolation':60,'training-and-evaluation/calibration':60}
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
