"""Three original game props built from geo parts. Each entry: (part, bone, style, smallest detail level that still shows it: 2 = always, 0 = close-up only)."""
import numpy as np
from geo import prism,box,lathe,cyl,ring,RX,RY,RZ
AX=np.array([[0,0,1],[0,1,0],[-1,0,0]],float) # a lathe (axis Z) turned to run along X
UP=np.array([[1,0,0],[0,0,1],[0,-1,0]],float) # a lathe turned to run along Y
EX=np.array([[0,1,0],[0,0,1],[1,0,0]],float) # a prism (extruded along X, profile z,y) turned to run along Z: profile z becomes x
S=lambda lod,a,b,c:(a,b,c)[lod]
STYLE=dict( # color 0-255, roughness, metal (paint and coatings 0, bare metal 1, nothing between), surface pattern
 receiver=((38,39,42),.42,0.,'fine'),steel=((160,160,162),.36,1.,'fine'),dark=((24,25,27),.5,0.,'fine'),polymer=((44,46,44),.72,0.,'stipple'),tan=((118,102,76),.7,0.,'stipple'),rubber=((24,24,25),.88,0.,'fine'),brass=((176,138,72),.34,1.,'fine'),
 olive=((74,80,52),.6,0.,'cast'),yellow=((178,148,44),.55,0.,'fine'),paint=((104,100,78),.55,0.,'grime'),paintdark=((62,62,54),.6,0.,'grime'),glass=((16,22,26),.2,0.,'none'),tire=((28,28,29),.92,0.,'grime'),rim=((58,58,54),.5,0.,'grime'),lamp=((222,218,200),.12,0.,'none'),red=((150,28,22),.25,0.,'none'),under=((34,34,34),.8,0.,'grime'))
