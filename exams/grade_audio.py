"""Grade sound from the .wav (and .srt) alone. Loudness and true peak come from ffmpeg's EBU R128 meter, not from our own code."""
import pathlib,re,subprocess,tempfile
import numpy as np
from scipy.io import wavfile
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter,sosfiltfilt
def read(p):sr,x=wavfile.read(p);return sr,x.astype(float)/32768 if x.dtype==np.int16 else x.astype(float)
box=lambda x,n:np.maximum(uniform_filter1d(x,n,mode='constant'),0)
db=lambda x:20*np.log10(max(float(x),1e-9));rms=lambda x:float(np.sqrt((np.asarray(x)**2).mean()))
def band(x,sr,a,b):return sosfiltfilt(butter(4,[a,b],'bandpass',fs=sr,output='sos'),x)
def loudness(x,sr=48000):
 # Both SciPy and FFmpeg reopen the path. Windows locks an open NamedTemporaryFile.
 with tempfile.TemporaryDirectory() as folder:
  path=pathlib.Path(folder)/'meter.wav'
  wavfile.write(path,sr,np.asarray(x,np.float32));o=subprocess.run(['ffmpeg','-hide_banner','-nostats','-i',str(path),'-af','ebur128=peak=true','-f','null','-'],capture_output=True,text=True).stderr
 o=o[o.rindex('Summary:'):];return float(re.search(r'I:\s+(-?[\d.]+)',o)[1]),float(re.search(r'Peak:\s+(-?[\d.]+|-inf)',o)[1])
def spec(x,sr):return np.fft.rfftfreq(len(x),1/sr),abs(np.fft.rfft(x))**2
def impact(p,b):
 sr,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));e=np.sqrt(box(x**2,48));pk=int(e.argmax())/sr*1000;add('fast_attack',pk,'loudest within 12 ms',pk<12)
 f,s=spec(x,sr);h=s[f>1000].sum()/s.sum();add('heard_on_phone_speaker',h,'at least 4% of energy above 1 kHz',h>.04);add('no_clipping',abs(x).max(),'peak under 0.99',abs(x).max()<.99);add('no_dc_offset',abs(x.mean()),'under 0.005',abs(x.mean())<.005)
 t=db(rms(x[-480:])/abs(x).max());add('tail_fades_out',t,'last 10 ms at least 50 dB below peak',t<-50)
 body=x[int(.02*sr):int(.15*sr)];f,s=spec(body*np.hanning(len(body)),sr);k=(f>40)&(f<400);q=f[k][s[k].argmax()];add('body_pitch',q,f"within 15% of {b['pitch_hz']} Hz",abs(q/b['pitch_hz']-1)<.15);return C
def footsteps(p,b):
 sr,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));X=x.reshape(b['takes'],-1);cr=[]
 for i in range(len(X)):
  for j in range(i):c=np.fft.irfft(np.fft.rfft(X[i],2*len(X[i]))*np.conj(np.fft.rfft(X[j],2*len(X[j]))));cr.append(abs(c).max()/np.sqrt((X[i]**2).sum()*(X[j]**2).sum()))
 add('takes_differ',max(cr),'best match between two takes under 0.8',max(cr)<.8);L=[db(rms(q[:int(.15*sr)])) for q in X];add('takes_equal_loudness',max(L)-min(L),'within 1.5 dB',max(L)-min(L)<1.5);return C
def onsets(x,sr):
 h=48;e=np.sqrt(box(x**2,240))[::h];d=np.diff(np.log(e+1e-3),prepend=np.log(e[-1]+1e-3));o=[]
 for i in np.argsort(d)[::-1]:
  if d[i]<.12:break
  if all(abs(i-j)>.12*sr/h for j in o):o.append(int(i))
 return np.sort(np.array(o))*h/sr
