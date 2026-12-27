"""Grade voice batches, adaptive music and a sound-event map against a resolved_spec.json. grade_audio_systems.py FOLDER|middleware.json SPEC.json [--save FILE]; exit 1 when a check fails.
A folder holds any of vo.json, music.json, middleware.json with the WAV files they name. What is not there is named ("not in this file"); a block set to null too; a missing or empty one fails. Bank and project files of a middleware are "not checkable" and fail. Limits: audio.vo, music, bus, duck, sample_rate_hz, true_peak_max_dbtp, and the subtitle size of dialogue.
VOICE vo.json {"lines": [{"id", "file", "language", "text", "speaker"}]}; each WAV has a .srt or .vtt of the same name, timed from the start of that WAV.
 vo_names: file names fit the pattern of the spec, end in the language of the line, ids and files used once, no WAV in the folder that no line names.
 subtitles_in_sync: speech is MEASURED in the sound (20 ms level, pauses under .25 s belong to a phrase; the start is the span from 30 to 20 dB under the loudest part, so a breath or a soft start is no fault). Each cue starts with a phrase, or goes straight on from the cue before inside a phrase and not within .5 s after its start (1.5 s when there are as many cues as phrases); each phrase is covered; the last cue does not end before the speech or after the file. All within the spec's offset.
 subtitles_readable: characters per second, lines and characters per line, no overlap, and the cues say the text of vo.json. vo_levels: BS.1770 loudness, true peak, sample rate.
MUSIC music.json {"bpm", "beats_per_bar", "bars", "layers": [{"name", "file", "group", "bpm"?}], "segments": [{"name", "file", "bars", "bpm"?}], "transitions": [{"from", "to", "at"}], "stingers": [{"name", "file", "at"?}]}
 stems_whole_bars: each layer lasts its bars, and is not silent. stems_same_length: layers have the same samples, rate, channels and tempo. stems_on_beat: in layers with at least 8 clear attacks that keep to a grid of quarter or third beats, that grid starts at 0, within 20 ms (own starting point); attacks that keep to a tempo up to 15% faster or slower instead are a fault; other layers are named as not judged. segments_whole_bars. transitions_on_grid: known segments, at a bar or a beat, and every segment but the first is entered. stinger_length.
MIDDLEWARE middleware.json {"buses": [{"name", "parent"}], "events": [{"name", "bus", "files", "priority"}], "banks": [{"name", "events"}], "ducking": [{"source", "target", "amount_db", "attack_ms", "release_ms"}]}
 bus_tree: one root (named master when the spec asks), no loop, no orphan, depth, every event on a known bus. events_in_banks: each event in a bank, banks name known events, files are readable sounds beside the .json. ducking_valid: known buses, numbers in range, no bus ducks itself, a bus above it or a bus inside it.
Cannot prove: that the words spoken are the text (no speech recognition; a wrong take at the right time passes), that a cue changes at the right word inside a phrase, who speaks, how a line, a mix or a transition sounds, that a real bank or project holds what the neutral file says, that ducking works in an engine, a layer that is late by exactly a quarter or third of a beat, or the tempo of soft layers. Not graded: breath and hiss cleanup (reviewer), reverb and occlusion zones (handoff)."""
import json,math,pathlib,re,sys
import numpy as np
from grade_audiotech import lufs,read,true_peak
from grade_character_rig import Skip,broken,judge,once
from grade_locomotion_camera import block,engine_file,keys,label,load,num,number,r3,rows,unknown
from grade_lookdev import plain
from grade_uv_forensics import Unfit,need,show
VOICE=['vo_names','subtitles_in_sync','subtitles_readable','vo_levels'];MUSIC=['stems_whole_bars','stems_same_length','stems_on_beat','segments_whole_bars','transitions_on_grid','stinger_length'];WARE=['bus_tree','events_in_banks','ducking_valid'];CHECKS=['known_keys']+VOICE+MUSIC+WARE
FORM=dict(vo=dict(lines=[keys('id file language text speaker')]),music=dict(bpm=0,beats_per_bar=0,bars=0,layers=[keys('name file group bpm')],segments=[keys('name file bars bpm')],transitions=[keys('from to at')],stingers=[keys('name file at')]),middleware=dict(buses=[keys('name parent')],events=[keys('name bus files priority')],banks=[keys('name events')],ducking=[keys('source target amount_db attack_ms release_ms')]))
MARK=dict(vo='lines',music='bpm',middleware='buses')
def level(x,sr,win=.02,hop=.005):
 """Level in dB of a mono signal every 5 ms; frame i covers the 20 ms that are centered on i times 5 ms."""
 c=np.r_[0,np.cumsum(x*x)];n=int(win*sr/2);m=np.round(np.arange(0,len(x)/sr,hop)*sr).astype(int);a,b=np.maximum(m-n,0),np.minimum(m+n,len(x));return 10*np.log10(np.maximum((c[b]-c[a])/np.maximum(b-a,1),1e-12))
