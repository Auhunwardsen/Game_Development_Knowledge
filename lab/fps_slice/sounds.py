"""Six layered sound effects, made from scratch. 48 kHz, 16 bit, mono, so an engine can place them in space. sounds.py OUT"""
import pathlib,subprocess,sys,wave,re,shutil
import numpy as np
from scipy.signal import butter,sosfilt,sosfiltfilt,resample_poly
SR=48000;R=np.random.default_rng(11);t_=lambda s:np.arange(int(round(s*SR)))/SR;noise=lambda n:R.normal(size=n)
def band(x,a,b=None,o=2):return sosfilt(butter(o,[a,b] if a and b else (a or b),'bandpass' if a and b else ('highpass' if a else 'lowpass'),fs=SR,output='sos'),x)
def at(out,x,s):i=int(s*SR);n=min(len(x),len(out)-i);out[i:i+n]+=x[:n];return out
def modes(s,F,D,A):t=t_(s);return sum(a*np.exp(-t/d)*np.sin(2*np.pi*f*t+p) for f,d,a,p in zip(F,D,A,R.uniform(0,6,len(F))))
tp=lambda x:float(np.abs(resample_poly(np.r_[np.zeros(64),x,np.zeros(64)],8,1)).max())
def finish(x,peak=-1.5,fade=.02,attack=.0004):
 x=band(x,25);n=int(fade*SR);x[-n:]*=np.cos(np.linspace(0,np.pi/2,n))**2;m=int(attack*SR);x[:m]*=np.linspace(0,1,m);w=np.hanning(len(x));x=x-w*x.sum()/w.sum();return x*10**(peak/20)/tp(x)
def shot():
 t=t_(.4);n=len(t);crack=band(noise(n),900,9000)*np.exp(-t/.006)*1.5;blast=band(noise(n),120,1800)*np.exp(-t/.028)*1.6;f=55+130*np.exp(-t/.018);thump=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.045)*1.5;x=np.tanh(1.5*(crack+blast+thump));at(x,modes(.12,[1850,2710,3920,5230],[.012,.010,.008,.006],[.5,.4,.3,.2])*.28,.055);at(x,modes(.10,[1400,2300,3600],[.012,.01,.007],[.5,.4,.3])*.22,.088);return finish(x+band(noise(n),300,2500)*np.exp(-t/.09)*.09,fade=.06)
def click():
 x=np.zeros(int(.25*SR));k=lambda a:band(noise(int(.03*SR)),1800,11000)*np.exp(-t_(.03)/.0022)*a;at(x,k(.6),.004);at(x,modes(.10,[950,2140,3480],[.016,.011,.007],[.5,.35,.2])*.5,.005);at(x,k(1.),.072);at(x,modes(.16,[620,1580,2890,4720],[.028,.018,.011,.007],[.8,.5,.4,.25]),.073);at(x,modes(.08,[210],[.018],[.7]),.073);return finish(x,-3,.05)
def pin():
 t=t_(.3);n=len(t);x=band(noise(n),2500,9000)*np.clip(t/.05,0,1)*np.exp(-np.maximum(t-.07,0)/.018)*(.6+.4*np.sign(np.sin(2*np.pi*170*t)))*.35;at(x,modes(.21,[2380,3710,5120,6840,8930],[.075,.06,.045,.03,.02],[.6,.5,.4,.25,.15]),.085);at(x,modes(.12,[3050,4480,7300],[.03,.022,.014],[.4,.3,.2])*.5,.165);return finish(x,-3,.06)
def explode():
 t=t_(1.5);n=len(t);f=28+62*np.exp(-t/.09);sub=np.sin(2*np.pi*np.cumsum(f)/SR)*np.exp(-t/.34)*1.7;b=band(noise(n),None,420)*np.exp(-t/.22)*6;m=band(noise(n),300,2600)*np.exp(-t/.10)*1.5;cr=band(noise(n),1500,12000)*np.exp(-t/.012)*1.6;x=np.tanh(1.3*(sub+b+m+cr));tail=band(noise(n),90,900)*np.exp(-t/.45)*.5*np.clip(t/.08,0,1)
 for _ in range(70):
  s=.10+1.15*R.random()**1.4;at(x,modes(.05,[R.uniform(700,5200)],[R.uniform(.003,.012)],[1])*R.uniform(.03,.15)*np.exp(-s/.8),s)
 return finish(x+tail,-1.5,.45)
def circ(n,lo,hi):F=np.fft.rfft(noise(n));f=np.fft.rfftfreq(n,1/SR);F*=1/np.sqrt(1+(lo/np.maximum(f,1e-3))**6)/np.sqrt(1+(f/hi)**6);x=np.fft.irfft(F,n);return x/x.std() # filtered in a circle, so end and start fit
def engine():
 n=4*SR;x=np.zeros(n);fire=160;cyl=1+.16*R.normal(size=8);jit=R.normal(0,.0006,8);w=lambda s,at_:np.add.at(x,(int(at_*SR)+np.arange(len(s)))%n,s) # V8 at 600 rpm: 160 firings in 4 s, 20 whole engine cycles
 for k in range(fire):
  a=cyl[k%8];s=k*4/fire+jit[k%8];w(modes(.11,[58,92,137],[.030,.022,.014],[1.,.6,.35])*a,s);c=band(noise(int(.02*SR)),1400,5200)*np.exp(-t_(.02)/.0035)*.16*a;w(c,s+.002)
 t=t_(4);x+=.10*circ(n,60,500)+.022*circ(n,800,5000)+sum(a*np.sin(2*np.pi*k/4*t+p) for k,a,p in ((80,.18,0),(160,.16,1),(320,.07,2),(1480,.012,0),(2220,.008,1)));x=np.tanh(1.9*x/np.abs(x).max());return x-x.mean() # rounded peaks leave room under -1 dBTP at -18 LUFS
def lufs(p,loops=0):o=subprocess.run([FF,'-hide_banner','-nostats','-stream_loop',str(loops),'-i',str(p),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr;return float(re.findall(r'I:\s+(-?[\d.]+) LUFS',o)[-1])
def save(p,x):
 with wave.open(str(p),'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(SR);w.writeframes(np.round(np.clip(x,-1,1)*32767).astype('<i2').tobytes())
def make(OUT):
 global FF
 FF=shutil.which('ffmpeg')
 for n,f in dict(SFX_Rifle_Shot_Dry=shot,SFX_Rifle_Mag_Click=click,SFX_Grenade_PinPull=pin,SFX_Grenade_Explode=explode).items():x=f();save(OUT/f'{n}.wav',x);print(n,len(x)/SR,'s peak',round(20*np.log10(tp(x)),2),'dc',f'{x.mean():.1e}')
 x=engine();p=OUT/'SFX_Truck_Engine_Idle_Loop.wav';x*=.2/np.abs(x).max()
 for _ in range(3):save(p,x);x*=10**((-18-lufs(p,3))/20)
 save(p,x);subprocess.run([FF,'-v','error','-y','-i',str(p),'-c:a','libvorbis','-q:a','6',str(p.with_suffix('.ogg'))],check=True);print('engine',len(x)/SR,'s',lufs(p,3),'LUFS, peak',round(20*np.log10(tp(np.tile(x,2))),2))
if __name__=='__main__':make(pathlib.Path(sys.argv[1]))
