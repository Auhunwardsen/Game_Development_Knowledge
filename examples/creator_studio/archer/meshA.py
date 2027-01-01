# ------------------------------------------------------------------ meshes
objs=[]; nid=[1]
def add(name,bn,pos,uv,idx,color,rough=.85,metal=0.,emis=0.,slot=-1,tex=None,at=(0,0,0),rot=(0,0,0)):
    pos=np.asarray(pos,float); o=dict(id=f'archer2_{nid[0]}',name=name,prim='capsule',visible=True,bone=bn,assetGroup='actor_1',pos=[float(x) for x in at],rot=list(rot),scale=[1,1,1],radius=.1,height=.2,depth=.1,segs=12,taper=0,bend=0,twist=0,bevel=0,mirrorX=False,arrayMode='none',arrayCount=3,arraySpan=.6,color=color,roughness=rough,metallic=metal,emissive=emis,texSlot=slot,sculptOffsets=None,
        bakedMesh=dict(pos=[round(float(x),5) for x in pos.ravel()],uv=[round(float(x),4) for x in np.asarray(uv,float).ravel()],idx=[int(i) for i in np.asarray(idx).ravel()]))
    if tex is not None: o.update(uvDirect=True,scanW=tex.shape[1],scanH=tex.shape[0],scanRgba=[int(v) for v in tex.ravel()])
    nid[0]+=1; objs.append(o); return o
def loft(rings,sides=18,caps=True,fn=None,uvr=(1,1)):
    """rings: (center, axisA, axisB) ellipse half-axes as vectors. Shared vertices: no gaps inside a part."""
    P=[];U=[];I=[]; n=len(rings)
    for i,(c,a,b) in enumerate(rings):
        for j in range(sides+1):
            t=2*math.pi*j/sides; k=fn(i/(n-1),t) if fn else 1; P.append(A(c)+(A(a)*math.cos(t)+A(b)*math.sin(t))*k); U.append((j/sides*uvr[0],i/(n-1)*uvr[1]))
    w=sides+1
    for i in range(n-1):
        for j in range(sides): q=i*w+j; I+= [q,q+w,q+1,q+1,q+w,q+w+1]
    if caps:
        for e,i in ((0,0),(1,n-1)):
            k=len(P); P.append(A(rings[i][0])); U.append((.5,e))
            for j in range(sides): q=i*w+j; I+= [k,q,q+1] if e==0 else [k,q+1,q]
    P=A(P); I=A(I).reshape(-1,3)
    v=np.einsum('ij,ij->i',P[I[:,0]],np.cross(P[I[:,1]],P[I[:,2]])).sum()
    c0=P.mean(0); v=np.einsum('ij,ij->i',P[I[:,0]]-c0,np.cross(P[I[:,1]]-c0,P[I[:,2]]-c0)).sum()
    return P,U,(I if v>0 else I[:,::-1])
def tube(pts,rad,sides=14,round0=True,round1=True,flat=1.,side=(0,0,1),**k):
    """Rounded tapered tube through points. Rounded ends share the joint centre, so bent joints stay closed."""
    pts=[A(p,float) for p in pts]; out=[]; rad=list(rad)
    def ax(d): d=unit(d); s=A(side,float); a=unit(s-d*np.dot(s,d)); return a,np.cross(d,a)
    def ring(p,d,r): a,b=ax(d); out.append((p,a*max(r,1e-4)*flat,b*max(r,1e-4)))
    d=pts[1]-pts[0]
    if round0:
        for q in (88,62,38,16): ring(pts[0]-unit(d)*rad[0]*math.sin(q/deg),d,rad[0]*math.cos(q/deg))
    for i,p in enumerate(pts): ring(p,pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)],rad[i])
    d=pts[-1]-pts[-2]
    if round1:
        for q in (16,38,62,88): ring(pts[-1]+unit(d)*rad[-1]*math.sin(q/deg),d,rad[-1]*math.cos(q/deg))
    return loft(out,sides,**k)
