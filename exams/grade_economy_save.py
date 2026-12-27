"""Grade the balance numbers and the save files of a game against its resolved_spec.json. grade_economy_save.py ECONOMY.json|SAVE_FOLDER SPEC.json [--save FILE]; exit 1 when a check fails. A .json is judged for its balance; a folder for its saves, and for its balance too when it holds economy.json. What is not there is named ("not in this file"). All limits come from economy.*. Weapons are made-up game numbers. null for loot, economy, xp, or for weapons and targets means not used.
ECONOMY. {"weapons": [{"name", "damage", "rate_hz", "accuracy", "reload_s", "magazine", "headshot": {"share", "multiplier"} or null}], "targets": [{"name", "health", "armor"}], "loot": [{"table", "rolls", "entries": [{"item", "weight", "rare"}], "pity", "weight_total"}], "economy": {"sources": [{"name", "per_hour", "growth_per_day"}], "sinks": [the same], "hours", "start"}, "xp": {"levels": [..]}}
 accuracy: share of shots that hit; headshot.share: share of hits; armor: share of the damage it takes away. First shot at 0 s, then one every 1/rate_hz, plus reload_s after each magazine. List ordinary targets, not bosses.
 ttk_in_range: the mean time to defeat of every weapon against every target. The verdict uses the exact mean (sums over shots and hits), so chance never decides; a seeded simulation (sim_seeds seeds, sim_confidence bounds) is shown next to it and must agree. ttk_no_dominant: on each target the slowest weapon takes at most ttk_spread_max times the fastest.
 loot_weights: finite, above 0 (a 0 never drops), adding up to weight_total where one is given. loot_rare_wait: within how many pulls 95 of 100 players have any entry marked rare, exact, pity included (pull number pity always has one); a pull opens the table once.
 economy_balance: day by day (24 hours; growth_per_day is a factor, 1 when left out): income grows at most income_growth_max_per_day, sinks take a share of income inside sink_share on every day, the balance never drops below 0 and does rise above it.
 xp_curve: levels holds the total XP at which each level starts; totals rise, and each step costs at most xp_step_ratio_max times its neighbor, up or down.
SAVE FOLDER. v1.json .. vN.json, one sample per version {"version", "data": {..}}; schema.json {"version": N, "fields": {name: {"type": "int|number|text|bool|list|table", "since", "default", "renamed_from", "until"}}, "checksum": {"algorithm", "covers": ["version", "data"]}, "newer_version": "refuse|load", "unknown_fields": "keep|drop", "atomic_write"}; and what the game wrote after loading vN.json: save.json {"version", "checksum", "data"} or save.bin (a line {"version", "checksum"}, then the data as JSON). The checksum is taken over the version in digits and a line feed, then the exact bytes of data; covers names the parts it uses. vN.json needs one field that the schema does not name.
 migrates_forward: every version from save.migrations_from is there; by since, renamed_from (a name or a list) and default each gives all current fields in their type, and no old field goes nowhere. until names the last version of a field that was dropped on purpose; the value shows it.
 round_trip: the save holds exactly the data of vN.json; whole numbers beyond 2^53 must be text, since many readers round them. corruption_found: a reader that follows schema.json opens the save, then spoiled copies: a flipped bit in every byte, cut at every length (at most 4000 of each, evenly spread), each field changed, an older and a newer version. A copy may only be refused or give the very same data. unknown_fields_kept: the unnamed field is still in the save.
Cannot prove: fun, fairness, how real players aim or spend, that the game reads or writes this way, that a write survives a power cut (save.atomic_write is a handoff), or anything about cheating: a checksum finds damage, not intent."""
import hashlib,json,math,pathlib,statistics,sys,zlib
import numpy as np
from grade_game_feel import Skip,Unfit,broken,judge,keys,known,need,number,once,parse,pick,plain,r3,rows,show,span,table
MONEY=['ttk_in_range','ttk_no_dominant','loot_weights','loot_rare_wait','economy_balance','xp_curve'];SAVE=['migrates_forward','round_trip','corruption_found','unknown_fields_kept'];CHECKS=['economy_keys']+MONEY+SAVE
T=lambda s:dict.fromkeys(s.split());FLOW=[T('name per_hour growth_per_day')]
KEYS=dict(weapons=[{**T('name damage rate_hz accuracy reload_s magazine'),'headshot':T('share multiplier')}],targets=[T('name health armor')],loot=[dict(table=None,rolls=None,entries=[T('item weight rare')],pity=None,weight_total=None)],economy=dict(sources=FLOW,sinks=FLOW,hours=None,start=None),xp=T('levels'))
FORM={**T('version fields newer_version unknown_fields atomic_write'),'checksum':T('algorithm covers')};FIELD=T('type since default renamed_from until')
SHOTS=20000;RUNS=64;SAFE=2**53-1
whole=lambda x,lo=1:type(x) is int and x>=lo
# ---- time to defeat
def exact(w,t):
 """Mean and spread in seconds until the health is gone, and a number of shots that is practically always enough."""
 n=w['name'];h=w.get('headshot') or dict(share=0,multiplier=1);life=pick(t,'health',t['name'],1e-9);keep=1-pick(t,'armor',t['name'],0,.99);body=pick(w,'damage',n,1e-9)*keep;head=body*pick(h,'multiplier',n,1e-9);s=pick(h,'share',n,0,1);a=pick(w,'accuracy',n,1e-9,1);gap=1/pick(w,'rate_hz',n,1e-9);load=pick(w,'reload_s',n,0);mag=w.get('magazine')
 if not whole(mag):raise Unfit(f'{n}: magazine is {mag!r}')
 low=min([body]*(s<1)+[head]*(s>0));most=math.ceil(life/low)
 if most>2000:raise Unfit(f"{n} needs up to {most} hits for {t['name']}")
 S=[];P=np.array([1.]) # P: heads among j hits; S[j]: chance that j hits are not enough
 for j in range(most+1):
  k=np.arange(j+1);S.append(P[(j-k)*body+k*head<life*(1-1e-9)].sum());P=np.r_[P*(1-s),0]+np.r_[0,P*s]
 S=np.array(S);H=np.zeros(most+1);H[0]=1;at=lambda i:i*gap+i//mag*load;m=q=0;i=0
 while (left:=float(H@S))>1e-13: # chance that shot i+1 is still needed
  if i:m+=left*(at(i)-at(i-1));q+=left*(at(i)**2-at(i-1)**2)
  G=H*(1-a);G[1:]+=H[:-1]*a;H=G;i+=1
  if i>SHOTS:raise Unfit(f"{n} needs over {SHOTS} shots for {t['name']}")
 return m,math.sqrt(max(0,q-m*m)),max(i,1),(body,head,s,a,at)
