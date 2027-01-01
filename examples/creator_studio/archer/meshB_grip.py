    # legs
    add('Thigh '+s,'thigh_'+s,*tube([(0,.0,0),(0,-.10,0),(0,-.25,0),(0,-.36,0),(0,-TH,0)],[.078,.082,.068,.056,.054],20),CLO,.92)
    add('Shin '+s,'shin_'+s,*tube([(0,0,0),(0,-.08,-.004),(0,-.18,-.008),(0,-.32,-.002),(0,-SH,0)],[.054,.055,.054,.040,.038],20),CLO,.92)
    add('Boot Shaft '+s,'shin_'+s,*loft([((0,y,z),(r,0,0),(0,0,r)) for y,z,r in ((-.085,-.004,.058),(-.09,-.004,.0655),(-.12,-.006,.0645),(-.20,-.008,.060),(-.32,-.002,.047),(-.375,0,.045),(-.415,0,.046))],20,uvr=(2,2)),LEA,.72,slot=2)
    add('Boot Cuff '+s,'shin_'+s,*loft([((0,y,-.004),(r,0,0),(0,0,r)) for y,r in ((-.078,.063),(-.074,.070),(-.110,.070),(-.114,.066))],20),RUST,.9)
    add('Boot Foot '+s,'foot_'+s,*loft([((0,y,z),(w,0,0),(0,h,0)) for z,y,w,h in ((-.062,-.036,.016,.022),(-.056,-.034,.034,.040),(-.03,-.022,.044,.052),(.01,-.018,.045,.056),(.05,-.030,.043,.043),(.09,-.040,.046,.034),(.13,-.045,.047,.029),(.165,-.048,.040,.025),(.188,-.050,.024,.018),(.194,-.052,.008,.008))],20,uvr=(2,1)),LEA,.72,slot=2)
    add('Boot Sole '+s,'foot_'+s,*loft([((x,-.083,z),(0,0,0),(0,0,0)) for x,z in ((0,0),)]*2+[],3) if False else loft([((0,y,.064),(w,0,0),(0,0,d)) for y,w,d in ((-.083,.046,.126),(-.081,.050,.131),(-.070,.050,.131),(-.068,.046,.127))],28),'#33241c',.95)
# quiver (on the right hip, tilted like a field quiver)
QB=A([0,.915-.015,0]); qb=lambda w:w-QB
y=-qAx; qx=unit(np.cross([0,0,1.],y)); qz=np.cross(qx,y)
add('Hip Quiver','pelvis',*loft([(qb(qMouth+qAx*a),qx*r,qz*r*.86) for a,r in ((.60,.030),(.595,.040),(.58,.044),(.30,.050),(.05,.055),(.0,.057),(.0,.050),(.06,.047),(.30,.044),(.57,.038))],24,caps=True,uvr=(2,3)),LEA,.75,slot=2)
for a in (.02,.28,.54): add(f'Quiver Band {a}','pelvis',*loft([(qb(qMouth+qAx*(a+d)),qx*r,qz*r*.86) for d,r in ((0,.0575-.022*a),(.018,.0572-.022*a))],24),BRZ,.5,.5)
add('Quiver Hanger','pelvis',*loft([(p,A([0,.012,0]),A([.004,0,0])) for p in (A([-.1345,.100,.012]),A([-.1385,.064,.016]),A([-.1560,.030,.024]),A([-.1860,-.020,.042]),qb(qMouth+qAx*.035+A([.0565,0,0])))],8),LEA,.75,slot=2)
SH_L=AL-.06
def vane():
    P=[];I=[]; e=[(0,.004),(.012,.0135),(.03,.0175),(.055,.0165),(.085,.010),(.098,.004)]
    for x,r in e:
        for h in (.003,r):
            for w in (-.0007,.0007): P.append((w,h,-AL+.022+x))
    for i in range(len(e)-1):
        a=i*4; b=a+4; I+=[a,b,a+2,a+2,b,b+2,a+1,a+3,b+1,a+3,b+3,b+1,a+2,b+2,a+3,a+3,b+2,b+3]
    return P,[(0,0)]*len(P),I
