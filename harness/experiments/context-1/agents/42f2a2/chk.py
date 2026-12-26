from audio import *
from scipy.signal import welch
db=lambda x:round(10*np.log10(np.mean(x**2)+1e-15),1)
_,x=wavfile.read('impact.wav');x=x/32768;print(len(x)/SR,'tp',tp(x),'dc',x.mean(),'end',db(x[-480:]),'pk@',abs(x).argmax()/48)
F=abs(np.fft.rfft(x,1<<20));print('f',F.argmax()*SR/(1<<20))
e=np.array([db(x[i:i+2400]) for i in range(0,60000,2400)]);print(e);p=np.polyfit(np.arange(4,20)*.05,e[4:20],1)[0];print('tau',-8.686/p)
_,x=wavfile.read('footsteps.wav');x=x/32768;print(len(x)/SR,'tp',tp(x));X=x.reshape(6,-1)
for y in X:
    f,P=welch(y,SR,nperseg=2048);print(db(y),abs(y).max().round(2),'cent',round((f*P).sum()/P.sum()),'end',db(y[-480:]),y[-1])
n=[np.fft.rfft(y/np.linalg.norm(y),48000) for y in X];print('maxcorr',max(abs(np.fft.irfft(n[i]*n[j].conj())).max() for i in range(6) for j in range(i)))
_,M=wavfile.read('mix.wav');M=M/32768;m=M.sum(1);print(M.shape,'L',lufs(m),'tp',tp(m),[tp(M[:,i]) for i in range(3)],'speechL',lufs(M[:,0]))
for i in range(0,48): print(i/4,[db(M[i*12000:(i+1)*12000,c]) for c in range(3)],end=' | ' if i%4<3 else '\n')
for a in(5.033,5.733,10.133,10.833):
    k=round(a*SR);print(a,db(M[k:k+4800,2]),db(M[k:k+4800,1]))
