"""Made-up network plans with a resolved spec, plus broken twins, for grade_netcode_contracts.py. NumPy only. Usage: make_netcode_contracts.py OUT SEED
net_shooter: 60 ticks. net_coop: 30 ticks. net_at_limits must pass: as many props as fit, history and rewind exactly long enough. net_slow_things must pass: rates below one a second and snapshots of several packets.
Each fault is sized from the limits of its own brief."""
import json,math,pathlib,sys
from fractions import Fraction
import numpy as np
from make_character_rig import run
def fill(J,limit,head,payload):
 """The largest number of the last entity (props) that keeps the busiest second inside the limit, counted snapshot by snapshot."""
 S=J['snapshot_hz'];K=[]
 for k in range(10*S): # 10 seconds hold every rate used here
  b=[]
  for e in J['entities']:n=sum(f['bits'] for f in e['fields'] for a,c in [Fraction(str(f['rate_hz'])).as_integer_ratio()] if (k+1)*a//(c*S)>k*a//(c*S));b.append((n+e['id_bits'])*(n>0))
  K.append((J['snapshot']['extra_bits']+sum(e['count']*x for e,x in zip(J['entities'][:-1],b)),b[-1]))
 def ok(n):
  z=[math.ceil((a+n*b)/8) for a,b in K];z=[x+head*max(1,math.ceil(x/payload)) for x in z];return max(sum(z[i:i+S]) for i in range(0,len(z),S))<=limit
 a=0;b=1
 while ok(b):a,b=b,2*b
 while b-a>1:
  m=(a+b)//2
  if ok(m):a=m
  else:b=m
 return a
def net(b,r,F=None):
 n=b['netcode'];S,H=n['snapshot_hz'],n['tick_hz'];u=lambda a,c:int(r.integers(a,c+1));top,pay,head=n['bytes_down_per_s_max'],n['payload_max_bytes'],n['header_bytes'];slow=b['slow'];mid=S//u(2,3);low=float(r.choice([.5,.25,.2])) if slow else u(1,4)
 T=[dict(name='near',priority=100,rate_hz=S),dict(name='far',priority=50,rate_hz=mid),dict(name='world',priority=10,rate_hz=low)]
 f=lambda name,bits,rate,owner='server',predicted=False:dict(name=name,bits=bits,owner=owner,predicted=predicted,rate_hz=rate)
 E=[dict(name='player',count=u(1,b['players']-1),tier='near',relevancy_m=None,fields=[f('position',u(42,60),S,predicted=True),f('velocity',u(24,36),S,predicted=True),f('aim',u(16,24),S,'client_input'),f('health',8,mid)]),
  dict(name='npc',count=u(1,6),tier='far',relevancy_m=float(u(40,120)),fields=[f('position',u(36,48),mid),f('state',u(4,8),mid)]),
  dict(name='prop',count=1,tier='world',relevancy_m=float(u(15,60)),fields=[f('position',u(8,24)*(6 if slow else 1),low),f('open',1,low)])]
 for e in E:e['id_bits']=u(8,16)
 J=dict(tick_hz=H,snapshot_hz=S,players=b['players'],payload_bytes=pay,entities=E,tiers=T,input=dict(bits=u(40,90),redundancy=u(1,3),seq=True,tick=True,extra_bits=32),snapshot=dict(ack=True,tick=True,extra_bits=48));p=E[-1];most=fill(J,top,head,pay);p['count']=max(1,int(most*(1 if b['edge'] else r.uniform(.3,.9))))
 if F=='one_prop_too_many':p['count']=most+1
 if F=='headers_forgotten':p['count']=fill(J,top,0,pay)
 i=J['input'];up=n['bytes_up_per_s_max']
 if F=='input_repeated_too_often':
  while (math.ceil((i['bits']*i['redundancy']+32)/8)+head)*H<=up:i['redundancy']+=1
 if b['edge']:
  while (math.ceil((i['bits']*(i['redundancy']+1)+32)/8)+head)*H<=up:i['redundancy']+=1
 if F=='split_too_late':J['payload_bytes']=pay+100
 if F=='low_tier_is_faster':T[1]['rate_hz'],T[2]['rate_hz']=low,mid;[q.update(rate_hz=min(q['rate_hz'],low)) for q in E[1]['fields']]
 if F=='entity_without_a_tier':E[u(0,2)]['tier']='wrold'
 if F=='field_faster_than_its_tier':E[1]['fields'][1]['rate_hz']=mid+1
 if F=='snapshot_without_ack':J['snapshot']['ack']=False
 if F=='client_owns_a_predicted_field':E[0]['fields'][u(0,1)]['owner']='client_input'
 if F=='entity_larger_than_a_packet':E[2]['fields'].append(f('contents',8*pay,low));p['count']=1
 if F=='tier_nobody_uses':E[1]['tier']='near'
 if F=='two_tiers_one_priority':T[1]['priority']=T[2]['priority']
 if F=='input_without_a_tick':i['tick']=False
 if F=='nothing_predicted':[q.update(predicted=False) for e in E for q in e['fields']]
 if F=='client_owns_more_than_it_sends':E[0]['fields'].append(f('look_target',i['bits'],S,'client_input'))
 rtt=u(230,330) if b['far'] else u(100,180);gap=1000/S+1000/H;need=max(n['reconcile_history_ticks_min'],math.ceil((rtt+max(gap,n['history_margin_ms']))*H/1000-1e-9));J.update(history_ticks=need+(0 if b['edge'] else u(1,20)),rtt_ms_design=rtt,lag_compensation_ms=n['lag_compensation_ms_max'] if b['edge'] else u(100,n['lag_compensation_ms_max']))
 if F=='history_one_tick_short':J['history_ticks']=need-1
 if F=='history_forgets_the_snapshot_gap':J['history_ticks']=max(n['reconcile_history_ticks_min'],math.ceil((rtt+n['history_margin_ms'])*H/1000)) if gap-n['history_margin_ms']>=1000/H else need-1
 if F=='rewind_too_long':J['lag_compensation_ms']=n['lag_compensation_ms_max']+10
 if F=='half_the_tick_rate':J['tick_hz']=H//2
 if F=='key_misspelled':E[0]['relevancy']=E[0]['relevancy_m']
 return J
def write(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps(net(b,r,F),indent=1))
MAKE=dict.fromkeys(('net_shooter','net_coop','net_at_limits','net_slow_things'),write)
def briefs(seed):
 r=np.random.default_rng([seed,161]);B={}
 for k in MAKE:
  fast=k=='net_shooter' or k!='net_coop' and r.random()<.5;B[k]=dict(netcode=dict(tick_hz=60 if fast else 30,snapshot_hz=30 if fast else 15,bytes_down_per_s_max=int(r.choice([24000,32000,48000])),bytes_up_per_s_max=8000,payload_max_bytes=int(r.choice([1000,1200])),header_bytes=28,priority_tiers_min=3,lag_compensation_ms_max=200,history_margin_ms=50,reconcile_history_ticks_min=15 if fast else 8),players=int(r.integers(2,11 if fast else 5)),edge=k=='net_at_limits',slow=k=='net_slow_things',far=k=='net_coop')
 return B
def main(O,seed,only=None):
 import grade_netcode_contracts as G
 run(O,seed,only,'netcode_contracts',G,MAKE,briefs,163)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