def arrowparts(bn,at,Rw,names,lit):
    """Arrow along local +z, tip at origin. Rw/at place copies inside the quiver."""
    def put(n,m,c,**k): P,U,I=m; add(names+n,bn,[at+Rw@A(p) for p in P],U,I,c,**k)
    put('Shaft',tube([(0,0,-AL+.006),(0,0,-.35),(0,0,-.045)],[.0042]*3,10,side=(1,0,0)),'#c79a62',rough=.7)
    put('Nock',loft([((0,0,z),(r,0,0),(0,r,0)) for z,r in ((-AL-.004,.0046),(-AL+.002,.0058),(-AL+.018,.0056),(-AL+.021,.0044))],10),RUST,rough=.5)
    for a in (0,120,240):
        P,U,I=vane(); P=[Rz(a)@A(p) for p in P]; put(f'Vane {a}',(P,U,I),'#ead9b0' if a else '#c2402c',rough=.9)
    put('Bodkin Head',loft([((0,0,z),(r,0,0),(0,r,0)) for z,r in ((-.052,.0050),(-.046,.0075),(-.034,.0078),(-.028,.0105),(-.014,.0065),(-.001,.0006))],8),'#aab0ba',rough=.3,metal=.85)
    if lit: put('Pitch Wrap',loft([((0,0,z),(r,0,0),(0,r,0)) for z,r in ((-.112,.006),(-.106,.0115),(-.092,.0140),(-.074,.0145),(-.060,.0120),(-.053,.006))],14,fn=lambda v,t:1+.08*math.sin(t*4+v*22)),'#3b2a22',rough=.95,emis=.15)
arrowparts('arrow',A([0,0,0.]),np.eye(3),'Arrow ',True)
ar=np.column_stack([qx,np.cross(qAx,qx),qAx])
for i,(dx,dz,du) in enumerate(((.022,.012,.02),(-.020,.016,-.012),(.012,-.022,.035),(-.018,-.016,.008))): arrowparts('pelvis',qb(inQ+qAx*(AL+du)+qx*dx+qz*dz),ar@Rz(25*i),f'Spare {i+1} ',False)
# one flame: every layer rides on the same sliding sides, so nothing is swapped or parked
_FB=['flame_%d'%l for l in range(4)]+[f'flame_{l}_{q}' for l in range(4) for q in range(FC)]
def ramp(cs,n=32):
    c=A([[int(h[i:i+2],16) for i in (1,3,5)] for h in cs]); x=np.linspace(0,1,len(cs)); g=np.stack([np.interp(np.linspace(0,1,n),x,c[:,k]) for k in range(3)],1); return np.dstack([np.repeat(g[:,None],4,1),np.full((n,4),255.)]).astype(np.uint8)
def flameLayer(name,prof,top,cs,em,seed,ctr=None,slim=1.):
    q_=np.random.default_rng(seed); ph=q_.uniform(0,6.3,3); P=[];U=[];I=[];J_=[];W_=[]; n=22
    for i in range(n+1):
        v=i/n; y=FLV[0]+(top-FLV[0])*v
        for j in range(FC+1):
            a=2*math.pi*j/FC; rr=prof(v,a); c=ctr(v) if ctr else (0,0); p=A([math.sin(a)*rr+c[0],0,math.cos(a)*rr+c[1]]); rho=math.hypot(p[0],p[2]); an=(math.atan2(p[0],p[2])%(2*math.pi))/(2*math.pi)*FC; l=min(2,int(np.searchsorted(FLV,y,'right'))-1); l=max(0,l); k=sm((y-FLV[l])/(FLV[l+1]-FLV[l])) if False else (y-FLV[l])/(FLV[l+1]-FLV[l]); k=min(1.,max(0.,k))
            q0=int(round(an))%FC; fr=min(1.,rho/FRM); P.append([p[0],y,p[2]]); U.append((j/FC,min(.98,max(.02,v)))); J_+=[l,l+1,4+l*FC+q0,4+(l+1)*FC+q0]; W_+=[(1-k)*(1-fr),k*(1-fr),(1-k)*fr,k*fr]
    w=FC+1
    for i in range(n):
        for j in range(FC): q=i*w+j; I+=[q,q+1,q+w,q+1,q+w+1,q+w]
    o=add(name,'flame',P,U,I,'#ffffff',.9,emis=em,tex=ramp(cs)); o['skin']=dict(bones=_FB,j=[int(x) for x in J_],w=[round(float(x),4) for x in W_]); o['free']=True; return o
