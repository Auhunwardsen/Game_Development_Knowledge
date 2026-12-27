#!/usr/bin/env python3
"""Five jobs on real files: a gesture on a spoken beat, a folding wing, an uneven screen recording, a live database backup, and room for translated text.
Each does the job the recommended way and the common wrong way; the first must hold and the second must fail.
Usage: APPS_DIR=... python3 lab/file_checks.py lab/report_files.json [SEED]     needs Blender, FFmpeg and, for the text check, one download of the Django package
The text check reads about 90 published translations from that package; nothing in it is run."""
import ast,collections,datetime,json,pathlib,re,shutil,sqlite3,subprocess,sys,tempfile,wave,zipfile
import numpy as np
L=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(L),str(L.parent/'exams')]
import toolbox
from asset_checks import clip,keys
C={}
def check(f):C[f.__name__]=f;return f
def ff(*a):subprocess.run([toolbox.find('ffmpeg'),'-y','-v','error',*map(str,a)],check=True)
@check
def gesture_lands_on_the_beat(w,r):
 """Combined sound and animation: find the pitch peak in the voice file, then read from the exported clip when the hand moves fastest."""
 sr=16000;T=2.4;t=np.arange(int(T*sr))/sr;at=r.uniform(.9,1.6);f=110+70*np.exp(-((t-at)/.12)**2)+r.normal(0,1);x=sum(np.sin(2*np.pi*np.cumsum(f)*k/sr)/k for k in (1,2,3,4))*.2;x=x*(.6+.4*np.sin(2*np.pi*4*t)**2)+r.normal(0,.004,len(t))
 with wave.open(str(w/'v.wav'),'wb') as g:g.setnchannels(1);g.setsampwidth(2);g.setframerate(sr);g.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes())
 with wave.open(str(w/'v.wav')) as g:y=np.frombuffer(g.readframes(g.getnframes()),'<i2')/32768
 n=640;c=[];P=[]
 for i in range(0,len(y)-2*n,80): # pitch from the repeat distance of the wave
  a=y[i:i+n];lag=np.arange(60,200);s=[a@y[i+l:i+l+n]/np.sqrt((a@a)*(y[i+l:i+l+n]@y[i+l:i+l+n])+1e-9) for l in lag];s=np.array(s);l=lag[np.argmax(s>.97*s.max())+np.argmax(s[np.argmax(s>.97*s.max()):][:6])];c.append((i+n/2+l/2)/sr);P.append(sr/l)
 beat=c[int(np.argmax(np.convolve(P,np.ones(5)/5,'same')[3:-3]))+3];m=.33 # seconds from the start of the stroke to its fastest moment
 def go(n,start):
  k=np.arange(0,int(T*60)+1);u=np.clip((k/60-start)/(2*m),0,1);g=clip(w,n,{'Hand':[[int(i),[0,0,float(1+.4*(q*q*(3-2*q)))]] for i,q in zip(k,u)]});a,p=keys(g,'Hand');v=np.linalg.norm(np.diff(p,axis=0),axis=1)/np.diff(a);top=np.flatnonzero(v>.98*v.max());return float((a[top]+a[top+1]).mean()/2)-at
 a,b=go('beat_ok',beat-m),go('beat_bad',beat);return abs(a)<=.05,abs(b)<=.05,f'fastest hand {a*1000:+.0f} ms from the pitch peak when the stroke starts 330 ms early, {b*1000:+.0f} ms when it starts on the word'
