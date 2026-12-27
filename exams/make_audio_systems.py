"""Voice batches with subtitles, layered music and sound-event maps with a resolved spec, plus broken twins, for grade_audio_systems.py. NumPy and SciPy only. Usage: make_audio_systems.py OUT SEED
vo_batch: vo.json, WAVs and .srt or .vtt. music_set: music.json with layers, segments and a stinger. middleware: middleware.json with short sounds. The voice is a buzz in syllables, not speech. Each fault is sized from the limits of its own brief."""
import json,pathlib,sys
import numpy as np
from scipy.io import wavfile
from make_character_rig import run
SR=48000
WORDS=dict(en='stay close to the wall and wait for my signal the gate opens at dawn so move now take left lantern count ten'.split(),de='bleibt nah an der Mauer und wartet auf mein Zeichen das Tor geht erst morgen auf nimm links Laterne zehn'.split())
WORDS['pt-BR']='fique perto do muro e espere meu sinal o portao abre ao amanhecer vamos agora pegue a lanterna conte dez'.split()
BUZZ=sum(np.sin(h*np.arange(4096)*np.pi/2048)/h**.8 for h in range(1,12))
def save(p,x,sr=SR):p=pathlib.Path(p);p.parent.mkdir(parents=True,exist_ok=True);wavfile.write(p,sr,np.round(np.clip(x,-1,1)*32767).astype(np.int16))
def talk(r,s):
 """A buzz with 4 to 6 syllables a second and no silence longer than a tenth of a second."""
 n=int(s*SR);t=np.arange(n)/SR;k=max(2,round(s*r.uniform(4,6)));f=float(r.uniform(100,210));ph=np.cumsum(f*(1+.12*np.sin(2*np.pi*(1.3*t+r.random()))))/SR*2*np.pi;x=BUZZ[(ph*4096/(2*np.pi)).astype(np.int64)&4095];e=abs(np.sin(np.pi*np.clip(t/s*k,0,k)))**.5;return x*e*np.repeat(r.uniform(.7,1,k),n//k+1)[:n]
def stamp(t,vtt):t=round(t*1000);return f"{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02}{'.' if vtt else ','}{t%1000:03}"
def wrap(t,wide):
 o=['']
 for w in t.split():
  if len(o[-1])+len(w)+1>wide and o[-1]:o.append('')
  o[-1]=(o[-1]+' '+w).strip()
 return '\n'.join(o)
def voice(path,b,r,F=None):
 from grade_audiotech import lufs
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);e=b['audio']['vo'];far=e['subtitle_offset_max_s'];u=lambda a,c:float(r.uniform(a,c));L=[];Q=[];wide=b['dialogue']['subtitle_chars_per_line_max'];pick=int(r.integers(b['lines']))
 for i in range(b['lines']):
  lang=b['languages'][i%len(b['languages'])];n=2 if i==pick else int(r.integers(1,4));T=[]
  while len(T)<n:
   t=' '.join(str(w) for w in r.permutation(WORDS[lang])[:int(r.integers(3,9))]);t=t[0].upper()+t[1:]+str(r.choice(['.','!','?']))
   if t not in T:T.append(t)
  t=u(.08,.4);X=[];P=[]
  for s in T:d=max(.7,len(s)/u(11,15));P.append((t,t+d));X.append(talk(r,d));t+=d+u(.4,.9)
  end=P[-1][1]+u(.25,.5);x=np.zeros(int(end*SR))
  for (a,_),y in zip(P,X):x[int(a*SR):int(a*SR)+len(y)]=y[:len(x)-int(a*SR)]
  x*=.1;x=x+r.normal(size=len(x))*10**(-62/20)*.5;x*=10**((e['loudness_lufs']+u(-.8,.8)*e['loudness_tolerance_lu']-lufs(x[:,None],SR))/20)
  if F=='one_line_quiet' and i==pick:x*=10**(-2*e['loudness_tolerance_lu']/20)
  C=[[a+u(-.4,.4)*far,z+u(0,.12),s] for (a,z),s in zip(P,T)]
  for c,d in zip(C,C[1:]):c[1]=min(c[1],d[0])
  if n>1 and b['one_cue_over_a_pause'] and i!=pick and len(C[0][2])+len(C[1][2])<2*wide-12:C[:2]=[[C[0][0],C[1][1],C[0][2]+' '+C[1][2]]]
  text=' '.join(T);k=i==pick;gone=u(1.4,2.2)*far+.02
  if k and F in('subtitle_late','subtitle_early'):
   d=(gone if F=='subtitle_late' else -gone)
   for c,(a,z) in zip(C,P):w=c[1]-c[0];c[0]=max(0,a+d);c[1]=c[0]+w
   if F=='subtitle_early':C[1][0]=P[1][0]-gone;C[0][1]=min(C[0][1],C[1][0])
  if k and F=='second_cue_late':C[1][0]=P[1][0]+gone
  if k and F=='subtitles_run_slower':g=1+gone/P[1][0];C=[[a*g,(a+c[1]-c[0])*g,c[2]] for c,(a,z) in zip(C,P)]
  if k and F=='text_too_fast':C[0][1]=C[0][0]+len(C[0][2])/(1.25*e['chars_per_s_max'])
  name=f"VO_{b['speaker']}_{i*10+10:04}_{lang}"
  if k and F=='name_without_number':name=f"VO_{b['speaker']}_{i*10+10}_{lang}"
  if k and F=='wrong_language_code':name=name[:-len(lang)]+next(l for l in WORDS if l!=lang)
  save(path/(name+'.wav'),x);L.append(dict(id=f"{b['speaker'].lower()}_{i*10+10:04}_{lang}",file=name+'.wav',language=lang,text=text,speaker=b['speaker']));Q.append((name,C))
 if F=='subtitle_of_another_line':j=(pick+1)%len(Q);Q[pick][1][0][2]=Q[j][1][0][2]+' '+Q[pick][1][0][2][:3]
 for i,(name,C) in enumerate(Q):
  vtt=b['vtt'] if i%2 else not b['vtt'];(path/(name+('.vtt' if vtt else '.srt'))).write_text(('WEBVTT\n\n' if vtt else '')+'\n'.join(f'{j+1}\n{stamp(a,vtt)} --> {stamp(z,vtt)}\n{wrap(s,wide)}\n' for j,(a,z,s) in enumerate(C)),encoding='utf-8')
 if F=='take_nobody_lists':save(path/f"VO_{b['speaker']}_{990:04}_en.wav",x)
 (path/'vo.json').write_text(json.dumps(dict(lines=L),indent=1,ensure_ascii=False),encoding='utf-8')
