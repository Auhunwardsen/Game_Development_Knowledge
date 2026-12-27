"""Synthesize the audio exam and its broken twins. All sound is generated here from math, nothing is sampled. Usage: make_audio.py OUT SEED"""
import json,os,pathlib,sys
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter,resample_poly,sosfilt
from scipy.ndimage import minimum_filter1d
SR=48000
OFF=lambda lesson:lesson in os.environ.get('DROP_LESSON','').split(',')
def filt(x,f,kind,o=2):return sosfilt(butter(o,f,kind,fs=SR,output='sos'),x)
def env(n,a,d):t=np.arange(n)/SR;return np.minimum(1,t/a)*np.exp(-np.maximum(0,t-a)/d)
def save(p,x):wavfile.write(p,SR,np.round(np.clip(np.asarray(x),-1,1)*32767).astype(np.int16))
def fade(x,a=.002,b=.02):x=x.copy();i,j=int(a*SR),int(b*SR);x[:i]*=np.linspace(0,1,i);x[-j:]*=np.linspace(1,0,j);return x
def impact(r,b,F=None):
 n=int(1.4*SR);t=np.arange(n)/SR;f=b['pitch_hz'];click=filt(r.normal(size=n),1500,'highpass')*env(n,.0005,.006 if OFF('bright-attack') else .012);body=np.sin(2*np.pi*(f*t+f*.6*.03*(1-np.exp(-t/.03))))*env(n,.002,b['decay_s'])
 ring=sum(np.sin(2*np.pi*f*k*t)*env(n,.001,b['decay_s']/k)/k for k in (3.7,6.3,9.1))*.5;tail=filt(r.normal(size=n),[200,5000],'bandpass')*env(n,.02,.28)*.12;c=click/abs(click).max();x=(.8 if OFF('bright-attack') else 1.1)*c+.7*body+.35*ring+tail
 q=np.fft.rfftfreq(n,1/SR)>1000;hi=lambda y:(lambda p:p[q].sum()/p.sum())(abs(np.fft.rfft(y))**2)
 if not OFF('check-low-long-thumps'):
  for _ in range(40): # long, low bodies need a louder click to be heard on a phone
   if hi(x)>.05:break
   x=x+.05*c
 if F=='bass_only':x=filt(x,150,'lowpass',4)
 if F=='slow_attack':x=x*np.minimum(1,t/.08)
 x=fade(x/abs(x).max()*.8)
 if F=='tail_cut':x=x[:int(.25*SR)]
 if F=='clipped':x=np.clip(x*4,-1,1)
 if F=='dc_offset':x=x+.08
 return x
def same(a,b):
 n=len(b);a=np.pad(a,(0,n-len(a)));c=np.fft.irfft(np.fft.rfft(a,2*n)*np.conj(np.fft.rfft(b,2*n)));return abs(c).max()/np.sqrt((a**2).sum()*(b**2).sum())
def footsteps(r,b,F=None):
 L=int(.5*SR);out=[];one=None
 for i in range(b['takes']):
  if F=='same_take_repeated' and one is not None:x=one.copy()
  else:
   for _ in range(30): # record another take if this one sounds too much like an earlier one
    n=int(.35*SR);h=np.sin(2*np.pi*r.uniform(60,125)*np.arange(n)/SR)*env(n,.003,.03);g=filt(r.normal(size=n),[r.uniform(400,900),r.uniform(3000,7000)],'bandpass')*env(n,.002,r.uniform(.02,.05));k=int(r.uniform(.06,.11)*SR);toe=np.r_[np.zeros(k),g[:n-k]]*r.uniform(.3,.6);x=h+g/abs(g).max()+toe/abs(g).max();x=fade(x);x*=.4/abs(x).max() if OFF('match-hit-loudness') else .09/np.sqrt((x[:int(.15*SR)]**2).mean()) # match the hit itself, not the peak or the whole slot
    if OFF('compare-takes') or all(same(x,q)<.7 for q in out):break
  one=x
  if F=='one_take_louder' and i==2:x=x*2.2
  s=np.zeros(L);s[:len(x)]=x;out.append(s)
 return np.clip(np.concatenate(out),-.98,.98)
