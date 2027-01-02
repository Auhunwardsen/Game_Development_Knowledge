"""Shape check of the hand and body in the rest pose. Usage: shape_check.py PROJECT.json
Proportions against measured women, and bumps: how far skin rises above a straight line laid over it 12 mm to each side."""
import sys; _p=sys.argv[1]
src=open(__file__.replace('shape_check','check_archer_v3')).read().split("fails=[]")[0].replace('sys.argv[1]','_p').replace('int(sys.argv[2]) if len(sys.argv)>2 else 1','1'); exec(src)
from collections import defaultdict
bad=0
def t(n,v,lo,hi,u):
    global bad; ok=lo<=v<=hi; bad+=not ok; print('PASS' if ok else 'FAIL',f'{n}: {v:.2f} {u} (range {lo} to {hi})')
b0_,p0_,s0_=V['Hand L']; J_=A(s0_['j']).reshape(-1,4); W_=A(s0_['w']).reshape(-1,4); th_=(W_*A([x.startswith('thumb') for x in s0_['bones']])[J_]).sum(1); h=p0_[th_<.35]; tip=h[:,0].max(); sl=lambda x,w=.0015:h[(abs(h[:,0]-x)<w)&(h[:,1]<.0405)]
L=tip*1000; br=np.ptp(h[(abs(h[:,0]-.071)<.003)][:,1])*1000; wr=np.ptp(sl(-.012)[:,1])*1000
H=max(max((V[n_][1]+REST['head'])[:,1]) for n_ in V if n_.startswith('Hair Combed'))*1000
t('hand length / height',L/H,.098,.113,''); t('hand breadth / length',br/L,.42,.48,''); t('wrist breadth / hand breadth',wr/br,.62,.76,'')
for k,lo,hi in (('index',.43,.50),('middle',.48,.55),('ring',.44,.51),('little',.34,.42)): t(f'{k} finger / hand length',(V[k+' finger L'][1][:,0].max())*1000/L,lo,hi,'')
def bump(x,z,arm=.012):
    i=np.argsort(x); x,z=x[i],z[i]; g=np.arange(x[0],x[-1],.001); z=np.interp(g,x,z); n=int(arm/.001); return max((z[j]-(z[j-n]+z[j+n])/2,g[j]) for j in range(n,len(g)-n))
def back(v,a,b):   # skin height on the back, every millimetre
    X=[];Z=[]
    for x in np.arange(a,b,.001):
        q=v[abs(v[:,0]-x)<.0016]
        if len(q): X.append(x); Z.append(-q[:,2].min())
    return A(X),A(Z)
for k in ('index','middle','ring','little'):
    v=V[k+' finger L'][1]; b,x=bump(*back(v,.010,v[:,0].max()-.010)); t(f'{k} finger bump on the back',b*1000,-9,1.2,f'mm, {x*1000:.0f} mm from the knuckle')
    y=REST[k+'_1_L'][1]-REST['hand_L'][1]; q=h[abs(h[:,1]-y*np.clip((h[:,0])/.08,.5,1))<.003]; b,x=bump(*back(q,-.05,.105),.016); t(f'back of hand over {k} bone bump',b*1000,-9,2.2,f'mm, {x*1000:.0f} mm from the wrist')
c=lambda a,b:math.pi*(3*(a+b)-math.sqrt((3*a+b)*(a+3*b)))
def girth(v,y,w=.006): q=v[abs(v[:,1]-y)<w]; return c(np.ptp(q[:,0])/2,np.ptp(q[:,2])/2)*1000
n=V['Neck'][1]; t('neck girth / height',girth(n,.03,.012)/H,.17,.21,'')
t('upper arm / height',abs(REST['forearm_L'][0]-REST['arm_L'][0])*1000/H,.17,.195,''); t('forearm / height',abs(REST['hand_L'][0]-REST['forearm_L'][0])*1000/H,.14,.16,'')
t('shoulder joint breadth / height',2*REST['arm_L'][0]*1000/H,.19,.235,''); hd=V['Head and Face'][1]; t('body height in heads',H/((max(V[n_][1][:,1].max() for n_ in V if n_.startswith('Hair Combed'))-hd[:,1].min())*1000),6.9,7.9,'')
if 'Shin L' not in V: lg=V['Thigh L'][1]; t('calf girth / height',max(girth(lg,y) for y in (-.5,-.53,-.56))/H,.19,.25,''); t('knee girth / calf girth',girth(lg,-.41)/max(girth(lg,y) for y in (-.5,-.53,-.56)),.85,1.08,'')
print('failures',bad); sys.exit(bool(bad))
