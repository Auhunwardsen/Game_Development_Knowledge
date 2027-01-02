"""Grow a head for one person: python3 face_kit.py NAME [OUT_DIR]. Same generic face mesh as the archer, but sized to measured men and aged
by what skin does with the years. Nobody real is copied: every number below is a build, not a likeness. Writes headkit_NAME.json for heads.js."""
import json,math,os,re,sys,numpy as np
A=np.array; deg=180/math.pi; R0_=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','archer','')
exec("from scipy.ndimage import gaussian_filter")
# canon units (about 1 cm). jaw/nose/mouth/cheek: width factors. brow: ridge forward. lid: eye opening. tail: outer brow height. lips: fullness.
BASE=dict(jaw=1.0,chinw=1.0,cheek=1.0,nose=1.0,nosel=0.,nosez=0.,bump=0.,tip=0.,brow=.25,mouth=1.08,lips=.80,lid=.38,lidup=0.,tail=-.18,browy=-.28,chiny=0.,chinz=.25,hollow=0.,full=0.,jowl=0.,fold=0.,bag=0.,ear=1.06,bn=430,bw=.86,skin=(206,146,114),lip=(168,98,82),hair=(74,50,32),iris=(92,64,38),stub=.35,beard=0.,tash=0.,length=.020,recede=0.,thin=0.,bald=False,freck=10,wr=0.,blush=.5,mess=.5,part=0.)
WHO=dict(
 average=dict(stub=.30,nose=1.15,jaw=1.0,length=.024,iris=(104,76,44)),
 heavy=dict(jaw=1.10,chinw=1.12,full=.55,nose=1.13,nosez=-.10,mouth=1.05,lid=.28,brow=.16,skin=(214,154,124),hair=(112,74,44),iris=(74,104,122),stub=.55,beard=1.,tash=1.,length=.020,blush=.95,ear=1.08,bw=.95,jowl=.15,recede=.25),
 strong=dict(jaw=1.09,chinw=1.22,nose=1.26,nosez=-.25,nosel=-.05,mouth=1.16,lips=1.10,brow=.50,lid=.26,chiny=-.25,chinz=.45,skin=(124,80,54),lip=(118,68,58),hair=(26,20,18),iris=(56,34,22),bald=True,stub=.75,beard=.45,tash=.45,bw=.95,bn=560,freck=0,blush=.2),
 lean=dict(jaw=.93,chinw=.92,cheek=1.02,hollow=.55,nose=1.06,nosel=-.30,nosez=.45,bump=.42,mouth=1.02,lips=.68,brow=.30,lid=.34,chiny=-.40,chinz=.10,skin=(224,172,142),hair=(146,88,42),iris=(88,118,92),length=.036,mess=.9,freck=90,stub=.10,tail=-.05,bn=380,bw=.72,blush=.8,part=1.),
 old=dict(jaw=.99,hollow=.75,nose=1.16,nosel=-.45,nosez=.25,bump=.25,tip=-.30,mouth=1.02,lips=.42,brow=.38,browy=-.48,tail=-.42,lid=.10,lidup=-.25,jowl=.60,fold=1.,bag=1.,wr=1.,ear=1.20,skin=(206,156,130),lip=(172,112,98),hair=(196,192,186),iris=(98,116,124),bn=420,bw=1.1,length=.026,recede=1.,thin=.45,tash=1.,beard=0.,stub=.30,blush=.9,freck=14))
name=sys.argv[1]; Q={**BASE,**WHO[name]}
objs=[]
def add(nm,bn,pos,uv,idx,color,rough=.85,tex=None,**k):
    o=dict(name=nm,prim='capsule',visible=True,bone='head',assetGroup='actor_1',pos=[0,0,0],rot=[0,0,0],scale=[1,1,1],radius=.1,height=.2,depth=.1,segs=12,taper=0,bend=0,twist=0,bevel=0,mirrorX=False,arrayMode='none',arrayCount=3,arraySpan=.6,color=color,roughness=rough,metallic=0,emissive=0,texSlot=-1,sculptOffsets=None); p=A(pos,float)
    if bn.startswith(('eye_','lid_')): p=p+EYE[bn[-1]]
    if bn=='jaw': p=p+JP
    o['bakedMesh']=dict(pos=p.round(5).ravel().tolist(),uv=A(uv,float).round(4).ravel().tolist(),idx=A(idx).astype(int).ravel().tolist())
    if tex is not None: o.update(uvDirect=True,scanW=tex.shape[1],scanH=tex.shape[0],scanRgba=[int(v) for v in tex.ravel()])
    objs.append(o); return o
