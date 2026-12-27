"""Does one sound effect behave like the real event it stands for? grade_audio_realism.py FILE.wav SPEC.json [SOUND_NAME] [--save FILE]
Reads only the .wav and reality_alignment.audio.sounds of the resolved spec; every limit comes from there. Without SOUND_NAME: the only sound of the spec, or the one named like the file.
 ballistic_weapon: sharp_attack (10 to 90% of a 1 ms level), decay_in_range (20 dB under the peak), bright_crack (1.5-16 kHz in the first 12 ms), low_punch (60-500 Hz in 150 ms), highs_fade_first, wide_band (5 of 7 octaves in the first 30 ms)
 mechanical_foley_sequence: stage_count, stages_apart (time and dip between them), stages_sharp, stages_differ, stages_not_copied
 engine_acceleration: brightness_rises, pitch_rises (summed over windows, safe against octave errors), engine_tone (periodic, at least 4 harmonics), exhaust_body (under 250 Hz). gear_count over 1 allows that many drops minus one.
 organic_ambient_bio: tonal_calls, pitch_moves, level_moves, pauses_and_air (pauses with quiet air, not digital silence). band_hz is reported only.
 toy_arcade_sfx: audible and quick_start; whether it is real does not apply, because the spec says toy.
States: PASS, FAIL, NOT GRADED. A sound without an archetype, or not close and dry, is NOT GRADED; that is never a pass: passed stays False and the command ends with 3 (1: a check failed, 0: all passed).
 Cannot prove: that it sounds real, good or like this very machine or animal, or that it is a recording. The limits were set on synthetic sounds; a synthesizer tuned to them passes, plain decaying pink noise sometimes passes as a shot, and a music box passes as a bird. Harsh or low voices (crows, geese) fail tonal_calls although they are real birds. Listen to it."""
import json,pathlib,re,sys
import numpy as np
from scipy.ndimage import gaussian_filter1d,uniform_filter1d
from scipy.signal import butter,sosfilt
from grade_audiotech import read
from grade_lookdev import plain
from grade_uv_forensics import Unfit
CHECKS=dict(ballistic_weapon=['sharp_attack','decay_in_range','bright_crack','low_punch','highs_fade_first','wide_band'],mechanical_foley_sequence=['stage_count','stages_apart','stages_sharp','stages_differ','stages_not_copied'],engine_acceleration=['brightness_rises','pitch_rises','engine_tone','exhaust_body'],organic_ambient_bio=['tonal_calls','pitch_moves','level_moves','pauses_and_air'],toy_arcade_sfx=['audible','quick_start'])
LONGEST=30. # seconds that are read
r2=lambda x:round(float(x),2);r3=lambda x:round(float(x),3);dB=lambda e:20*np.log10(np.maximum(e,1e-9))
env=lambda x,sr,ms:np.sqrt(np.maximum(uniform_filter1d(x*x,max(1,int(ms*sr/1000)),mode='constant'),0))
def share(x,sr,a,b):F=np.fft.rfftfreq(len(x),1/sr);s=abs(np.fft.rfft(x))**2;return float(s[(F>=a)&(F<b)].sum()/max(s.sum(),1e-20))
def bands(x,sr):F=np.fft.rfftfreq(len(x),1/sr);s=abs(np.fft.rfft(x*np.hanning(len(x))))**2;e=np.array([s[(F>=88*2**k)&(F<177*2**k)].sum() for k in range(7)]);return 10*np.log10(np.maximum(e/max(e.max(),1e-20),1e-8))
def high(x,sr,f):return sosfilt(butter(4,f,'high',fs=sr,output='sos'),x)
def rise(e,sr):
 """Milliseconds from 10 to 90% of the peak of a level curve, and the sample where it starts: after the last 5 ms that stay under 10%, because a low tone passes zero on its way up."""
 p=e.max();i9=int(np.argmax(e>=.9*p));q=np.flatnonzero(np.r_[True,e[:i9+1]>=.1*p]);g=np.diff(q);k=np.flatnonzero(g>.005*sr);i1=int(q[k[-1]+1] if len(k) else q[1])-1;return (i9-i1)/sr*1000,max(i1,0)
