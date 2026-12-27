"""Made-up NPC plans with a resolved spec, plus broken twins, for grade_ai_contracts.py. NumPy only. Usage: make_ai_contracts.py OUT SEED
ai_guard: a behavior tree. ai_planner: facts, actions and goals. ai_at_limits must pass: sizes right at their limits, every kind of node, certain branches in last place. ai_loops must pass: a planner whose states form many loops, more of them than the search looks at one by one.
Each fault is sized from the limits of its own brief."""
import json,math,pathlib,sys
import numpy as np
from make_character_rig import run
r3=lambda x:round(float(x),3)
def tree(b,r,F=None):
 """Grown from the root: composites with children, leaves at the end."""
 N=[];kinds=['selector','sequence','selector','sequence','parallel','decorator']
 def add(k,**x):N.append(dict(id=f'n{len(N)}_{k}',type=k,**x));return N[-1]
 def grow(deep,k=None):
  k=k or (str(r.choice(kinds)) if deep else str(r.choice(['action','condition'])))
  if k in('action','condition'):return add(k)['id']
  n=add(k,children=[])
  if k=='decorator':n['does']=str(r.choice(['invert','repeat','cooldown','guard']))
  n['children']=[grow(deep-1 if r.random()<.7 else 0) for _ in range(1 if k=='decorator' else int(r.integers(2,5)))];return n['id']
 root=add('selector',children=[]);seq=add('sequence',children=[]);sel=add('selector',children=[]);seq['children']=[grow(0,'condition'),grow(b['deep']),grow(0,'action')];sel['children']=[grow(b['deep']-1),grow(0,'action')];last=add('action',always='success');wrap=add('decorator',children=[add('action')['id']],does='repeat')
 if b['edge']:
  z=add('sequence',children=[grow(0,'condition'),add('condition',always='failure')['id']]);y=add('decorator',children=[z['id']],does='force_success');root['children']=[seq['id'],sel['id'],wrap['id'],grow(1,'parallel'),y['id']] # always succeeds, and nothing comes after it
  N.remove(last)
 else:root['children']=[seq['id'],sel['id'],wrap['id'],last['id']]
 if F=='tree_with_a_loop':sel['children'].append(seq['id']);seq['children'].append(sel['id']);root['children'].remove(sel['id']);root['children'].remove(seq['id']);root['children'].insert(0,seq['id'])
 if F=='node_with_two_parents':sel['children'].insert(0,str(r.choice(seq['children'])))
 if F=='branch_out_of_reach':root['children'].remove(str(r.choice([seq['id'],sel['id'],wrap['id']])))
 if F=='empty_selector':seq['children'].append(add('selector',children=[])['id'])
 if F=='decorator_with_two_children':wrap['children'].append(add('action')['id'])
 if F=='dead_branch':root['children'].insert(int(r.integers(3)),root['children'].pop())
 if F=='dead_branch_behind_a_decorator': # a guard that never holds, turned round, always succeeds
  j=add('decorator',children=[add('condition',always='failure')['id']],does='invert');k=add('sequence',children=[j['id']]);root['children'].insert(int(r.integers(3)),k['id'])
 return dict(root=root['id'],nodes=[N[i] for i in r.permutation(len(N))])
def planner(b,r,F=None):
 """A walk through the states writes the actions, so the goal at its end can be reached; most actions can be undone, which makes loops."""
 f=[f'f{i}' for i in range(b['facts'])];s={x:bool(r.random()<.3) for x in f};start=dict(s);A=[];S=[dict(s)]
 for i in range(b['steps']):
  g={x:not s[x] for x in map(str,r.choice(f,int(r.integers(1,3)),replace=False))};q={x:s[x] for x in map(str,r.choice(f,int(r.integers(0,3)),replace=False))};A.append(dict(name=f'do_{i}',cost=r3(r.uniform(.5,5)),needs=q,gives=g))
  if r.random()<.6:A.append(dict(name=f'undo_{i}',cost=r3(r.uniform(.5,5)),needs=dict(g),gives={x:s[x] for x in g}))
  s={**s,**g};S.append(dict(s))
 w=[x for x in f if s[x]!=start[x]]
 if not w:x=f[0];A.append(dict(name='do_last',cost=1,needs={},gives={x:not s[x]}));s[x]=not s[x];w=[x]
 want={x:s[x] for x in {w[0],*map(str,r.choice(f,2,replace=False))}};G=[dict(name='reach',want=want,start={x:v for x,v in start.items() if v})]
 f+=['key_here','has_key','door_open'];A+=[dict(name='take_key',cost=1,needs=dict(key_here=True),gives=dict(has_key=True,key_here=False)),dict(name='open_door',cost=2,needs=dict(has_key=True),gives=dict(door_open=True,has_key=False))];G.append(dict(name='open',want=dict(door_open=True),start=dict(key_here=True)))
 if F=='goal_keeps_what_the_plan_spends':G[1]['want']['has_key']=True
 if F=='goal_out_of_reach':f.append('has_code');A[-1]['needs']['has_code']=True
 if F=='action_never_usable':f.append('has_code');A.append(dict(name='use_code',cost=1,needs=dict(has_code=True),gives=dict(door_open=True)))
 if F=='free_action':A[int(r.integers(len(A)))]['cost']=0
 if F=='start_already_has_the_goal':G[1]['start']['door_open']=True
 return dict(facts=f,actions=[A[i] for i in r.permutation(len(A))],goals=G)
def switches(b,r):
 """Independent switches: every order of flipping them is another path, and each can be flipped back."""
 n=b['facts'];f=[f's{i}' for i in range(n)];A=[dict(name=f'{w}_{x}',cost=1+i%3,needs={x:w=='off'},gives={x:w=='on'}) for i,x in enumerate(f) for w in('on','off')];return dict(facts=f,actions=A,goals=[dict(name='all_on',want=dict.fromkeys(f,True),start={})])
