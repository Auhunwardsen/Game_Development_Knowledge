"""Made-up balance numbers and save folders with a resolved spec, plus broken twins, for grade_economy_save.py. NumPy only. Usage: make_economy_save.py OUT SEED
economy_balance_sheet: weapons, loot, income and levels in one .json. economy_at_limits must pass: times, waits, growth and steps right at their limits. save_folder: two to four versions with a rename, a new field and a dropped one, as text or binary. save_first_version must pass: nothing to migrate yet.
Each fault is sized from the limits of its own brief."""
import hashlib,json,math,pathlib,sys,zlib
import numpy as np
from make_character_rig import run
r3=lambda x:round(float(x),3)
# ---- balance
def shots(w,health):
 """(mean pauses between shots, mean reloads) until the health is gone, from the chance of each amount of damage done so far."""
 D=np.zeros(health);D[0]=1;h=w['headshot'] or dict(share=0,multiplier=1);head=round(w['damage']*h['multiplier']);a=w['accuracy'];s=h['share'];A=R=0;i=0
 while D.sum()>1e-12:
  if i:A+=D.sum();R+=D.sum()*(i%w['magazine']==0)
  N=D*(1-a)
  for k,p in((w['damage'],a*(1-s)),(head,a*s)):
   if k<health:N[k:]+=D[:health-k]*p
  D=N;i+=1
 return A,R
def arms(b,r):
 """Weapons and targets whose mean times sit well inside the limits."""
 e=b['economy'];lo,hi=e['ttk_s'];top=e['ttk_spread_max']
 while True:
  G=[dict(name=f'foe_{i}',health=int(r.integers(100,140)),armor=float(r.choice([0,.2]))) for i in range(b['targets'])];W=[];X=[]
  for i in range(b['weapons']):
   d=int(r.integers(5,16))*2;w=dict(name=f'tool_{i}',damage=d,rate_hz=1.,accuracy=round(float(r.uniform(.45,1)),2),reload_s=0.,magazine=int(r.integers(4,31)),headshot=None if r.random()<.3 else dict(share=round(float(r.uniform(.05,.4)),2),multiplier=1.5));N=[shots(w,math.ceil(g['health']/(1-g['armor'])-1e-9)) for g in G]
   mid=lo+(hi-lo)*float(r.uniform(.3,.45));w['reload_s']=r3(.1*mid*r.uniform(.5,1)/max(.2,N[0][1]));w['rate_hz']=round(N[0][0]/(mid-N[0][1]*w['reload_s']),4);W.append(w);X.append([a/w['rate_hz']+c*w['reload_s'] for a,c in N])
  X=np.array(X)
  if X.min()>lo*1.05 and X.max()<hi*.95 and (X.max(0)/X.min(0)).max()<top*.95:return W,G,X
def tables(b,r):
 e=b['economy'];O=[]
 for i in range(b['tables']):
  n=int(r.integers(3,8));rolls=int(r.integers(1,4));wait=e['rare_wait_p95_max']*float(r.uniform(.05,.8));p=1-.05**(1/(wait*rolls));w=r.dirichlet(np.ones(n))*(1-p)*.9+(1-p)*.1/n;w=np.round(np.r_[w,p]*100,6);w[0]=round(100-w[1:].sum(),6);t=dict(table=f'chest_{i}',rolls=rolls,entries=[dict(item=f'item_{j}',weight=float(x),rare=j==n) for j,x in enumerate(w)],pity=int(r.integers(20,e['rare_wait_p95_max'])) if r.random()<.4 else None)
  if r.random()<.6 or not i:t['weight_total']=100
  O.append(t)
 return O