def load(path):
 """One channel, the louder one: a mix could cancel out."""
 sr,_,x=read(path)
 if not np.isfinite(x).all():raise Unfit('the samples contain NaN or infinity')
 if not 16000<=sr<=192000:raise Unfit(f'{sr} Hz: 16 to 192 kHz can be judged')
 x=x[:int(LONGEST*sr)];x=x[:,int(np.argmax((x**2).sum(0)))].astype(float);x=x-x.mean()
 if len(x)<.03*sr or abs(x).max()<10**(-60/20):raise Unfit('silent, or shorter than 30 ms')
 return x/abs(x).max(),sr
# ---- one function per kind; each returns {check: (value, limit, passed)}. L(name, count) reads a limit
def ballistic(x,sr,L):
 a_max,(d0,d1),crack,punch,dull=L('attack_ms_max'),L('decay_20db_ms',2),L('crack_share_min'),L('punch_share_min'),L('dulling_db_min');attack,i=rise(env(x,sr,1.),sr);E=env(x,sr,8.);k=int(np.argmax(E));q=np.flatnonzero(E[k:]<E[k]*.1);d=q[0]/sr*1000 if len(q) else None
 cut=lambda a,b:np.r_[x[i+int(a*sr):i+int(b*sr)],np.zeros(16)];a,l=cut(0,.012),cut(.03,.1);hl=lambda y:10*np.log10((share(y,sr,1500,16000)+1e-6)/(share(y,sr,60,500)+1e-6));c,p,u,n=share(a,sr,1500,16000),share(cut(0,.15),sr,60,500),hl(a)-hl(l) if abs(l).max()>1e-5 else 0.,int((bands(cut(0,.03),sr)>-25).sum())
 return dict(sharp_attack=(r2(attack),f'at most {a_max} ms',attack<=a_max),decay_in_range=(r2(d) if d else 'never 20 dB down',f'{d0} to {d1} ms',bool(d) and d0<=d<=d1),bright_crack=(r3(c),f'at least {crack} of the energy in 12 ms',c>=crack),low_punch=(r3(p),f'at least {punch} of the energy in 150 ms',p>=punch),highs_fade_first=(r2(u),f'the balance of highs to lows falls by {dull} dB or more after 30 ms',u>=dull),wide_band=(n,'at least 5 of 7 octaves within 25 dB in 30 ms',n>=5))
def foley(x,sr,L):
 (n0,n1),gap,dip,sharp,differ,copy=L('stage_count',2),L('stage_gap_ms_min'),L('stage_dip_db_min'),L('attack_ms_max'),L('stage_difference_db_min'),L('stage_copy_max');y=high(x,sr,300);fine=env(y,sr,4.);h=sr/1000;t=np.arange(0,len(x)/h-1).astype(int);e=dB(fine[(t*h).astype(int)]);e=np.maximum(e-e.max(),-90)
 on=[];up=np.r_[np.zeros(6),e[6:]-e[:-6]]
 for i in np.flatnonzero(up>=9):
  m=int(i+np.argmax(e[i:i+20]))
  if e[m]>-26 and (not on or m-on[-1]>=25):on.append(m)
 S=[];n=len(on)
 for k,m in enumerate(on):end=on[k+1]-8 if k+1<n else len(e);S.append(y[int(max(0,m-8)*h):int(min(end,m+60)*h)])
 pause=[];dips=[]
 for a,b in zip(on,on[1:]):lo=min(e[a],e[b])-dip;pause.append(int((e[a:b]<lo).sum()));dips.append(min(e[a],e[b])-e[a:b].min())
 at=[rise(env(y[int(max(0,m-40)*h):int((m+6)*h)],sr,1.),sr)[0] for m in on];D=[float(np.sqrt(np.mean((bands(a,sr)-bands(b,sr)).clip(-40,40)**2))) for a,b in zip(S,S[1:])]
 def same(a,b):m=2**int(np.ceil(np.log2(len(a)+len(b))));return float(abs(np.fft.irfft(np.fft.rfft(a,m)*np.conj(np.fft.rfft(b,m)))).max()/max(np.sqrt((a**2).sum()*(b**2).sum()),1e-20))
 C=[same(a,b) for a,b in zip(S,S[1:])];two=n>1;none='fewer than two stages'
 return dict(stage_count=(n,f'{n0} to {n1} separate clicks',n0<=n<=n1),stages_apart=(dict(pause_ms=min(pause),dip_db=r2(min(dips))) if two else none,f'at least {gap} ms that are {dip} dB under both neighbors',two and min(pause)>=gap and min(dips)>=dip),stages_sharp=([r2(v) for v in at] if two else none,f'each at most {sharp} ms',two and max(at)<=sharp),stages_differ=(r2(np.median(D)) if two else none,f'octaves of neighbors differ by {differ} dB or more (median)',two and np.median(D)>=differ),stages_not_copied=(r3(max(C)) if two else none,f'neighbors correlate by at most {copy}',two and max(C)<=copy))
