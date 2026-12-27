"""Write a random branching story and a play log, with broken twins, for grade_story_ops.py. Usage: make_story_ops.py OUT SEED
The story: chapters in a row. Some offer a choice whose fact is used later, some have side scenes that hold a clue, some have a gate that needs a clue found in two places."""
import csv,io,json,pathlib,sys
import numpy as np
def story(r,b,F=None):
 n=b['chapters'];S=[];used=[];add=lambda i,**k:S.append(dict(id=i,**k)) or S[-1];gates=[]
 for c in range(n):
  to=f'ch{c+1}' if c+1<n else 'ending';kind=b['kinds'][c]
  if kind=='choice':
   f=f'promise_{c}';add(f'ch{c}',next=[dict(to=f'ch{c}_talk',choice=True,sets=[f]),dict(to=f'ch{c}_talk',choice=True,sets=[f'refused_{c}'])]);add(f'ch{c}_talk',next=[dict(to=to)]);used.append((f,f'refused_{c}'))
  elif kind=='gate': # the clue lies in a side scene, and whoever missed it is told at the gate
   f=f'clue_{c}';add(f'ch{c}',next=[dict(to=f'ch{c}_side'),dict(to=f'ch{c}_gate')]);add(f'ch{c}_side',sets=[f],next=[dict(to=f'ch{c}_gate')]);add(f'ch{c}_gate',next=[dict(to=to,needs=[f]),dict(to=f'ch{c}_hint',forbids=[f])]);add(f'ch{c}_hint',sets=[f],next=[dict(to=f'ch{c}_gate')]);gates.append((c,f))
  else:add(f'ch{c}',sets=[f'met_{c}'],next=[dict(to=to)])
 add('ending',next=[]);I={s['id']:s for s in S};end=I['ending'];end['next']=[]
 for k,(a,z) in enumerate(used): # each promise is paid back in its own scene before the end
  i=f'callback_{k}';add(i,reads=[a],end=False,next=[]);add(i+'_other',reads=[z],end=False,next=[])
 last='credits';add(last,end=True,next=[]);I={s['id']:s for s in S};chain=['ending']
 for k,(a,z) in enumerate(used):
  for q in chain:I[q]['next']=[dict(to=f'callback_{k}',needs=[a],choice=False),dict(to=f'callback_{k}_other',needs=[z],choice=False)]
  chain=[f'callback_{k}',f'callback_{k}_other']
 for q in chain:I[q]['next']=[dict(to=last)]
 for k,(a,z) in enumerate(used): # the promise is given again on the way, so its fact also has two sources
  i=f"ch{a.split('_')[1]}_talk";t=I[i]['next'][0]['to'];I[i]['next']=[dict(to=t,needs=[a],sets=[a]),dict(to=t,needs=[z],sets=[z])]
 met=[s for s in S if any(f.startswith('met_') for f in s.get('sets',[]))]
 for s in met:end.setdefault('reads',[]).append(s['sets'][0])
 pick=lambda L:L[int(r.integers(len(L)))]
 if F=='scene_nobody_reaches':add('lost_scene',next=[dict(to='ending')]);S[-1]['next'][0]['to']=pick(S[:-1])['id']
 if F=='locked_in_with_no_way_on':
  c,f=pick(gates);I[f'ch{c}_gate']['next']=[x for x in I[f'ch{c}_gate']['next'] if 'forbids' not in x];I[f'ch{c}_side']['next'].append(dict(to=f'ch{c}_hint'));I[f'ch{c}_hint']['next']=[dict(to=f'ch{c}_gate')] # the hint is still found by some, but whoever walks straight to the gate is stuck
 if F=='line_about_something_unseen':c,f=pick(gates);I[f'ch{c}_gate'].setdefault('reads',[]).append(f)
 if F=='choice_that_changes_nothing':a,z=pick(used);q=I[f"ch{a.split('_')[1]}"]['next'];s=pick([0,1]);I[f"ch{a.split('_')[1]}"]['next'].append(dict(to=q[s]['to'],choice=True,sets=[q[s]['sets'][0],'mood_'+a]))
 if F=='clue_given_once':
  c,f=pick(gates);I[f'ch{c}_side'].pop('sets') # only the hint gives it now, and the side scene is empty
 return json.dumps(dict(start='ch0',scenes=[S[i] for i in ([0,*(1+r.permutation(len(S)-1))])]),indent=1)