def rifle(lod):
 P=[];a=lambda p,bone,st,keep=2,R=None,t=(0,0,0):P.append((p.done(R,t),bone,st,keep));s=lambda n:S(lod,n,max(8,n//2),max(6,n//4));bz=.065
 a(prism([(-.062,.004),(.066,.0),(.070,-.012),(.146,-.012),(.150,.0),(.176,.006),(.176,.046),(-.062,.046)],.030,.0015,lod=lod),'receiver','receiver')
 a(prism([(-.064,.0462),(.178,.0462),(.178,.086),(.168,.0945),(-.056,.0945),(-.064,.086)],.036,.002,lod=lod),'receiver','receiver')
 a(box((.0185,.006,.552),.0008,lod),'receiver','dark',t=(0,.0975,.222))
 for i in range(52):a(box((.0212,.0052,.0054),.0007,lod),'receiver','dark',0,t=(0,.1030,-.044+i*.0104))
 if lod:a(box((.0212,.0052,.54),.0007,lod),'receiver','dark',t=(0,.1030,.222)) # LOD1 and LOD2: one bar in place of 52 teeth, on the same charts
 else:P.append(({**box((.0212,.0052,.54),.0007).done(),'v':np.zeros((0,3)),'n':np.zeros((0,3)),'uv':np.zeros((0,2)),'c':np.zeros(0,int),'f':np.zeros((0,3),int)},'receiver','dark',2))
 q=.0245;k=.0105;a(prism([(-q+k,-q),(q-k,-q),(q,-q+k),(q,q-k),(q-k,q),(-q+k,q),(-q,q-k),(-q,-q+k)],.298,.0016,.0012,lod),'receiver','receiver',R=EX,t=(0,bz+.0055,.332))
 for side in (-1,1):
  for i in range(8):a(box((.0032,.013,.022),.0009,lod),'receiver','dark',1,t=(side*.0252,bz+.0055,.215+i*.034))
 for i in range(8):a(box((.013,.0032,.022),.0009,lod),'receiver','dark',1,t=(0,bz-.0198,.215+i*.034))
 a(cyl(.0088,.36,s(40),.0006,lod=lod),'receiver','steel',t=(0,bz,.335))
 a(cyl(.0125,.016,s(32),.001,lod=lod),'receiver','dark',1,t=(0,bz,.492))
 a(lathe([(-.034,.0042),(-.034,.0112),(-.032,.0128),(-.012,.0128),(-.010,.0108),(-.006,.0108),(-.004,.0128),(.004,.0128),(.006,.0108),(.010,.0108),(.012,.0128),(.028,.0128),(.031,.0112),(.031,.0046),(.029,.0042),(-.034,.0042)],s(40)),'receiver','steel',t=(0,bz,.524))
 for x in (0,120,240):a(box((.0032,.0060,.030),.0006,lod),'receiver','dark',1,R=RZ(x),t=RZ(x)@[0,.0124,0]+[0,bz,.515])
 a(cyl(.0158,.150,s(36),.001,lod=lod),'receiver','dark',t=(0,.062,-.136))
 a(ring(.0168,.0022,s(36),S(lod,8,6,4)),'receiver','steel',1,t=(0,.062,-.068))
 a(prism([(-.268,-.052),(-.250,-.056),(-.200,-.006),(-.120,.030),(-.108,.040),(-.108,.082),(-.120,.088),(-.268,.088)],.038,.004,lod=lod),'receiver','polymer')
 a(prism([(-.282,-.056),(-.267,-.056),(-.267,.090),(-.282,.084)],.040,.003,lod=lod),'receiver','rubber')
 for i in range(6):a(box((.036,.0045,.0035),.0009,lod),'receiver','rubber',0,t=(0,-.040+i*.022,-.2825))
 a(prism([(-.060,.006),(-.004,.006),(-.012,-.020),(-.026,-.062),(-.036,-.100),(-.078,-.094),(-.066,-.050),(-.056,-.018)],.029,.0045,.004,lod),'receiver','polymer')
 for i in range(5):a(box((.0302,.0032,.018),.0009,lod),'receiver','rubber',0,R=RX(-16),t=(0,-.030-i*.013,-.0375-i*.0043))
 a(prism([(-.010,-.0385),(.058,-.0385),(.0695,-.012),(.0660,-.012),(.0555,-.0350),(-.008,-.0350)],.011,.0007,lod=lod),'receiver','receiver')
 T=[(.030,.003),(.038,.003),(.0365,-.008),(.0385,-.018),(.0435,-.027),(.0405,-.0285),(.0345,-.020),(.0315,-.010)];a(prism(T,.0070,.0009,lod=lod),'trigger','steel')
 c=lambda y:.108+.55*max(0,-y-.04)**1.35;ys=np.linspace(-.004,-.176,S(lod,9,6,4));M=[(c(y)+.0305,y) for y in ys]+[(c(y)-.0305,y) for y in ys[::-1]];a(prism(M,.0225,.0016,.0008,lod),'magazine','tan')
 for i in range(5):y=-.050-i*.024;a(box((.0240,.0026,.050),.0007,lod),'magazine','tan',1,R=RX(9+i*3.2),t=(0,y,c(y)))
 a(box((.0285,.008,.068),.0018,lod),'magazine','rubber',R=RX(23),t=(0,-.1795,c(-.178)+.001))
 for i in range(2):a(cyl(.0044,.040,s(20),.0012,lod=lod),'magazine','brass',0,t=(.004*(-1)**i,.0005+.0035*i,.106))
 a(box((.0050,.0185,.062),.0012,lod),'bolt_carrier','steel',t=(-.0170,.0705,.074))
 for i in range(4):a(box((.0014,.0140,.0030),.0004,lod),'bolt_carrier','dark',0,t=(-.0200,.0705,.054+i*.007))
 for y,z,h,l in ((.0820,.075,.0026,.078),(.0590,.075,.0026,.078)):a(box((.0034,h,l),.0006,lod),'receiver','dark',1,t=(-.0188,y,z))
 for z in (.0365,.1130):a(box((.0034,.0256,.0026),.0006,lod),'receiver','dark',1,t=(-.0188,.0705,z))
 a(prism([(.024,.056),(.034,.056),(.030,.088),(.024,.088)],.007,.001,lod=lod),'receiver','receiver',1,t=(-.0205,0,0))
 a(box((.012,.0075,.070),.0014,lod),'charging_handle','receiver',t=(0,.0885,-.052));a(prism([(-.0100,-.0055),(.0040,-.0055),(.0085,.0),(.0040,.0055),(-.0100,.0055)],.056,.0014,lod=lod),'charging_handle','dark',t=(0,.0885,-.082))
 for z,y in ((-.050,.022),(.020,.026),(.060,.020),(.164,.026),(-.030,.036)):a(cyl(.0036,.0335,s(20),.0007,lod=lod),'receiver','steel',0,R=AX,t=(0,y,z))
 a(cyl(.0052,.0350,s(24),.0008,lod=lod),'receiver','steel',1,R=AX,t=(0,.030,-.008));a(box((.0030,.0060,.0200),.0010,lod),'receiver','steel',1,R=RX(-28),t=(.0185,.0285,-.0010))
 a(box((.0040,.0100,.0100),.0014,lod),'receiver','dark',1,t=(-.0165,.022,.062))
 for z,h in ((-.030,.030),(.470,.034)): # folding sights
  a(box((.0240,.0090,.0200),.0014,lod),'receiver','dark',1,t=(0,.1090,z))
  for x in (-.0085,.0085):a(prism([(-.007,.0),(.007,.0),(.004,h),(-.004,h)],.0032,.0007,lod=lod),'receiver','dark',1,t=(x,.1125,z))
  a(cyl(.0014,.0150+0,s(12),.0003,lod=lod),'receiver','steel',0,R=UP,t=(0,.1190,z))
 a(ring(.0075,.0016,s(24),S(lod,8,6,4)),'receiver','steel',0,R=RY(90),t=(.0200,.030,-.216))
 a(box((.0200,.0070,.060),.0010,lod),'receiver','dark',1,t=(0,bz-.0225,.330))
 J=dict(root=(None,(0,0,0)),receiver=('root',(0,.05,0)),bolt_carrier=('receiver',(-.017,.0705,.074)),magazine=('receiver',(0,0,.108)),trigger=('receiver',(0,.003,.034)),charging_handle=('receiver',(0,.0885,-.052)))
 return P,J,dict(socket_muzzle=('receiver',(0,bz,.555)),socket_optic=('receiver',(0,.1056,.080)),socket_foregrip=('receiver',(0,bz-.0260,.330))),[]
def grenade(lod):
 P=[];a=lambda p,bone,st,keep=2,R=None,t=(0,0,0):P.append((p.done(R,t),bone,st,keep));s=lambda n:S(lod,n,max(10,n*9//20),max(8,n*3//10));n=13;y=np.linspace(0,1,n);B=np.c_[.001+.0665*y,.0312*np.sqrt(np.clip(1-(2*y-1)**2*.80,0,1))*(.985+.015*np.cos(2*np.pi*y))]
 a(lathe([(.001,0.),*B.tolist(),(.0675,0.)],s(44),short=.0002,arc=50),'root','olive',R=UP)
 a(ring(.0290,.0014,s(44),S(lod,6,4,4)),'root','yellow',1,R=UP,t=(0,.0468,0))
 a(lathe([(.0650,0.),(.0650,.0150),(.0720,.0150),(.0728,.0142),(.0728,.0120),(.0800,.0120),(.0850,.0098),(.0862,.0086),(.0862,0.)],s(32),short=.001),'root','steel',R=UP)
 for z in (-.0066,.0066):a(prism([(-.006,.078),(.008,.078),(.008,.092),(.004,.0965),(-.002,.0965),(-.006,.092)],.0024,.0006,lod=lod),'root','steel',R=None,t=(z*1.02,0,0))
 a(cyl(.0014,.0170,s(16),.0003,lod=lod),'root','dark',1,R=AX,t=(0,.0930,.0010))
 q=[(.0080,.0990),(-.0060,.1000),(-.0150,.0970),(-.0230,.0880),(-.0300,.0700),(-.0345,.0500),(-.0352,.0300),(-.0325,.0140)] # curved lever, hugging the back of the body
 q=np.array(q);d=np.gradient(q,axis=0);d/=np.linalg.norm(d,axis=1,keepdims=True);o=q+np.c_[-d[:,1],d[:,0]]*-.0014;idx=slice(None,None,1) if lod<2 else [0,2,4,6,7]
 a(prism(np.r_[q[idx],o[idx][::-1]],.0118,.0004,.0002,lod),'spoon','steel')
 a(cyl(.0011,.0300,s(14),.0002,lod=lod),'pin','steel',R=AX,t=(.0010,.0885,.0040));a(ring(.0115,.0011,s(36),S(lod,8,5,4)),'pin','steel',R=RY(12),t=(.0170,.0775,.0040))
 J=dict(root=(None,(0,0,0)),pin=('root',(0,.0885,.0040)),spoon=('root',(0,.0930,.0010)))
 t=np.arange(12)*np.pi/6;H=np.array([[r*np.cos(x),h,r*np.sin(x)] for h,r in ((-.0002,.016),(.012,.0305),(.034,.0340),(.056,.0305),(.069,.0175)) for x in t]+[[x,h,z] for x in (-.0092,.0092) for h,z in ((.0675,-.0100),(.0675,.0112),(.0982,.0100),(.0982,-.0040))])
 return P,J,{},[H]
def truck(lod):
 P=[];a=lambda p,bone,st,keep=2,R=None,t=(0,0,0):P.append((p.done(R,t),bone,st,keep));s=lambda n:S(lod,n,max(10,n//2),max(8,n//3))
 Rw=.44;ax=1.45;tx=.83;arc=lambda z,r=.56,k=S(lod,9,6,4):[(z-r*np.cos(x),Rw+r*np.sin(x)) for x in np.linspace(.12,np.pi-.12,k)]
 body=[(-2.28,.62),*arc(-ax),*[(-.80,.50),(.80,.50)],*arc(ax),(2.18,.62),(2.26,.72),(2.24,1.06),(2.16,1.12),(-2.28,1.12)];a(prism(body,1.74,.018,.012,lod),'root','paint')
 a(prism([(.80,1.10),(2.14,1.10),(2.10,1.24),(.86,1.32)],1.62,.022,lod=lod),'root','paint')
 a(prism([(-.86,1.10),(.98,1.10),(.94,1.32),(.52,1.90),(.44,1.94),(-.80,1.94),(-.86,1.88)],1.60,.026,lod=lod),'root','paint')
 for x in (-1,1): # side windows, doors, arches, steps, mirrors
  a(prism([(.10,1.36),(.80,1.36),(.46,1.82),(.10,1.82)],.012,.003,lod=lod),'root','glass',t=(x*.803,0,0));a(prism([(-.70,1.36),(.02,1.36),(.02,1.82),(-.70,1.82)],.012,.003,lod=lod),'root','glass',t=(x*.803,0,0))
  a(prism([(.06,.62),(.84,.62),(.90,1.30),(.06,1.30)],.016,.004,lod=lod),'root','paint',1,t=(x*.873,0,0));a(prism([(-.80,.62),(.02,.62),(.02,1.30),(-.80,1.30)],.016,.004,lod=lod),'root','paint',1,t=(x*.873,0,0))
  for z in (.14,-.66):a(box((.024,.028,.13),.005,lod),'root','paintdark',0,t=(x*.889,1.19,z))
  for z in (ax,-ax):
   o=[(z-r*np.cos(q),Rw+r*np.sin(q)) for r,A in ((.63,np.linspace(.18,np.pi-.18,S(lod,10,7,5))),(.555,np.linspace(np.pi-.14,.14,S(lod,10,7,5)))) for q in A];a(prism(o,.13,.008,.004,lod),'root','paintdark',t=(x*.915,0,0))
  a(box((.17,.05,1.40),.010,lod),'root','under',t=(x*.93,.53,0));a(box((.05,.17,.12),.012,lod),'root','paintdark',1,t=(x*.985,1.42,.80));a(box((.13,.028,.028),.006,lod),'root','under',0,t=(x*.90,1.38,.80))
  a(cyl(.088,.05,s(28),.008,lod=lod),'root','lamp',t=(x*.62,.93,2.262));a(ring(.092,.012,s(28),S(lod,6,4,4)),'root','under',1,t=(x*.62,.93,2.280));a(box((.13,.085,.03),.006,lod),'root','red',t=(x*.72,.92,-2.292))
  a(box((.12,.15,4.2),.012,lod),'root','under',t=(x*.40,.60,-.02));a(box((.05,.36,.05),.008,lod),'root','under',1,t=(x*.70,.80,2.36))
  for z in (-1.02,-2.18):a(box((.045,.50,.045),.007,lod),'root','under',1,t=(x*.80,1.36,z))
  a(box((.040,.040,1.20),.007,lod),'root','under',1,t=(x*.80,1.62,-1.60));a(box((.055,.30,1.36),.010,lod),'root','paint',t=(x*.835,1.26,-1.59))
 w0,w1=np.array([.945,1.36]),np.array([.545,1.87]);d=(w1-w0)/np.linalg.norm(w1-w0);nn=np.array([d[1],-d[0]]);a(prism([w0,w1,w1+nn*.012,w0+nn*.012],1.36,.003,lod=lod),'root','glass')
 a(box((1.70,.045,1.32),.010,lod),'root','under',t=(0,1.135,-1.60));a(box((1.70,.34,.055),.010,lod),'root','paint',t=(0,1.27,-2.27))
 a(prism([(2.26,.52),(2.42,.56),(2.42,.74),(2.26,.78)],1.86,.020,lod=lod),'root','under');a(prism([(-2.40,.54),(-2.27,.52),(-2.27,.74),(-2.40,.72)],1.80,.018,lod=lod),'root','under')
 a(box((.96,.32,.03),.008,lod),'root','under',t=(0,.95,2.252))
 for i in range(7):a(box((.05,.27,.03),.006,lod),'root','paint',0,t=(-.36+i*.12,.95,2.272))
 for h in (.98,.80):a(cyl(.028,1.44,s(16),.004,lod=lod),'root','under',0,R=AX,t=(0,h,2.385))
 a(cyl(.075,.40,s(24),.006,lod=lod),'root','dark',1,R=AX,t=(0,.79,2.40-.03));a(box((.46,.05,.62),.012,lod),'root','paintdark',1,R=RX(3.4),t=(0,1.300,1.42))
 for i in range(5):a(box((.36,.014,.030),.003,lod),'root','under',0,R=RX(3.4),t=(0,1.334-.0036*i,1.20+i*.07))
 for z in (ax,-ax):a(cyl(.055,1.30,s(16),.006,lod=lod),'root','under',R=AX,t=(0,Rw,z));a(lathe([(-.16,0.),(-.16,.09),(-.05,.17),(.05,.17),(.16,.09),(.16,0.)],s(20)),'root','under',R=AX,t=(.12,Rw,z))
 a(cyl(.045,1.05,s(16),.006,lod=lod),'root','under',1,R=UP,t=(.90,1.50,1.02));a(box((.10,.15,.10),.015,lod),'root','under',1,t=(.90,2.05,1.02));a(cyl(.006,.95,s(8),.001,lod=lod),'root','under',1,R=UP,t=(-.74,2.38,-.74))
 for x in (-.46,-.16):a(box((.24,.40,.16),.022,lod),'root','paintdark',t=(x,1.36,-2.06))
 a(box((.72,.30,.52),.015,lod),'root','under',t=(.36,1.31,-1.40));a(box((.74,.035,.54),.010,lod),'root','paintdark',1,t=(.36,1.475,-1.40))
 a(lathe([(-.02,.36),(-.02,.47),(.03,.47),(.045,.455),(.045,.375),(.03,.36),(-.02,.36)],s(48)),'root','under',R=UP,t=(0,1.950,-.16))
 a(lathe([(.0,.38),(.0,.445),(.05,.445),(.062,.43),(.062,.395),(.05,.38),(.0,.38)],s(48)),'turret_ring','paintdark',R=UP,t=(0,1.998,-.16))
 for i in range(12):a(cyl(.011,.016,S(lod,8,6,6),.002,lod=lod),'turret_ring','steel',0,R=UP,t=RY(i*30)@[.412,0,0]+[0,2.066,-.16])
 a(box((.10,.17,.05),.010,lod),'turret_ring','paintdark',t=(0,2.140,.262));a(prism([(-.02,2.06),(.02,2.06),(.02,2.30),(-.02,2.36)],.62,.006,lod=lod),'turret_ring','paint',t=(0,0,.300))
 W=[('wheel_FL',tx,ax),('wheel_FR',-tx,ax),('wheel_RL',tx,-ax),('wheel_RR',-tx,-ax)];tire=[(-.115,.235),(-.140,.270),(-.150,.330),(-.140,.395),(-.112,.4225),(.112,.4225),(.140,.395),(.150,.330),(.140,.270),(.115,.235),(-.115,.235)]
 for b,x,z in W:
  o=np.sign(x);R=AX if o>0 else RY(180)@AX;at=(x,Rw,z);a(lathe(tire,S(lod,44,20,14),short=.01,arc=48),b,'tire',R=R,t=at)
  n=22
  for i in range(n):
   for j,xx in enumerate((-.072,.072)):A=(i+.5*j)*360/n;h=.0230;a(box((.108,h,.062),.004,2),b,'tire',0,R=RX(A),t=RX(A)@[xx,np.sqrt(Rw**2-.031**2)-h/2,0]+np.array(at))
  if lod:a(cyl(.4395,.225,S(lod,44,20,14),.002),b,'tire',1 if lod==1 else 2,R=R,t=at)
  else:P.append(({**cyl(.4395,.225,44,.002).done(),'v':np.zeros((0,3)),'n':np.zeros((0,3)),'uv':np.zeros((0,2)),'c':np.zeros(0,int),'f':np.zeros((0,3),int)},b,'tire',2))
  a(lathe([(-.112,.0),(-.112,.236),(.108,.236),(.116,.228),(.112,.205),(.050,.190),(.040,.120),(.064,.105),(.064,0.)],s(32),short=.012),b,'rim',R=R,t=at);a(cyl(.052,.05,s(20),.006,lod=lod),b,'under',1,R=R,t=np.array(at)+[o*.082,0,0])
  for i in range(8):q=RX(i*45);a(cyl(.0115,.020,6,.002,lod=lod),b,'steel',0,R=R,t=q@[o*.052,.150,0]+np.array(at))
 J={'root':(None,(0,0,0)),**{b:('root',(x,Rw,z)) for b,x,z in W},'turret_ring':('root',(0,1.998,-.16))}
 bx=lambda x0,x1,y0,y1,z0,z1:np.array([[x,y,z] for x in (x0,x1) for y in (y0,y1) for z in (z0,z1)],float);pz=lambda x,q:np.array([[s_*x,y,z] for s_ in (-1,1) for z,y in q],float)
 return P,J,{},[pz(.99,[(-.86,.50),(.86,.50),(.86,1.14),(-.86,1.14)]),pz(.985,[(.80,.62),(2.43,.52),(2.43,.78),(2.27,1.14),(2.12,1.27),(.80,1.34)]),pz(.82,[(-.87,1.09),(.99,1.09),(.95,1.36),(.53,1.92),(.44,1.96),(-.87,1.96)]),pz(.985,[(-2.41,.52),(-.84,.62),(-.84,1.66),(-2.32,1.66),(-2.41,.75)]),pz(.48,[(-.64,1.93),(.33,1.93),(.33,2.37),(-.64,2.07)])]
ASSETS=dict(SK_Rifle_Carbine=dict(make=rifle,tex=2048,cap=2030.,ppm='2048 px, first person'),SK_FragGrenade=dict(make=grenade,tex=1024,cap=6000.),SK_TacticalTruck=dict(make=truck,tex=2048,cap=2000.))
def layout(name):
 """Parts for three detail levels, one texture layout for all: [(parts)], places, pixels per meter. Wheels share the charts of the front left one."""
 from geo import pack
 k=ASSETS[name];L=[k['make'](l) for l in range(3)];C=[];own={}
 for i,(p,b,st,keep) in enumerate(L[0][0]):
  if b in ('wheel_FR','wheel_RL','wheel_RR'):n=sum(1 for q in L[0][0][:i] if q[1]==b);own[i]=own[[j for j,q in enumerate(L[0][0]) if q[1]=='wheel_FL'][n]]
  else:own[i]=len(C);C+=[(c,b,st) for c in p['charts']]
 ppm,at=pack([c[0][:2] for c in C],k['tex'],max(4,k['tex']//256),k['cap'])
 for l in range(3):
  assert len(L[l][0])==len(L[0][0])
  for i,(p,b,st,keep) in enumerate(L[l][0]):
   assert len(p['charts'])==len(L[0][0][i][0]['charts']),(name,l,i,b,st);uv=np.zeros_like(p['uv'])
   for c,ch in enumerate(p['charts']):
    m=p['c']==c;w,h=C[own[i]+c][0][:2];x,y,turn=at[own[i]+c];q=p['uv'][m]*[w/max(ch[0],1e-9),h/max(ch[1],1e-9)]*ppm;uv[m]=(np.c_[x+q[:,1],y+q[:,0]] if turn else np.c_[x+q[:,0],y+q[:,1]])/k['tex']
   p['tex']=uv;p['shared']=b in ('wheel_FR','wheel_RL','wheel_RR')
 return L,C,at,ppm