def shifts(x,sr):
 """Pitch change in octaves between neighboring 250 ms windows (hop 125 ms), from the whole spectrum."""
 w,o=int(.25*sr),int(.125*sr);g=np.geomspace(40,2500,600);oc=np.log2(g[1]/g[0]);F=np.fft.rfftfreq(w,1/sr);P=[]
 for i in range(0,len(x)-w+1,o):s=abs(np.fft.rfft(x[i:i+w]*np.hanning(w)));v=gaussian_filter1d(np.log(np.interp(g,F,s)+s.max()*1e-5+1e-12),2);P.append(v-gaussian_filter1d(v,30))
 K=range(-40,41);out=[]
 for a,b in zip(P,P[1:]):c=[np.corrcoef(a[max(0,-k):600-max(0,k)],b[max(0,k):600-max(0,-k)])[0,1] for k in K];out.append(K[int(np.argmax(np.nan_to_num(c,nan=-1)))]*oc)
 return np.array(out)
def rank(v):r=np.argsort(np.argsort(v)).astype(float);return float(np.corrcoef(r,np.arange(len(v)))[0,1]) if len(v)>2 and np.ptp(v)>0 else 0.
def engine(x,sr,L):
 bright,octaves,gears=L('centroid_rise_min'),L('pitch_rise_octaves_min'),int(L('gear_count'));e=dB(env(x,sr,50.));k=np.flatnonzero(e>e.max()-40);x=x[k[0]:k[-1]+1]
 if len(x)<sr:raise Unfit('shorter than one second: an acceleration needs time')
 d=shifts(x,sr);use=np.ones(len(d),bool);cuts=[0]
 for _ in range(gears-1): # a gear change is a fall of the pitch; it may take three windows
  j=int(np.argmin(np.where(use,d,9.)))
  if d[j]<-.05:a=max(0,j-1);b=min(len(d),j+2);use[a:b]&=d[a:b]>0;cuts.append(j+1)
 w,o=int(.1*sr),int(.05*sr);F=np.fft.rfftfreq(w,1/sr);S=np.array([abs(np.fft.rfft(x[i:i+w]*np.hanning(w)))**2 for i in range(0,len(x)-w+1,o)])[:,F<8000];c=gaussian_filter1d((S*F[F<8000]).sum(1)/np.maximum(S.sum(1),1e-20),2);R=[];T=[];E=[int(q*.125/.05) for q in sorted(cuts)]+[len(c)]
 for a,b in zip(E,E[1:]):
  s=c[a:b]
  if len(s)>=8:n=len(s)//4;R.append(s[-n:].mean()/s[:n].mean());T.append(rank(s))
 ratio,trend=float(np.exp(np.mean(np.log(R)))),float(np.mean(T));up=float(d[use].sum());going=float((d[use]>0).mean());sure=float(d[use].mean()/(d[use].std()/np.sqrt(use.sum())+.002)) # mean step over its own error: an idling engine only wanders
 P=[];H=[] # periodic and harmonic, in the middle of several windows
 for i in np.linspace(0,len(x)-w,9)[1:-1].astype(int):
  y=x[i:i+w]*np.hanning(w);m=2*w;s=abs(np.fft.rfft(y,m))**2;s[np.fft.rfftfreq(m,1/sr)>1500]=0;a=np.fft.irfft(s);h=abs(np.fft.rfft(np.hanning(w),m))**2;a=a/np.maximum(np.fft.irfft(h),1e-9)*np.fft.irfft(h)[0]/max(a[0],1e-20);lo,hi=int(sr/400),min(int(sr/20),w//2);q=lo+int(np.argmax(a[lo:hi]));P.append(a[q]);f=sr/q
  s=abs(np.fft.rfft(y,4*w));G=np.fft.rfftfreq(4*w,1/sr);flo=np.median(s[(G>30)&(G<3000)]);H.append(sum(s[(G>f*n-6)&(G<f*n+6)].max()>max(3*flo,s.max()*.01) for n in range(1,17) if f*n<sr/2-10))
 p,n,b=float(np.median(P)),float(np.median(H)),share(x,sr,20,250);tl=.6 if gears==1 else .4
 return dict(brightness_rises=(dict(ratio=r3(ratio),trend=r2(trend)),f'spectral center of the last quarter over the first: at least {bright}, steady trend at least {tl}',ratio>=bright and trend>=tl),pitch_rises=(dict(octaves=r2(up),rising=r2(going),steady=r2(sure)),f'at least {octaves} octaves in all, rising in 60% of the windows, mean step at least 3 times its error',up>=octaves and going>=.6 and sure>=3),engine_tone=(dict(periodic=r2(p),harmonics=int(n)),'periodic at least 0.3 with 4 harmonics',p>=.3 and n>=4),exhaust_body=(r3(b),'0.15 to 0.97 of the energy under 250 Hz',.15<=b<=.97))
def bio(x,sr,L):
 tone,semis,turns,level,gaps,(a0,a1)=L('tonal_share_min'),L('pitch_range_semitones_min'),L('pitch_turns_min'),L('level_range_db_min'),L('gap_share_min'),L('air_db',2)
 y=high(x,sr,250);w,o=int(.02*sr),int(.005*sr)
 if len(y)<20*w:raise Unfit('shorter than 0.4 s: calls and pauses need time')
 I=np.arange(0,len(y)-w,o)[:,None]+np.arange(w);W=np.hanning(w);m=2048 if sr<=50000 else 8192;s=abs(np.fft.rfft(y[I]*W,m))**2;F=np.fft.rfftfreq(m,1/sr);e=10*np.log10(np.maximum((y[I]**2).mean(1),1e-13));e-=e.max();on=e>-20;k=s.argmax(1);b=np.ceil(np.clip(.1*F[k],110,200)/F[1]).astype(int);C=np.pad(np.cumsum(s,1),((0,0),(1,0)));near=C[np.arange(len(k)),np.minimum(k+b+1,len(F))]-C[np.arange(len(k)),np.maximum(k-b,0)];pure=near/np.maximum(C[:,-1],1e-30)>.5;t=float(pure[on].mean())
 f=12*np.log2(np.maximum(F[k],50)/440);ok=on&pure;p=f[ok];span=float(np.ptp(np.percentile(p,(5,95)))) if len(p)>4 else 0.;edge=np.flatnonzero(np.diff(np.r_[0,on.astype(int),0]));calls=[(a,b) for a,b in zip(edge[::2],edge[1::2]) if b-a>=4];n=0;last=way=None
 for v in gaussian_filter1d(p,1) if len(p)>4 else []: # turns of the pitch by more than .7 semitone
  if last is None:last=v
  elif way is None or (v-last)*way<=0:
   if abs(v-last)>.7:n+=way is not None;way=np.sign(v-last);last=v
  else:last=v
 tops=[e[a:b].max() for a,b in calls];r=float(np.ptp(tops)) if len(tops)>1 else float(np.ptp(np.percentile(e[on],(10,90)))) if len(tops) else 0.;quiet=e<-22;g=float(quiet.mean());air=float(np.median(e[quiet])) if quiet.any() else None
 return dict(tonal_calls=(r2(t),f'at least {tone} of the loud 20 ms frames hold one clear tone (half the energy within 110 to 200 Hz of the peak)',t>=tone),pitch_moves=(dict(semitones=r2(span),turns=n),f'a range of {semis} semitones and {turns} turns or more',span>=semis and n>=turns),level_moves=(r2(r),f'calls differ by {level} dB or more',r>=level),pauses_and_air=(dict(share=r2(g),air_db=r2(air) if air is not None else None),f'pauses in at least {gaps} of the time, their air {a0} to {a1} dB under the loudest call',g>=gaps and air is not None and a0<=air<=a1))
def toy(x,sr,L):
 lim=L('attack_ms_max');a=rise(env(x,sr,1.),sr)[0];return dict(audible=('declared toy sound: realism does not apply','a sound above -60 dBFS',True),quick_start=(('a loop: no attack' if L.loop else r2(a)),f'at most {lim} ms',L.loop or a<=lim))
KIND=dict(ballistic_weapon=ballistic,mechanical_foley_sequence=foley,engine_acceleration=engine,organic_ambient_bio=bio,toy_arcade_sfx=toy)
def pick(S,path,name):
 """The limits of one sound: (name, limits, is it a loop)."""
 T=((S.get('reality_alignment') or {}).get('audio') or {}).get('sounds') if isinstance(S,dict) else None
 if not isinstance(T,dict) or not T:raise Unfit('the spec has no reality_alignment.audio.sounds')
 n=name or (next(iter(T)) if len(T)==1 else pathlib.Path(path).stem)
 if n not in T:raise Unfit(f"the spec has no sound {n!r}, only {', '.join(T)}"[:150])
 return n,T[n],bool((((S.get('audio') or {}).get('sounds') or {}).get(n) or {}).get('gapless'))
def measure(path,spec,name=None):
 """Rows of (check, value, limit, passed), and the state: PASS, FAIL or NOT GRADED."""
 try:
  n,t,loop=pick(plain(spec),path,name);a=t.get('archetype') if isinstance(t,dict) else 1/0;view=t.get('perspective')
  if a is not None and a not in KIND:raise Unfit(f'unknown archetype {a!r}')
 except Exception as e:return [('sound_in_spec',f'cannot be judged: {e}'[:160],'a spec that names this sound',False)],'FAIL'
 if a is None:return [('realism','not applicable: no archetype fits this sound','an archetype in the spec; until then listen to it',False)],'NOT GRADED'
 if a!='toy_arcade_sfx' and view!='close_dry':return [('realism',f'not graded: perspective {view}','a close, dry sound; echo and distance hide what is measured',False)],'NOT GRADED'
 def L(k,count=1):
  v=t.get(k);ok=lambda q:type(q) in(int,float) and np.isfinite(q)
  if not (ok(v) if count==1 else isinstance(v,list) and len(v)==count and all(map(ok,v)) and v[0]<=v[1]):raise Unfit(f'the spec gives {k} as {v!r}')
  return v
 L.loop=loop
 try:x,sr=load(path);R=KIND[a](x,sr,L);O=[(c,*R[c][:2],bool(R[c][2])) for c in CHECKS[a]]
 except Unfit as e:O=[(c,f'cannot be judged: {e}'[:160],'a complete spec and a readable sound',False) for c in CHECKS[a]]
 except Exception as e:O=[(c,f'unreadable: {type(e).__name__} {e}'[:120],'a readable .wav',False) for c in CHECKS[a]]
 return O,'PASS' if all(o[3] for o in O) else 'FAIL'
def grade(path,spec,name=None):return measure(path,spec,name)[0]
GRADE=dict.fromkeys(('audio_shot','audio_reload','audio_engine','audio_bird','audio_toy'),grade);EXT=dict.fromkeys(GRADE,'.wav')
FAULTS=dict(
 audio_shot=dict(flat_noise_burst='low_punch',slow_attack='sharp_attack',crack_only='low_punch',thump_only='bright_crack',sine_drop='wide_band',never_fades='decay_in_range',toy_snap_not_declared='low_punch'),
 audio_reload=dict(one_click_repeated='stages_not_copied',same_part_again='stages_differ',one_click_only='stage_count',no_pause_between='stages_apart',soft_swells='stages_sharp'),
 audio_engine=dict(static_engine='pitch_rises',louder_only='pitch_rises',filter_opens_only='pitch_rises',sine_sweep='engine_tone',wind_rising='engine_tone',thin_whine='exhaust_body',pitch_up_but_duller='brightness_rises'),
 audio_bird=dict(steady_beeps='pitch_moves',wobbling_noise='tonal_calls',same_call_pasted='level_moves',dead_silence_between='pauses_and_air'),
 audio_toy=dict(slow_swell='quick_start',silent_file='audible'))
if __name__=='__main__':
 a=sys.argv[1:];save=a[a.index('--save')+1] if '--save' in a else None;a=a[:a.index('--save')]+a[a.index('--save')+2:] if save else a
 if len(a)<2:raise SystemExit(__doc__)
 O,state=measure(a[0],json.loads(pathlib.Path(a[1]).read_text(encoding='utf-8')),a[2] if len(a)>2 else None);[print('NOT GRADED' if state=='NOT GRADED' else 'PASS' if k else 'FAIL',c,v,'| needs',l) for c,v,l,k in O]
 if save:pathlib.Path(save).write_text(json.dumps(dict(state=state,checks={c:dict(value=v,limit=l,passed=k) for c,v,l,k in O}),indent=1)+'\n')
 raise SystemExit(dict(zip(('PASS','FAIL','NOT GRADED'),(0,1,3)))[state])
