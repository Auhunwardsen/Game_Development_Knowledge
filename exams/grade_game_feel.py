"""Grade the numbers behind game feel in a finished feel.json against its resolved_spec.json. grade_game_feel.py FEEL.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails. A folder needs feel.json. All limits come from gameplay.*. Recoil here is a camera curve of a made-up game weapon, nothing else.
FILE. {"tick_hz", "input_buffer_ms", "coyote_ms", "hit_stop": [{"event", "ms", "per_s"}], "recoil": [{"name", "t_ms": [..], "pitch_deg": [..], "yaw_deg": [..], "rest_pitch_deg", "rest_yaw_deg"}], "haptics": [{"event", "per_s", "keys": [{"t_ms", "low", "high"}]}]}. per_s is how often the event comes in the busiest moment of play; the rest angles are where the curve settles, 0 when left out. null for hit_stop, recoil or haptics means switched off on purpose; an empty list is a hole and fails.
 feel_keys: no unknown key at any level, not everything switched off.
 input_buffer, coyote_time: inside the range, and a whole number of ticks (within .05 tick), at least one.
 hit_stop: each freeze at most hit_stop_ms_max; all together, at their rates, at most hit_stop_share_max of the time.
 recoil_curve: judged in two phases. Kick: from the first sample, at or below rest, up to the highest pitch without dropping, within recoil.kick_s_max. Recovery: from the last highest sample down without rising, inside 2% of rest after recoil.recover_s (read between samples) and still there at the end. Yaw follows the same two phases around its own rest, but may lean to either side; a sway under 2% of the pitch is ignored. "Without" allows .2% of the height, counted from the best point so far, so slow drift is found too. Samples lie at most one tick apart, because a bump between two samples can't be seen.
 haptics: strengths inside haptic_amplitude, times that rise, both motors off at the last key, length at most haptic_ms_max, and the running time of all events at their rates at most haptic_duty_max.
Cannot prove: that any of this feels good or fair, that the engine uses these numbers, real input delay of a screen or controller, what a motor does with a strength, or that the declared rates are true."""
import difflib,json,math,pathlib,sys
import numpy as np
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain
from grade_uv_forensics import Unfit,need,show
CHECKS=['feel_keys','input_buffer','coyote_time','hit_stop','recoil_curve','haptics']
KEYS=dict(tick_hz=None,input_buffer_ms=None,coyote_ms=None,hit_stop=[dict.fromkeys(('event','ms','per_s'))],recoil=[dict.fromkeys(('name','t_ms','pitch_deg','yaw_deg','rest_pitch_deg','rest_yaw_deg'))],haptics=[dict(event=None,per_s=None,keys=[dict.fromkeys(('t_ms','low','high'))])])
r3=lambda x:round(float(x),3);number=lambda x:type(x) in(int,float) and math.isfinite(x)
# ---- shared by the four gameplay graders
def table(pairs):
 """A JSON table; a key written twice is an error, because readers disagree on which one counts."""
 d=dict(pairs)
 if len(d)<len(pairs):raise ValueError('the same key twice in one table')
 return d
def parse(raw):return json.loads(raw,object_pairs_hook=table)
def known(J,T,w=''):
 """Unknown keys at every level of J, with the nearest known name. T: key -> None, a table of the same form, or a list of one."""
 if J is None:return []
 if isinstance(T,list):return [x for i,v in enumerate(J) for x in known(v,T[0],f'{w}[{i}]')] if isinstance(J,list) else [f'{w} is not a list']
 if not isinstance(J,dict):return [f'{w or "the file"} is not a table']
 bad=[];w=w and w+'.'
 for k,v in J.items():
  if k not in T:n=difflib.get_close_matches(str(k),T,1,.5);bad.append(f'{w}{k}'[:80]+(f' (did you mean {n[0]}?)' if n else ''))
  elif T[k] is not None:bad+=known(v,T[k],w+k)
 return bad
def keys(J,T,parts):
 """The row of the ..._keys check."""
 bad=known(J,T);off=[k for k in parts if J.get(k,0) is None]
 if all(J.get(k) is None for k in parts):bad.append('nothing found: no part is in use')
 return bad[:8] or f'{len(J)} parts, all known'+(f"; off: {', '.join(off)}" if off else ''),'only known keys, at least one part in use',not bad
