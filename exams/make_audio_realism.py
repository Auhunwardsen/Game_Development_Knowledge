"""Sound effects made from numbers, with a resolved spec and broken twins, for grade_audio_realism.py. NumPy and SciPy only. Usage: make_audio_realism.py OUT SEED
A shot, a reload of three to five clicks, an engine that speeds up (one or two gears), bird calls, and a toy snap that is declared as one. Generic game sounds, nothing recorded.
Each twin keeps the rest of the good sound and breaks one thing: flat_noise_burst and static_engine are the flat ones, the others are harder to hear."""
import json,pathlib,sys
import numpy as np
from scipy.signal import butter,sosfilt
from make_audiotech import write
H=pathlib.Path(__file__).resolve().parent
def band(x,sr,a,b):return sosfilt(butter(2,[a,min(b,.45*sr)],'band',fs=sr,output='sos'),x)
unit=lambda x:x/max(abs(x).max(),1e-9)
# ---- limits as the resolver writes them
NONE='attack_ms_max decay_20db_ms crack_share_min punch_share_min dulling_db_min stage_count stage_gap_ms_min stage_dip_db_min stage_difference_db_min stage_copy_max centroid_rise_min pitch_rise_octaves_min gear_count band_hz tonal_share_min pitch_range_semitones_min pitch_turns_min level_range_db_min gap_share_min air_db'.split()
LIMITS=dict(ballistic_weapon=dict(attack_ms_max=10,decay_20db_ms=[15,800],crack_share_min=.08,punch_share_min=.12,dulling_db_min=2.5),mechanical_foley_sequence=dict(attack_ms_max=15,stage_count=[3,8],stage_gap_ms_min=30,stage_dip_db_min=10,stage_difference_db_min=4,stage_copy_max=.9),engine_acceleration=dict(centroid_rise_min=1.15,pitch_rise_octaves_min=.35,gear_count=1),organic_ambient_bio=dict(band_hz=[1000,8000],tonal_share_min=.7,pitch_range_semitones_min=1,pitch_turns_min=2,level_range_db_min=2,gap_share_min=.1,air_db=[-75,-24]),toy_arcade_sfx=dict(attack_ms_max=30))
def spec(name,archetype,perspective='close_dry',gapless=False,**k):return dict(audio=dict(sounds={name:dict(kind='one_shot_3d',gapless=gapless)}),reality_alignment=dict(audio=dict(sounds={name:dict(dict.fromkeys(NONE),archetype=archetype,perspective=perspective,**{**LIMITS.get(archetype,{}),**k})})))
# ---- makers: b holds the numbers of the brief, F the fault
def pulse(t,at,w):
 """One pressure jump up and down, w seconds wide."""
 v=(t-at)/w;return -v*np.exp(.5-v*v/2)
def shot(b,r,sr,F=None):
 t=np.arange(int(.7*sr))/sr;n=lambda:r.standard_normal(len(t));q=lambda ms:np.exp(-t*1000/ms);crack=unit(band(n(),sr,1800,14000))*q(b['crack_ms'])+1.1*pulse(t,.001,.00012);f=b['drop_hz'];body=unit(band(n(),sr,70,420))*q(b['body_ms'])+.8*np.sin(2*np.pi*(f*t+f*.02*(1-np.exp(-t/.02))))*q(b['body_ms']*.8);tail=unit(band(n(),sr,100,1500))*q(b['tail_ms'])*.2;up=np.minimum(t/.0006,1)
 if F=='flat_noise_burst':return unit(n())*up*(t<.12)*.9
 if F=='crack_only':return unit(crack+unit(band(n(),sr,1800,14000))*q(30)*.1)*up
 if F=='thump_only':return unit(sosfilt(butter(6,450,fs=sr,output='sos'),body))*up
 if F=='sine_drop':return np.sin(2*np.pi*(f*t+300*.012*(1-np.exp(-t/.012))))*q(b['body_ms'])*up
 if F=='toy_snap_not_declared':return toy(b['toy'],r,sr)
 x=b['crack']*crack+body*.6*np.minimum(t/.004,1)+tail
 if F=='slow_attack':x=(unit(band(n(),sr,1800,14000))*q(60)*.5+body)*np.minimum(t/.05,1)**2
 if F=='never_fades':x=x+unit(band(n(),sr,70,3000))*.9
 return unit(x*up)
