import numpy as np
from scipy.io import wavfile
from audio import lufs,tp,bp
d=lambda v:round(float(20*np.log10(v+1e-12)),1)
rms=lambda x:np.sqrt(np.mean(x**2))
_,x=wavfile.read('impact.wav');x=x/32768;print('impact',x.shape,'pk ms',np.abs(x).argmax()/48,'tp',tp(x),'dc',x.mean())
S=np.abs(np.fft.rfft(x,480000))**2;f=np.fft.rfftfreq(480000,1/48000);print('peakHz',f[S.argmax()],'centroid',(S*f).sum()/S.sum(),'frac>300',S[f>300].sum()/S.sum(),'>500',S[f>500].sum()/S.sum(),'>2k',S[f>2000].sum()/S.sum())
from scipy.signal import hilbert,butter,sosfiltfilt
for y,l in((x,'full'),(sosfiltfilt(butter(2,[50,120],'band',fs=48000,output='sos'),x),'low')):
    e=np.abs(hilbert(y));T=np.arange(len(x))/48000
    for a,b in((.02,.15),(.05,.25)):
        k=(T>a)&(T<b);print(l,'tau',-1/np.polyfit(T[k],np.log(e[k]+1e-9),1)[0])
print('rms by 50ms',[d(rms(x[i*2400:i*2400+2400])) for i in range(28)])
p=bp(x,500,None,4);print('phone peak',d(np.abs(p).max()),'rms20',d(rms(p[:960])))
_,x=wavfile.read('footsteps.wav');x=x/32768;print('steps',x.shape,'tp',tp(x));k=x.reshape(-1,24000)
print('rms',[d(rms(a)) for a in k],'pk',[d(abs(a).max()) for a in k],'pkms',[int(abs(a).argmax()/48) for a in k],'dc',k.mean(1).round(5),'endmax',abs(k[:,-960:]).max())
def cc(a,b):
    a=a-a.mean();b=b-b.mean();c=np.fft.irfft(np.fft.rfft(a,65536)*np.conj(np.fft.rfft(b,65536)));return c.max()/np.sqrt((a@a)*(b@b))
env=lambda a:np.abs(a).reshape(-1,240).mean(1)
def ls(a):
    s=np.abs(np.fft.rfft(a))**2;f=np.fft.rfftfreq(24000,1/48000);e=np.geomspace(60,12000,25);return np.log([s[(f>=p)&(f<q)].mean() for p,q in zip(e,e[1:])])
for n,F in(('wave',cc),('env',lambda a,b:np.corrcoef(env(a),env(b))[0,1]),('spec',lambda a,b:np.corrcoef(ls(a),ls(b))[0,1])):
    v=[F(k[i],k[j]) for i in range(6) for j in range(i)];print(n,min(v),max(v))
print('centroids',[int((np.abs(np.fft.rfft(a))**2*np.fft.rfftfreq(24000,1/48000)).sum()/(np.abs(np.fft.rfft(a))**2).sum()) for a in k])
_,x=wavfile.read('mix.wav');x=x/32768;s=x.sum(1);print('mix',x.shape,'lufs',lufs(s),'tp',tp(s))
W=lambda c,a,b:d(rms(c[int(a*48000):int(b*48000)]))
for a,b in((0.1,1.2),(1.4,4.3),(4.9,6.2),(6.4,9.3),(9.9,11.8)):print(a,b,'sp,mu,fx',[W(x[:,c],a,b) for c in range(3)])
for a in(5.069,5.769,10.169,10.869):print('ev',a,'fx rms',W(x[:,2],a,a+.2),'mix rms',W(s,a,a+.2),'mix pk',d(abs(s[int(a*48000):int((a+.2)*48000)]).max()),'mu',W(x[:,1],a,a+.2))
wavfile.write('_sum.wav',48000,(s*32767).astype(np.int16))
