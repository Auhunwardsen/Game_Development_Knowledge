import numpy as np
from PIL import Image
e=np.array(Image.open('explosion.png'))/255.;print(e.shape)
c=e.reshape(8,96,8,96,4).swapaxes(1,2).reshape(64,96,96,4);a=c[...,3];l=(c[...,:3]@[.2126,.7152,.0722]*a).mean((1,2))
bb=[(np.ptp(np.where(z>.05)[0])+1,np.ptp(np.where(z>.05)[1])+1) if (z>.05).any() else 0 for z in a]
print('alpha mean',a.mean((1,2)).round(3));print('lum',l.round(3),'peak',l.argmax());print('bbox',bb)
print('edge max alpha 1px/3px',max(a[:,0].max(),a[:,-1].max(),a[:,:,0].max(),a[:,:,-1].max()),max(a[:,:3].max(),a[:,-3:].max(),a[:,:,:3].max(),a[:,:,-3:].max()),'max a',a.max((1,2)).round(2))
def on(im,bg):return Image.fromarray(np.uint8((im[...,:3]*im[...,3:]+np.array(bg)*(1-im[...,3:]))*255))
on(e,(.25,.3,.38)).resize((1152,1152)).save('_e.png')
t=np.array(Image.open('telegraph.png'))/255.;y=np.linspace(0,1,256)[:,None,None]
W=Image.new('RGB',(1024,1024))
for i,b in enumerate([(.12,.13,.1),(.8,.78,.7)]):W.paste(on(t,b).resize((1024,512)),(0,512*i))
W.save('_t.png')
g=np.arange(256)-127.5;X,Y=np.meshgrid(g,g);R=np.hypot(X,Y)
for i,r in((0,2.631),(1,3.551)):
    A=t[:,i*256:(i+1)*256,3];th=np.arctan2(Y,X);k=[R[(A>.5)&(abs(th-q)<.03)].max(initial=0)/25.6 for q in np.linspace(-3,3,24)];print('edge m',np.round(k,2),'extent',R[A>.5].max()/25.6,'area r',np.sqrt((A>.5).sum()/np.pi)/25.6,'lum',((t[:,i*256:(i+1)*256,:3]**2.2@[.2126,.7152,.0722])*A).sum()/A.sum())
m=np.array(Image.open('material.png'))/255.;b,n,o,h=[m[:,i*256:(i+1)*256] for i in range(4)];h=h[...,0]
print('mat',m.shape,'metal frac',(o[...,2]>.5).mean(),'mid',((o[...,2]>.1)&(o[...,2]<.9)).mean(),'paint med',np.median(b[o[...,2]<.02],0),'metal med',np.median(b[o[...,2]>.98],0),'rough',np.percentile(o[...,1],[1,50,99]),'ao',np.percentile(o[...,0],[0,5,50]))
N=n*2-1;L=np.linalg.norm(N,axis=2);print('len',L.min(),L.max(),'minz',N[...,2].min())
dx=(np.roll(h,-1,1)-np.roll(h,1,1))*3.2;dr=(np.roll(h,-1,0)-np.roll(h,1,0))*3.2;q=np.dstack([-dx,dr,dx*0+1]);q/=np.linalg.norm(q,axis=2,keepdims=True)
an=np.degrees(np.arccos(np.clip((q*N).sum(2)/L,-1,1)));print('normal err deg mean/max',an.mean(),an.max(),'tilt mean',np.degrees(np.arccos(N[...,2]/L)).mean())
for nm,p in zip('bnoh',(b,n,o,h[...,None])):print(nm,'seam/inner',abs(p[:,0]-p[:,-1]).mean()/abs(np.diff(p,axis=1)).mean(),abs(p[0]-p[-1]).mean()/abs(np.diff(p,axis=0)).mean())
Lg=np.array([-.5,.5,.7]);Lg/=np.linalg.norm(Lg);lit=b**2.2*np.clip(N@Lg,0,1)[...,None]*1.4;lit=np.clip(lit,0,1)**(1/2.2)
V=np.vstack([m,np.hstack([b,b,lit,lit]),np.hstack([b,b,lit,lit])]);Image.fromarray(np.uint8(V*255)).save('_m.png')
