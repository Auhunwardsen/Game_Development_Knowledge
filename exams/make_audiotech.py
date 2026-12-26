"""Build a one-shot effect and a stereo loop from a random brief, plus one broken twin per check. Usage: make_audiotech.py OUT SEED"""
import json,pathlib,sys,wave
import numpy as np
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
def write(p,x,sr,bits):
 x=np.atleast_2d(x.T).T;n=2**(bits-1);q=np.clip(np.round(x*n),-n,n-1).astype('<i4');raw=q.astype('<i2').tobytes() if bits==16 else q.reshape(-1,1).view(np.uint8)[:,:3].tobytes()
 with wave.open(str(p),'wb') as w:w.setnchannels(x.shape[1]);w.setsampwidth(bits//8);w.setframerate(sr);w.writeframes(raw)
def sfx(r,b,F=None):
 """A struck-object sound: two decaying tones and a noise burst, ending in silence."""
 from grade_audiotech import lufs
 sr=b['sample_rate'];T=r.uniform(.7,1.1);t=np.arange(int(T*sr))/sr;f=r.uniform(220,600);k=np.convolve(r.standard_normal(len(t)),np.ones(6)/6,'same')
 x=(np.sin(2*np.pi*f*t)+.5*np.sin(2*np.pi*f*r.uniform(2.1,2.9)*t))*np.exp(-t*r.uniform(2.5,4))+.45*k*np.exp(-t*20);x*=np.clip(t/.002,0,1)*np.clip((T-t)/.08,0,1)**2;x-=x.mean()*np.clip((T-t)/.08,0,1)*np.clip(t/.002,0,1)
 x*=10**((b['target_lufs']-lufs(x,sr))/20)
 if F=='too_quiet':x*=10**(-8/20)
 if F=='dc_offset':x=x+.03*np.clip((T-t)/.08,0,1)
 if F=='intersample_over':i=int(.3*sr);x[i:i+400]=.92*np.sign(np.sin(np.pi/2*np.arange(400)+np.pi/4))
 if F=='silence_before_the_sound':x=np.r_[np.zeros(int(.2*sr)),x]
 if F=='clipped_then_turned_down':m=np.percentile(abs(x),67);x=np.clip(x,-m,m)+r.uniform(-.0005,.0005,len(x));x*=10**((b['target_lufs']-lufs(x,sr))/20)
 if F=='dead_tail_left_on':x=np.r_[x,np.zeros(sr)]
 return x
def loop(r,b,F=None):
 """A stereo pad that repeats exactly: whole cycles per loop and noise made periodic in the frequency domain."""
 sr,T=b['sample_rate'],b['seconds'];n=sr*T;t=np.arange(n)/sr;f=np.fft.rfftfreq(n,1/sr)
 def noise():
  s=np.exp(2j*np.pi*r.uniform(0,1,len(f)))*((f>80)&(f<1500))/np.sqrt(np.maximum(f,80));y=np.fft.irfft(s,n);return y/np.abs(y).max()
 pad=sum(a*np.sin(2*np.pi*round(h*T)/T*t+r.uniform(0,6.28)) for h,a in ((r.uniform(100,160),.2),(r.uniform(200,330),.12),(r.uniform(400,500),.06)))
 x=np.stack([pad+.08*noise(),pad+.08*noise()],1)
 from grade_audiotech import lufs
 x*=10**((b['target_lufs']-lufs(x,sr))/20)
 if F=='too_loud':x*=10**(4/20)
 if F=='dc_offset':x=x+.03
 if F=='clipped':m=np.percentile(abs(x),67);x=np.clip(x,-m,m);x*=10**((b['target_lufs']-lufs(x,sr))/20)
 if F=='cut_mid_cycle':x=x+.15*np.cos(2*np.pi*(round(110*T)+.5)/T*t)[:,None]
 if F=='two_ms_cut_at_the_seam':x=x[:-int(.002*sr)]
 if F=='one_side_inverted':x[:,1]*=-1
 return x
def main(O,seed):
 import grade_audiotech as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,21])
 B=dict(sfx=dict(target_lufs=round(float(r.uniform(-24,-20)),1),sample_rate=int(r.choice([44100,48000])),bits=int(r.choice([16,24]))),loop=dict(target_lufs=round(float(r.uniform(-26,-21)),1),sample_rate=48000,seconds=int(r.integers(2,5)),bits=16))
 (O/'audiotech.json').write_text(json.dumps(B,indent=1))
 for k,f in dict(sfx=sfx,loop=loop).items():
  for F in (None,*G.FAULTS[k]):
   b=B[k];x=f(np.random.default_rng([seed,22]),b,F);sr=b['sample_rate']
   if F=='wrong_sample_rate' and k=='loop':sr=8000;x=x[::6]
   elif F=='wrong_sample_rate':sr=32000;x=np.interp(np.arange(int(len(x)*sr/b['sample_rate']))/sr,np.arange(len(x))/b['sample_rate'],x)
   write(O/(k+('--'+F if F else '')+'.wav'),x,sr,b['bits'])
if __name__=='__main__':main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