def click(c,r,sr,ms=70):
 """One metal part: a short knock and its own ringing tones."""
 t=np.arange(int(ms*sr/1000))/sr;x=unit(band(r.standard_normal(len(t)),sr,*c['noise']))*np.exp(-t/.003)
 for f,a,d in c['tones']:x=x+a*np.sin(2*np.pi*f*t+r.uniform(0,6.28))*np.exp(-t*1000/d)
 return unit(x)*np.minimum(t/.0005,1)*c['level']
def reload(b,r,sr,F=None):
 C=b['clicks'];G=b['gaps'];x=.0006*r.standard_normal(int((sum(G)+.3)*sr));S=[click(c,r,sr) for c in C]
 if F=='one_click_repeated':S=[S[0]]*len(C)
 if F=='same_part_again':one=click(C[0],r,sr);S=[one+.1*click(C[0],r,sr) for _ in C]
 if F=='one_click_only':S=S[:1]
 if F=='soft_swells':S=[s[::-1].copy() for s in (click(dict(c,tones=[(f,a,d*3) for f,a,d in c['tones']],level=.8),r,sr,160) for c in C)]
 at=.03
 for s,g in zip(S,G):i=int(at*sr);x[i:i+len(s)]+=s[:len(x)-i];at+=g
 if F=='no_pause_between':
  i,j=int(.03*sr),int((.03+sum(G[:-1])+.05)*sr);x[i:j]+=.9*unit(band(r.standard_normal(j-i),sr,500,9000))
 return unit(x)*.9
def engine(b,r,sr,F=None):
 T=b['seconds'];t=np.arange(int(T*sr))/sr;u=t/T;f0,f1=b['firing_hz'];g=b['gears'];climb=(u*g)%1 if g>1 else u;top=climb if g==1 else np.clip(climb/.94,0,1);base=np.floor(u*g).clip(0,g-1)*b['gear_step'];oct_=np.log2(f1/f0);f=f0*2**(base+top*oct_)
 still=F in('static_engine','louder_only','filter_opens_only');f=f*0+f0 if still else f;ph=2*np.pi*np.cumsum(f)/sr;open_=u*0 if F in('static_engine','louder_only') else 1-u if F=='pitch_up_but_duller' else u;fc=300*(b['open']*(3 if F=='pitch_up_but_duller' else 1))**open_
 if F=='sine_sweep':x=np.sin(ph)+.004*r.standard_normal(len(t))
 elif F=='wind_rising':
  n=r.standard_normal(len(t));x=n*0;w=int(.05*sr)
  for i in range(0,len(n),w):j=min(len(n),i+2*w);x[i:j]+=(band(n[i:j],sr,60,900+2500*u[i])*np.hanning(j-i))
 else:
  x=sum(b['amps'][k-1]*np.sin(k*ph+b['phases'][k-1])/(1+(k*f/fc)**2)*(k*f<.42*sr) for k in range(1,25))+.25*np.sin(ph/2)
  x=unit(x);x+=b['noise']*unit(band(r.standard_normal(len(t)),sr,80,900))
 if F=='thin_whine':x=sosfilt(butter(6,420,'high',fs=sr,output='sos'),x)
 return unit(x*(.25+.75*u if F=='louder_only' else .6+.4*u)*np.clip(t/.05,0,1)*np.clip((T-t)/.05,0,1))*.9
def bird(b,r,sr,F=None):
 x=[np.zeros(int(.12*sr))];C=b['calls']
 if F=='same_call_pasted':C=[C[0]]*len(C)
 for c in C:
  t=np.arange(int(c['s']*sr))/sr;u=t/c['s'];n=c['bend'];f=c['hz']*2**((n*np.sin(2*np.pi*c['turns']*u)+c['slide']*u)/12)
  if F=='steady_beeps':f=f*0+b['calls'][0]['hz']
  y=np.sin(2*np.pi*np.cumsum(f)/sr);y=y+.12*np.sin(4*np.pi*np.cumsum(f)/sr)
  if F=='wobbling_noise':y=unit(band(r.standard_normal(len(t)),sr,1500,7500))*(1+.5*np.sin(2*np.pi*c['turns']*u))
  x+=[y*np.sin(np.pi*u)**.6*10**(c['db']/20),np.zeros(int(c['pause']*sr))]
 x=np.concatenate(x);return unit(x)*.8+(0 if F=='dead_silence_between' else .8*10**(b['air_db']/20))*r.standard_normal(len(x))
