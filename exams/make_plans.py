"""Plan a small game from a random task list and write it as a table (.csv), with broken twins. Days are working days. Usage: make_plans.py OUT SEED"""
import csv,functools,io,json,os,pathlib,sys
import numpy as np
def plan(r,b,F=None):
 T={t['id']:t for t in b['tasks']};kids={i:[j for j in T if i in T[j]['needs']] for i in T}
 @functools.cache
 def tail(i):return T[i]['days']+max([tail(j) for j in kids[i]],default=0)
 cut=set() # drop only work that nothing kept is waiting for, least useful first
 total=sum(t['days'] for t in T.values())
 while sum(T[i]['days'] for i in cut)<.2*total:
  q=[i for i in T if i not in cut and not T[i]['risky'] and all(j in cut for j in kids[i])];cut.add(min(q,key=lambda i:(T[i]['value'],i)))
 if F=='nothing_to_cut':cut=set()
 if F=='cut_breaks_the_rest':cut=cut|{next(i for i in T if any(j not in cut for j in kids[i]))}
 @functools.cache
 def need(i):return T[i]['risky'] or any(need(j) for j in kids[i]) # a risky task and all it waits for go first
 def below(i):return {i}.union(*[below(j) for j in kids[i]])
 def schedule(w,bonus=1000.,late=1000.):
  free={p:0 for p in b['people']};end={};S={}
  while len(S)<len(T):
   ready=[i for i in T if i not in S and all(k in S for k in T[i]['needs'])]
   if F=='risk_left_for_later':ready=[i for i in ready if not T[i]['risky'] or all(j in S or any(j in below(x) for x in T if T[x]['risky']) for j in T)]
   i=min(ready,key=lambda i:(late*(i in cut)-tail(i)+w[i]-bonus*need(i),i));p=min(free,key=lambda p:(free[p],p)) if F!='one_person_at_a_time' else b['people'][0]
   s=max([free[p]]+[end[k] for k in T[i]['needs']])
   if F=='risk_left_for_later' and T[i]['risky']:s=max(s,max(end.values())+max(x['days'] for x in T.values())+1) # put off, so the team waits as well
   S[i]=(p,s);end[i]=s+T[i]['days'];free[p]=end[i]
  return S,end,free
 # one pass of "longest chain first" left some risky work late and some plans long, so try many orders and keep the best
 @functools.cache
 def soon(i):return max([soon(k)+T[k]['days'] for k in T[i]['needs']],default=0) # the earliest day it could start at all
 tries=[schedule({i:0 for i in T})]+([schedule({i:float(x) for i,x in zip(T,r.normal(0,4,len(T)))},float(r.uniform(0,20)),float(r.uniform(0,20))) for _ in range(600)] if F!='risk_left_for_later' and 'search-many-orders' not in os.environ.get('DROP_LESSON','') else [])
 fast=[q for q in tries if max(q[1].values())<=1.15*min(max(x[1].values()) for x in tries)] # first keep the short plans, then take the one that starts risky work soonest
 S,end,free=min(fast,key=lambda q:(max(q[0][i][1]-soon(i) for i in T if T[i]['risky']),max(q[1].values())))
 if F=='starts_before_ready':i=next(i for i in T if T[i]['needs']);S[i]=(S[i][0],max(end[k] for k in T[i]['needs'])-1)
 if F=='person_double_booked':
  i=max(S,key=lambda i:S[i][1]);j=next((j for j in S if j!=i and S[j][0]!=S[i][0] and end[j]>S[i][1]),None)
  if j is None:k=[x for x in S if S[x][0]==S[i][0] and x!=i];S[i]=(S[i][0],max(S[x][1] for x in k))
  else:S[i]=(S[j][0],S[i][1])
 last=max(end.values());rows=[[i,T[i]['name'],'task',S[i][0],S[i][1],T[i]['days'],' '.join(T[i]['needs']),'yes' if i in cut else 'no'] for i in sorted(S,key=lambda i:(S[i][1],i))]
 step=10 if F!='builds_too_rare' else 25;rows+=[[f'B{k+1}','playable build','build','everyone',d,0,'','no'] for k,d in enumerate(sorted({*range(step,last,step),last})) if F!='builds_too_rare' or d>10]
 if F!='no_reserve':rows.append(['R1','held back for surprises','reserve','everyone',last,int(np.ceil(.2*total/len(free))),'','no'])
 o=io.StringIO();w=csv.writer(o,lineterminator='\n');w.writerow('id,name,kind,who,start_day,days,needs,can_cut'.split(','));w.writerows(rows);return o.getvalue()
MAKE=dict(plan=plan)
def main(O,seed):
 import grade_plans as G
 O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,13]);n=int(r.integers(12,20));W='movement camera combat map enemies menu saving sound music dialogue lighting vehicles weather tutorial shop boss credits settings photo replay'.split();T=[]
 for i in range(n):T.append(dict(id=f'T{i+1:02}',name=W[i],days=int(r.integers(1,7)),needs=sorted(f'T{int(k)+1:02}' for k in r.choice(i,min(i,int(r.integers(0,3))),False)) if i>1 else [],value=int(r.integers(1,10)),risky=False))
 for k in r.choice(np.arange(2,n//2),2,False):T[int(k)]['risky']=True
 B=dict(plan=dict(people=['Ana','Ben','Chi','Dev'][:int(r.integers(2,5))],tasks=T));(O/'plans.json').write_text(json.dumps(B,indent=1))
 for F in (None,*G.FAULTS['plan']):(O/('plan'+('--'+F if F else '')+'.csv')).write_text(plan(r,B['plan'],F))
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(pathlib.Path(sys.argv[1]),int(sys.argv[2]))