drop=lambda v,p=.34:(max(0.,min(1,v/p))**.55*(1 if v<p else (1-((v-p)/(1-p))**1.35))) if 0<v<1 else 0.
flameLayer('Flame Outer',lambda v,a:FRM*drop(v)*(1+.10*math.sin(3*a+v*6)),.150,['#ff9a2a','#ff7a1c','#f2560f','#d83a08'],.8,1)
flameLayer('Flame Mid',lambda v,a:FRM*.76*drop(v,.30)*(1+.10*math.sin(2*a-v*7)),.128,['#ffc24a','#ffb02e','#ff8a1e','#f8680f'],.9,2)
for q_ in range(3):
    a_=q_*2.1+.4
    flameLayer(f'Flame Tongue {q_+1}',lambda v,a:.0125*drop(v,.35),(.118,.100,.134)[q_],['#ffb43c','#ff8a20','#f4600f','#dc4008'],.85,3+q_,ctr=lambda v,a_=a_:(math.sin(a_+v*.9)*(.012+.020*math.sin(min(1,v*1.15)*math.pi*.62)),math.cos(a_+v*.9)*(.012+.020*math.sin(min(1,v*1.15)*math.pi*.62))))
# bow
for _n,_y0,_y1,_o,_c,_k in (('Bow Riser',-.745,.745,0,YEW,dict(rough=.5)),('Bow Grip',-.1335,-.0315,.0016,LEA,dict(rough=.8,slot=2)),('Limb Binding up',.176,.206,.0014,BRZ,dict(rough=.45,metal=.6)),('Limb Binding lo',-.206,-.176,.0014,BRZ,dict(rough=.45,metal=.6))):
    _ys=np.linspace(_y0,_y1,181 if _o==0 else 32); _r=[]
    for y in _ys:
        cx,cz,a,b=bowsec(y); e=min(y-_y0,_y1-y); o_=_o if e>.002 or _o==0 else _o*(e/.002)-.0006*(1-e/.002); t_=1 if _o or e>.006 else .25+.75*e/.006; _r.append(((cx,y,cz),((a+o_)*t_,0,0),(0,0,(b+o_)*t_)))
    _w=[(LP[0]-.03,0),(LP[0]+.03,1),(LP[1]-.045,1),(LP[1]+.045,2),(LP[2]-.045,2),(LP[2]+.045,3)]
    def _f(v):
        q=blend(_w,abs(v[1])); return [(i_ if i_==0 or v[1]>0 else i_+3,w_) for i_,w_ in q]
    skin(add(_n,'bow_riser',*loft(_r,24,uvr=(1,6 if _o==0 else 1.5)),_c,**_k),['bow_riser','bow_up_1','bow_up_2','bow_up_3','bow_lo_1','bow_lo_2','bow_lo_3'],_f)
for n,g in (('up',1),('lo',-1)):
    add(f'String Loop {n}',f'bow_{n}_3',*loft([((TIP[0]-LX[2]+x,g*(TIP[1]-LP[2]+d),0),(.0085,0,0),(0,0,.0092)) for x,d in ((.002,-.006),(0,.006))],12),'#efe3c8',.8)
    add(f'String {n}','string_'+n,*tube([(0,0,0),(0,-g*HL*.5,0),(0,-g*HL,0)],[.0016]*3,8),'#f4ead2',.8,emis=.15)
    add(f'String Serving {n}','string_'+n,*tube([(0,-g*(HL-.055),0),(0,-g*HL,0)],[.0024]*2,8),RUST,.8)
# ------------------------------------------------------------------ tree, split, ground
def noise1(t,s): return sum(math.sin(t*k+s*k*1.7)/k for k in (3,7,11,19))
def trunkR(y,t):
    fl=.20*math.exp(-y*3.4)*(1+.55*math.cos(5*t+.4)); return (TR-.018*y+fl)*(1+.020*noise1(t*2+y*.35,1)+.012*math.sin(23*t+5*math.sin(y*3)))