def toy(b,r,sr,F=None):
 """A plastic snap and a falling chirp: nothing real, on purpose."""
 t=np.arange(int(b['seconds']*sr))/sr;f=b['hz']*2**(-t*b['fall']);x=np.sign(np.sin(2*np.pi*np.cumsum(f)/sr))*.5*np.exp(-t*b['damp'])+unit(band(r.standard_normal(len(t)),sr,1200,6000))*np.exp(-t/.004)*.6
 if F=='slow_swell':x=np.sign(np.sin(2*np.pi*np.cumsum(f)/sr))*np.minimum(t/(.6*b['seconds']),1)
 if F=='silent_file':x=x*0+1e-5*np.sign(r.standard_normal(len(t)))
 return unit(x)*.8 if F!='silent_file' else x
MAKE=dict(audio_shot=shot,audio_reload=reload,audio_engine=engine,audio_bird=bird,audio_toy=toy);NAMES=dict(audio_shot='shot',audio_reload='reload',audio_engine='car_acceleration',audio_bird='bird_call',audio_toy='toy_blaster')
def numbers(kind,r):
 """The random numbers of one good sound."""
 u=lambda a,b:round(float(r.uniform(a,b)),4)
 if kind=='audio_toy':return dict(seconds=u(.2,.4),hz=u(700,1500),fall=u(2,6),damp=u(8,18))
 if kind=='audio_shot':return dict(crack=u(1.6,2.6),crack_ms=u(2.5,5),body_ms=u(28,60),drop_hz=u(75,120),tail_ms=u(90,200),toy=numbers('audio_toy',r))
 if kind=='audio_reload':
  n=int(r.integers(3,6));base=r.permutation(np.geomspace(500,5200,n));C=[]
  for i,f in enumerate(base):f=float(f);C.append(dict(noise=[round(f*.7),round(f*1.8)],tones=[[round(f*m*float(r.uniform(.96,1.04))),u(.4,1),u(6,16)] for m in (1,1.47,2.09)],level=u(.55,1)))
  return dict(clicks=C,gaps=[u(.13,.4) for _ in range(n)])
 if kind=='audio_engine':
  g=int(r.random()<.35)+1;f=u(38,60);return dict(seconds=u(2.4,3.2)*(1 if g==1 else 1.5),firing_hz=[f,round(f*2**u(.8,1.4),2)],gears=g,gear_step=u(.15,.3) if g>1 else 0.,open=u(3,5),noise=u(.03,.1),amps=[round(float(r.uniform(.5,1)),3) for _ in range(24)],phases=[round(float(r.uniform(0,6.28)),3) for _ in range(24)])
 n=int(r.integers(4,8));f=u(2300,4600);D=np.sort(r.uniform(-9,0,n));D[0]=min(D[0],-5);D[-1]=0;return dict(air_db=u(-62,-38),calls=[dict(s=u(.07,.2),hz=round(f*2**(float(r.uniform(-4,4))/12)),bend=u(1,3),turns=u(1,2.5),slide=u(-4,4),db=round(float(d),2),pause=u(.05,.25)) for d in r.permutation(D)])
def briefs(seed):
 r=np.random.default_rng([seed,113]);B={}
 for k in MAKE:
  a=dict(zip(MAKE,LIMITS))[k];v=numbers(k,r);B[k]=dict(spec(NAMES[k],a,**({'gear_count':v['gears']} if k=='audio_engine' else {})),sample_rate=int(r.choice([44100,48000])),make=v)
 return B
def main(O,seed,only=None):
 import grade_audio_realism as G
 O=pathlib.Path(O);O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'audio_realism.json').write_text(json.dumps(B,indent=1))
 for i,(k,f) in enumerate(MAKE.items()):
  sr=B[k]['sample_rate']
  for F in (None,*G.FAULTS[k]):
   if only is None or F==only:write(O/(k+('--'+F if F else '')+'.wav'),f(B[k]['make'],np.random.default_rng([seed,117,i]),sr,F),sr,16)
if __name__=='__main__':sys.path.insert(0,str(H));main(sys.argv[1],int(sys.argv[2]))
