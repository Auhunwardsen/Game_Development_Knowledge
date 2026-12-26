import numpy as np
from audio import steps
env=lambda a:np.abs(a).reshape(-1,240).mean(1)
res=[]
for b in range(100,4100,100):
    k=steps(base=b,write=False); E=np.corrcoef([env(a) for a in k]); np.fill_diagonal(E,0)
    pk=[20*np.log10(abs(a).max()) for a in k]
    res.append((E.max(),b,np.ptp(pk),min(20*np.log10(np.sqrt((a**2).mean())) for a in k)))
print(sorted(res)[:6])