def notes(r,n,beat,at,kind):
 """n samples of a layer with a note at each beat of `at`; tails run on over the loop point."""
 x=np.zeros(n)
 for a in at:
  m=int(min(.25 if kind=='drums' else 1.1*beat,n/SR)*SR);t=np.arange(m)/SR;y=r.normal(size=m)*np.exp(-t/.03) if kind=='drums' else np.sin(2*np.pi*float(r.choice([55,65.4,73.4]))*t)*np.exp(-t/.4)*np.minimum(t/.004,1)
  x[(int(round(a*beat*SR))+np.arange(m))%n]+=y
 return x*.4/abs(x).max()
def music(path,b,r,F=None):
 path=pathlib.Path(path);e=b['audio']['music'];bpm=b['bpm'];beat=60/bpm;k,n=b['beats_per_bar'],b['bars'];N=round(n*k*beat*SR);u=lambda a,c:float(r.uniform(a,c));T=n*k;G=[];S=[]
 eighth=np.arange(2*T)/2;at=dict(drums=eighth[(eighth%1==0)|(r.permutation(2*T)<T+4)],bass=np.arange(0,T,2.))
 for j,name in enumerate(b['layers']):
  if name=='pad':t=np.arange(N)/SR;y=.2*np.sin(2*np.pi*round(220*N/SR)/(N/SR)*t)*(1+.3*np.sin(2*np.pi*n*t*SR/N))
  else:y=notes(r,N,beat,at[name]/(1+u(1.,1.6)/(4*T) if F=='drums_at_another_tempo' and name=='drums' else 1),name)
  if F=='stem_one_beat_short' and j==1:y=y[:N-round(beat*SR)]
  if F=='stems_ten_ms_short':y=y[:N-round((.004+e['bar_error_max_ms']/1000)*SR)]
  if F=='one_stem_a_little_longer' and j==1:y=np.r_[y,y[:7]]
  if F=='stem_late_inside' and name=='drums':y=np.roll(y,round(u(.026,.038)*SR))
  G.append(dict(name=name,file=f'layers/{name}.wav',group='vertical'));save(path/G[-1]['file'],np.stack([y,y*.9],1))
 if F=='one_layer_at_another_tempo':
  # half a bar more in the same tempo field: the layer was made at its own speed
  G[1]['bpm']=round(bpm*1.04,3);m=round(n*k*60/G[1]['bpm']*SR);y=notes(r,m,60/G[1]['bpm'],at['bass'],'bass');save(path/G[1]['file'],np.stack([y,y],1))
 for i,(name,q) in enumerate(b['segments']):
  L=q*k*beat
  if F=='segment_half_a_bar_long' and i==1:L+=k*beat/2
  y=notes(r,round(L*SR),beat,np.arange(0,q*k),'bass');save(path/f'segments/{name}.wav',y);S.append(dict(name=name,file=f'segments/{name}.wav',bars=q))
 X=[s['name'] for s in S];Z=[{'from':a,'to':c,'at':str(r.choice(['bar','beat']))} for a,c in zip(X,X[1:]+X[:1])]
 if F=='cut_at_once':Z[int(r.integers(len(Z)))]['at']='immediate'
 if F=='segment_never_entered':Z=[z for z in Z if z['to']!=X[-1]]
 most=e['stinger_max_s'];s=1.1*most if F=='stinger_too_long' else u(.2,.5)*most;t=np.arange(round(s*SR))/SR;save(path/'stingers/hit.wav',.4*np.sin(2*np.pi*330*t)*np.exp(-2*t/s))
 (path/'music.json').write_text(json.dumps(dict(bpm=bpm,beats_per_bar=k,bars=n,layers=G,segments=S,transitions=Z,stingers=[dict(name='hit',file='stingers/hit.wav',at='beat')]),indent=1))
