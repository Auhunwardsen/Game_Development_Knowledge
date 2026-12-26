import numpy as np
from PIL import Image
e=Image.open('explosion.png');bg=Image.new('RGBA',e.size,(70,90,110,255));bg.alpha_composite(e)
bg.convert('RGB').resize((1152,1152)).save('_p1.png')
a=np.asarray(e).astype(float);F=a.reshape(8,96,8,96,4).transpose(0,2,1,3,4).reshape(64,96,96,4)
bd=max(F[:,0,:,3].max(),F[:,-1,:,3].max(),F[:,:,0,3].max(),F[:,:,-1,3].max());print('border alpha',bd)
A=F[...,3]/255;yy,xx=np.mgrid[:96,:96]
for i in range(64):
    s=A[i].sum()+1e-9;lum=(F[i,...,:3]@[.21,.72,.07]*A[i]).sum()/s;m=A[i]>.1
    print(i,'cov',round(m.mean(),3),'a',round(s/9216,3),'lum',int(lum),'r',[int((F[i,...,k]*A[i]).sum()/s) for k in(0,2)],'d',round(abs(A[i]-A[i-1]).mean(),3),end=' | ' if i%3<2 else '\n')
t=Image.open('telegraph.png');b=Image.new('RGBA',(512,512),(60,70,50,255));b.paste((205,200,185,255),(0,256,512,512));b.alpha_composite(t);b.alpha_composite(t,(0,256))
m=Image.open('material.png');o=Image.new('RGB',(1024,1040));o.paste(b.convert('RGB'));o.paste(m,(0,520))
o.paste(m.crop((0,0,256,256)).resize((512,512)),(512,0));o.paste(m.crop((256,0,512,256)),(0,780));o.save('_p2.png')
T=np.asarray(t)[...,3]>127
for k in(0,1):
    q=T[:,k*256:k*256+256];w=np.where(q.any(0))[0];print('\nradius m',np.sqrt(q.sum()/np.pi)/25.6,(w[-1]-w[0]+1)/51.2)
M=np.asarray(m)[:,:,:].astype(float)
for k in range(4):
    p=M[:,k*256:k*256+256];print('seam',abs(p[:,0]-p[:,-1]).mean(),'inner',abs(np.diff(p,axis=1)).mean(),'vs',abs(p[0]-p[-1]).mean(),abs(np.diff(p,axis=0)).mean())