def simulate(d,life,shots,seeds,tag):
 """Times to defeat from seeded random shots, RUNS per seed."""
 body,head,s,a,at=d;clock=np.array([at(i) for i in range(shots)]);O=[]
 for k in range(seeds):
  r=np.random.default_rng([k,*tag]);done=np.zeros(RUNS);left=np.full(RUNS,life*(1-1e-9));live=np.arange(RUNS);i=0
  while len(live) and i<shots:
   n=min(32,shots-i);hit=r.random((len(live),n))<a;harm=np.cumsum(hit*np.where(r.random((len(live),n))<s,head,body),1);dead=harm>=left[live,None];end=dead.any(1);done[live[end]]=clock[i+dead[end].argmax(1)];left[live]-=harm[:,-1];live=live[~end];i+=n
  done[live]=clock[-1];O.append(done)
 return np.concatenate(O)
def agree(seen,want,sd,reach,n,w):
 """The simulation may leave the formula only as far as chance allows once in a billion (Bernstein's bound)."""
 if abs(seen-want)>math.sqrt(42*sd*sd/n)+14*reach/n+1e-9:raise Unfit(f'{w}: simulation {seen} and formula {want} disagree')
# ---- saves
def members(b):
 """{key: (value, its exact bytes)} of a JSON table."""
 s=b.decode();skip=lambda i:i+len(s[i:])-len(s[i:].lstrip(' \t\r\n'));dec=json.JSONDecoder(object_pairs_hook=table,parse_constant=refuse);O={};i=skip(0)
 if s[i:i+1]!='{':raise ValueError('not a table')
 i=skip(i+1)
 while True:
  k,i=dec.raw_decode(s,i);i=skip(i)
  if s[i:i+1]!=':' or not isinstance(k,str) or k in O:raise ValueError('broken table')
  a=skip(i+1);v,i=dec.raw_decode(s,a);O[k]=(v,s[a:i].encode());i=skip(i)
  if s[i:i+1]=='}':break
  if s[i:i+1]!=',':raise ValueError('broken table')
  i=skip(i+1)
 if skip(i+1)!=len(s):raise ValueError('text after the end')
 return O