def pick(d,k,w,lo=-math.inf,hi=math.inf):
 """A finite number of a table, from lo to hi."""
 x=d.get(k) if isinstance(d,dict) else None
 if not number(x):raise Unfit(f'{w}.{k} is {x!r}, not a number')
 if not lo<=x<=hi:raise Unfit(f'{w}.{k} is {x}, outside {lo} to {hi}')
 return x
def rows(J,k,name='name'):
 """A part that is a list of tables with a name each, none used twice."""
 if k not in J:raise Unfit(f'nothing found: the file has no {k}')
 x=J[k]
 if x is None:raise Skip(f'switched off: {k} is null')
 if not isinstance(x,list) or not x or not all(isinstance(y,dict) for y in x):raise Unfit(f'nothing found: {k} is empty or not a list of tables')
 N=[y.get(name) for y in x]
 if not all(isinstance(n,str) and n.strip() for n in N) or len(set(N))<len(N):raise Unfit(f'{k}: each entry needs its own {name}')
 return x
def span(S,k):
 x=need(S,k)
 if not isinstance(x,list) or len(x)!=2 or not all(map(number,x)) or x[0]>x[1]:raise Unfit(f'{k} is {x!r}, not a range')
 return x
def opened(path,main):
 """The JSON of a file, or of main in a folder."""
 p=pathlib.Path(path);J=parse((p/main if p.is_dir() else p).read_text(encoding='utf-8'))
 if not isinstance(J,dict):raise ValueError('not a table')
 return J
