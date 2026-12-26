"""Grade a finished production plan from the table alone. It shows the plan is workable, not that the game will be good or on time. Returns (check, value, limit, passed)."""
import csv
FAULTS=dict(plan=dict(starts_before_ready='work_waits_for_what_it_needs',person_double_booked='nobody_does_two_things_at_once',no_reserve='a_fifth_is_held_back',nothing_to_cut='a_fifth_can_be_cut',cut_breaks_the_rest='cuts_break_nothing',builds_too_rare='playable_every_two_weeks',one_person_at_a_time='close_to_the_shortest_time',risk_left_for_later='risky_work_comes_early'))
def plan(p,b):
 X=list(csv.DictReader(open(p)));t={x['id']:x for x in X if x['kind']=='task'};s={i:int(x['start_day']) for i,x in t.items()};d={i:int(x['days']) for i,x in t.items()};A={a['id']:a for a in b['tasks']};R=[];a=lambda n,v,l,ok:R.append((n,v,l,bool(ok)))
 whole=set(t)==set(A) and all(d[i]==A[i]['days'] for i in t);a('all_work_is_planned',len(t),len(A),whole)
 if not whole:return R+[(n,None,'all work planned',False) for n in FAULTS['plan'].values()]
 e={i:s[i]+d[i] for i in t};w=[i for i in t for k in A[i]['needs'] if e[k]>s[i]];a('work_waits_for_what_it_needs',w,'none',not w)
 o=[(i,j) for i in t for j in t if i<j and t[i]['who']==t[j]['who'] and s[i]<e[j] and s[j]<e[i]];a('nobody_does_two_things_at_once',o,'none',not o and {x['who'] for x in t.values()}<=set(b['people']))
 T=sum(d.values());r=sum(int(x['days']) for x in X if x['kind']=='reserve')*len(b['people'])/T;a('a_fifth_is_held_back',round(r,2),'at least 0.2',r>=.2)
 c={i for i in t if t[i]['can_cut']=='yes'};q=sum(d[i] for i in c)/T;a('a_fifth_can_be_cut',round(q,2),'at least 0.2',q>=.2);k=[i for i in t if i not in c and any(j in c for j in A[i]['needs'])];a('cuts_break_nothing',k,'none',not k)
 end=max(e.values());B=[0]+sorted(int(x['start_day']) for x in X if x['kind']=='build');g=max(y-x for x,y in zip(B,B[1:])) if len(B)>1 else 999;a('playable_every_two_weeks',g,'at most 10 working days, and one at the end',g<=10 and B[-1]>=end)
 chain=lambda i:d[i]+max([chain(j) for j in A[i]['needs']],default=0);low=max(max(chain(i) for i in t),T/len(b['people']));a('close_to_the_shortest_time',round(end/low,2),'at most 1.35 times the lower bound',end<=1.35*low)
 # a risky task may start only as late as the work it needs, plus one task length
 late=[i for i in t if A[i]['risky'] and s[i]>chain(i)-d[i]+max(d.values())];a('risky_work_comes_early',late,'none',not late)
 return R
GRADE=dict(plan=plan)