@check
def wing_folds_on_the_way_up(w,r):
 """Air force on a stiff wing grows with span cubed and flap speed squared, down-beats lifting and up-beats pushing down."""
 fold=float(r.uniform(.4,.6));F=36
 def go(n,k):
  t=np.arange(F+1)/F;phi=.7*np.cos(2*np.pi*t);up=np.sin(np.pi*np.clip(2*t-1,0,1));b=1-(1-k)*up;g=clip(w,n,{'Tip':[[i,[float(b[i]*np.cos(phi[i])),0,float(b[i]*np.sin(phi[i]))]] for i in range(F+1)]});a,p=keys(g,'Tip');s=np.hypot(p[:,0],p[:,1]);q=np.arctan2(p[:,1],p[:,0]);w_=np.diff(q)/np.diff(a);B=(s[1:]+s[:-1])/2;f=-np.sign(w_)*w_**2*B**3*np.cos((q[1:]+q[:-1])/2);return float(f.sum()/np.abs(f).sum())
 a,b=go('wing_ok',fold),go('wing_bad',1.);return a>.4,b>.4,f'{a:.0%} of the force is left as lift when the span folds to {fold:.0%}, {b:.0%} with a stiff wing'
@check
def uneven_recording_keeps_sync(w,r):
 """A screen recorder writes frames at uneven times. Flash and beep happen together; both are read back from the finished .mp4."""
 d=r.choice([1,1,1,2,3,5],240)/60*np.linspace(.6,1.5,240);t=np.r_[0,np.cumsum(d)][:-1];T=float(d.sum());hit=int(r.integers(170,220));L_=[]
 from PIL import Image
 for n,v in (('dark',10),('light',245)):Image.new('RGB',(64,64),(v,)*3).save(w/f'{n}.png')
 for i,q in enumerate(d):L_+=[f"file '{w/('light' if hit<=i<hit+4 else 'dark')}.png'",f'duration {q:.6f}']
 (w/'l.txt').write_text('\n'.join(L_+[f"file '{w}/dark.png'"]));sr=48000;x=np.zeros(int(T*sr));i=int(t[hit]*sr);x[i:i+4800]=.5*np.sin(2*np.pi*1000*np.arange(4800)/sr)
 with wave.open(str(w/'a.wav'),'wb') as g:g.setnchannels(1);g.setsampwidth(2);g.setframerate(sr);g.writeframes((x*32000).astype('<i2').tobytes())
 def go(n,vf):
  ff('-f','concat','-safe','0','-i',w/'l.txt','-i',w/'a.wav','-vf',vf,'-r','60','-c:v','libx264','-pix_fmt','yuv420p','-c:a','aac',w/f'{n}.mp4');ff('-i',w/f'{n}.mp4','-f','rawvideo','-pix_fmt','gray','-s','8x8',w/'v.raw');ff('-i',w/f'{n}.mp4','-ac','1','-ar',sr,'-f','s16le',w/'a.raw')
  v=np.fromfile(w/'v.raw',np.uint8).reshape(-1,64).mean(1);a=np.fromfile(w/'a.raw','<i2')/32768;return float(np.argmax(v>128)/60-np.argmax(np.abs(a)>.1)/sr)
 a,b=go('sync_ok','fps=60'),go('sync_bad',f'setpts=N/({240/T:.5f}*TB)');return abs(a)<=.034,abs(b)<=.034,f'picture is {a*1000:+.0f} ms from the beep when frames keep their own times, {b*1000:+.0f} ms when they are spread evenly'
@check
def live_database_restores(w,r):
 """A server keeps writing while the backup is made. The backup is opened somewhere else and asked for the last finished trade."""
 p=w/'live.db';db=sqlite3.connect(p);db.execute('pragma journal_mode=wal');db.execute('pragma wal_autocheckpoint=0');db.execute('create table t(id integer primary key,gold int)');n=int(r.integers(50,300))
 with db:db.executemany('insert into t(gold) values(?)',[(int(v),) for v in r.integers(1,99,n)])
 (w/'copy').mkdir();shutil.copy(p,w/'copy/live.db');o=sqlite3.connect(w/'good.db');db.backup(o);o.close()
 def go(f):
  try:q=sqlite3.connect(f);return q.execute('pragma integrity_check').fetchone()[0]=='ok' and q.execute('select count(*) from t').fetchone()[0]
  except sqlite3.DatabaseError as e:return 0
 a,b=go(w/'good.db'),go(w/'copy/live.db');db.close();return a==n,b==n,f"{a} of {n} trades come back from the database's own backup, {b} from a plain copy of the open file"