def phrases(x,sr,hop=.005):
 """Spoken phrases as (earliest start, latest start, end) in seconds."""
 e=level(x,sr);top=np.percentile(e,95);floor=np.percentile(e,5)
 if top<-60 or not len(e):raise Unfit('nothing found: the sound is silent')
 cut=lambda d:max(top-d,min(floor+8,top-12))
 def runs(t):
  k=np.flatnonzero(np.diff(np.r_[0,(e>t).astype(int),0]));o=[]
  for a,b in zip(k[::2],k[1::2]):
   if o and (a-o[-1][1])*hop<.25:o[-1][1]=b
   else:o.append([a,b])
  return o
 O=[];loud=runs(cut(20))
 for a,b in runs(cut(30)):
  q=[(i,j) for i,j in loud if i<b and j>a]
  if q and e[a:b].max()>top-12 and (b-a)*hop>=.05:O.append((a*hop,q[0][0]*hop,(b-1)*hop))
 if not O:raise Unfit('nothing found: no speech in the sound')
 return O
def cues(p):
 """Cues of a .srt or .vtt as (start, end, lines)."""
 t=p.read_text(encoding='utf-8-sig').replace('\r\n','\n').replace('\r','\n');vtt=p.suffix.lower()=='.vtt'
 if vtt and not t.startswith('WEBVTT'):raise Unfit(f'{p.name} does not start with WEBVTT')
 T=r'(?:(\d+):)?(\d{2}):(\d{2})'+(r'\.' if vtt else ',')+r'(\d{3})';s=lambda g:int(g[0] or 0)*3600+int(g[1])*60+int(g[2])+int(g[3])/1000;O=[]
 for q in re.split(r'\n\s*\n',t.strip()):
  L=q.split('\n');i=next((i for i,l in enumerate(L) if '-->' in l),None)
  if i is None:
   if vtt and (q.startswith(('WEBVTT','NOTE','STYLE','REGION'))):continue
   raise Unfit(f'{p.name}: a cue without times')
  m=re.match(r'\s*'+T+r'\s+-->\s+'+T+r'(\s.*)?$',L[i])
  if not m:raise Unfit(f'{p.name}: times {L[i].strip()[:40]!r}')
  O.append((s(m.groups()[:4]),s(m.groups()[4:8]),[re.sub(r'<[^>]*>|\{\\[^}]*\}','',l).strip() for l in L[i+1:] if l.strip()]))
 if not O:raise Unfit(f'nothing found: no cue in {p.name}')
 return O
def attacks(x,sr):
 """Times in seconds of clear attacks: the level jumps by 10 dB inside 15 ms, up to 25 dB under the loudest."""
 e=level(x,sr,.004,.001);d=e[15:]-np.array([e[i:len(e)-15+i] for i in(0,3,6)]).max(0);top=np.percentile(e,99.5);k=(d>=10)&(e[15:]>=top-25);z=np.flatnonzero(np.diff(np.r_[0,k.astype(int),0]));O=[]
 for a in z[::2]:
  t=(a+15)*.001
  if not O or t-O[-1]>.05:O.append(t)
 # the first sample may already be an attack: there is nothing before it to jump from
 if len(e)>30 and e[:8].max()>=top-25 and (not O or O[0]>.05):O.insert(0,0.)
 return np.array(O)
