"""Grade a replay file and a server session file from the finished file and the brief only."""
import copy,hashlib,json,math,os,pathlib,shutil,sys
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import toolbox
def load(p):return json.loads(pathlib.Path(p).read_text())
def guard(names,f):
 """A missing or damaged file fails every check instead of stopping the grader."""
 def g(path,b):
  try:return f(path,b)
  except Exception as e:return [(n,'unreadable: '+type(e).__name__,'a readable, complete file',False) for n in names]
 return g
def resim(b,start,inputs):
 """Written from the brief's rules; states are quantized to 1 mm and 1 mm/s before hashing."""
 dt=1.0/b['tick_hz'];B=[[o['x'],o['y'],o['vx'],o['vy'],o['r']] for o in start];by={}
 for i in inputs:by.setdefault(i['tick'],[]).append(i)
 chain=hashlib.sha256(b'replay-v1').hexdigest()[:16];out=[];L0=b['wall_x']-b['wall_thickness']/2;R0=b['wall_x']+b['wall_thickness']/2;e=b['restitution'];M=b['max_speed']
 for t in range(b['ticks']):
  for i in by.get(t,()):B[i['body']][2:4]=i['vx'],i['vy']
  for o in B:
   x,y,vx,vy,r=o;vy=vy-b['gravity']*dt;vx=min(M,max(-M,vx));vy=min(M,max(-M,vy));nx=x+vx*dt;ny=y+vy*dt
   for face,side in ((L0-r,1),(R0+r,-1)):
    if side*(x-face)<=0 and side*(nx-face)>0:nx=face;vx=-vx*e;break
   if ny<r:ny=r;vy=-vy*e
   o[:4]=nx,ny,vx,vy
  s=[math.floor(v*1000+.5) for o in B for v in o[:4]];chain=hashlib.sha256((chain+','.join(str(v) for v in s)).encode()).hexdigest()[:16];out.append((s,chain))
 return out
def replay(path,b):
 d=load(path);runs={x['fps']:x for x in d['runs']};assert sorted(runs)==sorted(b['render_rates']) and d['inputs'] and d['initial']
 ends=[runs[f]['states'][-1] for f in b['render_rates']];apart=max(abs(a-c) for e in ends for a,c in zip(e,ends[0]))
 whole=all(sum(x['frame_ticks'])==b['ticks']==len(x['states'])==len(x['hashes']) and x['end']==x['states'][-1] for x in runs.values())
 even=all(all(math.floor(b['tick_hz']/f)<=n<=math.ceil(b['tick_hz']/f) for n in runs[f]['frame_ticks'][:-1]) and abs(len(runs[f]['frame_ticks'])-b['ticks']*f/b['tick_hz'])<=1 for f in runs) # each file really ran at its frame rate
 mine=resim(b,d['initial'],d['inputs']);bad=0
 for x in runs.values():bad+=sum(x['hashes'][t]!=h or x['states'][t]!=s for t,(s,h) in enumerate(mine))+abs(len(x['states'])-len(mine))
 dt=1/b['tick_hz'];cross=0;fast=0
 for x in runs.values():
  prev=[math.floor(o[a]*1000+.5) for o in d['initial'] for a in ('x','y','vx','vy')]
  for s in x['states']:
   for k,o in enumerate(d['initial']):
    a=prev[4*k]/1000-b['wall_x'];c=s[4*k]/1000-b['wall_x'];reach=b['wall_thickness']/2+o['r']
    cross+=(a*c<0) or abs(c)<reach-.002;fast=max(fast,abs(s[4*k+2])/1000*dt-(b['wall_thickness']+2*o['r']))
   prev=s
 return [('fixed_step_independent',apart,'end states equal (0 mm apart) and all ticks run, spread over frames as 30, 60 and 144 fps would',whole and even and apart==0),
  ('hash_matches',bad,'0 ticks differ from re-simulation of the inputs',bad==0),
  ('no_tunneling',int(cross),f'0 wall crossings, and at least one body fast enough to skip the wall in a step (speed*step exceeds thickness+size by up to {fast:.2f} m here)',cross==0 and fast>0)]
def step(b,S,m):
 who=m['sender'];a=m['action'];g=m['args'];S=copy.deepcopy(S)
 if who not in S:return None
 if a=='gather':
  if type(g.get('amount')) is not int or not 0<g['amount']<=b['max_gather']:return None
  S[who]['ore']+=g['amount']
 elif a=='craft':
  if S[who]['ore']<b['craft_cost']:return None
  S[who]['ore']-=b['craft_cost'];S[who]['parts']+=1
 elif a=='give':
  n=g.get('amount');k=g.get('item');to=g.get('to')
  if k not in ('ore','parts') or to not in S or to==who or type(n) is not int or n<1 or n>S[who][k]:return None
  S[who][k]-=n;S[to][k]+=n
 else:return None
 return S