bone=lambda *a,**k:None; SK='#%02x%02x%02x'%tuple(Q['skin'])
top=open(R0_+'top.py').read(); exec('\n'.join(l for l in top.split('\n') if re.match(r'def (unit|Rx|Ry|Rz)\(',l)))
mA=open(R0_+'meshA.py').read(); exec(mA[mA.index('def loft'):mA.index('def tube')]); fl=open(R0_+'flesh.py').read(); exec(fl[:fl.index('def four')])
src=open(R0_+'face.py').read().split('# gaze:')[0]; src=src[src.index('_cn='):].replace('os.path.dirname(os.path.abspath(__file__))','R0_')
def rep(a,b,n=1):
    global src
    assert src.count(a)>=1,a[:60]; src=src.replace(a,b)
i0=src.index('for s_,cx in'); i1=src.index('def fsp(v)')
def shape(CV):
    """The man's own proportions, set on the generic face before it is made smooth."""
    x,y=CV[:,0].copy(),CV[:,1].copy(); z=CV[:,2].copy(); G=lambda cx,cy,wx,wy:np.exp(-((abs(x)-cx)/wx)**2-((y-cy)/wy)**2); s=np.sign(x)
    for s_ in (-1,1):
        g=np.exp(-(((x-s_*3.155)/2.6)**2+((y-2.66)/1.35)**2)**1.5); dx,dy=x-s_*3.155,y-2.66; CV[:,0]+=g*dx*.12; CV[:,1]+=g*(dy*Q['lid']+np.where(dy>0,Q['lidup'],0)*.6)
    low=np.clip((1.5-y)/7.,0,1); CV[:,0]*=1+(Q['jaw']-1)*low**.6; ch=np.exp(-((y+8.6)/2.0)**2); CV[:,0]*=1+(Q['chinw']-1)*ch; CV[:,0]*=1+(Q['cheek']-1)*np.exp(-((y-.5)/2.5)**2)
    sq=np.exp(-((y+6.4)/1.8)**2)*np.clip((abs(x)-3)/3,0,1); CV[:,0]+=s*sq*.35*Q['chinw']   # the corner of the jaw stands out
    nz=np.exp(-((x/2.3)**2+((y+1.3)/1.5)**2)**2); CV[:,0]*=1+(Q['nose']-1)*nz; br=np.exp(-(x/1.3)**4); nose=br*np.clip((3.6-y)/3.5,0,1)*np.clip((y+2.9)/1.2,0,1)
    CV[:,1]+=nose*Q['nosel']; CV[:,2]+=nose*(Q['nosez']-.12); CV[:,2]+=Q['bump']*np.exp(-(x/1.1)**2-((y-1.6)/.9)**2); CV[:,1]+=Q['tip']*np.exp(-(x/1.1)**2-((y+.7)/.8)**2)
    bR=np.exp(-((y-4.35)/.85)**2)*np.exp(-((abs(x)-2.3)/2.6)**4); CV[:,2]+=Q['brow']*1.35*bR; CV[:,1]+=Q['browy']*np.exp(-((y-4.7)/.9)**2)*(z>2)+Q['tail']*G(5.2,4.6,1.4,1.0)
    CV[:,2]-=.45*np.clip((y-5.6)/3,0,1)   # a man's forehead slopes back
    m=np.exp(-((x/3.4)**2+((y+4.35)/1.3)**2)**2); CV[:,0]*=1+(Q['mouth']-1)*m; d=y+4.3; L=np.exp(-((x/2.7)**2+(d/1.35)**2)**2); CV[:,1]+=L*d*(Q['lips']-1)*.55; CV[:,2]-=L*(1-Q['lips'])*.62
    c=np.clip((-6.2-y)/2.6,0,1); CV[:,1]+=c*Q['chiny']; CV[:,2]+=np.exp(-((y+8.2)/1.3)**2)*np.exp(-(x/1.9)**2)*Q['chinz']
    CV[:,2]-=Q['hollow']*.75*G(4.3,-2.9,1.4,1.9); CV[:,0]-=s*Q['hollow']*.45*G(5.2,-2.8,1.6,2.0)
    f=Q['full']; CV[:,2]+=f*.95*G(3.9,-2.6,2.0,2.3); CV[:,0]+=s*f*1.15*G(5.6,-3.6,2.4,2.8)
    j=Q['jowl']; CV[:,0]+=s*j*.55*G(4.6,-6.9,1.3,1.2); CV[:,1]-=j*.55*G(4.3,-6.6,1.4,1.3); CV[:,2]+=j*.25*G(3.6,-6.6,1.1,1.2); CV[:,2]-=j*.35*G(2.7,-7.2,.6,1.0)
    return CV
