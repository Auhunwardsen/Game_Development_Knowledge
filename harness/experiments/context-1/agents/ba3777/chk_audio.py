from audio import *
db=lambda x:10*np.log10((x**2).mean()+1e-15)
x=wavfile.read('impact.wav')[1]/32768.
print('IMPACT',len(x)/SR,'tp',tp(x),'pk ms',np.abs(x).argmax()/48,'dc',x.mean(),'end',np.abs(x[-480:]).max(),'first',x[0])
P=np.abs(np.fft.rfft(x,1<<20))**2;f=np.fft.rfftfreq(1<<20,1/SR);print('peak hz',f[P.argmax()],'centroid',(P*f).sum()/P.sum(),'>500 frac',P[f>500].sum()/P.sum(),'>2k',P[f>2000].sum()/P.sum())
y=x[:960];Q=np.abs(np.fft.rfft(y,8192))**2;q=np.fft.rfftfreq(8192,1/SR);print('attack centroid',(Q*q).sum()/Q.sum())
for nm,z in(('full',x),('body',bp(x,80,150))):
    e=np.sqrt(uniform_filter1d(z**2,960));a,b=int(.05*SR),int(.45*SR);print(nm,'tau',-1/np.polyfit(np.arange(a,b)/SR,np.log(e[a:b]),1)[0])
E_=np.cumsum(x[::-1]**2)[::-1];d=10*np.log10(E_/E_[0]);print('t -20/-60dB',[(d>-k).sum()/SR for k in(20,60)])
x=wavfile.read('footsteps.wav')[1]/32768.;k=x.reshape(-1,24000)
print('STEPS',k.shape,'tp',tp(x),'dc',x.mean());print('rms',[round(db(i),1) for i in k],'pk',[round(20*np.log10(abs(i).max()),1) for i in k],'end',[abs(i[-480:]).max() for i in k],'on ms',[int(np.argmax(abs(i)>.1*abs(i).max())/48) for i in k])
from scipy.signal import stft
def sims(a,b):
    c=np.fft.irfft(np.fft.rfft(a,48000)*np.conj(np.fft.rfft(b,48000)));w=abs(c).max()/np.sqrt((a@a)*(b@b))
    ea,eb=[np.sqrt(uniform_filter1d(z**2,480).clip(0))[::48] for z in(a,b)];e=np.corrcoef(ea,eb)[0,1]
    A,B=[abs(stft(z,SR,nperseg=1024)[2]) for z in(a,b)];s=np.corrcoef(A.ravel(),B.ravel())[0,1]
    l=np.corrcoef(np.log(A+1e-4).ravel(),np.log(B+1e-4).ravel())[0,1]
    m=np.corrcoef(A.mean(1),B.mean(1))[0,1];return w,e,s,l,m
import itertools
R=np.array([sims(k[i],k[j]) for i,j in itertools.combinations(range(6),2)]);print('sim max wave/env/spec/logspec/meanspec',R.max(0).round(2));print(R.round(2))
print('centroids',[int((abs(np.fft.rfft(i))**2*np.fft.rfftfreq(24000,1/SR)).sum()/(abs(np.fft.rfft(i))**2).sum()) for i in k])
sr,x=wavfile.read('mix.wav');x=x/32768.;m=x.sum(1);t=np.arange(len(m))/SR
print('MIX',x.shape,sr,'LUFS',lufs(m),'tp',tp(m),'dc',m.mean())
S=lambda c,a,b:db(kw(c)[int(a*SR):int(b*SR)])
for a,b in((1.249,4.249),(6.249,9.249)):print('speech',S(x[:,0],a,b),'music in',S(x[:,1],a,b),'out',S(x[:,1],b+.5,b+1.0),'fx',S(x[:,2],a,b))
print('speech outside',db(x[(t<1.248)|(t>9.25),0]),'music 0.2-0.9',S(x[:,1],.2,.9))
for w in(.05,.1,.2,.4):print(w,'events mix',[round(S(m,a,a+w),1) for a in(4.949,5.649,10.049,10.749)],'music',[round(S(x[:,1],a,a+w),1) for a in(4.949,5.649,10.049,10.749)],'fx',[round(S(x[:,2],a,a+w),1) for a in(4.949,5.649,10.049,10.749)])
print('peaks',[round(20*np.log10(abs(m[int(a*SR):int((a+.1)*SR)]).max()),1) for a in(4.949,5.649,10.049,10.749)])