def server(b,d):
 bad=[]
 if d['initial']!={p:dict(ore=b['start_ore'],parts=b['start_parts']) for p in b['players']}:bad.append('starting state is not the one in the brief')
 if len({m['id'] for m in d['log'] if m['type']=='request'})<b['requests']:bad.append('log is missing requests')
 if any(m['type'] not in ('request','apply','reject') or (m['type']=='reject' and m['sender']!='server') for m in d['log']):bad.append('unknown message, or a decision not made by the server')
 if sum(m['type']=='request' for m in d['log'])!=sum(m['type']!='request' for m in d['log']):bad.append('a request without exactly one answer')
 S={p:dict(d['initial'][p]) for p in b['players']};req={};applied=set();waiting=None
 for m in d['log']:
  if m['type']=='request':
   if waiting:bad.append('valid request never applied '+waiting)
   req.setdefault(m['id'],m);waiting=m['id'] if m['id'] not in applied and step(b,S,m) is not None else None
  elif m['type']=='apply':
   i=m['id'];new=step(b,S,req[i]) if i in req else None
   if m['sender']!='server':bad.append('state sent by a client')
   elif i in applied:bad.append('applied twice '+i)
   elif new is None:bad.append('applied an invalid request '+i)
   else:
    if {p:new[p] for p in S if new[p]!=S[p]}!=m['players']:bad.append('wrong effect '+i)
    S=new;applied.add(i)
   waiting=None
 cur=json.loads(d['saves']['current'])
 if cur['players']!=S:bad.append('save differs from server state')
 return bad
def fields(b,o):
 whole=lambda v:type(v) is int and v>=0
 return set(o)=={'schema_version','world_id','tick','players'} and o['schema_version']==b['schema_version'] and type(o['world_id']) is str and o['world_id'].isdigit() and whole(o['tick']) and set(o['players'])==set(b['players']) and all(set(v)=={'ore','parts'} and all(map(whole,v.values())) for v in o['players'].values())
def saves(b,d):
 s=d['saves'];cur,rel,old,mig=(json.loads(s[k]) for k in ('current','reloaded','old','migrated'));bad=[]
 if not fields(b,cur):bad.append('current save: version, fields or types')
 if rel!=cur:bad.append('load then save changed the data')
 if old['schema_version']!=1:bad.append('old save is not v1')
 want=dict(schema_version=b['schema_version'],world_id=old['world_id'],tick=old['tick'],players={p:dict(ore=old['ore'][p],parts=old['parts'][p]) for p in b['players']})
 if mig!=want or not fields(b,mig):bad.append('migration of v1 is wrong')
 return bad
def session(path,b):
 d=load(path);out=[]
 for n,f,t in (('server_owns_state',server,'only the server changes state; invalid rejected; each id once'),('save_round_trip',saves,'v2 fields and types, load(save(x))==x, v1 migrated')):
  try:bad=f(b,d)
  except Exception as e:bad=['unreadable: '+type(e).__name__]
  out.append((n,'; '.join(bad[:3]) or 'ok',t,not bad))
 return out
def godot_two_engines(work):
 """Run the repository's engine lab on Jolt and Godot Physics in a temporary copy of lab/."""
 root=next((p for p in (os.environ.get('GDK_ROOT'),H.parent,pathlib.Path.cwd()) if p and (pathlib.Path(p)/'lab/godot/lab.gd').is_file()),None)
 if root is None:return ('SKIPPED','lab/godot/lab.gd not found')
 lab=pathlib.Path(work)/'lab';shutil.rmtree(lab,ignore_errors=True);shutil.copytree(pathlib.Path(root)/'lab',lab,ignore=shutil.ignore_patterns('.godot','override.cfg','report_*.json','previews'))
 g=lab/'godot';exe=toolbox.find('godot');code,log=toolbox.sh(exe,'--headless','--path',g,'--import')
 if code:return (False,'import failed: '+log[-200:])
 res=[];ok=True
 for name in ('jolt','godot_physics'):
  if name=='godot_physics':(g/'override.cfg').write_text('[physics]\n3d/physics_engine="GodotPhysics3D"\n')
  out=lab/f'report_{name}.json';code,log=toolbox.sh(exe,'--headless','--path',g,'--fixed-fps','60','-s','lab.gd','--',out)
  try:R=load(out);f=R['failures'];engine=R['physics_engine']
  except Exception:return (False,f'{name}: no report (exit {code}) '+log[-200:])
  ok&=f==[] and code==0 and (engine=='GodotPhysics3D')==(name=='godot_physics');res.append(f'{name}[{engine}] failures={f}')
 return (bool(ok),'; '.join(res))
GRADE=dict(replay=guard(('fixed_step_independent','hash_matches','no_tunneling'),replay),session=guard(('server_owns_state','save_round_trip'),session))
FAULTS=dict(replay={'input_read_per_frame':'fixed_step_independent','other_gravity':'hash_matches','discrete_collision':'no_tunneling','all_ticks_in_one_frame':'fixed_step_independent','nothing_moves_fast':'no_tunneling'},
 session={'richer_start_than_agreed':'server_owns_state','client_sets_state':'server_owns_state','empty_log':'server_owns_state','client_writes_state':'server_owns_state','accepts_out_of_range':'server_owns_state','duplicate_applied_twice':'server_owns_state','migration_drops_parts':'save_round_trip','reload_loses_field':'save_round_trip','id_saved_as_number':'save_round_trip'})
EXT=dict(replay='.json',session='.json')
def drills(work):
 """Every concept drill on fresh cases: the right way passes and the common wrong way fails."""
 import random
 c,o=toolbox.sh(sys.executable,H.parent/'tools/drill.py','--trials','25','--round',random.randrange(10**6,10**9));n=len(json.loads((H.parent/'training/suite/drills.json').read_text())['latest']);return c==0,f'{n} drills, multiplayer and physics among them: '+('all pass' if c==0 else o[-200:])
OFFLINE=[('session/concept_drills',drills)] if (H.parent/'tools/drill.py').is_file() else []
TIER_B=[dict(id='replay/godot_physics_and_jolt',needs='godot',run=godot_two_engines)]
