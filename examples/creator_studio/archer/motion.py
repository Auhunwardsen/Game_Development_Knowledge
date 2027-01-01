"""How much weight the motion has. Usage: motion.py A.json [B.json]"""
import sys,json; files=sys.argv[1:]
src=open('check_archer_v3.py').read(); src=src[:src.index("worst={}; ang=")]
import numpy as np
for fn in files:
    sys.argv=['x',fn]; g={}; exec(src,g); N,FPS,REL=g['N'],g['FPS'],g['REL']; J=('pelvis','chest','head','clavicle_R','forearm_R','hand_R','hand_L'); off=dict(pelvis=(0,0,.1),chest=(0,0,.12),clavicle_R=(-.14,0,0))
    X={j:[] for j in J}
    for f in range(N+1):
        c=g['W'](f)
        for j in J: P,R=c[j]; X[j].append(P+R@np.array(off.get(j,(0,0,0))))
    V={j:np.linalg.norm(np.gradient(np.array(x),axis=0),axis=1)*FPS for j,x in X.items()}
    print(fn,'frames',N+1)
    for nm,a,b in (('reach',20,114),('pull and swing',125,262),('raise',285,420),('shot',REL+1,REL+50),('lower',530,N)):
        print(f'  {nm:15s} peak speed m/s (time s):',' '.join(f"{j}:{V[j][a:b].max():.2f}({(a+int(V[j][a:b].argmax()))/FPS:.2f})" for j in J))
    A=np.stack([V[j] for j in J]); still=(A.max(0)<.012); print('  frames where the whole body is frozen:',int(still.sum()),' longest run',max((len(s) for s in ''.join('1' if q else ' ' for q in still).split()),default=0))
    for j in ('hand_R','hand_L'): x=np.array(X[j]); e=x[-1]; d=(x[540:]-e)[:,1]; print('  ',j,'goes past its rest height by mm',round(-d.min()*1000,1))