src=src[:i0]+'CV=shape(CV)\n'+src[i1:]
# folds and bags go on once the surface is fine enough to hold them
def crease(P,line,w,depth,side):
    """A fold: skin drops along the line and swells on one side of it."""
    d=np.full(len(P),9.); sg=np.zeros(len(P)); q=P[:,:2]
    for a,b in zip(line[:-1],line[1:]):
        ab=b-a; t=np.clip(((q-a)@ab)/(ab@ab),0,1); v=q-a-t[:,None]*ab; r=np.hypot(*v.T); c=(ab[0]*v[:,1]-ab[1]*v[:,0])/math.hypot(*ab); m=r<d; d[m]=r[m]; sg[m]=c[m]
    u=sg*side; fr=P[:,2]>.045; return (-depth*np.exp(-(d/w)**2)+depth*.8*np.exp(-((d-w*1.9)/(w*1.3))**2)*(u>0))*fr
def age(HV):
    P=HV.copy(); K=lambda i:fsp(CV)[i][:2]
    for g in (1,-1):
        al,mc=K(327 if g>0 else 98),K(291 if g>0 else 61); N=A([al+A([g*.003,.005]),al+A([g*.0085,-.006]),mc+A([g*.0065,.006]),mc+A([g*.0085,-.006])]); HV[:,2]+=crease(P,N,.0026,.0007+.0024*Q['fold'],g)
        M=A([mc+A([g*.002,-.001]),mc+A([g*.005,-.009]),mc+A([g*.006,-.018])]); HV[:,2]+=crease(P,M,.0024,.0019*Q['fold'],g); e=K(374 if g>0 else 145); B_=A([e+A([-g*.012,-.0035]),e+A([0,-.0085]),e+A([g*.012,-.0045])]); HV[:,2]+=crease(P,B_,.0024,.0014*Q['bag'],g)
    if Q['wr']:
        for y0 in (.126,.1325,.139): xs=np.linspace(-.036,.036,9); HV[:,2]+=crease(P,np.stack([xs,y0+.0022*np.cos(xs*85)+.0012*np.sin(xs*210+y0*900)],1),.0013,.0007*Q['wr'],1)
        for g in (1,-1): HV[:,2]+=crease(P,A([[g*.004,.103],[g*.0052,.112],[g*.0046,.118]]),.0013,.0009*Q['wr'],g)
    return HV
