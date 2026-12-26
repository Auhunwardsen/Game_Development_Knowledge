import numpy as np
from PIL import Image
e=np.asarray(Image.open('explosion.png')).astype(float);F=e.reshape(8,96,8,96,4).swapaxes(1,2).reshape(64,96,96,4)
A=F[...,3];lum=((F[...,:3]@[.2126,.7152,.0722])*A/255).mean((1,2))
print('lum',lum.round(1));print('alpha',A.mean((1,2)).round(0))
print('border max',max(A[:,0].max(),A[:,-1].max(),A[:,:,0].max(),A[:,:,-1].max()))
def ext(a):
    y,x=np.nonzero(a>12); return tuple(map(int,(x.min(),x.max(),y.min(),y.max()))) if len(x) else None
print('ext',[ext(a) for a in A[::4]],'all',ext(A.max(0)))
print('ups after peak',np.maximum(np.diff(lum)[lum.argmax():],0).max(),lum.argmax())
P=F[...,:3]*A[...,None]/255;print('step diff',np.abs(np.diff(P,axis=0)).mean((1,2,3)).round(1))
t=np.asarray(Image.open('telegraph.png')).astype(float)
for c,R in((0,2.383),(256,3.912)):
    a=t[:,c:c+256,3];y,x=np.nonzero(a>=128);rr=np.hypot(x-127.5,y-127.5)*10/256;print('tele r',rr.max()+.02,'bbox',x.min(),x.max(),y.min(),y.max(),'area r',np.sqrt((a>127).sum()/np.pi)*10/256,'want',R)
m=np.asarray(Image.open('material.png')).astype(float)/255;b,n,o,h=np.split(m,4,1);h=h[...,0]
v=n*2-1;L=np.linalg.norm(v,axis=2);print('mat',m.shape,'len',L.min(),L.max(),'meanN',v.mean((0,1)),'minz',v[...,2].min(),'tilt',np.degrees(np.arccos(v[...,2].clip(-1,1))).mean())
gx=(np.roll(h,-1,1)-np.roll(h,1,1))/2;gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2
print('corr',np.corrcoef(-gx.ravel(),(v[...,0]/v[...,2]).ravel())[0,1],np.corrcoef(gy.ravel(),(v[...,1]/v[...,2]).ravel())[0,1],'slope',np.polyfit(gy.ravel()*256,(v[...,1]/v[...,2]).ravel(),1)[0])
M=o[...,2];p=M<.1;q=M>.9
print('metal',q.mean(),'mid',1-p.mean()-q.mean(),'paint med',np.median(b[p],0),b[p].mean(0),'met',np.median(b[q],0),'rough',o[p][:,1].mean(),o[q][:,1].mean(),'h',h[p].mean(),h[q].mean(),'ao',o[...,0].min(),o[...,0].mean())
for nm,q in zip('bnoh',(b,n,o,h[...,None])):print(nm,'seam',np.abs(q[:,0]-q[:,-1]).mean()/np.abs(np.diff(q,axis=1)).mean(),np.abs(q[0]-q[-1]).mean()/np.abs(np.diff(q,axis=0)).mean())
bg=Image.new('RGBA',(768,768),(70,90,120,255));bg.alpha_composite(Image.open('explosion.png'));bg.resize((1152,1152)).save('_e.png')
w=Image.new('RGBA',(1024,1040),(60,70,50,255));w.paste((205,200,190,255),(512,0,1024,256));T=Image.open('telegraph.png').convert('RGBA');w.alpha_composite(T,(0,0));w.alpha_composite(T,(512,0));w.paste(Image.open('material.png'),(0,264))
z=Image.open('material.png').crop((0,0,256,256));[w.paste(z,(i*256,528+j*256)) for i in range(4) for j in (0,1)]
w.save('_m.png')