def body_rings(rows): return [((cx,y,cz),(rx,0,0),(0,0,rz)) for y,rx,rz,cx,cz in rows]
def interp_rows(rows,n):
    r=A(rows,float); t=np.linspace(0,1,len(r)); q=np.linspace(0,1,n); m=np.zeros((n,r.shape[1]))
    for c in range(r.shape[1]):
        y=r[:,c]; d=np.gradient(y,t)
        for i,x in enumerate(q):
            k=min(len(t)-2,int(x*(len(t)-1))); h=t[k+1]-t[k]; s=(x-t[k])/h; m[i,c]=(2*s**3-3*s*s+1)*y[k]+(s**3-2*s*s+s)*h*d[k]+(-2*s**3+3*s*s)*y[k+1]+(s**3-s*s)*h*d[k+1]
    return m
LOOK=dict(dict(fit=0.,sleeve='short',hem=-.266,flare=1.,pleat=1.,tunic='#2f5a5c',legs='#3a3f55',trim=True),**json.loads(os.environ.get('LOOK','{}')))
SK='#e0a27f'; TUN=LOOK['tunic']; LEA='#6b4028'; CLO=LOOK['legs']; RUST='#a8452f'; HAIR='#9a4a24'; BRZ='#b08a45'; YEW='#8a5430'
# torso
add('Tunic Body','chest',*loft(body_rings(interp_rows([(-.215,.112,.086,0,0),(-.13,.112,.088,0,.002),(-.04,.130,.100,0,.006),(.03,.142,.112,0,.014),(.09,.140,.100,0,.006),(.135,.108,.078,0,-.004),(.165,.062,.056,0,-.008)],20)),28,uvr=(2,2)),TUN,.9,slot=1)
add('Tunic Hips','pelvis',*loft(body_rings(interp_rows([(-.10,.128,.084,0,-.002),(-.04,.134,.090,0,-.002),(.05,.118,.088,0,0),(.10,.100,.076,0,0),(.125,.090,.066,0,0)],14)),28,uvr=(2,1.4)),TUN,.9,slot=1)
add('Tunic Skirt','pelvis',*loft(body_rings(interp_rows([(.085,.126,.0975,0,0),(.06,.134,.104,0,0),(.03,.149,.119,0,0),(-.05,.184,.147,0,0),(-.14,.211,.168,0,0),(-.235,.232,.182,0,0),(-.262,.237,.186,0,0)],12)),44,caps=False,fn=lambda v,t:1+.11*v*math.sin(2*t)**2+.030*v*math.sin(9*t+.6)+.012*v*math.sin(17*t),uvr=(3,1.2)),TUN,.9,slot=1)
add('Skirt Hem Trim','pelvis',*loft([((0,-.258,0),(.2395,0,0),(0,0,.1885)),((0,-.276,0),(.2415,0,0),(0,0,.1905))],44,caps=False,fn=lambda v,t:1+.11*math.sin(2*t)**2+.030*math.sin(9*t+.6)+.012*math.sin(17*t)),BRZ,.6,.35)
add('Wide Belt','spine_1',*loft(body_rings([(-.045,.126,.099,0,0),(-.04,.131,.104,0,0),(.035,.126,.100,0,0),(.04,.120,.095,0,0)]),28,uvr=(3,.4)),LEA,.7,slot=2)
add('Belt Buckle','spine_1',*loft([((0,0,.094),(.026,0,0),(0,.026,0)),((0,0,.109),(.024,0,0),(0,.024,0)),((0,0,.112),(.017,0,0),(0,.017,0))],20),BRZ,.35,.8)
# chest strap as a closed band lying on the torso surface
def strap():
    R=[]
    for i in range(41):
        t=2*math.pi*i/40; y=-.035+.115*math.cos(t+.0)*1.0; x=math.cos(t)*.0
        ph=t; X=math.sin(ph); Z=math.cos(ph)
        yy=-.02-.10*X; r=A(interp_rows([(-.215,.112,.086),(-.13,.112,.088),(-.04,.130,.103),(.03,.142,.118),(.09,.140,.106)],60)); k=np.argmin(abs(r[:,0]-yy)); c=A([X*(r[k,1]+.003),yy,Z*(r[k,2]+.012)]); nrm=unit([X,0,Z]); R.append((c,nrm*.005,A([0,.014,0])))
    return loft(R,8,caps=False,uvr=(.3,4))