def log(r,b,F=None):
 X=[];first=b['today']-b['keep_days'];ev=['door_opened','boss_met','item_bought','level_done','died'];pick=lambda L:L[int(r.integers(len(L)))];P=b['players'];adults=[p for p in P if p not in b['minors']];gone=set(r.choice(adults,2,False).tolist());no=pick([p for p in adults if p not in gone])
 for i,p in enumerate(P):
  d=first+int(r.integers(0,3));row=lambda s,k,e,t='':X.append([d,p,s,k,e,t]);kid=p in b['minors']
  if p==no:row('',0,'consent_no');continue
  row('',0,'consent_yes');left=int(r.integers(1,4))
  for q in range(int(r.integers(2,5))):
   s=f'{p}_{q}'
   if p in gone and q==left:row('',0,'opt_out');break
   if kid:
    if r.random()<.6 or q==0:row(s,0,'crash',f'code {int(r.integers(100,999))}')
   else:
    m=int(r.integers(4,12))
    for k in range(m):row(s,k,'session_start' if k==0 else 'session_end' if k==m-1 else pick(ev),'' if k in(0,m-1) else f'area {int(r.integers(1,9))}')
    if r.random()<.2:row(s,m,'crash',f'code {int(r.integers(100,999))}')
   d=min(b['today'],d+int(r.integers(0,9)))
  else:
   if p in gone:row('',0,'opt_out')
 key={id(x):i for i,x in enumerate(X)};X.sort(key=lambda x:(x[0],key[id(x)]));play=[i for i,x in enumerate(X) if x[4] in ev]
 if F=='logs_before_the_answer':X.insert(0,[first,no,f'{no}_0',0,'crash','code 100'])
 if F=='keeps_logging_after_opt_out':i=next(i for i,x in enumerate(X) if x[4]=='opt_out');X.append([b['today'],X[i][1],f'{X[i][1]}_9',0,'crash','code 101'])
 if F=='mail_address_in_detail':X[pick(play)][5]+=f' from {pick(b["real_names"])[:1].lower()}x{int(r.integers(10,99))}@example.org'
 if F=='real_name_in_detail':X[pick(play)][5]+=' with '+pick(b['real_names']).lower()
 if F=='single_events_drawn':drop=set(r.choice(play,max(1,len(play)//4),False).tolist());X=[x for i,x in enumerate(X) if i not in drop]
 if F=='old_days_kept':x=next(x for x in X if x[4]=='consent_yes');x[0]=first-1-int(r.integers(0,30))
 if F=='child_tracked_by_default':i=next(i for i,x in enumerate(X) if x[1] in b['minors'] and x[4]=='crash');k=X[i];X[i:i]=[[k[0],k[1],k[2],0,'session_start',''],[k[0],k[1],k[2],1,'session_end','']]
 o=io.StringIO();w=csv.writer(o,lineterminator='\n');w.writerow('day,player,session,step,event,detail'.split(','));w.writerows(X);return o.getvalue()
MAKE=dict(story_graph=story,event_log=log)
def briefs(seed):
 r=np.random.default_rng([seed,171]);n=int(r.integers(5,10));K=['choice','gate']+[str(x) for x in r.choice(['choice','gate','plain'],n-2,p=[.25,.35,.4])];K=[K[i] for i in r.permutation(n)]
 while K.count('choice')>4:K[K.index('choice')]='plain'
 m=int(r.integers(8,16));P=[f'p{int(x):05}' for x in r.choice(99999,m,False)];names=['Ana','Bruno','Chiara','Dmitri','Elif','Farah','Goran','Hana'];return dict(story_graph=dict(chapters=n,kinds=K),event_log=dict(today=int(r.integers(200,900)),keep_days=int(r.choice([30,60,90])),players=P,minors=P[:int(r.integers(1,4))],real_names=sorted(str(x) for x in r.choice(names,4,False))))
def main(O,seed):
 import grade_story_ops as G
 O.mkdir(parents=True,exist_ok=True);B=briefs(seed);(O/'story_ops.json').write_text(json.dumps(B,indent=1))
 for i,(k,f) in enumerate(MAKE.items()):
  for F in (None,*G.FAULTS[k]):(O/(k+('--'+F if F else '')+G.EXT[k])).write_text(f(np.random.default_rng([seed,173,i]),B[k],F))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