wy=np.linspace(0,3.0,64); ys=sorted(set(list(np.round(wy,4))+list(np.round(np.linspace(hy-.17,hy+.17,26),4))))
P=[];U=[];I=[]; SD=96
def cav(y,t):  # torn hollow under the bark plates (faces -X)
    a=math.atan2(math.sin(t-math.pi),math.cos(t-math.pi))*TR; e=(a/.062)**2+((y-hy)/.115)**2; return max(0,1-e)
for i,y_ in enumerate(ys):
    for j in range(SD+1):
        t=2*math.pi*j/SD; r=trunkR(y_,t); near=math.exp(-((math.atan2(math.sin(t-math.pi),math.cos(t-math.pi))*TR/.09)**2+((y_-hy)/.16)**2)); r=r*(1-near)+TR*near; c=cav(y_,t); r-=.042*min(1,c*2.2)
        P.append((r*math.cos(t),y_,r*math.sin(t))); U.append((j/SD*3,y_*.8))
for i in range(len(ys)-1):
    for j in range(SD): q=i*(SD+1)+j; I+=[q,q+SD+1,q+1,q+1,q+SD+1,q+SD+2]
add('Oak Trunk','tree',P,U,I,'#6a4a35',.95,slot=0)
def patch(y0,y1,a0,a1,off,org,amp=0,thick=.016,jag=0):
    """Curved slab of trunk surface, angles in metres along the bark around -X."""
    P=[];U=[];I=[]; nu,nv=14,14
    for side in (0,1):
        for i in range(nv+1):
            for j in range(nu+1):
                v=i/nv; u=j/nu; yv=y0+(y1-y0)*v+(jag*math.sin(u*17+1)*(1 if y1>y0 else -1) if i==0 else 0); a=a0+(a1-a0)*u+(jag*math.sin(v*19) if j==0 else 0); t=math.pi+a/TR; r=TR+off-(thick if side else 0)+(amp*math.sin(a*260+2*math.sin(yv*30)) if not side else 0)
                P.append(A([r*math.cos(t),yv,r*math.sin(t)])-A(org)); U.append((1.5+a/TR*3/(2*math.pi),yv*.8))
    w=nu+1; n=(nv+1)*w
    for i in range(nv):
        for j in range(nu): q=i*w+j; I+=[q,q+1,q+w,q+1,q+w+1,q+w, n+q,n+q+w,n+q+1,n+q+1,n+q+w,n+q+w+1]
    def wall(a,b): I.extend([a,b,n+a,b,n+b,n+a])
    for j in range(nu): wall(j+1,j); wall(nv*w+j,nv*w+j+1)
    for i in range(nv): wall(i*w,(i+1)*w); wall((i+1)*w+nu,i*w+nu)
    if (y1>y0)==(a1>a0): I=[x for k in range(0,len(I),3) for x in (I[k],I[k+2],I[k+1])]   # keep faces outward
    return P,U,I
add('Torn Heartwood','tree',*patch(hy-.112,hy+.112,-.056,.056,-.030,(0,0,0),.004,.01),'#e2b57a',.85)
add('Crack Shadow','tree',*loft([((-TR+.0275,hy+d,.004*math.sin(d*70)),(.004,0,0),(0,0,.0012+.0085*(1-abs(d)/.1)**1.2)) for d in np.linspace(-.098,.098,15)],8),'#2a1711',1.)
for n,o,a in (('bark_U',(-TR+.01,hy+.03,0),(hy+.0,hy+.125,-.050,.050)),('bark_D',(-TR+.01,hy-.03,0),(hy-.0,hy-.125,-.050,.050))):
    # hinge at the far edge so the plate peels away from the hole
    b=B[n]; far=a[1]; b['rest']=[-TR+.006,round(far,5),0]; add('Bark Plate '+n[-1],n,*patch(a[0],a[1],a[2],a[3],.0015,(-TR+.006,far,0),.0008,.016,.006),'#6a4a35',.95,slot=0)
for n,s in (('bark_A',1),('bark_B',-1)):
    b=B[n]; t=math.pi+s*.072/TR; org=(TR*math.cos(t),hy,TR*math.sin(t)); b['rest']=[round(float(x),5) for x in org]; add('Bark Sliver '+n[-1],n,*patch(hy-.085,hy+.085,s*.046,s*.072,.001,org,.0006,.014,.004),'#6a4a35',.95,slot=0)