def catalog(t):
 """Pairs of source and translation from a .po file."""
 for b in re.split(r'\n\s*\n',t):
  if '#, fuzzy' in b or 'msgid_plural' in b:continue
  g=lambda k:''.join(ast.literal_eval(q) for q in re.findall(r'"(?:[^"\\]|\\.)*"',m[1])) if (m:=re.search(k+r'\s+((?:"(?:[^"\\]|\\.)*"\s*)+)',b)) else ''
  a,z=g('msgid'),g('msgstr')
  if a and z:yield a,z
BANDS=[(1,10,3.),(11,20,2.),(21,30,1.8),(31,50,1.6),(51,70,1.7),(71,400,1.3)]
@check
def short_labels_need_the_most_room(w,r):
 """Room per label length from the W3C page, tried on published translations in languages with Latin, Greek or Cyrillic letters."""
 cache=pathlib.Path(toolbox.__dict__.get('APPS') or tempfile.gettempdir())/'django_wheel';cache.mkdir(parents=True,exist_ok=True)
 if not list(cache.glob('*.whl')):subprocess.run([sys.executable,'-m','pip','download','-q','--no-deps','--only-binary',':all:','-d',str(cache),'django'],check=True)
 z=zipfile.ZipFile(next(cache.glob('*.whl')));D=collections.defaultdict(lambda:collections.defaultdict(list));skip={'ja','ko','zh_Hans','zh_Hant','en','en_GB','en_AU','ar','ar_DZ','he','fa','ur','hi','bn','th','ta','te','mr','ne','kn','ml','my','km','ug'}
 for f in z.namelist():
  m=re.search(r'locale/([^/]+)/LC_MESSAGES/django\.po$',f)
  if m and m[1] not in skip:
   for a,b in catalog(z.read(f).decode()):
    for i,(lo,hi,_) in enumerate(BANDS):
     if lo<=len(a)<=hi:D[m[1]][i].append(len(b)/len(a))
 D={k:v for k,v in D.items() if sum(map(len,v.values()))>=200};fit=lambda room:min(float(np.mean([np.mean(np.array(v[i])<=room(i)) for v in D.values() if v[i]])) for i in range(len(BANDS)))
 a,b=fit(lambda i:BANDS[i][2]),fit(lambda i:1.3);J={f'{lo}-{hi}':round(float(np.percentile(np.concatenate([v[i] for v in D.values() if v[i]]),95)),2) for i,(lo,hi,_) in enumerate(BANDS)};n=sum(len(q) for v in D.values() for q in v.values())
 return a>=.9,b>=.9,f'{n} texts in {len(D)} languages: in the worst length group {a:.0%} fit with room by length, {b:.0%} with 30% extra everywhere. 95% need at most this many times the English length: {J}'
def main(a):
 seed=int(a[1]) if len(a)>1 else int(np.random.default_rng().integers(1e6));o={};skip=[toolbox.missing(k) for k in ('blender','ffmpeg') if not toolbox.find(k)]
 for i,(n,f) in enumerate({} if skip else C.items()):
  with tempfile.TemporaryDirectory() as d:ok,bad,why=f(pathlib.Path(d),np.random.default_rng([seed,i]))
  o[n]=dict(recommended=bool(ok),wrong_way=bool(bad),detail=why);print('PASS' if ok and not bad else 'FAIL',n,'|',why)
 for s in skip:print('SKIPPED',s)
 if a:pathlib.Path(a[0]).write_text(json.dumps(dict(date=str(datetime.date.today()),seed=seed,checks=o,skipped=skip,failures=[n for n,v in o.items() if not v['recommended'] or v['wrong_way']]),indent=1)+'\n')
 return any(not v['recommended'] or v['wrong_way'] for v in o.values())
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
