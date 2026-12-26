"""Base color, ORM and normal map from the texture layout and the baked occlusion. Row 0 is the top, as glTF counts V."""
import pathlib,sys
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter,zoom
import assets as A
def smooth(r,n,s):x=gaussian_filter(r.normal(size=(n//8,n//8)),s,mode='wrap');x=zoom(x/x.std(),8,order=1);return np.clip(x[:n,:n],-2.5,2.5)
def make(OUT):
 for n,k in A.ASSETS.items():
  T=k['tex'];L,C,at,ppm=A.layout(n);r=np.random.default_rng(7);pad=max(4,T//256);col=np.full((T,T,3),40.);ro=np.full((T,T),.8);me=np.zeros((T,T));H=np.zeros((T,T));big,small=smooth(r,T,10),smooth(r,T,2.2);grit=r.normal(size=(T,T))
  for (ch,b,st),(x,y,turn) in zip(C,[at[i] for i in range(len(C))]):
   w,h=np.array(ch[:2])*ppm;w,h=(h,w) if turn else (w,h);x0,y0,x1,y1=int(x)-pad,int(y)-pad,int(np.ceil(x+w))+pad,int(np.ceil(y+h))+pad;s=np.s_[max(0,y0):min(T,y1),max(0,x0):min(T,x1)];c,rough,metal,pat=A.STYLE[st];g,q=big[s],small[s];yy,xx=np.mgrid[s];tone=1+.035*g+.02*q
   col[s]=np.array(c)*tone[...,None];ro[s]=np.clip(rough+.05*g+.03*q,.04,1);me[s]=metal;px=lambda m:max(2,int(m*ppm))
   if pat=='stipple':H[s]+=.5*np.maximum(0,np.sin(xx*2*np.pi/6)*np.sin(yy*2*np.pi/6))
   if pat=='cast':H[s]+=.35*q
   if pat=='grime':d=np.clip(g-.4,0,1)[...,None]*.35;col[s]=col[s]*(1-d)+np.array([92,80,60])*d;ro[s]=np.clip(ro[s]+.15*d[...,0],0,1)
   if ch[2]=='side' and ch[3]>0 and st in('receiver','dark','steel','olive','paint','paintdark','rim','under'): # worn paint along the real edges: the two bevel strips of a side chart
    e=px(ch[3]+(.0007 if ppm>1000 else .004));t=(xx if turn else yy);o=(x if turn else y);W=(w if turn else h);m=(np.minimum(t-o,o+W-t)<e+q*1.2);col[s][m]=col[s][m]*.25+np.array([176,176,178])*.2+np.array([176,176,178])*.55*(.8 if st in('under','rim') else 1.);ro[s][m]=.34;me[s][m]=1.
  ao=np.asarray(Image.open(OUT/f'{n}_ao.png').convert('L'),float);ao=zoom(gaussian_filter(ao,.7),T//len(ao),order=1);col*=(.72+.28*ao/255)[...,None]
  q8=lambda x,s=1:np.clip(np.round(x*255/s)*s,0,255).astype('u1');H=gaussian_filter(H,.6);gx,gy=np.gradient(H,axis=1),np.gradient(H,axis=0);N=np.dstack([-gx*1.3,gy*1.3,np.ones_like(H)]);N/=np.linalg.norm(N,axis=2,keepdims=True) # +Y: rows grow downward, so the slope along rows changes sign
  Image.fromarray(np.clip(np.round(col/2)*2,0,255).astype('u1')).save(OUT/f'T_{n[3:]}_BC.png',optimize=True);Image.fromarray(np.dstack([(ao//3*3).astype('u1'),q8(ro,4),q8(me)])).save(OUT/f'T_{n[3:]}_ORM.png',optimize=True);Image.fromarray(q8((N+1)/2,2)).save(OUT/f'T_{n[3:]}_N.png',optimize=True);print(n,'texture',T,'px/cm',round(ppm/100,2))
if __name__=='__main__':make(pathlib.Path(sys.argv[1]))