def music(p,b):
 """scale (steps above the root, major unless named) and beats_per_bar (4) may stand in the brief."""
 bpb=b.get('beats_per_bar',4)
 sr,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)));beat=60/b['bpm'];want=b['bars']*bpb*beat;add('length_is_whole_bars',len(x)/sr-want,'within 1 ms',abs(len(x)/sr-want)<.001)
 y=x.sum(1);st=abs(y[0]-y[-1]);ty=np.percentile(abs(np.diff(y)),99.5);add('loop_point_has_no_step',st/ty,'no bigger than normal sample steps',st<=ty*1.2)
 r=rms(x[:int(.03*sr),0])/rms(x[-int(.03*sr):,0]);r3=rms(x[:int(.02*sr),0]);a=x[:int(.012*sr),0];add('tails_carry_over_loop',rms(a)/rms(x[-int(.03*sr):,0]),'chord level just after the loop is over 40% of just before',rms(a)>.4*rms(x[-int(.03*sr):,0]))
 o=onsets(x[:,2],sr);g=(o/(beat)+.5)%1-.5;off=abs(np.median(g))*beat*1000;add('drums_on_the_beat',off,'median within 10 ms',off<10 and len(o)>=8)
 scale=np.array(b.get('scale',[0,2,4,5,7,9,11]));bad=tot=0;inter=[]
 R=lambda bar:[0,1,2,3] if bar%2==0 else [0,.5,1,2.5]
 for bar in range(b['bars']):
  N=[]
  for at in [q for q in R(bar) if q<bpb]:
   i=int((bar*bpb+at)*beat*sr);s=x[i+int(.03*sr):i+int(.03*sr)+int(beat*.45*sr),3];f,q=spec(np.r_[s*np.hanning(len(s)),np.zeros(3*len(s))],sr);k=(f>b['root_hz']*1.9)&(f<b['root_hz']*8);n=12*np.log2(f[k][q[k].argmax()]/b['root_hz']);N.append(n);tot+=1;bad+=min(abs((n-scale+6)%12-6))>.4
  inter.append(np.sign(np.round(np.diff(N))))
 add('melody_in_key',bad,f'0 of {tot} notes out of key',bad==0);same=np.mean([np.array_equal(inter[0],q) for q in inter]);add('motif_returns',same,'same rise and fall in every version',same==1);return C
def mix(p,b):
 sr,S=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),3),l,bool(k)));I,P=loudness(S.sum(1),sr);add('loudness_on_target',I,f"within 1 LU of {b['target_lufs']}",abs(I-b['target_lufs'])<=1);add('true_peak_headroom',P,'at or under -1 dBTP',P<=-1)
 D,M=band(S[:,0],sr,300,4000),band(S[:,1],sr,300,4000);cut=lambda x,a,e:x[int(a*sr):int(e*sr)];g=min(db(rms(cut(D,a,e)))-db(rms(cut(M,a+.2,e-.2))) for a,e in b['speech_s']);add('speech_over_music',g,'at least 9 dB in the speech band',g>=9)
 a,e=b['speech_s'][0];up=db(rms(cut(M,e+.4,e+1.6)))-db(rms(cut(M,a+.3,e-.3)));add('music_returns_after_speech',up,'at least 5 dB louder in the gap',up>=5)
 L=[db(abs(cut(S[:,2],t,t+.3)).max()) for t,_ in b['events']];d=min(L[0]-L[1],L[2]-L[3]);add('loud_and_quiet_stay_different',d,'at least 5 dB',d>=5);return C