add('Chest Strap','chest',*strap(),LEA,.75,slot=2)
add('Neck','neck',*tube([(0,-.045,-.004),(0,.03,0),(0,.085,.008)],[.050,.043,.043],20),SK,.8)
add('Scarf Wrap','neck',*loft([((math.sin(t)*.0610,-.010+.010*math.cos(t)+.010*math.sin(t)**2,math.cos(t)*.056+.001),A([math.sin(t),0,math.cos(t)])*.0255,A([0,.032,0])) for t in np.linspace(0,2*math.pi,33)],14,caps=False,fn=lambda v,t:1+.10*math.sin(t*3+v*25)),RUST,.95)
for i in range(3): add(f'Scarf Tail {i+1}',f'scarf_{i+1}',*tube([(0,0,0),(0,-.05,0),(0,-.10,0)],[.030-.002*i,.031,.030 if i<2 else .034],14,flat=.19),RUST,.95)
# head -----------------------------------------------------------------
TS=192
def headpt(u,v):
    """u 0..1 around (0.5 = face front +z), v 0..1 chin to crown."""
    th=(u-.5)*2*math.pi; ph=(v-.5)*math.pi; cy=math.sin(ph); c=math.cos(ph); x=math.sin(th)*c; z=math.cos(th)*c; y=cy
    X=x*.0735; Y=.098+y*.112; Z=z*.092-.004
    low=max(0,-y); X*=1-.34*low**1.4; fr=max(0,math.cos(th)); Z+= .012*low*fr*c; Z-=(1-fr)*.018*low*c
    def b(a0,y0,wa,wy,h): return h*math.exp(-((th-a0)/wa)**2-((y-y0)/wy)**2)
    Z+=b(0,-.16,.13,.12,.019)+b(0,.02,.10,.18,.008)+b(0,-.47,.24,.07,.005)+b(0,-.55,.22,.06,.004)+b(0,-.82,.35,.15,.006)
    Z-=b(.42,.06,.22,.11,.0075)+b(-.42,.06,.22,.11,.0075); X+=(b(.85,-.18,.4,.22,.004)-b(-.85,-.18,.4,.22,.004))
    return X,Y,Z
W,H=64,44; P=[];U=[];I=[]
for i in range(H+1):
    for j in range(W+1): P.append(headpt(j/W,i/H)); U.append((j/W,i/H))
for i in range(H):
    for j in range(W): q=i*(W+1)+j; I+=[q,q+1,q+W+1,q+1,q+W+2,q+W+1]
SS=4; yy,xx=np.mgrid[0:TS*SS,0:TS*SS]; th=((xx+.5)/(TS*SS)-.5)*2*math.pi; sy=np.sin(((yy+.5)/(TS*SS)-.5)*math.pi)
img=np.ones(th.shape+(3,))*A([226,164,130.])
def mix(m,c): 
    global img; m=np.clip(m,0,1)[...,None]; img=img*(1-m)+A(c,float)*m
g2=lambda a,y,wa,wy:np.exp(-((th-a)/wa)**2-((sy-y)/wy)**2)
for s in (1,-1): mix(.42*g2(s*.62,-.22,.28,.16),(214,110,88)); mix(.35*g2(s*.42,.10,.24,.12),(178,112,92))
mix(.35*g2(0,-.24,.12,.05),(180,104,84)); mix(.3*g2(0,-.66,.3,.05),(186,118,94))
aa=lambda d,w=.010:np.clip(.5-d/w,0,1)
for s in (1,-1):
    a=(th*s-.40)/.185; yl=(sy-.035)/.062; lid=np.abs(a); up=1-lid**2.2; lo=-(1-lid**2)*.72
    eye=(lid<1)*np.clip((up-yl)*6,0,1)*np.clip((yl-lo)*6,0,1); mix(eye,(246,240,232)); ir=np.hypot((th*s-.395)/.082,(sy-.042)/.054); mix(eye*aa(ir-1,.14),(46,92,74)); mix(eye*aa(ir-.72,.2)*.6,(84,150,112)); mix(eye*aa(ir-.46,.16),(18,16,20))
    mix(aa(np.hypot((th-.395*s-.028)/.018,(sy-.062)/.012)-1,.3),(255,255,255)); mix(eye*np.clip((yl-up+.42)*2.2,0,.55),(90,60,60))
    mix((lid<1.12)*np.exp(-((yl-(1.02-.98*np.minimum(lid,1.1)**2.2))/.20)**2),(44,24,20)); mix(.5*(lid<1)*np.exp(-((yl-lo)/.12)**2),(140,82,66)); mix(.35*(lid<1)*np.exp(-((yl-up-.55)/.12)**2),(150,92,74))
    bw=(th*s-.42)/.25; mix(.92*(np.abs(bw)<1)*np.exp(-((sy-(.215+.035*(1-(bw-.15)**2)))/(.020*(1.15-.55*np.clip(bw,-1,1))))**2),(112,52,28))
    mix(.55*g2(s*.085,-.275,.035,.016),(120,60,50))