rep("# eyes: 24 mm balls behind real lids","HV=age(HV)\n")
# paint: his own skin, weaker red, thicker brows, no make-up
S_=A(Q['skin'],float); tone=lambda c:tuple((A(c)/A([228,170,138.])*S_).round(1)); rep('A([228,170,138.])','S_')
for c in ((206,138,110),(176,106,88),(178,112,100),(208,124,102),(178,106,78),(168,104,86),(150,84,76)): rep('(%d,%d,%d)'%c,str(tone(c)))
rep('(214,112,92)',str(tone((216,128,106)))); rep('.34*blob','%.2f*blob'%(.34*Q['blush'])); rep('(212,118,96)',str(tone((214,126,104)))); rep('.30*blob(LM[4]','%.2f*blob(LM[4]'%(.32*Q['blush']))
rep('mix(.80*lips,(196,98,92))','mix(.62*lips,%s)'%str(tuple(Q['lip']))); rep('mix(.35*lips*(GY','mix(.22*lips*(GY'); rep('(160,70,70)',str(tuple((A(Q['lip'])*.8).round()))); rep('dm/.0011','dm/.0008'); rep('mix(.85*np.clip(1-dm','mix(.80*np.clip(1-dm'); rep('(112,44,44)',str(tuple((A(Q['lip'])*.42).round())))
h_=A(Q['hair'],float); hb_=h_*(.62 if name=='old' else .60); rep('range(420)','range(%d)'%(Q['bn']*3)); rep('(136,76,48)',str(tuple(hb_))); rep('(108,56,36)',str(tuple((hb_*.72).round()))); rep('(v-.5)*1.15','(v-.5)*%.2f'%(2.3*Q['bw'])); rep('.0026,.0044','.0021,.0036'); rep('mix(.42*np.clip(1-segd','mix(.22*np.clip(1-segd')
rep('mix(.75*np.clip(1-d/.0013','mix(.42*np.clip(1-d/.0011'); rep('range(46)','range(%d)'%Q['freck']); I_r=A(Q['iris'],float); rep('(34,58,46)',str(tuple(I_r*.45))); rep('(74,128,92)',str(tuple(I_r))); rep('(138,176,120)',str(tuple(np.minimum(255,I_r*1.5)))); rep('(150,138,74)',str(tuple(I_r*1.2)))
rep("_ep=_ep-.52*(_em@_ep-_ep)","_ep=_ep-.52*(_em@_ep-_ep)\n_ep=_ep*%f"%Q['ear']); ec=(S_/A([228,170,138.])*A([229,168,138.])); rep('((229,212),(168,140),(138,112),(255,255))','((%d,%d),(%d,%d),(%d,%d),(255,255))'%(ec[0],ec[0]*.90,ec[1],ec[1]*.82,ec[2],ec[2]*.80))
# where hair, stubble and beard grow, by angle around the head and height
def hairY(a):
    b=abs(a); r=Q['recede']; y=np.interp(b,[0,18,36,52,64,76,88,102,120,145,180],[.1480,.1490,.147,.137,.121,.108,.113,.106,.060,.038,.036]); return y+r*.020*np.exp(-((b-34)/16)**2)+r*.010*np.exp(-(b/22)**2)+.0015*np.sin(a*.9)+.001*np.sin(a*2.3)
def areas(x,y,z):
    a=np.arctan2(x,z+.005)*deg; b=abs(a); g=np.clip((y-hairY(a))/.0035+.5,0,1); K=fsp(CV); g=g*(1-np.clip((.118-y)/.004,0,1)*np.clip((b-76)/3,0,1)*np.clip((118-b)/5,0,1)*(y>.040)); my=K[61][1]; mw=abs(K[61][0]); ax=abs(x)
    ck=np.interp(ax,[0,.012,.022,mw+.006,.045,.058,.066,.072],[my+.0135,my+.0125,my+.006,my+.002,my+.004,my+.016,my+.040,my+.066]); be=np.clip((ck-y)/.009+.5,0,1)*np.clip((84-b)/4+np.clip((.050-y)/.008,0,1)*4,0,1)*(b<102)*np.clip((y+.012)/.006,0,1); lp=np.exp(-((x/(mw+.002))**2+((y-my+.0005)/.0085)**2)**3)
    t=(y>my-.002)&(ax<mw+.008)&(b<60); be=be*(1-.97*lp); return g,np.where(t,0,be),np.where(t,be,0)