def ware(path,b,r,F=None):
 path=pathlib.Path(path);path.mkdir(parents=True,exist_ok=True);e=b['audio']['duck'];u=lambda k:round(float(r.uniform(*e[k])),1);U=[('Master Bus',None),('Music','Master Bus'),('SFX','Master Bus'),('Voice','Master Bus'),('Ambience','Master Bus'),('Weapons','SFX'),('Footsteps','SFX'),('Music Stems','Music')][:b['buses']];U=[dict(name=n,parent=p) for n,p in U];r.shuffle(U)
 E=[];names=[x['name'] for x in U if x['name']!='Master Bus']
 for i in range(b['events']):
  f=[f'sounds/event_{i}_{j}.wav' for j in range(int(r.integers(1,3)))];E.append(dict(name=f'Play_{i}',bus=names[int(r.integers(len(names)))],files=f,priority=int(r.integers(0,101))))
  for q in f:save(path/q,.3*r.normal(size=480)*np.exp(-np.arange(480)/90))
 c=int(r.integers(1,b['events']));B=[dict(name='Common',events=[x['name'] for x in E[:c]]),dict(name='Level_1',events=[x['name'] for x in E[c-1:]])]
 D=[dict(source=s,target=t,amount_db=u('amount_db'),attack_ms=u('attack_ms'),release_ms=u('release_ms')) for s,t in(('Weapons','Ambience'),('Voice','Music'),('Voice','Ambience'),('Weapons','Music'))[:b['ducks']]];i=int(r.integers(len(D)));by={x['name']:x for x in U}
 if F=='two_masters':by['SFX']['parent']=None
 if F=='buses_in_a_loop':by['SFX']['parent']='Weapons'
 if F=='bus_without_its_parent':by['Weapons']['parent']='Effects'
 if F=='event_in_no_bank':n=E[int(r.integers(len(E)))]['name'];B=[dict(x,events=[q for q in x['events'] if q!=n]) for x in B];B=[x for x in B if x['events']]
 if F=='file_missing':(path/E[int(r.integers(len(E)))]['files'][-1]).unlink()
 if F=='music_ducks_itself':D[i].update(source='Music',target='Music')
 if F=='bus_ducks_its_parent':D[i].update(source='Weapons',target=str(r.choice(['SFX','Master Bus'])))
 if F=='duck_too_deep':D[i]['amount_db']=e['amount_db'][1]+4
 if F=='duck_in_seconds':D[i]['release_ms']=round(D[i]['release_ms']/1000,3)
 J=dict(buses=U,events=E,banks=B,ducking=D)
 if F=='key_misspelled':J['ducking'][i]['atack_ms']=5
 (path/'middleware.json').write_text(json.dumps(J,indent=1))
MAKE=dict(vo_batch=voice,music_set=music,middleware=ware)
def briefs(seed):
 r=np.random.default_rng([seed,151]);u=lambda a,b:int(r.integers(a,b+1));B={};loud=bool(r.random()<.5)
 for k in MAKE:
  B[k]=dict(audio=dict(sample_rate_hz=SR,true_peak_max_dbtp=-1.,vo=dict(name_pattern='VO_[A-Z][A-Za-z0-9]*_[0-9]{4}_[a-z]{2}(-[A-Z]{2})?',subtitle_offset_max_s=float(r.choice([.1,.15])),chars_per_s_max=20,loudness_lufs=-18,loudness_tolerance_lu=2),music=dict(bar_error_max_ms=1,bpm_equal=True,stinger_max_s=4),bus=dict(master_required=True,depth_max=6),duck=dict(amount_db=[6,18] if loud else [3,18],attack_ms=[5,100],release_ms=[100,1500])),dialogue=dict(subtitle_lines_max=2,subtitle_chars_per_line_max=40),
   lines=u(2,4),languages=[['en'],['en','de'],['de','pt-BR']][u(0,2)],speaker=str(r.choice(['Mara','Scout7','Rex'])),vtt=bool(r.random()<.5),one_cue_over_a_pause=bool(r.random()<.5),bpm=round(float(r.uniform(90,170)),2) if r.random()<.5 else u(90,170),beats_per_bar=u(3,4),bars=2 if r.random()<.7 else 3,layers=['drums','bass','pad'][:u(2,3)],segments=[('explore',1),('tension',1),('combat',2)][:u(2,3)],buses=u(6,8),events=u(4,9),ducks=u(1,4))
 return B
def main(O,seed,only=None):
 import grade_audio_systems as G
 run(O,seed,only,'audio_systems',G,MAKE,briefs,153)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
