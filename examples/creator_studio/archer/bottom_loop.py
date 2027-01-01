FLS={}
def turnTo(a,b):   # the shortest turn from one direction to the other
    c=np.cross(a,b); s=np.linalg.norm(c); return np.eye(3) if s<1e-9 else rod(c/s,math.atan2(s,float(a@b)))
def flameKeys(f,R,tip):
    """Hot gas rises at about 1 m/s and is left behind by the moving arrow; each height follows later than the one below. A small flame puffs about 7 times a second."""
    t=f/FPS; v=(A(tip)-FLS.get('tip',A(tip)))*FPS; FLS['tip']=A(tip); want=unit(A([0,1.,0])*1.1-v+A([.16*math.sin(t*9.1)+.08*math.sin(t*23.3),0,.13*math.sin(t*7.3+1)+.08*math.sin(t*19.7)]))
    D=FLS.setdefault('D',[A([0,1.,0]) for _ in range(4)])
    for l,k in enumerate((.30,.22,.17,.13)): D[l]=unit(D[l]+(want-D[l])*k)
    u=(f-S(2.3))/FPS; g=0. if u<=0 else 1-math.exp(-u*11)*math.cos(u*16)
    h=(f-HIT)/FPS
    if h>0: g*=.80+.55*math.exp(-h*9)*math.cos(h*20)
    setk(f,'flame',np.eye(3)); prev=R
    if u<-.1: D[:]=[R[:,1].copy() for _ in range(4)]
    for l in range(4):
        W_=turnTo(R[:,1],D[l])@R; y=FLV[l]-(FLV[l-1] if l else 0)
        puff=.16*l/3*math.sin(2*math.pi*(7.*t)-l*1.5)+.10*l/3*math.sin(2*math.pi*11.3*t-l*2.1+1)
        setk(f,f'flame_{l}',prev.T@W_,ty=y*(g*(1+puff)-1)); prev=W_
        for q in range(FC):
            a=2*math.pi*q/FC; w=.17*math.sin(2*math.pi*7.*t-l*2.2+.6*math.sin(a))+.14*math.sin(2*math.pi*12.7*t-l*2.9+2*a)+.10*math.sin(2*math.pi*17.9*t-l*1.7+3*a+2)
            setk(f,f'flame_{l}_{q}',e=(0,a*deg,0),tz=FRM*(g*(1+w*(.45+.3*l))-1))

curlL=dict(index=(-44,-82,-52),middle=(-46,-82,-54),ring=(-48,-82,-54),little=(-46,-86,-56))
hook=dict(index=(12,86,48),middle=(10,88,52),ring=(14,84,50),little=(44,72,46)); openR=dict(index=(6,16,9),middle=(9,20,11),ring=(13,25,14),little=(17,29,16))
state={}; HK={}; SPR=dict(index=-1.5,middle=1.5,ring=0,little=0)
def chain(f,name,n,L,start,prev,colliders,down=A([0,-1,0])):
    pass
state={}
def verlet(f,name,n,L,par,colls,wind):
    c={}; O,_=world(f,name+'_1',c)
    if name not in state or f==0:
        P=[O+A([0,-L*(i+1),-.004*(i+1)]) for i in range(n)]; state[name]=(P,[p.copy() for p in P]); warm=700
    else: warm=1
    P,Q=state[name]
    for _ in range(warm):
        for sub in range(4):
            dt=1/FPS/4; new=[]
            for i in range(n): v=(P[i]-Q[i])*.9925; new.append(P[i]+v+A([wind*math.sin(f*.045+i),-G,0])*dt*dt)
            Q=P; P=new
            for it in range(8):
                a=O
                for i in range(n):
                    w=P[i]-a; l=np.linalg.norm(w); e=w*(1-L/l)
                    if i==0: P[i]=P[i]-e
                    else: P[i]=P[i]-e*.5; P[i-1]=P[i-1]+e*.5
                    a=P[i]
                for bid,off,r in colls:
                    X,R=world(f,bid,c); X=X+R@A(off)
                    for i in range(n):
                        w=P[i]-X; l=np.linalg.norm(w)
                        if l<r: P[i]=X+w*(r/l)
            a=O
            for i in range(n): P[i]=a+unit(P[i]-a)*L; a=P[i]
    state[name]=(P,Q); a=O; PR=world(f,par,c)[1]
    for i in range(n):
        y=-unit(P[i]-a); x=unit(np.cross(y,PR0[:,2] if i==0 else pz)) if i else unit(np.cross(y,world(f,par,c)[1][:,2])); R=np.column_stack([x,y,np.cross(x,y)]); pz=R[:,2]
        if i==0: PR0=R
        setk(f,f'{name}_{i+1}',PR.T@R); PR=R; a=P[i]