mo=th/.25; mx=np.abs(mo)<1; mix(mx*np.exp(-((sy+.455-.012*np.abs(mo))/.028)**2)*(1-mo**4)*.8,(196,88,78)); mix(mx*np.exp(-((sy+.525)/.034)**2)*(1-mo**2)*.8,(206,100,88)); mix(mx*np.exp(-((sy+.488-.014*mo**2)/.009)**2)*.95,(110,42,40))
fr=np.random.default_rng(3)
for _ in range(26): mix(.35*aa(np.hypot(th-fr.uniform(-.6,.6),(sy-fr.uniform(-.24,-.06))*2)-.014,.012),(176,104,76))
face=img.reshape(TS,SS,TS,SS,3).mean((1,3)); face=np.dstack([face,np.full((TS,TS),255.)]).clip(0,255).astype(np.uint8)
add('Head and Face','head',P,U,I,SK,.82,tex=face)
# hair: shell with hairline, side locks, then braid on a simulated chain
hp=[];hu=[];hi=[]; hw,hh=56,22
for i in range(hh+1):
    for j in range(hw+1):
        u=j/hw; th_=(u-.5)*2*math.pi; front=max(0,math.cos(th_)); line=.20+.60*front**1.5-.03*math.cos(6*th_)*front; v=line+(1-line)*i/hh; x,y,z=headpt(u,v)
        c=A([0,.10,-.006]); d=A([x,y,z])-c; k=1+(.13+.02*math.sin(th_*13+i*.35))*min(1,i/2.5+.25); q=c+d*k; hp.append(q); hu.append((u*3,i/hh))
for i in range(hh):
    for j in range(hw): q=i*(hw+1)+j; hi+=[q,q+1,q+hw+1,q+1,q+hw+2,q+hw+1]
add('Hair','head',hp,hu,hi,HAIR,.6,slot=3)
add('Hair Knot','head',*tube([(0,.10,-.085),(0,.07,-.095)],[.034,.030],16,uvr=(2,1)),HAIR,.6,slot=3)
for s in (1,-1): add('Side Lock '+('L' if s>0 else 'R'),'head',*tube([(s*.050,.172,.050),(s*.071,.135,.046),(s*.073,.085,.040),(s*.064,.040,.040)],[.012,.013,.010,.003],12,flat=.7,uvr=(1,1)),HAIR,.6,slot=3)
def bandring(t):
    fr_=max(0,math.cos(t))**.7; v=.700-.07*(1-math.cos(t))/2; p=A(headpt(.5+t/(2*math.pi),v)); c=A([0,.10,-.006]); return c+(p-c)*(1.035+.155*(1-fr_)**.6)
add('Hair Band','head',*loft([(bandring(t),unit(bandring(t)-A([0,.14,-.006]))*.0045,A([0,.0085,0])) for t in np.linspace(-math.pi,math.pi,57)],8,caps=False),RUST,.8)
for i in range(4):
    r=.030-.0035*i
    for k in range(3):
        y=-.0175-.035*k; s=1 if (k+i)%2 else -1
        add(f'Braid {i+1}{"abc"[k]}',f'braid_{i+1}',*tube([(s*.006,y+.016,0),(-s*.006,y-.016,0)],[r*.92,r*.84],12,uvr=(1,1)),HAIR,.6,slot=3)
add('Braid Tie','braid_4',*tube([(0,-.098,0),(0,-.112,0)],[.019,.019],12),RUST,.8); add('Braid End','braid_4',*tube([(0,-.115,0),(0,-.145,0),(0,-.175,0)],[.017,.018,.003],12),HAIR,.6,slot=3)