cut=src.index('faceTex=np.dstack([img,np.full(GX.shape,255.)])'); src=src[:cut]+"img=beardPaint(img)\n"+src[cut:]
def beardPaint(img):
    x,y,z=np.sin(GX/RF)*.08,GY,np.cos(GX/RF)*.08; 
    from scipy.interpolate import griddata
    th=np.arctan2(HV[:,0],HV[:,2]+.005); m=np.linalg.norm(HV-SKC,axis=1)>.05; px=griddata(np.stack([th[m]*RF,HV[m,1]],1),HV[m],(GX,GY),method='nearest'); px=np.stack([gaussian_filter(px[...,i],1.2) for i in range(3)],-1); x,z=px[...,0],px[...,2]
    g,be,ta=areas(x,GY,z); rn=np.random.default_rng(5); no=rn.uniform(0,1,GX.shape); h=h_*.75; out=img.copy()
    dens=gaussian_filter(be*max(Q['stub'],.55+.5*Q['beard'] if Q['beard'] else 0)+ta*max(Q['stub'],Q['tash']*.95),5 if Q['beard']<.3 else 3); k=(dens*.66+dens*.24*(no>.72))[...,None]; out=out*(1-k)+(h*.55+S_*.14)*k
    if not Q['bald']: k=(gaussian_filter(g,1.3)*(.93-.45*Q['thin']))[...,None]; out=out*(1-k)+(h*.6+S_*.08)*k
    else: k=(gaussian_filter(g,9)*.10)[...,None]; out=out*(1-k)+h*k
    if Q['wr']:
        for _ in range(26): p=A([rn.uniform(-.06,.06),rn.uniform(.10,.17)]); w=rn.uniform(.0008,.0022); k=(rn.uniform(.10,.28)*np.clip(1.4-np.hypot(GX-p[0],GY-p[1])/w,0,1))[...,None]; out=out*(1-k)+S_*A([.78,.68,.62])*k
    return out
exec(src)
def strips(area,n,length,lift,way,seed,col=(4,7),wide=.0015,mess=.35):
    """Hair as thin see-through strips that lie along the skin; way(p,n) says where a hair points."""
    rn=np.random.default_rng(seed); T=HT; a,b,c=HV[T[:,0]],HV[T[:,1]],HV[T[:,2]]; N=np.cross(b-a,c-a); ar=np.linalg.norm(N,axis=1); cen=(a+b+c)/3; w=ar*area(cen); w[np.linalg.norm(cen-SKC,axis=1)<.06]=0
    VN=np.zeros_like(HV); [np.add.at(VN,T[:,k],N) for k in range(3)]; VN/=np.maximum(np.linalg.norm(VN,axis=1),1e-12)[:,None]; t=rn.choice(len(T),n,p=w/w.sum()); u,v=rn.uniform(0,1,(2,n)); f=u+v>1; u[f],v[f]=1-u[f],1-v[f]
    P=a[t]+u[:,None]*(b-a)[t]+v[:,None]*(c-a)[t]; M=VN[T[t,0]]*(1-u-v)[:,None]+VN[T[t,1]]*u[:,None]+VN[T[t,2]]*v[:,None]; M/=np.linalg.norm(M,axis=1)[:,None]; kd=cKDTree_(HV[:nf0]); nn=lambda x:x/np.maximum(np.linalg.norm(x,axis=1),1e-9)[:,None]
    L=length(P)*rn.uniform(.7,1.1,n); D=way(P,M)+rn.normal(0,mess,(n,3))*.5; st=5; rows=[]; p=P+M*.0004; lf=rn.uniform(.4,1.,n)*lift
    for s in range(st):
        rows.append((p.copy(),M.copy())); d=nn(D-M*(D*M).sum(1)[:,None]); d=nn(d+M*(lf*(1-.55*s/st))[:,None]); p=p+d*(L/(st-1))[:,None]; i=kd.query(p)[1]; M=nn(M*.5+VN[i]*.5); h=((p-HV[i])*VN[i]).sum(1); p=p+VN[i]*np.maximum(0,.0008+.0004*s-h)[:,None]
    X=[r[0] for r in rows]; VP=[];UV=[];x0=rn.integers(col[0],col[1]+1,n); hw=wide*rn.uniform(.7,1.25,n)
    for s in range(st):
        t_=nn(X[min(st-1,s+1)]-X[max(0,s-1)]); sd=nn(np.cross(t_,rows[s][1]))*(hw*(1-.55*(s/(st-1))**2))[:,None]; VP+=[X[s]-sd,X[s]+sd]; UV+=[np.stack([(x0+.06)/8,np.full(n,s/(st-1))],1),np.stack([(x0+.94)/8,np.full(n,s/(st-1))],1)]
    VP=np.stack(VP,1).reshape(-1,3); UV=np.stack(UV,1).reshape(-1,2); q=[]; [q.extend([(2*s,2*s+1,2*s+2),(2*s+1,2*s+3,2*s+2)]) for s in range(st-1)]; I=(A(q)[None]+np.arange(n)[:,None,None]*st*2).reshape(-1,3); return VP,UV,I