MAJ=[0,2,4,5,7,9,11]
def music(r,b,F=None):
 """Four stems: chords, bass, drums, melody with its echo. The motif returns moved up and with a changed rhythm."""
 beat=60/b['bpm'];N=int(round(b['bars']*4*beat*SR));S=np.zeros((4,N*2));hz=lambda d,o=0:b['root_hz']*2**((MAJ[d%7]+12*(d//7+o))/12)
 def put(k,at,x):i=int(round(at*SR));S[k,i:i+len(x)]+=x[:S.shape[1]-i]
 def tone(f,sec,a,d,h=(1,.4,.2)):n=int(sec*SR);t=np.arange(n)/SR;return fade(sum(w*np.sin(2*np.pi*f*(i+1)*t) for i,w in enumerate(h))*env(n,a,d),.002,.03)
 for bar in range(b['bars']):
  c=[0,5,3,4][bar%4];T=bar*4*beat
  for q in (0,2,4):put(0,T,.09*tone(hz(c+q),4*beat+1.2,.05,2.2))
  for k in range(4):put(1,T+k*beat,.2*tone(hz(c,-1),beat*.9,.005,.3))
  for k in range(4):n=int(.1*SR);put(2,T+k*beat,.35*np.sin(2*np.pi*60*np.arange(n)/SR)*env(n,.001,.05) if k%2==0 else .16*filt(r.normal(size=n),1800,'highpass')*env(n,.001,.03))
  m=[int(x)+(bar%4 if bar<4 else 0) for x in b['motif']];m=[(m[0]+m[1]-x) if F=='motif_is_lost' and bar==2 else x for x in m];R=[0,1,2,3] if bar%2==0 else [0,.5,1,2.5]
  for x,at,to in zip(m,R,R[1:]+[R[-1]+1.4]):
   f=hz(x,1)*(2**(1/12) if F=='wrong_notes' and bar%2 else 1)
   for e,w in ((0,1),(.75,.35),(1.5,.15)):put(3,T+(at+e)*beat,.16*w*tone(f,beat*(1.4 if e else min(1.4,to-at)),.004,.35)) # one voice: a note stops when the next begins, or it hides it
 if F=='drums_late':S[2]=np.roll(S[2],int(.045*SR))
 x=S[:,:N].copy()
 if F!='tail_cut_at_loop':x+=S[:,N:]
 if F=='length_off_the_beat':x=x[:,:N-int(.11*SR)]
 if F=='seam_clicks':x+=np.linspace(0,.12,x.shape[1])
 return x.T
def speech(r,sec,f0):
 """Speech-like buzz with syllables. A stand-in, not a voice of any person."""
 n=int(sec*SR);t=np.arange(n)/SR;ph=2*np.pi*np.cumsum(f0*(1+.08*np.sin(2*np.pi*.7*t)))/SR;x=sum(np.sin(k*ph)/k for k in range(1,25));y=sum(filt(x,[f*.85,f*1.15],'bandpass',1)*g for f,g in ((600,1),(1400,.7),(2600,.4)));return fade(y*(.35+.65*np.clip(np.sin(2*np.pi*3.6*t+.6),0,1)),.01,.04)
def rms(x):return np.sqrt((x**2).mean())
def mix(r,b,F=None):
 n=int(12*SR);t=np.arange(n)/SR;D=np.zeros(n);talk=np.zeros(n)
 for a,e in b['speech_s']:i,j=int(a*SR),int(e*SR);x=speech(r,e-a,120)[:j-i];D[i:i+len(x)]=x/rms(x)*.1;talk[i:j]=1
 M=sum(np.sin(2*np.pi*f*t+p)*(.6+.4*np.sin(2*np.pi*.5*t+p)) for f,p in ((220,0),(277,1),(330,2),(660,3),(1320,4)))+filt(r.normal(size=n),[300,3000],'bandpass');M=M/rms(M)*.075
 k=np.ones(n);
 if F!='music_covers_speech':s=np.convolve(np.r_[np.repeat(talk[0],4800),talk,np.repeat(talk[-1],4800)],np.ones(9600)/9600,'same')[4800:-4800];k=1-.75*np.minimum(1,s*2)
 M*=k;X=np.zeros(n)
 for a,g in b['events']:x=impact(r,dict(pitch_hz=90,decay_s=.12));i=int(a*SR);X[i:i+len(x)]+=(x*g*.55)[:n-i]
 if F=='dynamics_crushed':
  for a,g in b['events']:i=int(a*SR);X[i:i+SR//2]/=max(g,.01)/.6
 S=np.stack([D,M,X],1);y=S.sum(1);import grade_audio as G
 for _ in range(4):
  S*=10**((b['target_lufs']-G.loudness(S.sum(1))[0])/20)
  if OFF('limit-whole-mix'):pk=G.loudness(S.sum(1))[1];S[:,2]=np.clip(S[:,2],-1,1) if pk<=-1 else np.sign(S[:,2])*np.minimum(abs(S[:,2]),abs(S[:,2]).max()*10**(-pk/20-.09))
  elif F!='no_headroom':
   # limit the whole mix together: limiting only the effects flattened loud and quiet ones to the same level; peaks between the samples count too
   hot=abs(resample_poly(S.sum(1),4,1)).reshape(-1,4).max(1);need=np.minimum(1,.78/np.maximum(np.maximum(hot,np.roll(hot,1)),1e-6));w=480;low=minimum_filter1d(need,2*w);S*=np.convolve(np.pad(low,w,'edge'),np.ones(w)/w,'same')[w:-w,None]
 if F=='too_loud':S*=2
 return S
def spatial(r,b,F=None):
 """Channels: footstep and explosion heard from each distance, then a source crossing from left to right in stereo."""
 L=int(1.2*SR);rows=[]
 st=impact(r,dict(pitch_hz=220,decay_s=.03));ex=impact(r,dict(pitch_hz=60,decay_s=.4))
 for d in b['distances_m']:
  o=[]
  for x,(near,far) in ((st,(1,25)),(ex,(8,200)) if F!='same_curve_for_all' else (ex,(1,25))):
   g=np.clip(near/max(d,near),0,1)*np.clip(1-((d-near)/(far-near)),0,1)**.5 if d<far else 0;y=x*g
   if F!='no_air_loss':y=filt(y,min(20000,20000/(1+d/12)),'lowpass',1)
   z=np.zeros(L);z[:min(L,len(y))]=y[:L];o.append(z)
  rows.append(np.stack(o,1))
 A=np.concatenate(rows);n=len(A);p=np.linspace(0,1,n);x=filt(r.normal(size=n),[300,6000],'bandpass')*.15;l,q=(np.cos(p*np.pi/2),np.sin(p*np.pi/2)) if F!='quiet_in_the_middle' else ((1-p),p);return np.c_[A,x*l,x*q]
def voice(r,b,F=None):
 n=int(b['length_s']*SR);x=np.zeros(n)
 for i,(a,e,_) in enumerate(b['lines']):y=speech(r,e-a,115+i*12);k=int(a*SR);x[k:k+len(y)]=y/rms(y)*.09*(2.4 if F=='one_line_louder' and i==1 else 1)
 return x+r.normal(size=n)*10**(-62/20)
def srt(b,F=None):
 f=lambda t:f'{int(t//3600):02}:{int(t//60%60):02}:{int(t%60):02},{int(round(t%1*1000)):03}';o=[]
 for i,(a,e,s) in enumerate(b['lines']):
  s0=a+(.6 if F=='subtitles_late' else 0);e0=max(e,a+len(s)/16+.05)
  if F=='text_too_fast':e0=s0+len(s)/40
  o.append(f'{i+1}\n{f(s0)} --> {f(e0)}\n{s}\n')
 return '\n'.join(o)
ONLY=os.environ.get('ONLY_KIND')
MAKE=dict(impact=impact,footsteps=footsteps,music=music,mix=mix,spatial=spatial,voice=voice)
def main(O,seed):
 import grade_audio as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,3]);u=lambda a,b:round(float(r.uniform(a,b)),3);a=u(.8,1.5);W=['Stay close to the wall.','The gate opens at dawn, so we move tonight.','Did you hear that?','Take the lantern and count to ten.'];T=.5;L=[]
 for i in r.permutation(4)[:3]:d=round(max(1.1,len(W[i])/15),2);L.append([round(T,2),round(T+d,2),W[i]]);T+=d+u(.5,1.)
 B=dict(impact=dict(pitch_hz=u(70,180),decay_s=u(.08,.2)),footsteps=dict(takes=6),music=dict(bpm=int(r.integers(80,140)),bars=4,root_hz=u(200,280),motif=[0]+[int(x) for x in r.choice([1,2,3,4,5],3,False)]),mix=dict(target_lufs=-16,speech_s=[[a,a+3],[a+5.,a+8]],events=[[a+3.7,1.],[a+4.4,.25],[a+8.8,1.],[a+9.5,.25]]),spatial=dict(distances_m=[2,10,30,60,120]),voice=dict(lines=L,length_s=round(T+.6,2)))
 (O/'audio.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  if ONLY and k!=ONLY:continue
  for F in (None,*G.FAULTS[k]):
   p=O/(k+('--'+F if F else '')+'.wav');save(p,f(np.random.default_rng([seed,4]),B[k],F))
   if k=='voice':p.with_suffix('.srt').write_text(srt(B[k],F))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
