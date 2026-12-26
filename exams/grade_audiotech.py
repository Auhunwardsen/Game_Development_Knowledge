"""Grade a one-shot effect or a loop from the .wav alone. Loudness is our own ITU-R BS.1770 meter; Tier B compares it with ffmpeg."""
import json,pathlib,re,struct,subprocess,sys,tempfile
import numpy as np
from scipy.signal import lfilter,resample_poly
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
LAB=next((p for p in (H/'lab_audio',H.parent/'lab'/'audio') if (p/'patch.pd').is_file()),H/'lab_audio')
def read(p):
 """PCM or float WAV, including the extensible form that some tools write."""
 b=pathlib.Path(p).read_bytes();assert b[:4]==b'RIFF' and b[8:12]==b'WAVE','not a WAV file';o=12;fmt=data=None
 while o+8<=len(b):
  c,n=b[o:o+4],struct.unpack_from('<I',b,o+4)[0];d=b[o+8:o+8+n];o+=8+n+(n&1)
  if c==b'fmt ':fmt=d
  if c==b'data':assert len(d)==n,'data chunk cut short';data=d
 tag,ch,sr=struct.unpack_from('<HHI',fmt);bits=struct.unpack_from('<H',fmt,14)[0]
 if tag==0xFFFE:tag=struct.unpack_from('<H',fmt,24)[0]
 if tag==3:x=np.frombuffer(data,'<f4' if bits==32 else '<f8').astype(float)
 elif bits==24:q=np.frombuffer(data,np.uint8).reshape(-1,3);x=((q[:,0].astype(np.int32)<<8|q[:,1].astype(np.int32)<<16|q[:,2].astype(np.int32)<<24)>>8)/2**23
 else:x=np.frombuffer(data,f'<i{bits//8}')/2**(bits-1)
 assert tag in (1,3) and len(x),'empty or unsupported';return sr,bits,x.reshape(-1,ch)
def kfilter(x,sr):
 """K weighting: a high shelf then a high pass, designed for any sample rate."""
 K=np.tan(np.pi*1681.974450955533/sr);Q=.7071752369554196;V=10**(3.999843853973347/20);M=V**.4996667741545416;a=1+K/Q+K*K
 x=lfilter([(V+M*K/Q+K*K)/a,2*(K*K-V)/a,(V-M*K/Q+K*K)/a],[1,2*(K*K-1)/a,(1-K/Q+K*K)/a],x,axis=0)
 K=np.tan(np.pi*38.13547087602444/sr);Q=.5003270373238773;a=1+K/Q+K*K
 return lfilter([1,-2,1],[1,2*(K*K-1)/a,(1-K/Q+K*K)/a],x,axis=0)
def lufs(x,sr):
 """Integrated loudness: 400 ms blocks every 100 ms, gate at -70 LUFS, then at 10 LU under the mean."""
 x=np.atleast_2d(x.T).T;y=kfilter(x,sr)**2;n=int(.4*sr);h=int(.1*sr)
 z=np.array([y[i:i+n].mean(0).sum() for i in range(0,max(1,len(y)-n+1),h)]);L=lambda v:-.691+10*np.log10(np.maximum(v,1e-12));z=z[L(z)>-70]
 if not len(z):return -70.
 return float(L(z[L(z)>L(z.mean())-10].mean()))
db=lambda v:20*np.log10(max(float(v),1e-9))
def true_peak(x):return db(max(abs(resample_poly(x,4,1,axis=0)).max(),abs(x).max()))
def clipped(x):
 """Share of samples within 2% of the file's own peak. Turning a clipped sound down, or adding dither, does not hide it. A pure sine has 13%."""
 m=abs(x);top=m.max();return float((m>=.98*top).mean()) if top>0 else 1.
def sfx(p,b):
 sr,bits,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)))
 add('sample_format',sr,'44100 or 48000 Hz at 16 or 24 bit, as in the brief',sr in (44100,48000) and bits in (16,24) and sr==b['sample_rate'] and bits==b['bits'])
 t=true_peak(x);add('true_peak',t,'at or under -1 dBTP (4x oversampled)',t<=-1)
 I=lufs(x,sr);add('loudness_range',I,f"within 1 LU of {b['target_lufs']} LUFS",abs(I-b['target_lufs'])<=1)
 d=abs(x.mean(0)).max();add('no_dc_offset',d,'under 0.005',d<.005)
 m=abs(x).max(1);i=np.flatnonzero(m>m.max()*10**(-60/20));dead=(len(m)-1-i[-1])/sr if len(i) else len(m)/sr;end=db(m[-int(.005*sr):].max()/max(m.max(),1e-9))
 add('tail_trimmed',dead,'under 0.1 s below -60 dB at the end, last 5 ms under -40 dB',dead<.1 and end<-40)
 k=np.flatnonzero(m>m.max()*10**(-40/20))[0]/sr;add('starts_at_once',k,'over -40 dB of its peak within 0.02 s',k<=.02)
 q=clipped(x);add('not_clipped',q,'under 2% of samples within 2% of the peak',q<.02);return C