def grid(t,beat):
 """How a row of attacks keeps to quarter or third beats: (strength 0 to 1, offset in seconds)."""
 z=[(abs(v:=np.exp(2j*np.pi*t*n/beat).mean()),float(np.angle(v))/(2*np.pi)*beat/n) for n in(4,3)];return max(z,key=lambda q:q[0])
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);home=path if path.is_dir() else path.parent
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};D={}
  for n,j in load(path,[k+'.json' for k in FORM]).items():
   k=n[:-5] if path.is_dir() else next((k for k,m in MARK.items() if m in j),None)
   if k is None:raise Unfit('nothing found: no lines, bpm or buses in the file')
   D[k]=j
 except Unfit as e:return [(c,str(e)[:200],'a neutral vo, music or middleware .json',False) for c in CHECKS],{}
 except Exception as e:return broken(CHECKS,e,'a readable vo, music or middleware .json'),{}
 A=lambda k,*a:need(S,'audio.'+k,*a);W={};rep={}
 def got(k):
  if k not in D:raise Skip(f'not in this file: no {k}.json here')
  return D[k]
 def place(f,w):
  if not isinstance(f,str) or not f.strip():raise Unfit(f'{w} names no file')
  q=pathlib.PurePosixPath(f.replace('\\','/'))
  if q.is_absolute() or '..' in q.parts or ':' in f:raise Unfit(f'{w}: {f!r} is not a path inside the folder')
  return home/q
 def wav(f,w):
  """(rate, bits, samples by channels) of a sound that the file names."""
  p=place(f,w)
  if p not in W:
   if not p.is_file():raise Unfit(f'nothing found: {w} has no file {f}')
   try:W[p]=read(p);assert np.isfinite(W[p][2]).all(),'not numbers'
   except Exception as e:raise Unfit(f'{f}: {type(e).__name__} {str(e)[:60]}')
  return W[p]
 def known_keys():bad=[f'{k}: {m}' for k,j in D.items() for m in unknown(j,FORM[k])];return bad[:8] or f'{len(D)} files, all keys known','only known keys',not bad
 # ---- voice
 @once
 def lines():
  L=block(got('vo'),'lines',list)
  for i,x in enumerate(L):
   for k in FORM['vo']['lines'][0]:
    if not isinstance(x.get(k),str) or not x[k].strip():raise Unfit(f"line {x.get('id',i)}: {k} is {x.get(k)!r}")
  return L
 @once
 def subs():
  O={}
  for x in lines():
   p=place(x['file'],x['id']);q=[p.with_suffix(e) for e in('.srt','.vtt') if p.with_suffix(e).is_file()]
   if not q:raise Unfit(f"nothing found: no subtitle beside {x['file']}")
   O[x['id']]=[(f.name,cues(f)) for f in q]
  return O
 def vo_names():
  L=lines();pat=re.compile(A('vo.name_pattern'));bad=[]
  for x in L:
   p=place(x['file'],x['id']);s=p.stem
   if p.suffix.lower()!='.wav' or not pat.fullmatch(s):bad.append(f'{p.name} does not fit')
   elif s.lower().rsplit('_',1)[-1]!=x['language'].lower().replace('_','-'):bad.append(f"{p.name}: the line says {x['language']}")
   if not p.is_file():bad.append(f'no file {p.name}')
  for k in('id','file'):
   v=[x[k].lower() for x in L];bad+=[f'{k} {q} used twice' for q in sorted({q for q in v if v.count(q)>1})]
  known={place(x['file'],'').resolve() for x in L}|{place(y['file'],'').resolve() for k in('layers','segments','stingers') for y in (D.get('music',{}).get(k) or []) if isinstance(y,dict) and isinstance(y.get('file'),str)}
  if 'middleware' not in D:bad+=[f'{f.name} is in no line' for f in sorted(home.rglob('*')) if f.suffix.lower()=='.wav' and f.resolve() not in known]
  return rows(dict(lines=len(L),languages=sorted({x['language'] for x in L})),bad),f'{pat.pattern}, ending in the language; every WAV in one line',not bad
 def subtitles_in_sync():
  L=lines();T=subs();far=A('vo.subtitle_offset_max_s','number');bad=[];worst=[0.,''];n=0;eps=.011 # subtitles are often written in steps of 10 ms, the level has steps of 5
  for x in L:
   sr,_,y=wav(x['file'],x['id']);P=phrases(y.mean(1),sr);end=len(y)/sr
   for name,C in T[x['id']]:
    prev=None
    for a,b,_ in C:
     n+=1;d=min((max(p-a,a-q,0.) for p,q,_ in P));inside=[p for p in P if p[1]+far<a<p[2]-.05]
     straight=prev is not None and abs(a-prev)<=far and inside and (a-inside[0][1]>=(1.5 if len(C)==len(P) else .5) or any(max(inside[0][0]-c[0],c[0]-inside[0][1],0)<=far for c in C if c[0]<a))
     if not straight:
      if d>worst[0]:worst=[d,name]
      if d>far+eps:bad.append(f'{name}: the cue at {a:.2f} s is {d:.2f} s off')
     if b<=a:bad.append(f'{name}: the cue at {a:.2f} s ends before it starts')
     prev=b
    for p,q,z in P:
     if not any(a<=q+far+eps and b>p for a,b,_ in C):bad.append(f'{name}: speech at {q:.2f} s has no cue')
    last=max(b for _,b,_ in C)
    if last<P[-1][2]-far-eps:bad.append(f'{name}: ends {P[-1][2]-last:.2f} s before the speech')
    if last>end+far+eps:bad.append(f'{name}: ends {last-end:.2f} s after the file')
  return rows(dict(cues=n,worst_offset_s=r3(worst[0]),**({'in':worst[1]} if worst[1] else {})),bad),f'measured in the sound: cues start with the speech within {far} s, cover it, and end inside the file',not bad
 def subtitles_readable():
  L=lines();T=subs();cps=A('vo.chars_per_s_max','number');many=need(S,'dialogue.subtitle_lines_max','number');wide=need(S,'dialogue.subtitle_chars_per_line_max','number');bad=[];top=0;flat=lambda t:re.sub(r'\s+',' ',t).strip()
  for x in L:
   for name,C in T[x['id']]:
    for i,(a,b,t) in enumerate(C):
     s=' '.join(t);v=len(s)/max(b-a,1e-3);top=max(top,v)
     if not s:bad.append(f'{name}: cue {i+1} is empty')
     if v>cps*(1+1e-6):bad.append(f'{name}: {v:.1f} characters per second')
     if len(t)>many or max(map(len,t),default=0)>wide:bad.append(f'{name}: {len(t)} lines, {max(map(len,t),default=0)} characters wide')
     if i and a<C[i-1][1]-1e-6:bad.append(f'{name}: cues {i} and {i+1} overlap')
    s=flat(' '.join(' '.join(t) for _,_,t in C));w=flat(x['text'])
    if w not in(s,re.sub(r'^'+re.escape(x['speaker'])+r'\s*:\s*','',s,flags=re.I)):bad.append(f'{name} does not say the text of the line')
  return rows(dict(fastest=r3(top)),bad),f'at most {cps} characters per second, {many} lines of {wide}, no overlap, the text of the line',not bad
 def vo_levels():
  L=lines();I,t=A('vo.loudness_lufs','number'),A('vo.loudness_tolerance_lu','number');peak=A('true_peak_max_dbtp','number');rate=A('sample_rate_hz','number');V=[];bad=[]
  for x in L:
   sr,_,y=wav(x['file'],x['id']);l=lufs(y,sr);p=true_peak(y);V.append(l)
   if abs(l-I)>t+1e-6:bad.append(f"{x['file']}: {l:.1f} LUFS")
   if p>peak+.01:bad.append(f"{x['file']}: peak {p:.1f} dB")
   if sr!=rate:bad.append(f"{x['file']}: {sr} Hz")
  return rows(dict(quietest=r3(min(V)),loudest=r3(max(V))),bad),f'{I} LUFS within {t}, true peak at most {peak} dBTP, {rate} Hz',not bad
 # ---- music
 @once
 def song():
  m=got('music');b=num(m,'bpm','music',20,400);k=num(m,'beats_per_bar','music',1,32);n=num(m,'bars','music',1)
  if k!=int(k) or n!=int(n):raise Unfit('bars and beats_per_bar are whole numbers')
  return m,b,int(k),int(n)
 def parts(k):
  m,*_=song();X=block(m,k,list);N=[x.get('name') for x in X]
  if not all(isinstance(n,str) and n for n in N) or len(set(N))<len(N):raise Unfit(f'{k} need names, each used once')
  return [(x['name'],x,*wav(x.get('file'),x['name'])) for x in X]
 def tempo(x):return num(x,'bpm',x['name'],20,400) if x.get('bpm') is not None else song()[1]
 def bars(P,count):
  ms=A('music.bar_error_max_ms','number');V={};bad=[]
  for n,x,sr,_,y in P:
   q=count(x);e=(len(y)/sr-q*song()[2]*60/tempo(x))*1000;V[n]=r3(e)
   if abs(e)>ms+.5e3/sr:bad.append(f'{n}: {e:+.1f} ms')
   if np.sqrt((y**2).mean())<1e-3:bad.append(f'{n} is silent')
  return rows(V,bad),f'ms away from whole bars, at most {ms}; not silent',not bad
 def stems_whole_bars():_,b,k,n=song();v,l,ok=bars(parts('layers'),lambda x:n);return v,f'{n} bars of {k} beats at {b} bpm: {l}',ok
 def stems_same_length():
  P=parts('layers');same=A('music.bpm_equal','bool');G={}
  for n,x,sr,_,y in P:G.setdefault(str(x.get('group','vertical')),[]).append((n,(len(y),sr,y.shape[1])+((tempo(x),) if same else ())))
  bad=[f"{g}: {n} differs from {q[0][0]}" for g,q in G.items() for n,v in q if v!=q[0][1]];return rows({n:v[0] for q in G.values() for n,v in q},bad),'same number of samples, rate, channels'+(' and tempo' if same else '')+' in each group',not bad
 def stems_on_beat():
  V={};bad=[];seen=0
  for n,x,sr,_,y in parts('layers'):
   beat=60/tempo(x);t=attacks(y.mean(1),sr);r,o=grid(t,beat) if len(t)>=8 else (0,0)
   if len(t)>=8 and r<.5:
    q=np.linspace(.85,1.15,301);g=[grid(t,beat/v)[0] for v in q]
    if max(g)>.97:v=tempo(x)*float(q[int(np.argmax(g))]);seen+=1;V[n]=f'plays at {v:.1f} bpm';bad.append(f'{n} keeps to {v:.1f} bpm, not {tempo(x):g}');continue
   if r<.8:V[n]=f'not judged: {len(t)} clear attacks'+(', no steady grid' if len(t)>=8 else '');continue
   seen+=1;V[n]=r3(o*1000)
   if abs(o)>.02:bad.append(f'{n}: {o*1000:+.0f} ms off the beat')
  return rows(V,bad),'ms from the beat, at most 20, at the declared tempo, where a layer has clear attacks on a grid'+('' if seen else ' (none here: not checkable by sound)'),not bad
 def segments_whole_bars():return bars(parts('segments'),lambda x:num(x,'bars',x['name'],1))
 def transitions_on_grid():
  m,*_=song();T=block(m,'transitions',list);N=[x.get('name') for x in block(m,'segments',list)];bad=[]
  for t in T:
   w=f"{t.get('from')} to {t.get('to')}"
   if t.get('from') not in N+['any'] or t.get('to') not in N:bad.append(f'{w}: no such segment')
   if t.get('at') not in('bar','beat'):bad.append(f"{w}: at {t.get('at')!r}")
  into={t.get('to') for t in T if t.get('from')!=t.get('to')};bad+=[f'{n} is never entered' for n in N[1:] if n not in into];return rows(dict(transitions=len(T),segments=len(N)),bad),'between known segments, at a bar or beat; every segment can be entered',not bad
 def stinger_length():
  most=A('music.stinger_max_s','number');V={n:r3(len(y)/sr) for n,_,sr,_,y in parts('stingers')};bad=[n for n,v in V.items() if v>most+1e-3];return rows(V,bad),f'at most {most} s',not bad
 # ---- middleware
 @once
 def buses():
  X=block(got('middleware'),'buses',list);N=[x.get('name') for x in X]
  if not all(isinstance(n,str) and n for n in N) or len(set(N))<len(N):raise Unfit('buses need names, each used once')
  return {x['name']:x.get('parent') for x in X}
 def above(b,U):
  """The buses over one bus, up to the root, or None in a loop."""
  o=[];p=U.get(b)
  while p in U:
   if p in o or p==b:return None
   o.append(p);p=U[p]
  return o
 @once
 def events():
  X=block(got('middleware'),'events',list);N=[x.get('name') for x in X]
  if not all(isinstance(n,str) and n for n in N) or len(set(N))<len(N):raise Unfit('events need names, each used once')
  return X
 def bus_tree():
  U=buses();most=A('bus.depth_max','number');root=[b for b,p in U.items() if p is None];bad=[f'{b}: no parent {p!r}' for b,p in U.items() if p is not None and p not in U];up={b:above(b,U) for b in U};bad+=[f'{b} is in a loop' for b,v in up.items() if v is None];deep=max(len(v)+1 for v in up.values() if v is not None) if any(v is not None for v in up.values()) else 0
  if len(root)!=1:bad.append(f'{len(root)} roots: {root[:4]}')
  elif A('bus.master_required','bool') and 'master' not in root[0].lower():bad.append(f'the root is {root[0]!r}, not a master bus')
  if deep>most:bad.append(f'{deep} levels')
  bad+=[f"{x['name']}: no bus {x.get('bus')!r}" for x in events() if x.get('bus') not in U];return rows(dict(buses=len(U),depth=deep,root=root[:1]),bad),f'one root, no loop, no orphan, at most {most} levels, events on known buses',not bad
 def events_in_banks():
  X=events();N=[x['name'] for x in X];B=block(got('middleware'),'banks',list);bad=[];on=set();q=[b.get('name') for b in B]
  if len(set(map(str,q)))<len(q) or not all(isinstance(n,str) and n for n in q):bad.append('banks need names, each used once')
  for i,b in enumerate(B):
   E=b.get('events')
   if not isinstance(E,list) or not E:bad.append(f'{label(b,i)} is empty');continue
   on|={str(e) for e in E};bad+=[f'{label(b,i)}: no event {e!r}' for e in E if e not in N]
  bad+=[f'{n} is in no bank' for n in N if n not in on];count=0
  for x in X:
   F=x.get('files')
   if not isinstance(F,list) or not F:bad.append(f"{x['name']} has no files");continue
   for f in F:
    count+=1
    try:wav(f,x['name'])
    except Unfit as e:bad.append(str(e))
   if x.get('priority') is not None and not number(x['priority']):bad.append(f"{x['name']}: priority {x['priority']!r}")
  raw=engine_file(home);return rows(dict(events=len(X),banks=len(B),files=count,**({'not checkable (SKIPPED)':raw[:4]} if raw else {})),bad),'every event in a bank, every file there and readable',not bad
 def ducking_valid():
  X=block(got('middleware'),'ducking',list);U=buses();R={k:A('duck.'+k) for k in('amount_db','attack_ms','release_ms')};bad=[];seen=set()
  for d in X:
   s,t=d.get('source'),d.get('target');w=f'{s} ducks {t}'
   if s not in U or t not in U:bad.append(f'{w}: no such bus');continue
   if s==t:bad.append(f'{s} ducks itself')
   elif t in (above(s,U) or []):bad.append(f'{w}, which carries it')
   elif s in (above(t,U) or []):bad.append(f'{w}, which is part of it')
   if (s,t) in seen:bad.append(f'{w} twice')
   seen.add((s,t));bad+=[f'{w}: {k} {d[k]}' for k,(a,b) in R.items() if not a-1e-9<=num(d,k,w)<=b+1e-9]
  return rows(dict(ducks=len(X)),bad),f'known buses, {R}, never itself, its parents or its own parts',not bad
 loc=locals();O=judge({c:loc[c] for c in CHECKS});raw=engine_file(path);return O,{**rep,**({'middleware or engine files, not judged':raw} if raw else {})}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('vo_batch','music_set','middleware'),grade);EXT=dict.fromkeys(GRADE,'')