for i,c in enumerate(chips):
    h=c[4]; l=rng.uniform(.014,.030); add(f'Chip {i}',f'chip_{i}',*loft([((0,0,z*l),(h*.9*k,0,0),(0,h*.42*k,0)) for z,k in ((-1,.15),(-.7,.8),(0,1),(.6,.7),(1,.1))],5),'#e2b57a' if i%3 else '#6a4a35',.9)
LT=48; yy,xx=np.mgrid[0:LT,0:LT]; lt=np.zeros((LT,LT,4))
for k in range(9):
    a=k*2.399; cx,cy=24+13*math.cos(a)*(k/9)**.4,24+13*math.sin(a)*(k/9)**.4; ca,sa=math.cos(a),math.sin(a); u=((xx-cx)*ca+(yy-cy)*sa)/10; v=(-(xx-cx)*sa+(yy-cy)*ca)/5; m=(np.abs(v)<(1-u*u)*.95)&(abs(u)<1); base_=A([58,104,58])*(0.72+.09*(k%5)); lt[m,:3]=(base_[None]*(1+.25*(v[m]>0)[:,None])); lt[m&(abs(v)<.12),:3]=base_*1.45; lt[m,3]=255
leaf=lt.clip(0,255).astype(np.uint8)
def leaves(c,r,n,sz,sd,sq=.72):
    q=np.random.default_rng(sd); P=[];U=[];I=[]
    for _ in range(n):
        d=unit(q.normal(size=3)); p=A(c)+d*A([r,r*sq,r])*q.uniform(.62,1.03); nrm=unit(d+A([0,.5,0])+q.normal(size=3)*.35); a=unit(np.cross(nrm,q.normal(size=3))); b=np.cross(nrm,a); s=sz*q.uniform(.7,1.25); k=len(P); P+=[p-a*s-b*s,p+a*s-b*s,p+a*s+b*s,p-a*s+b*s]; U+=[(0,0),(1,0),(1,1),(0,1)]; I+=[k,k+1,k+2,k,k+2,k+3]
    return P,U,I
def treeAt(name,bn,o,hgt,sc,sd,trunk):
    q=np.random.default_rng(sd); o=A(o,float)
    if trunk: add(name+' Trunk',bn,*tube([o,o+A([.03,hgt*.5,0]),o+A([0,hgt,.04])],[.17*sc,.12*sc,.08*sc],12,round0=False,uvr=(2,2)),'#4a382c',.95,slot=0)
    cs=[]
    for k in range(5):
        a=k*1.2566+sd; e=o+A([math.cos(a)*.62*sc,hgt+.12+.34*sc*(k%2),math.sin(a)*.62*sc]); cs.append(e); add(f'{name} Branch {k}',bn,*tube([o+A([0,hgt-.45*sc,0]),o+(e-o)*A([.45,1,.45])-A([0,.20*sc,0]),e],[.075*sc,.05*sc,.02*sc],10,uvr=(1,1)),'#5b4232',.95,slot=0)
    cs.append(o+A([0,hgt+.72*sc,0])); P=[];U=[];I=[]
    for k,e in enumerate(cs): p,u,i=leaves(e,.56*sc,95,.105*sc,sd*10+k); I+=[x+len(P) for x in i]; P+=p; U+=u
    add(name+' Leaves',bn,P,U,I,'#4b7042',.95,tex=leaf)
treeAt('Oak','tree',(0,0,0),2.85,1.,1,False)
for k,(x,z,h,s) in enumerate(((-1.7,-2.6,2.3,1.1),(.9,-3.1,2.6,1.25),(2.9,-2.7,2.2,1.0),(5.6,-2.2,2.5,1.2))): treeAt(f'Back Tree {k+1}','root',(x,-.02,z),h,s,k+2,True)
GW,GD,gx0,gz0=17.6,10.,-5.4,-5.2; GTs=224
def gh(x,z):
    flat=1-math.exp(-(max(0,abs(z)-.55)/.9)**2); return flat*(.05*math.sin(x*1.7+z)+.04*math.sin(z*2.3-x*.8))+.16*max(0,-z-1.3)**1.3*.6
P=[];U=[];I=[]; nx_,nz_=116,66
for i in range(nz_+1):
    for j in range(nx_+1): x=gx0+GW*j/nx_; z=gz0+GD*i/nz_; P.append((x,gh(x,z)-.001,z)); U.append((j/nx_,i/nz_))