def refuse(x):raise ValueError(f'{x} is not JSON')
canon=lambda x:json.dumps(x,sort_keys=True)
SUM=dict(sha256=lambda b:hashlib.sha256(b).hexdigest(),sha1=lambda b:hashlib.sha1(b).hexdigest(),md5=lambda b:hashlib.md5(b).hexdigest(),crc32=lambda b:f'{zlib.crc32(b):08x}')
class Reader:
 """Opens a save the way schema.json says the game does."""
 def __init__(s,D,binary):
  c=D.get('checksum') or {};s.binary=binary;s.how=c.get('algorithm');s.covers=c.get('covers') or [];s.now=D['version'];s.newer=D.get('newer_version')
  if s.how is not None and s.how not in SUM:raise Unfit(f'checksum algorithm {s.how!r} is not one of {", ".join(SUM)}')
  if not isinstance(s.covers,list) or not set(s.covers)<={'version','data'}:raise Unfit('checksum.covers names version and data only')
 def digest(s,v,raw):return SUM[s.how]((f'{v}\n'.encode() if 'version' in s.covers else b'')+(raw if 'data' in s.covers else b''))
 def split(s,b):
  if s.binary:h,_,raw=b.partition(b'\n');M=members(h);return M,raw
  M=members(b);return M,M.pop('data')[1]
 def pack(s,v,raw,sum_=None):
  sum_=sum_ or (s.digest(v,raw) if s.how else '');h=json.dumps(dict(version=v,checksum=sum_));return h.encode()+b'\n'+raw if s.binary else h[:-1].encode()+b', "data": '+raw+b'}'
 def open(s,b):
  """(version, data); an error means refused."""
  M,raw=s.split(b);v=M['version'][0]
  if set(M)-({'checksum'} if s.how is None else set())!={'version'}|({'checksum'} if s.how else set()):raise ValueError('unknown parts')
  if not whole(v):raise ValueError(f'version {v!r}')
  if s.how and M['checksum'][0]!=s.digest(v,raw):raise ValueError('checksum does not fit')
  if v>s.now and s.newer!='load':raise ValueError(f'version {v} is newer than {s.now}')
  d=json.loads(raw.decode(),object_pairs_hook=table,parse_constant=refuse)
  if not isinstance(d,dict):raise ValueError('data is not a table')
  return v,d
def fits(v,t):
 k=type(v);return dict(int=k is int and abs(v)<=SAFE,number=number(v) and abs(v)<=(SAFE if k is int else math.inf),text=k is str,bool=k is bool,list=k is list,table=k is dict)[t]