FAULTS=dict(
 vo_batch=dict(subtitle_late='subtitles_in_sync',subtitle_early='subtitles_in_sync',second_cue_late='subtitles_in_sync',subtitles_run_slower='subtitles_in_sync',subtitle_of_another_line='subtitles_readable',text_too_fast='subtitles_readable',one_line_quiet='vo_levels',name_without_number='vo_names',wrong_language_code='vo_names',take_nobody_lists='vo_names'),
 music_set=dict(stem_one_beat_short='stems_whole_bars',stems_ten_ms_short='stems_whole_bars',one_stem_a_little_longer='stems_same_length',stem_late_inside='stems_on_beat',drums_at_another_tempo='stems_on_beat',one_layer_at_another_tempo='stems_same_length',segment_half_a_bar_long='segments_whole_bars',cut_at_once='transitions_on_grid',segment_never_entered='transitions_on_grid',stinger_too_long='stinger_length'),
 middleware=dict(two_masters='bus_tree',buses_in_a_loop='bus_tree',bus_without_its_parent='bus_tree',event_in_no_bank='events_in_banks',file_missing='events_in_banks',music_ducks_itself='ducking_valid',bus_ducks_its_parent='ducking_valid',duck_too_deep='ducking_valid',duck_in_seconds='ducking_valid',key_misspelled='known_keys'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
