"""Draw the simulation replay and server session exam and its broken twins. Usage: make_systems.py OUT SEED"""
import copy,hashlib,json,math,pathlib,sys
import numpy as np
dump=lambda p,o:pathlib.Path(p).write_text(json.dumps(o,separators=(',',':'))+'\n')
q=lambda v:math.floor(v*1000+.5)
def simulate(b,start,inputs,fps,F=None):
 """Fixed step inside a render loop. Per tick: inputs, gravity, speed clamp, move, swept wall, floor."""
 dt=1/b['tick_hz'];g=b['gravity']*(1.02 if F=='other_gravity' else 1);M=b['max_speed'];e=b['restitution'];half=b['wall_thickness']/2;W=b['wall_x']
 B=[dict(x) for x in start];h=hashlib.sha256(b'replay-v1').hexdigest()[:16];states=[];hashes=[];frames=[];tick=0;frame=0
 while tick<b['ticks']:
  frame+=1;n=(b['ticks'] if F=='all_ticks_in_one_frame' else min(b['ticks'],frame*b['tick_hz']//fps))-tick;frames.append(n)
  for k in range(n):
   for i in inputs:
    at=i['tick']
    if F=='input_read_per_frame' and fps==30:at=at+1 if at%2 else at
    if at==tick:B[i['body']].update(vx=i['vx'],vy=i['vy'])
   for o in B:
    r=o['r'];o['vy']-=g*dt;o['vx']=max(-M,min(M,o['vx']));o['vy']=max(-M,min(M,o['vy']));x=o['x']+o['vx']*dt;y=o['y']+o['vy']*dt
    if F=='discrete_collision':
     if abs(x-W)<half+r:s=1 if x>=W else -1;x=W+s*(half+r);o['vx']=-o['vx']*e
    else:
     L=W-half-r;R=W+half+r
     if o['x']<=L<x:x=L;o['vx']=-o['vx']*e
     elif o['x']>=R>x:x=R;o['vx']=-o['vx']*e
    if y<r:y=r;o['vy']=-o['vy']*e
    o['x']=x;o['y']=y
   tick+=1;s=[q(o[a]) for o in B for a in ('x','y','vx','vy')];h=hashlib.sha256((h+','.join(map(str,s))).encode()).hexdigest()[:16];states.append(s);hashes.append(h)
 return dict(fps=fps,frame_ticks=frames,states=states,hashes=hashes,end=states[-1])
def replay_brief(r):
 return dict(rules='Per tick at tick_hz, for each body in order: apply inputs stamped with this tick (set vx, vy); vy -= gravity*dt; clamp vx and vy to max_speed; move by velocity*dt (semi-implicit Euler); swept test against both wall faces (x = wall_x -/+ (thickness/2 + r)): a body crossing a face stops on it and vx = -vx*restitution; floor: y < r gives y = r and vy = -vy*restitution. State hash: every x, y, vx, vy as floor(v*1000+0.5), joined by commas, sha256 chained with the previous 16 hex digits, starting from sha256("replay-v1").',
  tick_hz=60,ticks=int(r.integers(150,241)),render_rates=[30,60,144],gravity=round(float(r.uniform(8,12)),2),restitution=round(float(r.uniform(.4,.7)),2),max_speed=40.0,wall_x=0.0,wall_thickness=round(float(r.uniform(.08,.12)),3))
def replay_case(r,b):
 rad=round(float(r.uniform(.08,.12)),3);v=round(float(r.uniform(26,38)),2);k=int(r.integers(3,8));T=int(r.integers(5,30))|1
 # body 0 is thrown at the wall from a distance that a discrete overlap test steps over
 start=[dict(x=b['wall_x']-(k+.5)*v/b['tick_hz'],y=rad,vx=0.0,vy=0.0,r=rad)]
 for j in range(2):start.append(dict(x=round(float((-1)**j*r.uniform(2,5)),3),y=round(float(r.uniform(.5,3)),3),vx=round(float(r.uniform(-2,2)),3),vy=0.0,r=rad))
 inputs=[dict(tick=T,body=0,vx=v,vy=0.0)]
 for t in sorted(r.choice(np.arange(31,b['ticks']-10,2),4,replace=False)):inputs.append(dict(tick=int(t),body=int(r.integers(1,3)),vx=round(float(r.uniform(-4,4)),3),vy=round(float(r.uniform(2,6)),3)))
 return start,inputs
def replay(b,start,inputs,F=None):return dict(version=1,initial=start,inputs=inputs,runs=[simulate(b,start,inputs,f,F) for f in b['render_rates']])
def session_brief(r):
 return dict(rules='Only the server changes state, with an apply message naming a request id. gather {amount 1..max_gather} adds ore to the sender. craft {} spends craft_cost ore for 1 part. give {to, item, amount >= 1} moves items the sender has to another player. Invalid requests get reject. A request id is applied at most once. Save v2: schema_version (int), world_id (string), tick (int), players {id:{ore:int,parts:int}}. Old v1: {schema_version:1, world_id, tick, ore:{id:n}, parts:{id:n}} migrates to v2 with the same values.',
  players=['p%d'%i for i in range(1,int(r.integers(2,5))+1)],max_gather=int(r.integers(3,9)),craft_cost=int(r.integers(3,7)),start_ore=int(r.integers(6,12)),start_parts=1,schema_version=2,requests=40)
def effect(b,S,who,a,args):
 """New players table, or None when the request is not allowed."""
 S=copy.deepcopy(S);me=S[who]
 if a=='gather' and 1<=args['amount']<=b['max_gather']:me['ore']+=args['amount']
 elif a=='craft' and me['ore']>=b['craft_cost']:me['ore']-=b['craft_cost'];me['parts']+=1
 elif a=='give' and args['to'] in S and args['to']!=who and args['item'] in ('ore','parts') and 1<=args['amount']<=me[args['item']]:me[args['item']]-=args['amount'];S[args['to']][args['item']]+=args['amount']
 else:return None
 return S
def session(r,b,F=None):
 P=b['players'];S={p:dict(ore=b['start_ore']+(1000000 if F=='richer_start_than_agreed' else 0),parts=b['start_parts']) for p in P};start=copy.deepcopy(S);log=[];done=set();R=[]
 for i in range(b['requests']):
  who=P[int(r.integers(len(P)))];u=r.random();to=P[(P.index(who)+1)%len(P)]
  if i in (7,23):a,args='gather',dict(amount=b['max_gather']*10)           # out of range on purpose
  elif u<.45 or i<3:a,args='gather',dict(amount=int(r.integers(1,b['max_gather']+1)))
  elif u<.7:a,args='craft',{}
  else:a,args='give',dict(to=to,item='ore',amount=int(r.integers(1,4)))
  R.append(dict(sender=who,id='req-%03d'%i,action=a,args=args))
 R.insert(12,copy.deepcopy(R[1]));R.insert(30,copy.deepcopy(R[2]))        # network retries
 for m in R:
  log.append(dict(type='request',**m));who=m['sender'];dup=m['id'] in done;new=effect(b,S,who,m['action'],m['args'])
  if F=='accepts_out_of_range' and m['id']=='req-007':new=copy.deepcopy(S);new[who]['ore']+=m['args']['amount']
  twice=F=='duplicate_applied_twice' and dup and m['id']=='req-001'
  if new is not None and (not dup or twice):
   done.add(m['id']);log.append(dict(type='apply',sender='server',id=m['id'],players={p:new[p] for p in P if new[p]!=S[p]}));S=new
  else:log.append(dict(type='reject',sender='server',id=m['id']))
 if F=='client_writes_state':
  p=P[0];S[p]['parts']+=5;log.append(dict(type='apply',sender=p,id='req-000',players={p:dict(S[p])}))
 if F=='client_sets_state':log.insert(5,dict(type='set_state',sender=P[0],id='req-000',players={}))
 if F=='empty_log':log=[];S=copy.deepcopy(start)
 world=str(2**53+1+int(r.integers(1000))*2);cur=dict(schema_version=b['schema_version'],world_id=world,tick=1000+len(log),players=S)
 old=dict(schema_version=1,world_id=world,tick=500,ore={p:int(r.integers(0,30)) for p in P},parts={p:int(r.integers(1,9)) for p in P})
 mig=dict(schema_version=2,world_id=world,tick=500,players={p:dict(ore=old['ore'][p],parts=old['parts'][p]) for p in P})
 rel=copy.deepcopy(cur)
 if F=='migration_drops_parts':
  for p in P:mig['players'][p]['parts']=0
 if F=='reload_loses_field':del rel['tick']
 if F=='id_saved_as_number':cur['world_id']=rel['world_id']=float(world)
 return dict(initial=start,log=log,saves=dict(current=json.dumps(cur),reloaded=json.dumps(rel),old=json.dumps(old),migrated=json.dumps(mig)))
def main(out,seed):
 d=pathlib.Path(out);d.mkdir(parents=True,exist_ok=True);r=np.random.default_rng(seed)
 B=dict(replay=replay_brief(r),session=session_brief(r));dump(d/'systems.json',B)
 b=B['replay'];start,inputs=replay_case(r,b);dump(d/'replay.json',replay(b,start,inputs))
 for F in ('input_read_per_frame','other_gravity','discrete_collision','all_ticks_in_one_frame'):dump(d/f'replay--{F}.json',replay(b,start,inputs,F))
 dump(d/'replay--nothing_moves_fast.json',replay(b,start,[dict(i,vx=min(2.0,i['vx'])) for i in inputs]))
 b=B['session'];s=int(r.integers(2**31))
 for F in (None,'richer_start_than_agreed','client_sets_state','empty_log','client_writes_state','accepts_out_of_range','duplicate_applied_twice','migration_drops_parts','reload_loses_field','id_saved_as_number'):
  dump(d/('session.json' if F is None else f'session--{F}.json'),session(np.random.default_rng(s),b,F))
if __name__=='__main__':main(sys.argv[1],int(sys.argv[2]))