def sheet(b,r,F=None):
 e=b['economy'];W,G,X=arms(b,r);lo,hi=e['ttk_s'];top=e['ttk_spread_max'];L=tables(b,r);g=round(1+float(r.uniform(0,.9))*(e['income_growth_max_per_day']-1),4);a,z=e['sink_share'];share=a+(z-a)*float(r.uniform(.1,.9));days=b['days'];I=np.round(r.uniform(20,200,3),1);start=1.;H=days*24-int(r.integers(12))
 if F=='broke_before_the_end':share=1+.8*(z-1)
 O=np.round(r.dirichlet(np.ones(2)*3)*I.sum()*share,2);loss=float(sum((O.sum()-I.sum())*24*g**d for d in range(days)));start=r3(max(0,loss)*1.05+r.uniform(0,50))
 if F=='broke_before_the_end':start=r3(loss*.7)
 M=dict(sources=[dict(name=f'job_{i}',per_hour=float(x),growth_per_day=g) for i,x in enumerate(I)],sinks=[dict(name=f'shop_{i}',per_hour=float(x),growth_per_day=g) for i,x in enumerate(O)],hours=H,start=start);q=float(r.uniform(1.05,1.35));s=100*q**np.arange(b['levels']);T=np.round(np.cumsum(s));T=[0,*T.tolist()] if r.random()<.5 else T.tolist()
 if F=='one_weapon_too_slow':k=X[-1].max()/(hi*1.05);W[-1]['rate_hz']*=k;W[-1]['reload_s']/=k
 if F=='reload_after_every_shot':W[-1].update(magazine=1,reload_s=r3(hi*1.02))
 if F=='one_weapon_wins_everywhere':k=(top*1.1/(np.delete(X,0,0).max(0)/X[0])).min();W[0]['rate_hz']*=k;W[0]['reload_s']/=k
 t=L[0];E=t['entries']
 if F=='item_that_never_drops':E[0]['weight']+=E[1]['weight'];E[1]['weight']=0
 if F=='negative_weight':E[0]['weight']+=2*E[1]['weight'];E[1]['weight']*=-1
 if F=='weights_miss_their_total':E[0]['weight']+=100*20*e['loot_weight_sum_tolerance']
 if F=='rare_item_out_of_reach':p=1-.05**(1/(1.2*e['rare_wait_p95_max']*t['rolls']));E[0]['weight']+=E[-1]['weight']-100*p;E[-1]['weight']=100*p;t['pity']=None
 if F=='income_runs_away':
  for x in M['sources']+M['sinks']:x['growth_per_day']=1+1.4*(e['income_growth_max_per_day']-1)
 if F=='sinks_fall_behind': # each number looks fine on the first day
  for x in M['sources']:x['growth_per_day']=1+.9*(e['income_growth_max_per_day']-1)
  for x,y in zip(M['sinks'],O):x.update(growth_per_day=1,per_hour=float(y*min(1,z*.95/share)))
 if F=='nothing_can_be_saved':M.update(sinks=[dict(name='shop',per_hour=float(I.sum()),growth_per_day=g)],start=0)
 if F=='level_costs_triple':
  T=[0,*np.cumsum(s)];j=int(r.integers(1,len(s)));T=[float(x) for x in np.array(T)+(s[j-1]*top_(e)*1.2-s[j])*(np.arange(len(T))>j)]
 if F=='steps_listed_as_totals':T=[r3(x) for x in s]
 J=dict(weapons=W,targets=G,loot=L,economy=M,xp=dict(levels=T))
 if F=='key_misspelled':W[0]['magazin']=W[0]['magazine']
 return J
top_=lambda e:e['xp_step_ratio_max']
def limits(b,r,F=None):
 """Exact by construction: every shot hits, so the time is a plain number of pauses."""
 e=b['economy'];lo,hi=e['ttk_s'];k=e['ttk_spread_max'];fast=lo if r.random()<.5 else hi/k;n=int(r.integers(3,12));w=lambda i,t:dict(name=f'tool_{i}',damage=10,rate_hz=(n-1)/t,accuracy=1,reload_s=0,magazine=99,headshot=None);wait=e['rare_wait_p95_max'];p=1-.05**(1/wait)*(1-1e-9);g=e['income_growth_max_per_day'];d=b['days'];z=e['sink_share'][1] if r.random()<.5 else e['sink_share'][0];start=max(0,z-1)*100*24*sum(g**i for i in range(d));q=e['xp_step_ratio_max']
 return dict(weapons=[w(0,fast),w(1,fast*k)],targets=[dict(name='foe',health=10*n,armor=0)],loot=[dict(table='box',rolls=1,entries=[dict(item='stone',weight=1-p,rare=False),dict(item='gem',weight=p,rare=True)],pity=None),dict(table='egg',rolls=1,entries=[dict(item='dust',weight=10**6,rare=False),dict(item='star',weight=1,rare=True)],pity=wait)],economy=dict(sources=[dict(name='job',per_hour=100,growth_per_day=g)],sinks=[dict(name='shop',per_hour=100*z,growth_per_day=g)],hours=24*d,start=start*(1+1e-6)+.01),xp=dict(levels=[0,*np.cumsum([10*q**i for i in range(b['levels'])]).tolist()]))
