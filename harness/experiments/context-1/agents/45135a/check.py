import numpy as np
from scipy.io import wavfile
from PIL import Image
sr,x=wavfile.read('impact.wav');x=x/32768.;print(len(x)/sr,'dc',x.mean(),'pk@ms',abs(x).argmax()/48,'tail',abs(x[-480:]).max(),x[0],x[-1])
N=2**19;f=np.fft.rfftfreq(N,1/sr);print('pitch',f[abs(np.fft.rfft(x,N)).argmax()],'late',f[abs(np.fft.rfft(x[2400:],N)).argmax()])
e=np.array([np.sqrt((x[i:i+1208]**2).mean()) for i in range(480,20000,240)]);t=np.arange(len(e))*.005
for db in(20,30,40):
    m=20*np.log10(e/e[0])>-db;print('tau',db,-1/np.polyfit(t[m],np.log(e[m]),1)[0])
sr,s=wavfile.read('footsteps.wav');s=s.reshape(6,-1)/32768.
print('steps rms',(20*np.log10(s.std(1))).round(2),'pk',abs(s).max(1),'end',abs(s[:,-200:]).max())
g=np.fft.rfftfreq(24000,1/48000)
for a in s:
    p=np.array([(abs(np.fft.rfft(a))**2)[(g>=lo)&(g<2*lo)].sum() for lo in(60,120,250,500,1000,2000,4000,8000)]);print((10*np.log10(p/p.sum())).round(1))
print('xcorr',max(abs(np.fft.irfft(np.fft.rfft(s[i],48000)*np.conj(np.fft.rfft(s[j],48000)))).max()/np.linalg.norm(s[i])/np.linalg.norm(s[j]) for i in range(6) for j in range(i)))
sr,m=wavfile.read('mix.wav');print(m.shape,m.dtype,np.where(m[:,0])[0][[0,-1]]/sr)
im=np.array(Image.open('explosion.png'));a=im[...,3];print(im.shape,'cell edge alpha',max(a[::96].max(),a[95::96].max(),a[:,::96].max(),a[:,95::96].max()))
mm=np.array(Image.open('material.png')).astype(float);print(mm.shape)
for k in range(4):
    p=mm[:,k*256:k*256+256];print(k,'seam',abs(p[:,0]-p[:,-1]).mean(),abs(p[0]-p[-1]).mean(),'inner',abs(np.diff(p,axis=1)).mean(),abs(np.diff(p,axis=0)).mean(),'range',p.min(),p.max())
h=mm[:,768:,0]/255;nn=mm[:,256:512]/255*2-1;s=.021*256
gx=-(np.roll(h,-1,1)-np.roll(h,1,1))/2*s;gy=(np.roll(h,-1,0)-np.roll(h,1,0))/2*s
for q,c in((gx,0),(gy,1)):
    v=(nn[...,c]/nn[...,2]).ravel();print('normal/height corr',np.corrcoef(q.ravel(),v)[0,1],'slope',np.polyfit(q.ravel(),v,1)[0])
