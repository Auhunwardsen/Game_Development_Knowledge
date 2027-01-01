# ------------------------------------------------------------------ skirt, belt and quiver strap: cloth hangs from the belt in pipe folds and gives way to what presses on it
from scipy.interpolate import PchipInterpolator as _Pc
_sy=A([.085,.05,.02,-.02,-.08,-.16,-.27]); _srx=_Pc(_sy[::-1],A([.1215,.1235,.145,.177,.205,.216,.225])[::-1]); _srz=_Pc(_sy[::-1],A([.0935,.0950,.112,.132,.151,.165,.180])[::-1])
_FA=A([.2,.62,1.05,1.55,1.93,2.42,2.85,3.3,3.72,4.2,4.62,5.1,5.5,5.95]); _FH=A([.9,.6,1.,.7,1.,.65,.9,1.,.6,.95,.7,1.,.75,.85])
def pleat(t):   # narrow ridges with wider valleys between them, no two alike
    d=(t-_FA+math.pi)%(2*math.pi)-math.pi; return float((_FH*np.exp(-(d/.115)**2)).sum())-.42
HEM=LOOK['hem']
_sx,_sz=_srx,_srz; _srx=lambda y:float(_sx(max(y,-.27)))*(1+(LOOK['flare']-1)*.5*np.clip((.02-y)/.28,0,1))+max(0,-.27-y)*.11*LOOK['flare']; _srz=lambda y:float(_sz(max(y,-.27)))*(1+(LOOK['flare']-1)*.5*np.clip((.02-y)/.28,0,1))+max(0,-.27-y)*.13*LOOK['flare']
def skirtP(y,t,o=0.):
    v=np.clip((.045-y)/.30,0,1)**.8; rx,rz=float(_srx(y)),float(_srz(y)); k=1+.11*v*math.sin(2*t)**2; f=.0165*LOOK['pleat']*v*pleat(t+.10*v*math.sin(3*t)); ca,sa=math.cos(t),math.sin(t); n=unit([ca/rx,0,sa/rz]); p=A([rx*ca*k,y,rz*sa*k])+n*(f+o)
    # the quiver rests against the cloth and presses it in
    q=p+REST_P-qMouth; s=float(np.clip(q@qAx,-.03,.60)); c=qMouth+qAx*s-REST_P; d=p-c; d=d-qAx*(d@qAx); r=.0665+(.014 if HEM<-.3 else 0)+o-.022*max(0,s)+.016*sm((.02-y)/.12); e=float(np.hypot(d[0],d[2]))
    if p[0]<0 and s>-.03+1e-6:
        h=r*r-d[2]**2; lim=c[0]+math.sqrt(h) if h>0 else -9.; p[0]=lim+.5*((p[0]-lim)+math.sqrt((p[0]-lim)**2+.00003)) if h>0 else p[0]
    return p
def sheet(ys,os,n,uvr):
    P=[];U=[];I=[]; w=n+1
    for i,(y,o) in enumerate(zip(ys,os)):
        for j in range(w): P.append(skirtP(y,2*math.pi*(j%n)/n,o)); U.append((j/n*uvr[0],i/(len(ys)-1)*uvr[1]))
    for i in range(len(ys)-1):
        for j in range(n): q=i*w+j; I+=[q,q+1,q+w,q+1,q+w+1,q+w]
    P=A(P); T_=A(I).reshape(-1,3); v=np.einsum('ij,ij->i',P[T_[:,0]],np.cross(P[T_[:,1]],P[T_[:,2]])).sum(); return P,U,(T_ if v>0 else T_[:,::-1])
add('Tunic Skirt','pelvis',*sheet(np.concatenate([np.linspace(.085,.03,4),np.linspace(.01,HEM,max(5,int(-HEM*55)))]),[0]*(4+max(5,int(-HEM*55))),132,(3,1.2)),TUN,.9,slot=1)
add('Skirt Hem Trim','pelvis',*sheet([HEM+.0225,HEM+.0225,HEM-.001,HEM-.0025,HEM-.0005],[0,.0022,.0026,.001,-.0012],132,(3,.1)),BRZ,.6,.35)
# the belt is on the hips like the skirt under it, so the two never slide through each other
_by=[.054,.058,.066,.134,.140,.140]; _bo=[.0005,.0052,.0072,.0078,.0055,.000]
add('Wide Belt','pelvis',*loft([((0,y,0),(.1235+o,0,0),(0,0,.0965+o)) for y,o in zip(_by,_bo)],44,caps=False,uvr=(3,.4)),LEA,.7,slot=2)
add('Belt Buckle','pelvis',*loft([((0,.099,.0985),(.026,0,0),(0,.026,0)),((0,.099,.1095),(.024,0,0),(0,.024,0)),((0,.099,.1125),(.017,0,0),(0,.017,0))],20),BRZ,.35,.8)