def loop(p,b):
 sr,bits,x=read(p);C=[];add=lambda n,v,l,k:C.append((n,round(float(v),4),l,bool(k)))
 add('sample_format',sr,'44100 or 48000 Hz at 16 or 24 bit, as in the brief',sr in (44100,48000) and bits in (16,24) and sr==b['sample_rate'] and bits==b['bits'])
 t=true_peak(x);q=clipped(x);add('true_peak',t,'at or under -1 dBTP, and under 16% of samples within 2% of the peak',t<=-1 and q<.16);I=lufs(x,sr);add('loudness_range',I,f"within 1 LU of {b['target_lufs']} LUFS",abs(I-b['target_lufs'])<=1);o=abs(x.mean(0)).max();add('no_dc_offset',o,'under 0.005',o<.005)
 d=np.diff(x,axis=0);dd=np.diff(d,axis=0);w=np.r_[x[-2:],x[:2]];e=np.diff(w,axis=0)
 step=(abs(e[1])/(np.percentile(abs(d),99.9,axis=0)+1e-9)).max();slope=(abs(np.diff(e,axis=0)).max(0)/(np.percentile(abs(dd),99.9,axis=0)+1e-9)).max()
 add('no_click',max(step,slope),'step and slope change at the boundary at most 1.5 times the 99.9th percentile inside',x.shape[0]>8 and max(step,slope)<=1.5)
 c=float(np.corrcoef(x[:,0],x[:,1])[0,1]) if x.shape[1]==2 else float('nan');add('stereo_in_phase',c,'stereo, correlation at least 0.2',x.shape[1]==2 and c>=.2);return C
def safe(f,names):
 def g(p,b):
  try:return f(p,b)
  except Exception as e:return [(n,str(e)[:80],'a readable file',False) for n in names]
 return g
FAULTS=dict(sfx={'wrong_sample_rate':'sample_format','intersample_over':'true_peak','too_quiet':'loudness_range','dc_offset':'no_dc_offset','dead_tail_left_on':'tail_trimmed','silence_before_the_sound':'starts_at_once','clipped_then_turned_down':'not_clipped'},loop={'wrong_sample_rate':'sample_format','clipped':'true_peak','too_loud':'loudness_range','dc_offset':'no_dc_offset','cut_mid_cycle':'no_click','two_ms_cut_at_the_seam':'no_click','one_side_inverted':'stereo_in_phase'})
GRADE={k:safe(f,list(dict.fromkeys(FAULTS[k].values()))) for k,f in dict(sfx=sfx,loop=loop).items()}
EXT=dict(sfx='.wav',loop='.wav')
# ---- Tier B: real programs ----
def toolbox_():import toolbox;return toolbox
def made(w):
 import make_audiotech as M
 M.main(pathlib.Path(w),7);return json.loads((pathlib.Path(w)/'audiotech.json').read_text())
def run_pd(w):
 T=toolbox_();w=pathlib.Path(w);src=(LAB/'patch.pd').read_text()
 def render(text,name,gain):
  p=w/f'{name}.pd';out=w/f'{name}.wav';p.write_text(text.replace('@OUT@',str(out)).replace('@GAIN@',f'{gain:.6f}'));rc,o=T.sh(T.find('pd'),'-nogui','-noaudio','-batch','-r','48000',p,timeout=300);return rc,o,out
 b=dict(target_lufs=-20,sample_rate=48000,bits=24)
 rc,o,f=render(src,'first',.2)
 if rc or not f.is_file():return False,'render failed: '+o[-120:]
 gain=.2*10**((b['target_lufs']-lufs(read(f)[2],48000))/20);rc,o,f=render(src,'sfx',gain);R=GRADE['sfx'](f,b);bad=[c[0] for c in R if not c[3]]
 rc2,o2,f2=render(src.replace('noise~','no_such_object~').replace('osc~','no_such_object~'),'broken',gain)
 rejected=not f2.is_file() or not all(c[3] for c in GRADE['sfx'](f2,b))
 return not bad and rejected,f"pd wrote {f.name}; failed checks {bad}; broken patch rejected {rejected}"