def money(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps((limits if b['edge'] else sheet)(b,r,F),indent=1))
# ---- saves
SUM=dict(sha256=lambda b:hashlib.sha256(b).hexdigest(),crc32=lambda b:f'{zlib.crc32(b):08x}')
def saves(path,b,r,F=None):
 """Renamed in version 2, one field new in the last version, one dropped after version 1."""
 d=pathlib.Path(path);d.mkdir(parents=True,exist_ok=True);N=b['versions'];V={};world=str(2**60+int(r.integers(2**40)))
 K=dict(player=dict(type='text'),level=dict(type='int'),hp=dict(type='number'),world_id=dict(type='text'),position=dict(type='list'),bag=dict(type='table'))
 K['gold']=dict(type='int',since=2,renamed_from='coins') if N>1 else dict(type='int')
 if N>1:K['quests']=dict(type='list',since=N,default=[]);K['old_map']=dict(type='bool',until=1)
 for v in range(1,N+1):
  x=dict(player=f'Ann {v} \u00e4',level=int(r.integers(1,60)),hp=r3(r.uniform(1,100)),world_id=world,position=[r3(q) for q in r.uniform(-500,500,3)],bag={f'item_{i}':int(r.integers(1,99)) for i in range(b['bag'])});x['gold' if v>1 or N==1 else 'coins']=int(r.integers(0,10**6))
  if N>1 and v==N:x['quests']=['q1','q2']
  if N>1 and v==1:x['old_map']=True
  if v==N:x['mod_note']=dict(by='someone',n=int(r.integers(99)))
  V[v]=x
 if F=='rename_forgotten':del K['gold']['renamed_from'];K['gold']['default']=0 # loads without an error, and everyone is poor
 if F=='new_field_without_default':del K['quests']['default']
 if F=='level_became_text':V[1]['level']=str(V[1]['level'])
 if F=='id_saved_as_number':K['world_id']['type']='int';[x.update(world_id=int(world)) for x in V.values()]
 how='crc32' if F=='weak_checksum' else 'sha256';covers=['data'] if F=='version_not_in_checksum' else ['version','data'];D=dict(version=N,fields=K,checksum=None if F=='no_checksum' else dict(algorithm=how,covers=covers),newer_version='load' if F=='newer_save_is_loaded' else 'refuse',unknown_fields='keep',atomic_write=True)
 out=json.loads(json.dumps(V[N]))
 if F=='one_value_lost':out['bag'].pop('item_0')
 if F=='unknown_field_dropped':del out['mod_note']
 raw=json.dumps(out,indent=b['indent'],ensure_ascii=b['ascii']).encode();s='' if F=='no_checksum' else SUM[how]((f'{N}\n'.encode() if 'version' in covers else b'')+raw)
 if F=='one_byte_damaged':i=raw.index(b'"gold": ')+8;raw=raw[:i]+(b'7' if raw[i:i+1]!=b'7' else b'3')+raw[i+1:]
 h=dict(version=N,checksum=s)
 if F=='no_checksum':del h['checksum']
 (d/('save.bin' if b['binary'] else 'save.json')).write_bytes(json.dumps(h).encode()+b'\n'+raw if b['binary'] else json.dumps(h)[:-1].encode()+b',\n "data": '+raw+b'\n}\n')
 (d/'schema.json').write_text(json.dumps(D,indent=1))
 for v,x in V.items():
  if not(F=='old_version_missing' and v==1):(d/f'v{v}.json').write_text(json.dumps(dict(version=v,data=x),indent=1))
MAKE=dict(economy_balance_sheet=money,economy_at_limits=money,save_folder=saves,save_first_version=saves)
STYLE=dict(tactical=[.2,1.5],stylized=[2,8],retro=[.5,4],film=[.3,3]) # time to defeat
def briefs(seed):
 r=np.random.default_rng([seed,151]);B={}
 for k in MAKE:
  s=str(r.choice(list(STYLE)));B[k]=dict(style=s,economy=dict(ttk_s=STYLE[s],ttk_spread_max=2,loot_weight_sum_tolerance=1e-6,rare_wait_p95_max=int(r.choice([100,200])),income_growth_max_per_day=1.05,sink_share=[.6,1.1],xp_step_ratio_max=2,sim_seeds=32,sim_confidence=.999,save=dict(version_required=True,atomic_write=True,checksum='sha256',migrations_from=1)),
   edge=k=='economy_at_limits',weapons=int(r.integers(2,5)),targets=int(r.integers(1,4)),tables=int(r.integers(1,4)),days=int(r.integers(18,41)),levels=int(r.integers(6,30)),versions=1 if k=='save_first_version' else int(r.integers(2,5)),bag=int(r.integers(2,6)),indent=None if r.random()<.5 else 1,ascii=bool(r.random()<.5),binary=bool(r.random()<.5))
 return B
def main(O,seed,only=None):
 import grade_economy_save as G
 run(O,seed,only,'economy_save',G,MAKE,briefs,153)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