from scipy.spatial import cKDTree as cKDTree_
nf0=len(HV); HV=A(HV); hexs=lambda c:'#%02x%02x%02x'%tuple(int(max(0,min(255,v))) for v in c); F3=lambda q:areas(q[:,0],q[:,1],q[:,2]); out_s=[]
def hair(nm,*a,**k):
    P,U,I=strips(*a,**k); o=add(nm,'head',P,U,I,hexs(h_*k_col),.6); o.update(strands=True,material='hair')
k_col=1.
if not Q['bald']:
    crown=A([.012,.185,-.055])
    def comb(p,n):
        d=p-crown; d[:,0]+=.004; f=np.clip((p[:,2]+.01)/.06,0,1)*np.clip((p[:,1]-.13)/.03,0,1); side=np.tanh((p[:,0]-.022)/.012); w=np.stack([side*(.8 if Q['part'] else .35),np.full(len(p),.0),np.full(len(p),.35 if not Q['recede'] else -.9)],1); d=d/np.linalg.norm(d,axis=1)[:,None]+A([0,-.35,-.25]); return d*(1-f)[:,None]+w*f[:,None]
    ln=lambda p:Q['length']*np.clip(.28+(p[:,1]-.060)/.105,.22,1.1); hair('Short Hair',lambda q:F3(q)[0]*(1-Q['thin']*.55*(q[:,1]>.155)),int(9500*(1-.3*Q['thin'])),ln,.30,comb,3,mess=.2+.35*Q['mess'],col=(4,7))
if Q['beard']>.3: hair('Beard',lambda q:F3(q)[1],int(5200+2600*Q['beard']),lambda p:(.004+.014*Q['beard']*np.clip((.06-p[:,1])/.05,.25,1))*1.,.35,lambda p,n:np.stack([p[:,0]*3,np.full(len(p),-1.),np.full(len(p),.2)],1),4,wide=.0010,col=(5,7),mess=.5)
if Q['tash']>.3: hair('Moustache',lambda q:F3(q)[2],int(1500+900*Q['tash']),lambda p:np.full(len(p),.004+.009*Q['tash']),.30,lambda p,n:np.stack([p[:,0]*40,np.full(len(p),-1.),np.zeros(len(p))],1),5,wide=.0009,mess=.3,col=(5,7))
keep=[o for o in objs if not o['name'].startswith('Lashes')]
json.dump(dict(parts=keep,skin=SK,hair=hexs(h_),textures=[]),open(os.path.join(sys.argv[2] if len(sys.argv)>2 else '.','headkit_%s.json'%name),'w')); K=fsp(CV); W=lambda a,b:round(float(abs(K[a]-K[b])[0])*1000,1)
print(name,'mm jaw',W(172,397),'cheek',W(234,454),'nose',W(64,294),'mouth',W(61,291),'face height',round(float(K[168][1]-K[152][1])*1000,1),[ (o['name'],len(o['bakedMesh']['idx'])//3) for o in keep])