def run_fluidsynth(w):
 T=toolbox_();w=pathlib.Path(w);sys.path.insert(0,str(LAB));from midiwrite import write_midi
 sf=next((p for p in ('/usr/share/sounds/sf2/TimGM6mb.sf2','/usr/share/sounds/sf2/default-GM.sf2','/usr/share/sounds/sf2/FluidR3_GM.sf2') if pathlib.Path(p).is_file()),None)
 if not sf:return 'SKIPPED','a General MIDI SoundFont'
 def render(name,notes):
  m=w/f'{name}.mid';out=w/f'{name}.wav';secs=write_midi(m,notes,bpm=120);rc,o=T.sh(T.find('fluidsynth'),'-ni','-r','48000','-F',out,sf,m);return rc,out,secs
 def ok(f,secs):
  sr,bits,x=read(f);L=len(x)/sr;rms=db(np.sqrt((x[:int(secs*sr)]**2).mean()));return sr==48000 and rms>-50 and secs-.05<=L<=secs+8,rms,L
 rc,f,secs=render('stem',[60,64,67,72]);good,rms,L=ok(f,secs);rc2,f2,_=render('silent',[None]*4);rejected=not ok(f2,secs)[0]
 return not rc and good and rejected,f"{L:.2f} s for a {secs:.2f} s score, {rms:.1f} dBFS; silent score rejected {rejected}"
def run_ffmpeg(w):
 T=toolbox_();w=pathlib.Path(w);B=made(w)
 if not T.find('ffprobe'):return 'SKIPPED','ffprobe'
 worst=0;fmt=True
 for k in ('sfx','loop'):
  f=w/f'{k}.wav';sr,bits,x=read(f);rc,o=T.sh(T.find('ffprobe'),'-v','error','-show_entries','stream=sample_rate,channels,bits_per_sample','-of','json',f);s=json.loads(o)['streams'][0]
  fmt&=(int(s['sample_rate']),s['channels'],s['bits_per_sample'])==(sr,x.shape[1],bits)
  rc,o=T.sh(T.find('ffmpeg'),'-hide_banner','-nostats','-i',f,'-af','ebur128','-f','null','-');I=float(re.search(r'I:\s+(-?[\d.]+)',o[o.rindex('Summary:'):])[1]);worst=max(worst,abs(I-lufs(x,sr)))
 (w/'bad.wav').write_bytes(b'RIFFnot a wave');rc,o=T.sh(T.find('ffprobe'),'-v','error',w/'bad.wav')
 return fmt and worst<=.3 and rc!=0,f"stream info matches {fmt}; loudness differs by at most {worst:.2f} LU; damaged file refused {rc!=0}"
def run_sox(w):
 T=toolbox_();w=pathlib.Path(w);made(w)
 def stat(f):
  rc,o=T.sh(T.find('sox'),f,'-n','stat');v=lambda k:float(re.search(k+r':\s+(-?[\d.]+)',o)[1]);return v('Maximum amplitude'),v('Minimum amplitude'),v('Mean    amplitude')
 x=read(w/'sfx.wav')[2];hi,lo,mean=stat(w/'sfx.wav');agree=abs(hi-x.max())<1e-3 and abs(lo-x.min())<1e-3;bad=abs(stat(w/'sfx--dc_offset.wav')[2])
 return agree and abs(mean)<.005 and bad>.005,f"peaks agree {agree}; mean {mean:.5f}, offset twin {bad:.4f}"
def run_godot(w):
 T=toolbox_();w=pathlib.Path(w);(w/'project.godot').write_text('config_version=5\n[application]\nconfig/name="audio_check"\n');(w/'check_audio.gd').write_text((LAB/'check_audio.gd').read_text())
 def go(*a):
  rc,o=T.sh(T.find('godot'),'--headless','--path',w,'-s','check_audio.gd','--',*a);m=re.search(r'RESULT (\{.*\})',o);return rc,json.loads(m[1]) if m else {},o
 rc,r,o=go()
 if not r:return False,'no result: '+o[-160:]
 want=20*np.log10(4);ok=r['buses'] and abs(r['inverse_2m_minus_8m_db']-want)<1.5 and r['square_2m_minus_8m_db']>r['inverse_2m_minus_8m_db']+6 and abs(r['disabled_2m_minus_8m_db'])<1
 rc2,r2,_=go('broken');rejected=rc2!=0
 return bool(ok and rc==0 and rejected),f"2 m to 8 m: inverse {r['inverse_2m_minus_8m_db']:.1f} dB (expect {want:.1f}), squared {r['square_2m_minus_8m_db']:.1f}, disabled {r['disabled_2m_minus_8m_db']:.1f}; broken setup rejected {rejected}"
TIER_B=[dict(id='sfx/pd_render',needs='pd',run=run_pd),dict(id='loop/fluidsynth_stem',needs='fluidsynth',run=run_fluidsynth),dict(id='sfx/ffmpeg_agrees',needs='ffmpeg',run=run_ffmpeg),dict(id='sfx/sox_stat',needs='sox',run=run_sox),dict(id='loop/godot_audio_server',needs='godot',run=run_godot)]