for i in range(nz_):
    for j in range(nx_): q=i*(nx_+1)+j; I+=[q,q+nx_+1,q+1,q+1,q+nx_+1,q+nx_+2]
yy,xx=np.mgrid[0:GTs,0:GTs]; wx=gx0+GW*(xx+.5)/GTs; wz=gz0+GD*(yy+.5)/GTs; nz=np.random.default_rng(5).normal(size=(GTs,GTs)); 
low=sum(np.sin(wx*a+wz*b+c)/k for a,b,c,k in ((1.3,2.1,0,1),(3.1,-2.2,1,1.5),(-4.7,3.9,2,2),(7.3,6.1,4,3)))
gt=A([62,86,52.])[None,None]*(1+.10*low+.10*nz)[...,None]; pathm=np.clip(1.15-np.abs(wz-.05-.12*np.sin(wx*1.1))/.50+.18*low*.5+.10*nz,0,1)[...,None]; gt=gt*(1-pathm)+A([122,98,70.])*(1+.07*nz+.05*low)[...,None]*pathm
for cx,cz,rx,rz,k in ((0,0,.42,.26,.55),(treeC[0],treeC[2],.62,.55,.6)): gt*=(1-k*np.exp(-((wx-cx-.06)/rx)**2-((wz-cz+.04)/rz)**2))[...,None]
gtex=np.dstack([gt,np.full((GTs,GTs),255.)]).clip(0,255).astype(np.uint8); add('Forest Floor','root',P,U,I,'#3f5a38',1.,tex=gtex)
gs=np.zeros((32,32,4)); q=np.random.default_rng(9)
for k in range(9):
    x0=4+k*3; bend=q.uniform(-5,5); hh_=q.uniform(15,31)
    for y_ in range(int(hh_)):
        v=y_/hh_; x=int(x0+bend*v*v); w=1 if v>.5 else 2
        gs[y_,max(0,x):min(32,x+w)]=(*(A([70,112,56])*(.6+.65*v)*(0.85+.04*k)),255)
gs=gs.clip(0,255).astype(np.uint8); P=[];U=[];I=[]
_land=[]   # where wood chips come low: no blade stands in their way
for i,(yaw,sp,vy,w_,h_) in enumerate(chips):
    c_=A(B['tree']['rest'])+A(B[f'chip_{i}_dir']['rest']); d_=Ry(yaw)@A([0,0,1.]); y0=c_[1]; T1=(vy+math.sqrt(vy*vy+2*G*(y0-h_)))/G; v2=.28*math.sqrt(vy*vy+2*G*(y0-h_)); T2=2*v2/G
    for t_ in np.arange(0,T1+T2+.02,.004):
        if t_<T1: y=y0+vy*t_-.5*G*t_*t_; z=sp*t_
        else: q0=min(t_-T1,T2); y=h_+v2*q0-.5*G*q0*q0; z=sp*T1+sp*.4*q0+(.03 if t_-T1>=T2 else 0)
        if y<.30: _land.append((c_[0]+d_[0]*z,c_[2]+d_[2]*z,y))
_land=A(_land)
for _ in range(1100):
    x=q.uniform(gx0+.1,gx0+GW-.1); z=q.uniform(gz0+.2,gz0+GD-.1)
    if abs(z-.05)<.50 or math.hypot(x-treeC[0],z-treeC[2])<.36: 
        if q.random()<.93 or math.hypot(x-treeC[0],z-treeC[2])<.36 or abs(x)<.5: continue
    s=q.uniform(.07,.15)*(1.3 if z<-1 else 1)
    if ((np.hypot(_land[:,0]-x,_land[:,1]-z)<s*.7+.03)&(_land[:,2]<s*1.4+.03)).any(): continue
    for a in (q.uniform(0,3.14),): 
        for aa_ in (a,a+1.57):
            d=A([math.cos(aa_),0,math.sin(aa_)])*s*.7; b=A([x,gh(x,z)-.006,z]); k=len(P); P+=[b-d,b+d,b+d+A([0,s*1.4,0]),b-d+A([0,s*1.4,0])]; U+=[(0,0),(1,0),(1,.98),(0,.98)]; I+=[k,k+1,k+2,k,k+2,k+3]