# ---- curves
def phases(t,v,rest):
 """Kick time and recovery time in seconds of a curve that leaves its rest and comes back, and what is wrong with it."""
 d=v-rest;top=d.max();tol=max(1e-9,.002*top);a=int(d.argmax());z=len(d)-1-int(d[::-1].argmax());bad=[]
 if top<=1e-6:return 0,0,['never rises above its rest']
 if a==0:return 0,0,['starts at its highest point: no kick to see']
 if d[0]>.02*top:bad.append('starts above its rest')
 if (np.maximum.accumulate(d[:a+1])-d[:a+1]).max()>tol:bad.append('drops during the kick')
 if (d[a:z+1]<top-tol).any():bad.append('drops between two peaks')
 if (d[z:]-np.minimum.accumulate(d[z:])).max()>tol:bad.append('rises during the recovery')
 far=np.flatnonzero(abs(d)>.02*top);i=int(far[-1])
 if i==len(d)-1:bad.append(f'ends {r3(d[-1])} from its rest');back=t[-1]
 else:g=.02*top*np.sign(d[i]);back=t[i]+(t[i+1]-t[i])*(d[i]-g)/(d[i]-d[i+1])
 return (t[a]-t[0])/1000,(back-t[z])/1000,bad
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 try:S=plain(spec);S=S if isinstance(S,dict) else {};J=opened(path,'feel.json')
 except Exception as e:return broken(CHECKS,e,'a readable feel.json'),{}
 C=lambda k,*a:need(S,'gameplay.'+k,*a);R=lambda k:span(S,'gameplay.'+k);tick=lambda:pick(J,'tick_hz','feel',1,1000)
 def feel_keys():return keys(J,KEYS,('hit_stop','recoil','haptics'))
 def window(k):
  if k not in J:raise Unfit(f'nothing found: the file has no {k}')
  lo,hi=R(k);hz=tick();x=pick(J,k,'feel');n=x*hz/1000;return dict(ms=x,ticks=r3(n)),f'{lo} to {hi} ms, a whole number of ticks at {hz} a second, at least 1',lo-1e-9<=x<=hi+1e-9 and round(n)>=1 and abs(n-round(n))<=.05
 def input_buffer():return window('input_buffer_ms')
 def coyote_time():return window('coyote_ms')
 def hit_stop():
  top=C('hit_stop_ms_max','number');most=C('hit_stop_share_max','number');V={};s=0
  for h in rows(J,'hit_stop','event'):x=pick(h,'ms',h['event'],0);s+=x*pick(h,'per_s',h['event'],0)/1000;V[h['event']]=x
  return dict(ms=V,share=r3(s)),f'each at most {top} ms, together at most {most} of the time',max(V.values())<=top+1e-9 and s<=most+1e-9
 def recoil_curve():
  kick=C('recoil.kick_s_max','number');lo,hi=R('recoil.recover_s');step=1000/tick();V={};ok=True
  for q in rows(J,'recoil'):
   n=q['name'];A=[]
   for k in('t_ms','pitch_deg','yaw_deg'):
    x=q.get(k)
    if not isinstance(x,list) or len(x)<4 or not all(map(number,x)):raise Unfit(f'{n}: {k} is not a list of at least 4 numbers')
    A.append(np.array(x,float))
   t,p,y=A;rp,ry=(pick(q,k,n) if k in q else 0 for k in('rest_pitch_deg','rest_yaw_deg'))
   if not len(t)==len(p)==len(y) or (np.diff(t)<=0).any():raise Unfit(f'{n}: the lists differ in length or the times do not rise')
   bad=[] if np.diff(t).max()<=step*1.001 else [f'samples {r3(np.diff(t).max())} ms apart']
   a,b,w=phases(t,p,rp);bad+=['pitch '+x for x in w]
   if not w and a>kick+1e-6:bad.append('kick too slow')
   if not w and not lo-1e-6<=b<=hi+1e-6:bad.append('recovery too short or too long')
   if abs(y-ry).max()>.02*(p.max()-rp):s=y[int(abs(y-ry).argmax())]-ry;bad+=['yaw '+x for x in phases(t,(y-ry)*np.sign(s),0)[2]]
   ok&=not bad;V[n]=dict(peak_deg=r3(p.max()),kick_s=r3(a),recover_s=r3(b),**(dict(problems=bad[:5]) if bad else {}))
  return V,f'kick rises within {kick} s, then recovery falls to rest in {lo} to {hi} s, samples at most {r3(step)} ms apart',ok
 def haptics():
  lo,hi=R('haptic_amplitude');top=C('haptic_ms_max','number');most=C('haptic_duty_max','number');V={};bad=[];s=0
  for h in rows(J,'haptics','event'):
   n=h['event'];K=h.get('keys')
   if not isinstance(K,list) or len(K)<2:raise Unfit(f'nothing found: {n} needs at least two keys')
   t=np.array([pick(k,'t_ms',n,0) for k in K]);A=np.array([[pick(k,m,n) for m in('low','high')] for k in K])
   if (np.diff(t)<=0).any():bad.append(f'{n}: times do not rise')
   if A.min()<lo or A.max()>hi:bad.append(f'{n}: strength {r3(A.min())} to {r3(A.max())}')
   if A.max()<=0:bad.append(f'{n}: never on')
   if A[-1].any():bad.append(f'{n}: a motor stays on')
   on=(A[:-1]>0).any(1)|(A[1:]>0).any(1);x=float(np.diff(t)[on].sum());s+=x*pick(h,'per_s',n,0)/1000;V[n]=r3(t[-1])
   if t[-1]>top+1e-9:bad.append(f'{n}: too long')
  if s>most+1e-9:bad.append('on for too much of the time')
  return dict(ms=V,duty=r3(s),**(dict(problems=bad[:6]) if bad else {})),f'strength {lo} to {hi}, off at the end, at most {top} ms each, on for at most {most} of the time',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('feel_shooter','feel_brawler','feel_at_limits','feel_plain'),grade);EXT=dict.fromkeys(GRADE,'.json')
FAULTS=dict(
 feel_shooter=dict(recoil_dips_while_kicking='recoil_curve',recoil_bounces_back_up='recoil_curve',recoil_stops_short_of_rest='recoil_curve',recoil_recovers_too_slowly='recoil_curve',recoil_kick_too_slow='recoil_curve',recoil_every_fourth_sample='recoil_curve',recoil_yaw_wobbles='recoil_curve',buffer_between_two_ticks='input_buffer',key_misspelled='feel_keys'),
 feel_brawler=dict(buffer_one_tick_too_long='input_buffer',coyote_one_tick_too_short='coyote_time',freeze_a_little_too_long='hit_stop',freezes_add_up='hit_stop',motor_left_on='haptics',rumble_too_strong='haptics',rumble_adds_up='haptics'),
 feel_at_limits={},feel_plain={})
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
