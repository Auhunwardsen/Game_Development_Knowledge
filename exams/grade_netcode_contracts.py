"""Grade the network plan of a multiplayer game in a finished net.json against its resolved_spec.json. grade_netcode_contracts.py NET.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails. A folder needs net.json. All limits come from netcode.*.
FILE. {"tick_hz", "snapshot_hz", "players", "payload_bytes", "entities": [{"name", "count", "tier", "relevancy_m", "id_bits", "fields": [{"name", "bits", "owner": "server|client_input", "predicted", "rate_hz"}]}], "tiers": [{"name", "priority", "rate_hz"}], "input": {"bits", "redundancy", "seq", "tick", "extra_bits"}, "snapshot": {"ack", "tick", "extra_bits"}, "history_ticks", "rtt_ms_design", "lag_compensation_ms"}
 count: the most of this kind that one client can be sent at a time. relevancy_m: how near it must be, null for always. bits: after packing. payload_bytes: where the game splits packets, the spec's limit when left out. id_bits and extra_bits (sequence numbers, acks, ticks per message): 0 when left out, and then the value says they were not counted. A larger priority matters more.
 net_keys: no unknown key at any level. tick_rates: both rates are those of the spec.
 bandwidth: exact, for one client. Down: of S snapshots a second, number k carries a field of rate f when floor((k+1)f/S) > floor(kf/S), so equal rates go out together, which is the worst case; its bits are rounded up to bytes, split into packets, and each packet pays netcode.header_bytes. The busiest whole second counts, over a window in which all rates come round (at most 60 s). Up: one message per tick with the input repeated redundancy times. packet_size: the split is at most payload_max_bytes, and one update of one entity and one input message each fit into one packet.
 tiers_ordered: enough tiers in use, each priority once, a higher priority is never slower, every entity in a known tier, no field faster than its tier, no tier faster than the snapshots, relevancy above 0 or null.
 prediction_schema: inputs carry sequence and tick, snapshots carry the tick and the last input they include; something is predicted; the server owns every predicted field; what clients own fits into the input message.
 history_covers_rtt: the client keeps its inputs at least reconcile_history_ticks_min ticks and until the server's answer can be back: rtt_ms_design plus history_margin_ms, or plus one snapshot gap and one tick where that is longer, because an input that just missed a snapshot waits for the next one. lag_compensation: from 0 (off) to lag_compensation_ms_max.
Cannot prove: real traffic, loss, jitter or delay, compression, resends, what encryption or the engine adds, that count is the true worst case, that the design delay fits real players, that corrections look smooth, or that the game is fair or safe from cheating."""
import math,sys
from fractions import Fraction
import numpy as np
from grade_game_feel import Unfit,broken,judge,keys,need,number,once,opened,pick,plain,r3,rows,show
CHECKS=['net_keys','tick_rates','bandwidth','packet_size','tiers_ordered','prediction_schema','history_covers_rtt','lag_compensation']
T=lambda s:dict.fromkeys(s.split())
KEYS=dict(**T('tick_hz snapshot_hz players payload_bytes history_ticks rtt_ms_design lag_compensation_ms'),entities=[dict(**T('name count tier relevancy_m id_bits'),fields=[T('name bits owner predicted rate_hz')])],tiers=[T('name priority rate_hz')],input=T('bits redundancy seq tick extra_bits'),snapshot=T('ack tick extra_bits'))
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 try:S=plain(spec);S=S if isinstance(S,dict) else {};J=opened(path,'net.json')
 except Exception as e:return broken(CHECKS,e,'a readable net.json'),{}
 def C(k,lo=0):
  x=need(S,'netcode.'+k,'number')
  if type(x) is not int or x<lo:raise Unfit(f'netcode.{k} is {x!r}, not a whole number from {lo}')
  return x
 def count(d,k,w,lo=1,hi=10**7):
  x=pick(d,k,w,lo,hi)
  if type(x) is not int:raise Unfit(f'{w}.{k} is {x}, not a whole number')
  return x
 extra=lambda d,k,w:count(d,k,w,0) if k in d else 0
 def part(k):
  if not isinstance(J.get(k),dict):raise Unfit(f'nothing found: the file has no {k}')
  return J[k]
 def rate(d,w):return Fraction(str(pick(d,'rate_hz',w,.001,1000)))
 split=lambda n,p:max(1,-(-n//p)) # packets for n bytes
 cut=lambda:count(J,'payload_bytes','net',16,65507) if 'payload_bytes' in J else C('payload_max_bytes',1)
 def net_keys():return keys(J,KEYS,('entities','tiers','input','snapshot'))
 def tick_rates():
  a,b=(count(J,k,'net',1,1000) for k in('tick_hz','snapshot_hz'));x,y=C('tick_hz',1),C('snapshot_hz',1);return [a,b],f'[ticks, snapshots] a second: {[x,y]}',[a,b]==[x,y]
 @once
 def things():
  O=[]
  for e in rows(J,'entities'):
   n=e['name'];F=[(f['name'],count(f,'bits',f'{n}.{f["name"]}'),rate(f,f'{n}.{f["name"]}'),f) for f in rows(e,'fields')];O.append((n,count(e,'count',n),extra(e,'id_bits',n),F,e))
  return O
 @once
 def message():i=part('input');return count(i,'bits','input'),count(i,'redundancy','input',1,1000),extra(i,'extra_bits','input')
 def bandwidth():
  E=things();hz=count(J,'snapshot_hz','net',1,1000);p=cut();h=C('header_bytes');down,up=C('bytes_down_per_s_max',1),C('bytes_up_per_s_max',1);R={f[2] for e in E for f in e[3]};W=next((w for w in range(1,60) if all((r*w).denominator==1 for r in R)),60);k=np.arange(W*hz+1);due={r:np.diff(k*r.numerator//(r.denominator*hz)).clip(0,1).astype(bool) for r in R};bits=np.full(W*hz,extra(part('snapshot'),'extra_bits','snapshot'),np.int64)
  for n,c,i,F,_ in E:bits+=c*(sum(b*due[r] for _,b,r,_ in F)+i*np.any([due[f[2]] for f in F],0))
  size=(bits+7)//8;packs=np.maximum(1,-(-size//p));sec=(size+packs*h).reshape(W,hz).sum(1);d=int(sec.max());b,q,x=message();n=(b*q+x+7)//8;t=count(J,'tick_hz','net',1,1000);u=(n+split(n,p)*h)*t;free=[k for k,v in (('entity ids',any(e[2] for e in E)),('snapshot extras','extra_bits' in J['snapshot']),('input extras','extra_bits' in J['input'])) if not v]
  return dict(down=d,up=u,largest_snapshot=int(size.max()),packets_in_it=int(packs.max()),headers_down=int(packs.reshape(W,hz).sum(1).max()*h),**(dict(not_counted=free) if free else {})),f'busiest second of one client: at most {down} bytes down, {up} up, {h} bytes of headers per packet counted',d<=down and u<=up
 def packet_size():
  p,top=cut(),C('payload_max_bytes',1);b,q,x=message();V=dict(split_at=p if 'payload_bytes' in J else f'{p} (not in the file, taken from the spec)',input=(b*q+x+7)//8);z,n=max(((sum(f[1] for f in F)+i+7)//8,n) for n,_,i,F,_ in things());V['largest_entity']=[n,z];return V,f'packets of at most {top} bytes, one entity and one input message fit into one',p<=top and z<=min(p,top) and V['input']<=min(p,top)
 def tiers_ordered():
  G={t['name']:(pick(t,'priority',t['name']),rate(t,t['name'])) for t in rows(J,'tiers')};least=C('priority_tiers_min',1);hz=count(J,'snapshot_hz','net',1,1000);bad=[];used=set()
  for n,_,_,F,e in things():
   t=e.get('tier')
   if not isinstance(t,str) or t not in G:bad.append(f'{n}: no tier {t!r}');continue
   used.add(t);bad+=[f'{n}.{f}: {float(r)} Hz in a tier of {float(G[t][1])}' for f,_,r,_ in F if r>G[t][1]]
   if 'relevancy_m' not in e or e['relevancy_m'] is not None and not(number(e['relevancy_m']) and e['relevancy_m']>0):bad.append(f"{n}: relevancy {e.get('relevancy_m')!r}")
  O=sorted(G.items(),key=lambda x:-x[1][0]);bad+=[f'{b} matters less than {a} but is faster' for (a,x),(b,y) in zip(O,O[1:]) if y[1]>x[1]]+[f'{a} and {b} have one priority' for (a,x),(b,y) in zip(O,O[1:]) if x[0]==y[0]]+[f'{a}: faster than the snapshots' for a,x in O if x[1]>hz]
  if len(used)<least:bad.append(f'{len(used)} tiers in use')
  return dict(rates={a:float(x[1]) for a,x in O[:8]},in_use=len(used),**(dict(problems=bad[:6]) if bad else {})),f'at least {least} tiers in use, higher priority never slower, every entity in one',not bad
 def prediction_schema():
  i,s=part('input'),part('snapshot');bad=[f'{w}.{k} is not true' for w,d,K in(('input',i,('seq','tick')),('snapshot',s,('ack','tick'))) for k in K if d.get(k) is not True];n=0;b,_,_=message()
  for e,_,_,F,_ in things():
   for f,_,_,d in F:
    if d.get('owner') not in('server','client_input'):bad.append(f"{e}.{f}: owner {d.get('owner')!r}")
    if type(d.get('predicted')) is not bool:bad.append(f'{e}.{f}: predicted not said')
    if d.get('predicted') is True:
     n+=1
     if d.get('owner')!='server':bad.append(f'{e}.{f}: predicted, but the server does not own it')
   x=sum(z for _,z,_,d in F if d.get('owner')=='client_input')
   if x>b:bad.append(f'{e}: {x} bits owned by the client, the input holds {b}')
  if not n:bad.append('nothing found: no field is predicted')
  return dict(predicted=n,**(dict(problems=bad[:6]) if bad else {})),'input: sequence and tick; snapshot: tick and last input; predicted fields owned by the server',not bad
 def history_covers_rtt():
  t,s=(count(J,k,'net',1,1000) for k in('tick_hz','snapshot_hz'));n=count(J,'history_ticks','net',0);rtt=pick(J,'rtt_ms_design','net',1,10000);least=C('reconcile_history_ticks_min',1);m=C('history_margin_ms');gap=1000/s+1000/t;need_=rtt+max(m,gap);return dict(ticks=n,ms=r3(1000*n/t)),f'at least {least} ticks and {r3(need_)} ms: delay {rtt}, then '+(f'the margin of {m}' if m>=gap else f'one snapshot gap and one tick, {r3(gap)}, more than the margin of {m}'),n>=least and 1000*n/t>=need_-1e-6
 def lag_compensation():
  x=pick(J,'lag_compensation_ms','net');rtt=pick(J,'rtt_ms_design','net',1,10000);top=C('lag_compensation_ms_max');return dict(ms=x)|(dict(note='off') if x==0 else dict(note='shorter than the design delay: those players must lead their aim') if x<rtt else {}),f'0 to {top} ms',0<=x<=top
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('net_shooter','net_coop','net_at_limits','net_slow_things'),grade);EXT=dict.fromkeys(GRADE,'.json')
FAULTS=dict(
 net_shooter=dict(one_prop_too_many='bandwidth',headers_forgotten='bandwidth',input_repeated_too_often='bandwidth',split_too_late='packet_size',low_tier_is_faster='tiers_ordered',entity_without_a_tier='tiers_ordered',field_faster_than_its_tier='tiers_ordered',snapshot_without_ack='prediction_schema',client_owns_a_predicted_field='prediction_schema',history_one_tick_short='history_covers_rtt',rewind_too_long='lag_compensation',half_the_tick_rate='tick_rates',key_misspelled='net_keys'),
 net_coop=dict(entity_larger_than_a_packet='packet_size',tier_nobody_uses='tiers_ordered',two_tiers_one_priority='tiers_ordered',input_without_a_tick='prediction_schema',nothing_predicted='prediction_schema',client_owns_more_than_it_sends='prediction_schema',history_forgets_the_snapshot_gap='history_covers_rtt'),
 net_at_limits={},net_slow_things={})
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