add('Grass Tufts','root',P,U,I,'#4f7a40',1.,tex=gs)
for k,(x,z,r) in enumerate(((1.35,.95,.15),(1.62,1.02,.09),(3.3,-.95,.20),(-.9,-.95,.17),(5.0,.8,.18),(2.1,-.9,.10))):
    P,U,I=loft([((0,r*.62*math.sin(p),0),(r*math.cos(p)*1.2,0,0),(0,0,r*math.cos(p))) for p in np.linspace(-.5,1.55,9)],11,fn=lambda v,t:1+.14*math.sin(3*t+k)+.09*math.sin(5*t+v*6+k)); add(f'Field Stone {k+1}','root',P,U,I,'#77808c',.95,at=(x,gh(x,z)+r*.05,z))
# dusk backdrop: a curved wall with a sky gradient and two rows of distant trunks
BW,BH=256,96; yy,xx=np.mgrid[0:BH,0:BW]; v=yy/BH; q=np.random.default_rng(21)
bd=A([34,44,74.])*(1-v)[...,None]+A([16,22,44.])*v[...,None]; glow=np.exp(-((v-.18)/.20)**2)[...,None]; bd=bd*(1-glow*.75)+A([150,92,78.])*glow*.75
for row,(col,n,top) in enumerate(((A([66,62,82.]),34,.62),(A([36,44,58.]),24,.72))):
    for k in range(n):
        x0=q.uniform(0,BW); w=q.uniform(1,2.6)*(1+row*.5); bd[(np.abs(xx-x0-2*np.sin(yy*.07+k))<w)&(v<top)]=col
        for _ in range(7): cx=x0+q.normal()*9; cy=(top+q.uniform(-.14,.22))*BH; rr=q.uniform(5,11); bd[((xx-cx)/1.25)**2+(yy-cy)**2<rr*rr*(1+.35*np.sin(xx*1.9+yy*1.3))]=col
bd[v<.13+.03*np.sin(xx*.11)+.012*np.sin(xx*.53)]=A([26,38,40.])
P=[];U=[];I=[]
for i in range(41):
    a=math.radians(22-(224)*i/40); 
    for y_ in (-.3,6.6): P.append((2.1+9.6*math.cos(a),y_,.4+8.6*math.sin(a)*.62)); U.append((i/40,0 if y_<0 else 1))
    if i<40: k=i*2; I+=[k,k+1,k+2,k+1,k+3,k+2]
add('Dusk Backdrop','root',P,U,I,'#1b2540',1.,emis=.55,tex=np.dstack([bd,np.full((BH,BW),255.)]).clip(0,255).astype(np.uint8))
# ------------------------------------------------------------------ 64 px tiling materials
q=np.random.default_rng(11); S=64; yy,xx=np.mgrid[0:S,0:S]; tw=2*math.pi/S
def pack(c): return [int(v) for v in np.dstack([c,np.full((S,S),255.)]).clip(0,255).astype(np.uint8).ravel()]
ns=q.normal(size=(S,S)); rid=np.abs(np.sin(xx*tw*4+1.1*np.sin(yy*tw*2)+.5*np.sin(yy*tw*5)))
bark=A([112,80,56.])[None,None]*(.42+.72*np.minimum(1,rid*1.5)*(1-.45*(np.sin(yy*tw*6+3*np.sin(xx*tw*4))>.93))+.07*ns)[...,None]
weave=A([50,98,98.])[None,None]*(.90+.09*np.where((xx//2+yy//2)%2,1,-1)+.05*np.sin(xx*tw*2)*np.sin(yy*tw)+.035*ns)[...,None]
lea=A([118,72,44.])[None,None]*(.90+.10*np.sin(xx*tw*3+2*np.sin(yy*tw*2))*np.sin(yy*tw*4)+.07*ns)[...,None]
hair=A([158,76,38.])[None,None]*(.80+.26*np.sin(xx*tw*8+.9*np.sin(yy*tw))+.13*np.sin(xx*tw*17+yy*tw)+.04*ns)[...,None]
base['textures']=[dict(id=i,bump=1.6,rgba=pack(c)) for i,c in enumerate((bark,weave,lea,hair))]
