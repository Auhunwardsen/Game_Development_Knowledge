# ------------------------------------------------------------------ tunic: chest, shoulder caps and sleeves as one cloth surface
from scipy.interpolate import PchipInterpolator
TB=['spine_1','spine_2','chest']+[x+s for s in 'LR' for x in ('clavicle_','shoulder_','upper_')]
def tunX(a):
    X=[(A([0,-.24,0]),np.eye(3)),(A([0,-.13,0]),np.eye(3)),(A([0,0,0.]),np.eye(3))]
    for s,g in (('L',1),('R',-1)):
        c0=A(B['clavicle_'+s]['rest']); j0=c0+A(B['arm_'+s]['rest']); X+=[(c0,np.eye(3)),(j0,Rz(-g*a/2)),(j0,Rz(-g*a))]
    return X
_TR=A([(-.222,.108,.083,0),(-.215,.112,.086,0),(-.13,.112,.088,.002),(-.04,.128,.098,.006),(.03,.138,.108,.012),(.09,.132,.096,.005),(.135,.100,.076,-.004),(.165,.066,.060,-.007),(.178,.056,.052,-.008)]); _tr=PchipInterpolator(_TR[:,0],_TR[:,1:])
TUNA=60.; TX=tunX(TUNA)
def tunF(p):
    y=np.clip(p[:,1],_TR[0,0],_TR[-1,0]); rx,rz,cz=_tr(y).T; e=np.sqrt((p[:,0]/rx)**2+((p[:,2]-cz)/rz)**2); d=(e-1)*np.minimum(rx,rz); d=np.maximum(d,np.maximum(p[:,1]-.172,-.215-p[:,1]))
    for s,g in (('L',1),('R',-1)):
        J_,R=TX[TB.index('upper_'+s)]; q=(p-J_)@R*A([g,1,1]); x=q[:,0]; r_=np.interp(x,[-.05,0,.04,.09,.15],[.0475,.0475,.0500,.0510,.0530]); b=np.sqrt(q[:,1]**2+q[:,2]**2+np.minimum(0,x)**2)-r_; b=np.maximum(b,x-.1505)
        tz_=cone(p,[g*.030,.152,-.014],[g*.135,.116,-.010],.031,.040); la=cone(p,[g*.085,-.09,-.018],[g*.150,.070,-.014],.030,.036); pe=cone(p,[g*.045,.045,.045],[g*.140,.092,.014],.050,.036)
        k=smin(smin(tz_,la,.03),pe,.03); d=smin(d,k,.035); d=smin(d,np.where(x>.149,np.maximum(b,0)+b*0+np.maximum(0,x-.1505),b),.030)
    f=.0016*np.sin(p[:,1]*95+4*np.sin(p[:,0]*14))*SM((-.02-p[:,1])/.06)*SM((p[:,1]+.2)/.03); return d-f
TP,TT=grow(tunF,(-.33,-.222,-.16),(.33,.185,.17),.0058); print('tunic',len(TT),'tris')
def tunW(p):
    W_=np.zeros((len(p),len(TB))); ix=TB.index; y=p[:,1]; rest_=np.ones(len(p))
    for s,g in (('L',1),('R',-1)):
        J_,R=TX[ix('upper_'+s)]; q=(p-J_)@R*A([g,1,1]); x=q[:,0]; rad=np.hypot(q[:,1],q[:,2]); pr=SM(1-(rad-.058)/.030); a2=pr*SM((x-.012)/.075); a1=pr*SM((x+.040)/.060); cl=SM((p[:,0]*g-.035)/.10)*SM((y+.01)/.10)*.85
        W_[:,ix('upper_'+s)]+=a2; W_[:,ix('shoulder_'+s)]+=np.maximum(0,a1-a2); c_=(1-np.maximum(a1,a2))*cl; W_[:,ix('clavicle_'+s)]+=c_; rest_=rest_-np.maximum(a1,a2)-c_
    u=SM((y+.16)/.10); v=SM((y+.235)/.075); W_[:,2]+=rest_*u; W_[:,1]+=rest_*(1-u)*v; W_[:,0]+=rest_*(1-u)*(1-v); M=nbr(TT,len(p))
    for _ in range(14): W_=.5*W_+.5*(M@W_)
    return W_
_X0=tunX(0.); sculptSkin('Tunic Body','chest',TP,TT,TB,tunW(TP),TX,_X0,TUN,np.column_stack([np.arctan2(TP[:,0],TP[:,2])*2/math.pi,TP[:,1]*5]),A([0,0,0.]),rough=.9,slot=1)