def npc(b,r,F=None):
 a=b['ai'];u=lambda lo,hi:r3(r.uniform(lo,hi));e=b['edge'];w=max(2*a['agent_radius_m']+a['doorway_clearance_m'],b['gameplay']['doorway_min_m'][0]);h=max(a['agent_height_m'],b['gameplay']['doorway_min_m'][1]);up=a['step_height_m'];steep=math.tan(math.radians(a['slope_max_deg']));q=lambda s:s[int(r.integers(2))] if e else u(s[0]+.05*(s[1]-s[0]),s[1])
 body=dict(radius_m=a['agent_radius_m'],height_m=a['agent_height_m'],step_height_m=up,slope_max_deg=a['slope_max_deg']);D=[[w,h] if e else [r3(w+u(.02,1.5)),r3(h+u(0,1))] for _ in range(b['doors'])];Z=[]
 for _ in range(b['stairs']):x=up if e else u(.3*up,.95*up);Z.append(dict(rise_m=x,run_m=math.ceil(1e6*x/steep*(1 if e else float(r.uniform(1.05,2))))/1e6))
 p=[u(-9,9),0.,u(-9,9)];L=[dict(kind='jump',**{'from':p,'to':[p[0]+u(1,3),u(-.5,.8),p[2]]},both_ways=bool(r.random()<.5)),dict(kind='drop',**{'from':[p[0],u(1,4),p[2]],'to':[p[0]+1,0.,p[2]]},both_ways=False),dict(kind='ladder',**{'from':p,'to':[p[0]+u(0,.4),r3(up+u(1,4)),p[2]]},both_ways=True)]
 sight,hear,wait=a['vision_range_m'],a['hearing_range_m'],a['reaction_s'];P=[]
 for i in range(b['senses']):x=q(sight);P.append(dict(name=f'eyes_{i}',half_angle_deg=q(a['vision_half_angle_deg']),range_m=x,lose_range_m=x if e else r3(x*u(1.02,1.4)),reaction_s=q(wait)))
 x=q(hear);P.append(dict(name='ears',sense='hearing',range_m=x,lose_range_m=r3(x*1.2),reaction_s=q(wait)))
 if F=='doorway_a_centimeter_too_narrow':D[-1][0]=r3(w-.01)
 if F=='step_too_high':Z[-1]=dict(rise_m=r3(up*1.05),run_m=r3(up*1.05/steep*1.5))
 if F=='stair_too_steep':Z[-1]=dict(rise_m=r3(.5*up),run_m=r3(.5*up/steep/1.1))
 if F=='body_thinner_than_the_spec':body['radius_m']=r3(a['agent_radius_m']*.9)
 if F=='drop_that_goes_up':L[1]['from'],L[1]['to']=L[1]['to'],L[1]['from']
 if F=='ladder_that_lies_flat':L[2]['to'][0]+=1.2*(L[2]['to'][1]-p[1])
 if F=='lost_before_found':P[0]['lose_range_m']=r3(P[0]['range_m']*.95)
 if F=='sees_too_far':P[0].update(range_m=r3(sight[1]*1.05),lose_range_m=r3(sight[1]*1.3))
 if F=='reacts_too_fast':P[-1]['reaction_s']=r3(wait[0]*.8)
 J=dict(behavior_tree=tree(b,r,F) if b['brain']!='planner' else None,goap=switches(b,r) if b['loops'] else planner(b,r,F) if b['brain']!='tree' else None,agent=body,level=dict(doorways_m=D,stairs=Z,slopes_deg=[a['slope_max_deg'] if e else u(0,.95*a['slope_max_deg'])],links=None if e else L),perception=P)
 if F=='key_misspelled':P[0]['reaction']=P[0]['reaction_s']
 return J
def write(path,b,r,F=None):pathlib.Path(path).write_text(json.dumps(npc(b,r,F),indent=1))
MAKE=dict.fromkeys(('ai_guard','ai_planner','ai_at_limits','ai_loops'),write)
STYLE=dict(tactical=([10,60],[.2,.6]),stylized=([6,30],[.3,.8]),retro=([4,20],[.3,.8])) # sight range, reaction time
def briefs(seed):
 r=np.random.default_rng([seed,141]);B={};u=lambda a,b:round(float(r.uniform(a,b)),2)
 for k in MAKE:
  s=str(r.choice(list(STYLE)));far,wait=STYLE[s];big=r.random()<.3
  B[k]=dict(style=s,gameplay=dict(doorway_min_m=[.9,2.0]),ai=dict(agent_radius_m=u(.5,1.2) if big else .35,agent_height_m=u(2,3.5) if big else 1.8,doorway_clearance_m=.1,step_height_m=u(.3,.7) if big else .4,slope_max_deg=int(r.choice([30,45])),vision_half_angle_deg=[30,75],vision_range_m=far,hearing_range_m=[2,30],reaction_s=wait),
   brain='tree' if k=='ai_guard' else 'planner' if k in('ai_planner','ai_loops') else 'both',edge=k=='ai_at_limits',loops=k=='ai_loops',deep=int(r.integers(1,4)),facts=int(r.integers(8,17)) if k=='ai_loops' else int(r.integers(4,9)),steps=int(r.integers(3,9)),doors=int(r.integers(1,5)),stairs=int(r.integers(1,4)),senses=int(r.integers(1,4)))
 return B
def main(O,seed,only=None):
 import grade_ai_contracts as G
 run(O,seed,only,'ai_contracts',G,MAKE,briefs,143)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