def arrowPose(f):
    """tip, forward, side-up. Held arrow is rigidly tied to the nock; the forearm of the bow side is its rest."""
    if f<=NOCK:
        n=nockW[f]; d1=unit(ris(f)+bowR[f]@A([.0,0,0])-n) if f>GRAB else qAx
        rest=ris(f); k=sm((f-S(1.56))/S(.56)); d=unit(qAx*(1-k)+unit(rest-n)*k) if k<1 else unit(rest-n); up=bowR[f][:,1]; u=unit(unit(np.cross(unit(np.cross([0,0,1.],qAx)),qAx))*-(1-k)+up*k)
        return n+d*AL,d,u
    if f<=REL: d=bowR[f][:,0]; return nockW[f]+d*AL,d,bowR[f][:,1]
    t=(f-REL)/FPS
    if t<T_SEP: return anchor+d0*(DRAW-nockDist(f))+d0*AL,d0,up0
    if f<=HIT: dp,d=ballistic(t-T_SEP); return sepNock+d0*AL+dp,d,np.cross([0,0,1.],d)
    t=(f-HIT)/FPS; pen=PEN*(1-math.exp(-t*140)); a=.060*math.exp(-t*7.5)*math.sin(t*2*math.pi*17); d=rod(unit([0,.3,1]),a)@hd; return hitTip+hd*pen,d,np.cross([0,0,1.],d)
for f in FR_ALL:
    leg(f,'L',A([.195,.083,.015]),30); leg(f,'R',A([-.195,.083,-.015]),-4)
    tl=f/FPS; fo=sm((tl-REL/FPS-.02)/.07) if f>REL else 0
    cl_=(1-sm((tl-.62)/.28)) if f<=GRAB else fo*(1-.0)            # 1 = open hand, 0 = hooked on the string
    for n_,k in enumerate(FY):
        lg=.0 if f>REL else .035*n_; c_=(1-sm((tl-.62-lg)/.28)) if f<=S(1.1) else fo
        for j in range(3):
            setk(f,f'{k}_{j+1}_L',e=tuple(GL[k][j])); setk(f,f'{k}_{j+1}_R',e=(0,hook[k][j]*(1-c_)+openR[k][j]*c_,SPR[k]*(1-c_) if j==0 else 0))
    [setk(f,f'thumb_{j+1}_L',e=tuple(GL['thumb'][j])) for j in range(3)]
    setk(f,'thumb_1_R',e=(0,10,26)); setk(f,'thumb_2_R',e=(0,8,26)); setk(f,'thumb_3_R',e=(0,8,18))
    limb(f,'',-BRACE if f<NOCK else -nockDist(f))
    if f in (NOCK,S(2.95),S(3.25),REL):   # solve the string fingers where the string angle changes most
        c={}; world(f,'hand_R',c); sc=stringCloud(f,c); HK[f]={}
        for k in ('index','middle','ring'): HK[f][k],e_=hookSolve(k,sc); print('hook',f,k,HK[f][k].round(),'cost',round(float(e_),2))
    tip,d,u=arrowPose(f)
    z=unit(d); x=unit(np.cross(u,z)); R=np.column_stack([x,np.cross(z,x),z])
    setk(f,'arrow_x',e=(0,90,0),tz=0); keys[f]['arrow_x']['tz']=0.
    # arrow_x is turned 90 deg so its child's z slides along world x; the next bone turns back
    setk(f,'arrow_yz',e=(0,-90,0),tz=tip[0]); setk(f,'arrow',R,ty=tip[1],tz=tip[2])
    flameKeys(f,R,tip)
    t=(f-HIT)/FPS; o=0 if t<0 else 1-math.exp(-t*34)*math.cos(t*40); o=max(0,o)
    setk(f,'bark_U',e=(0,0,-27*o)); setk(f,'bark_D',e=(0,0,24*o)); setk(f,'bark_A',e=(0,-34*o,0)); setk(f,'bark_B',e=(0,30*o,0))
    for i,(yaw,sp,vy,w,h) in enumerate(chips):
        y0=B[f'chip_{i}_dir']['rest'][1]; setk(f,f'chip_{i}_dir',e=(0,yaw,0))
        if t<=0: setk(f,f'chip_{i}',e=(0,0,0),tz=-.03); continue
        T1=(vy+math.sqrt(vy*vy+2*G*(y0-h)))/G
        if t<T1: y=vy*t-.5*G*t*t; z=sp*t; r=w*t
        else:
            v2=.28*math.sqrt(vy*vy+2*G*(y0-h)); T2=2*v2/G; q=t-T1; zz=sp*T1
            if q<T2: y=-(y0-h)+v2*q-.5*G*q*q; z=zz+sp*.4*q; r=w*T1+w*.4*q
            else: y=-(y0-h); z=zz+sp*.4*T2+.03*(1-math.exp(-(q-T2)*9)); r0=w*T1+w*.4*T2; r=r0+(round(r0/180)*180-r0)*min(1,(q-T2)*9)
        setk(f,f'chip_{i}',e=((r+180)%360-180 if f==N else r,0,0),ty=y,tz=z)
    cl=[('head',(0,.09,0),.118),('neck',(0,.03,0),.075),('chest',(0,.07,-.02),.139),('spine_2',(0,.03,-.015),.126),('chest',(.09,.09,-.02),.10),('chest',(-.09,.09,-.02),.10)]
    verlet(f,'braid',4,.105,'head',cl,.5); verlet(f,'scarf',3,.10,'chest',[('chest',(0,.05,-.005),.155),('chest',(0,-.05,-.005),.142),('chest',(0,-.15,0),.127)],.8)