def spatial(p,b):
 sr,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),3),l,bool(k)));N=len(b['distances_m']);X=x[:len(x)//N*N].reshape(N,-1,4);f=[db(abs(q[:,0]).max()) for q in X];e=[db(abs(q[:,1]).max()) for q in X]
 add('each_sound_has_its_range',e[3]-f[3],'footstep silent at 30 m, explosion heard at 60 m',f[2]<-50 and e[3]>-30);add('level_falls_with_distance',max(np.diff(e)),'never louder further away',all(np.diff(e)<0))
 def br(q):F,s=spec(q,sr);return s[F>3000].sum()/max(s.sum(),1e-12)
 h=br(X[3][:,1])/br(X[0][:,1]);add('distance_dulls_sound',h,'high share at 60 m under 60% of at 2 m',h<.6)
 l,r=x[:,2],x[:,3];n=len(l)//9;pw=[db(np.sqrt((l[i*n:i*n+n]**2+r[i*n:i*n+n]**2).mean())) for i in range(9)];il=[db(rms(r[i*n:i*n+n]))-db(rms(l[i*n:i*n+n])) for i in range(9)];add('pan_moves_smoothly',min(np.diff(il)),'always toward the right',min(np.diff(il))>0);add('pan_keeps_level',max(pw)-min(pw),'within 1.5 dB',max(pw)-min(pw)<1.5);return C
def voice(p,b):
 sr,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),3),l,bool(k)));e=np.sqrt(box(x**2,960));on=e>.012;on=box(on.astype(float),int(.25*sr))>1e-9;ed=np.flatnonzero(np.diff(np.r_[0,on.astype(int),0]));S=[(a/sr+.125,z/sr-.125) for a,z in zip(ed[::2],ed[1::2])]
 T=[tuple(int(h)*3600+int(m)*60+float(s.replace(',','.')) for h,m,s in re.findall(r'(\d+):(\d+):(\d+,\d+)',q))+(q.strip().split('\n',2)[2],) for q in pathlib.Path(p).with_suffix('.srt').read_text().strip().split('\n\n')]
 add('every_line_has_text',len(T)-len(S),'as many subtitles as spoken lines',len(T)==len(S) and all(t[2].strip() for t in T))
 d=max(abs(t[0]-s[0]) for t,s in zip(T,S));add('subtitle_starts_with_speech',d,'within 0.15 s',d<.15);cps=max(len(t[2])/(t[1]-t[0]) for t in T);add('subtitle_readable',cps,'at most 20 characters per second',cps<=20)
 ov=max([0]+[a[1]-c[0] for a,c in zip(T,T[1:])]);add('subtitles_do_not_overlap',ov,'0 s',ov<=0);L=[db(rms(x[int(a*sr):int(z*sr)])) for a,z in S];add('lines_equal_loudness',max(L)-min(L),'within 2 dB',max(L)-min(L)<2)
 nz=db(rms(x[:int(.3*sr)]));add('noise_floor_low',nz-max(L),'at least 35 dB under speech',nz-min(L)<-35);return C
GRADE=dict(impact=impact,footsteps=footsteps,music=music,mix=mix,spatial=spatial,voice=voice)
FAULTS=dict(impact={'slow_attack':'fast_attack','bass_only':'heard_on_phone_speaker','clipped':'no_clipping','dc_offset':'no_dc_offset','tail_cut':'tail_fades_out'},footsteps={'same_take_repeated':'takes_differ','one_take_louder':'takes_equal_loudness'},
music={'motif_is_lost':'motif_returns','length_off_the_beat':'length_is_whole_bars','seam_clicks':'loop_point_has_no_step','tail_cut_at_loop':'tails_carry_over_loop','drums_late':'drums_on_the_beat','wrong_notes':'melody_in_key'},mix={'too_loud':'loudness_on_target','no_headroom':'true_peak_headroom','music_covers_speech':'speech_over_music','dynamics_crushed':'loud_and_quiet_stay_different'},
spatial={'same_curve_for_all':'each_sound_has_its_range','no_air_loss':'distance_dulls_sound','quiet_in_the_middle':'pan_keeps_level'},voice={'subtitles_late':'subtitle_starts_with_speech','text_too_fast':'subtitle_readable','one_line_louder':'lines_equal_loudness'})
from grade_audiotech import sfx as delivery_sfx,loop as delivery_loop # Track 2, Tier A: delivery checks for any one-shot or loop; run.py lists them under their own area