def migrate(v,d,F,extra):
 """The data of an old version in today's shape, what goes wrong, and what was dropped on purpose."""
 O={};bad=[];used=set();gone=[]
 for n,f in F.items():
  since=f.get('since',1);end=f.get('until')
  if end is not None:
   if n in d and v<=end:used.add(n);gone.append(n)
   continue
  if v>=since:src=[n]
  else:o=f.get('renamed_from') or [];src=[x for x in ([o] if isinstance(o,str) else o) if x in d]
  if len(src)>1:bad.append(f'v{v}: {n} has two older names');continue
  if src and src[0] in d:O[n]=d[src[0]];used.add(src[0])
  elif src or 'default' not in f:bad.append(f'v{v}: no {n}'+('' if src else ' and no default'));continue
  else:O[n]=f['default']
  if not fits(O[n],f['type']):bad.append(f'v{v}: {n} is {json.dumps(O[n])[:24]}, not a safe {f["type"]}')
 for n in d:
  if n not in used:
   if n in extra:O[n]=d[n]
   else:bad.append(f'v{v}: {n} goes nowhere')
 return O,bad,gone
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 p=pathlib.Path(path);folder=p.is_dir();J=D=None
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {}
  if not folder or (p/'economy.json').is_file():J=parse((p/'economy.json' if folder else p).read_text(encoding='utf-8'))
  if folder:D=parse((p/'schema.json').read_text(encoding='utf-8'))
  assert all(x is None or isinstance(x,dict) for x in(J,D)),'not a table'
 except Exception as e:return broken(CHECKS,e,'a readable economy .json, or folder with schema.json'),{}
 C=lambda k,*a:need(S,'economy.'+k,*a)
 def part(k,name=None):
  if J is None:raise Skip('not in this file: no economy.json here')
  if name:return rows(J,k,name)
  if k in J and J[k] is None:raise Skip(f'switched off: {k} is null')
  if not isinstance(J.get(k),dict) or not J[k]:raise Unfit(f'nothing found: the file has no {k}')
  return J[k]
 def economy_keys():
  bad=[];n='parts'
  if J is not None:v,l,ok=keys(J,KEYS,('weapons','loot','economy','xp'));bad+=[] if ok else v;n=v
  if D is not None:
   bad+=known(D,FORM,'schema');F=D.get('fields');bad+=[x for k,f in (F if isinstance(F,dict) else {}).items() for x in known(f,FIELD,f'schema.fields.{k}')];n=f'schema with {len(F or ())} fields' if J is None else n
  return bad[:8] or n,'only known keys, at least one part in use',not bad
 # ---- balance
 @once
 def times():
  W=part('weapons','name');G=part('targets','name');seeds=C('sim_seeds','number');c=C('sim_confidence','number');z=statistics.NormalDist().inv_cdf(.5+c/2);O={};sim={}
  if not whole(seeds) or seeds>1000:raise Unfit(f'sim_seeds {seeds} is not 1 to 1000')
  for i,w in enumerate(W):
   for j,t in enumerate(G):
    m,sd,n,d=exact(w,t);x=simulate(d,t['health'],n,seeds,(i,j));e=float(x.mean());agree(e,m,sd,d[4](n),len(x),f"{w['name']} against {t['name']}");O[w['name'],t['name']]=m;b=z*sd/math.sqrt(len(x));sim[w['name'],t['name']]=[r3(e-b),r3(e+b)]
  return O,sim
 def ttk_in_range():
  O,sim=times();lo,hi=span(S,'economy.ttk_s');out=[f'{w} against {t}: {r3(x)}' for (w,t),x in O.items() if not lo-1e-9<=x<=hi+1e-9];a,b=min(O,key=O.get),max(O,key=O.get);say=lambda k:dict(who=' against '.join(k),mean_s=r3(O[k]),simulated=sim[k]);return dict(pairs=len(O),fastest=say(a),slowest=say(b),**(dict(outside=out[:6]) if out else {})),f'exact mean time to defeat {lo} to {hi} s for every pair',not out
 def ttk_no_dominant():
  O,_=times();top=C('ttk_spread_max','number');W={w for w,_ in O};X={}
  for (_,t),v in O.items():X.setdefault(t,[]).append(v)
  V={t:r3(max(x)/max(min(x),1e-9)) for t,x in X.items()}
  return V if len(W)>1 else 'one weapon, nothing to compare',f'slowest weapon at most {top} times the fastest, per target',all(max(x)<=min(x)*top*(1+1e-9) for x in X.values())
 @once
 def loot():
  O={};bad=[];tol=C('loot_weight_sum_tolerance','number')
  for t in part('loot','table'):
   n=t['table'];E=t.get('entries')
   if not whole(t.get('rolls')):raise Unfit(f"{n}: rolls is {t.get('rolls')!r}")
   if not isinstance(E,list) or not E or not all(isinstance(e,dict) and isinstance(e.get('item'),str) for e in E):raise Unfit(f'nothing found: {n} has no entries with an item each')
   W=[e.get('weight') for e in E];odd=[f"{n}: {e['item']} weight {x}" for e,x in zip(E,W) if not number(x) or x<=0];bad+=odd
   if not odd and t.get('weight_total') is not None and abs(math.fsum(W)-pick(t,'weight_total',n))>tol*max(1,abs(t['weight_total'])):bad.append(f"{n}: adds up to {math.fsum(W)}, not {t['weight_total']}")
   O[n]=(t,E,W,not odd)
  return O,bad
 def loot_weights():O,bad=loot();return dict(tables=len(O),entries=sum(len(o[1]) for o in O.values()),**(dict(problems=bad[:6]) if bad else {})),'every weight a number above 0, sums as declared',not bad
 def loot_rare_wait():
  O,_=loot();top=C('rare_wait_p95_max','number');seeds=C('sim_seeds','number');V={};bad=[]
  for i,(n,(t,E,W,ok)) in enumerate(O.items()):
   if not ok:raise Unfit(f'{n}: the weights are not usable')
   if not all(type(e.get('rare')) is bool for e in E):raise Unfit(f'{n}: every entry must say rare true or false')
   pity=t.get('pity');R=np.array([e['rare'] for e in E])
   if pity is not None and (not whole(pity) or not R.any()):bad.append(f'{n}: pity {pity!r}'+('' if R.any() else ' without a rare entry'));continue
   if not R.any():continue
   Q=np.array(W,float)/math.fsum(W);p=float(Q[R].sum());miss=t['rolls']*math.log1p(-p) if p<1-1e-12 else -math.inf;wait=1 if miss==-math.inf else max(1,math.ceil(math.log(.05)/miss-1e-9));wait=min(wait,pity or wait);V[n]=dict(chance_per_pull=round(-math.expm1(miss),6),pulls=wait)
   if wait>top:bad.append(f'{n}: {wait} pulls')
   runs=min(seeds*RUNS,int(2.5e5/(wait*t['rolls'])))
   if runs>=100:
    r=np.random.default_rng([i,seeds]);k=np.minimum(np.searchsorted(np.cumsum(Q),r.random((runs,wait*t['rolls'])),'right'),len(Q)-1);g=R[k];got=float(g.any(1).mean());c=-math.expm1(miss*wait) if miss>-math.inf else 1.;agree(float(g.mean()),p,math.sqrt(p*(1-p)),1,g.size,n);agree(got,c,math.sqrt(c*(1-c)),1,runs,n);V[n]['simulated']=1. if pity==wait else r3(got)
  if not V and not bad:raise Skip('not used: every entry says rare false')
  return {**V,**(dict(problems=bad[:6]) if bad else {})},f'95 of 100 players have a rare entry within {top} pulls',not bad
 def economy_balance():
  e=part('economy');up=C('income_growth_max_per_day','number');lo,hi=span(S,'economy.sink_share');h=pick(e,'hours','economy',1e-9,24*3650);gold=start=pick(e,'start','economy',0);N=math.ceil(h/24-1e-9);d=np.arange(N);flow=lambda k:np.sum([pick(x,'per_hour',x['name'],0)*float(pick(x,'growth_per_day',x['name'],0,100) if 'growth_per_day' in x else 1)**d for x in rows(e,k)],0)
  with np.errstate(all='ignore'):I,O=flow('sources'),flow('sinks')
  if not np.isfinite(I).all() or not np.isfinite(O).all():raise Unfit('income or sinks grow beyond any number')
  if I.min()<=0:return dict(income_per_hour=0),'income on every day',False
  g=float((I[1:]/I[:-1]).max()) if N>1 else 1.;s=O/I;len_=np.minimum(24,h-24*d);G=start+np.cumsum((I-O)*len_);eps=1e-9*max(1,start,float((I*len_).sum()));bad=[]
  if g>up+1e-9:bad.append('income runs away')
  if s.min()<lo-1e-9:bad.append('sinks take too little: money piles up')
  if s.max()>hi+1e-9:bad.append('sinks take too much')
  if G.min()<-eps:bad.append(f'broke on day {int((G<-eps).argmax())+1}')
  if max(G.max(),start)<=eps:bad.append('nothing can ever be saved')
  return dict(days=N,income_growth=round(g,4),sink_share=[r3(s.min()),r3(s.max())],lowest=r3(min(start,G.min())),end=r3(G[-1]),**(dict(problems=bad) if bad else {})),f'income grows at most {up} a day, sinks {lo} to {hi} of income every day, the balance never below 0 and at some time above it',not bad
 def xp_curve():
  L=part('xp').get('levels');top=C('xp_step_ratio_max','number')
  if not isinstance(L,list) or len(L)<3 or not all(map(number,L)):raise Unfit('nothing found: xp.levels needs at least 3 numbers')
  s=np.diff(L if L[0]==0 else [0,*L])
  if L[0]<0 or (s<=0).any():return f'level {int((s<=0).argmax())+1+(L[0]==0)} starts no higher than the one before','totals that rise',False
  q=s[1:]/s[:-1];x=float(np.maximum(q,1/q).max()) if len(q) else 1.;return dict(levels=len(L),largest_step_ratio=r3(x)),f'totals that rise, neighbor steps at most {top} times each other',x<=top+1e-9
 # ---- saves
 @once
 def form():
  if D is None:raise Skip('not in this file: no saves here; grade the folder')
  N,F=D.get('version'),D.get('fields')
  if not whole(N) or N>10000:raise Unfit(f'schema version is {N!r}')
  if not isinstance(F,dict) or not F or not all(isinstance(f,dict) for f in F.values()):raise Unfit('nothing found: the schema has no fields')
  for n,f in F.items():
   if f.get('type') not in('int','number','text','bool','list','table'):raise Unfit(f"{n}: type {f.get('type')!r}")
   if not whole(f.get('since',1)) or f.get('since',1)>N or 'until' in f and not(whole(f['until']) and f['until']<N):raise Unfit(f'{n}: since or until does not fit version {N}')
   o=f.get('renamed_from') or []
   if not isinstance(o,(str,list)) or isinstance(o,list) and not all(isinstance(x,str) for x in o):raise Unfit(f'{n}: renamed_from is not a name or a list of names')
   if 'default' in f and not fits(f['default'],f['type']):raise Unfit(f"{n}: default {f['default']!r} is not {f['type']}")
  return N,F
 @once
 def samples():
  N,F=form();a=C('save.migrations_from','number');must=C('save.version_required','bool');O={}
  for v in range(a,N+1):
   f=p/f'v{v}.json'
   if not f.is_file():raise Unfit(f'nothing found: no {f.name}')
   j=json.loads(f.read_text(encoding='utf-8'),object_pairs_hook=table,parse_constant=refuse)
   if not isinstance(j,dict) or not isinstance(j.get('data'),dict) or set(j)-{'version','data'}:raise Unfit(f'{f.name} is not {{version, data}}')
   if type(j.get('version')) is not int and (must or 'version' in j) or j.get('version',v)!=v:raise Unfit(f"{f.name} says version {j.get('version')!r}")
   O[v]=j['data']
  if N not in O:raise Unfit(f'nothing found: migrations start at {a}, the schema is at {N}')
  return N,F,O,set(O[N])-set(F)
 @once
 def saved():
  form();f=[q for q in(p/'save.json',p/'save.bin') if q.is_file()]
  if len(f)!=1:raise Unfit('nothing found: no save.json or save.bin' if not f else 'both save.json and save.bin')
  R=Reader(D,f[0].suffix=='.bin');b=f[0].read_bytes()
  if len(b)>2_000_000:raise Unfit('the sample save is over 2 MB; save a small game')
  try:v,d=R.open(b)
  except Exception as e:raise Unfit(f'the save is refused by its own rules: {type(e).__name__} {e}'[:160])
  return R,b,v,d
 def migrates_forward():
  N,F,O,extra=samples();bad=[];gone={}
  for v,d in O.items():
   _,w,g=migrate(v,d,F,extra);bad+=w
   if g:gone[f'v{v}']=g
  return dict(versions=list(O)[:12],**(dict(dropped_on_purpose=gone) if gone else {}),**(dict(problems=bad[:6]) if bad else {})),'each version gives every current field in its type, and nothing old goes nowhere',not bad
 def round_trip():
  N,F,O,extra=samples();R,b,v,d=saved();w=O[N];bad=[] if v==N else [f'the save has version {v}, not {N}']
  bad+=[f"{k}: {str(w.get(k,'nothing'))[:24]} became {str(d.get(k,'nothing'))[:24]}" for k in {**w,**d} if (k in F or k not in w) and canon(w.get(k,refuse.__name__))!=canon(d.get(k,refuse.__name__))]
  bad+=[f'{k}: {str(x)[:24]} is not a safe {F[k]["type"]}' for k,x in d.items() if k in F and not fits(x,F[k]['type'])]
  if canon(R.open(R.pack(v,R.split(b)[1]))[1])!=canon(d):bad.append('a second save differs')
  return dict(fields=len(d),**(dict(problems=bad[:6]) if bad else {})),f'the data of v{N}.json, value for value, in safe types',not bad
 def corruption_found():
  R,b,v,d=saved();ask=C('save.checksum',None,True);atomic=C('save.atomic_write','bool',True);same=v,canon(d);M,raw=R.split(b);old=M['checksum'][0] if R.how else '';bad=[];count=0
  if ask and R.how!=ask:bad.append(f'checksum is {R.how!r}')
  def test(name,c):
   nonlocal count;count+=1
   try:x=R.open(c)
   except Exception:return
   if (x[0],canon(x[1]))!=same:bad.append(f'{name} is accepted')
  at=lambda n:sorted({int(i) for i in np.linspace(0,n-1,min(n,4000))})
  for i in at(len(b)):c=bytearray(b);c[i]^=1<<(i*5+i//8)%8;test(f'a flipped bit in byte {i}',bytes(c))
  for i in at(len(b)):test(f'a file cut to {i} bytes',b[:i])
  for k,x in d.items():y=dict(d);y[k]=not x if type(x) is bool else x+1 if number(x) else [x];test(f'a changed {k}',R.pack(v,json.dumps(y).encode(),old))
  if v>1:test(f'version {v-1} written over {v}',R.pack(v-1,raw,old))
  test(f'a save of the newer version {R.now+1}',R.pack(R.now+1,raw));n=len(bad);return dict(copies=count,**(dict(problems=list(dict.fromkeys(bad[-2:]+bad))[:4],count=n) if bad else {}),atomic_write='not graded here: '+('asked for, ' if atomic else 'not asked for, ')+f"schema says {D.get('atomic_write')}"),f'every spoiled copy refused, checksum {ask}',not bad
 def unknown_fields_kept():
  N,F,O,extra=samples();R,b,v,d=saved()
  if not extra:raise Unfit(f'nothing found: v{N}.json needs one field that the schema does not name')
  bad=[f'{k} is lost or changed' for k in sorted(extra) if k not in d or canon(d[k])!=canon(O[N][k])]
  if D.get('unknown_fields')!='keep':bad.append(f"the schema says {D.get('unknown_fields')!r}")
  return dict(unnamed=sorted(extra)[:6],**(dict(problems=bad[:6]) if bad else {})),'fields the schema does not name stay in the save',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('economy_balance_sheet','economy_at_limits','save_folder','save_first_version'),grade);EXT=dict(economy_balance_sheet='.json',economy_at_limits='.json',save_folder='',save_first_version='')
FAULTS=dict(
 economy_balance_sheet=dict(one_weapon_too_slow='ttk_in_range',reload_after_every_shot='ttk_in_range',one_weapon_wins_everywhere='ttk_no_dominant',item_that_never_drops='loot_weights',negative_weight='loot_weights',weights_miss_their_total='loot_weights',rare_item_out_of_reach='loot_rare_wait',income_runs_away='economy_balance',sinks_fall_behind='economy_balance',broke_before_the_end='economy_balance',nothing_can_be_saved='economy_balance',level_costs_triple='xp_curve',steps_listed_as_totals='xp_curve',key_misspelled='economy_keys'),
 economy_at_limits={},
 save_folder=dict(rename_forgotten='migrates_forward',new_field_without_default='migrates_forward',old_version_missing='migrates_forward',level_became_text='migrates_forward',one_value_lost='round_trip',id_saved_as_number='round_trip',one_byte_damaged='corruption_found',version_not_in_checksum='corruption_found',weak_checksum='corruption_found',no_checksum='corruption_found',newer_save_is_loaded='corruption_found',unknown_field_dropped='unknown_fields_kept'),
 save_first_version={})
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
