"""Grade the plan of an NPC (behavior tree, planner, body, level, senses) in a finished ai.json against its resolved_spec.json. grade_ai_contracts.py AI.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails. A folder needs ai.json. Limits come from ai.* and gameplay.doorway_min_m. Meters, Y up.
FILE. {"behavior_tree": {"root", "nodes": [{"id", "type": "selector|sequence|parallel|decorator|action|condition", "children": [..], "does": "invert|force_success|force_failure|repeat|cooldown|guard" (decorators), "always": "success|failure" (leaves, only where it is certain)}]} or null, "goap": {"facts": [..], "actions": [{"name", "cost", "needs": {fact: bool}, "gives": {fact: bool}}], "goals": [{"name", "want": {..}, "start": {..}}]} or null, "agent": {"radius_m", "height_m", "step_height_m", "slope_max_deg"}, "level": {"doorways_m": [[w, h]], "stairs": [{"rise_m", "run_m"}], "slopes_deg": [..], "links": [{"kind": "jump|ladder|drop", "from", "to", "both_ways"}] or null}, "perception": [{"name", "sense": "sight|hearing", "half_angle_deg", "range_m", "lose_range_m", "reaction_s"}]}. Facts missing from a start are false. sense is sight when left out.
 ai_keys: no unknown key at any level; a tree or a planner must be there.
 tree_shape: one root without a parent, no loop, no node with two parents, none out of reach; selector, sequence and parallel have children, a decorator has exactly one, actions and conditions have none.
 tree_can_fail: no branch behind a sibling that always succeeds (selector) or always fails (sequence). Follows the marks and the decorators up the tree; without marks the value says so.
 goap_plans: a loop between states of a planner is normal and never an error, so nothing looks for one. Each goal is searched from its start: cheapest first, then guided when that passes the limit of 20000 states. Fails when the search ends without a plan, when no plan was found within the limit ("not decided"), when the start already holds the goal, when a cost is not above 0, and for an action that no start can ever make usable or that changes nothing.
 nav_fits: the body is the one in the spec; every doorway holds 2 x radius + ai.doorway_clearance_m, the height, and gameplay.doorway_min_m; a stair rises at most a step and is no steeper than the slope; slopes too.
 links_valid: known kind, two different places, both_ways said; a drop goes down and only one way; a ladder climbs more than a step and is steeper than 45 degrees. Links null: none.
 perception_valid: angle, range and reaction time in range, hearing has a range only, and a target is lost no nearer than it is found.
Cannot prove: that the NPC is smart, fair or fun, that conditions and marks are true in the game, that walls block sight, that a navigation mesh really was baked with this body, that a jump can be made, or squad behavior (ai.squad_max is a handoff)."""
import heapq,itertools,math,pathlib,sys
from grade_game_feel import Skip,Unfit,broken,judge,keys,need,number,once,opened,pick,plain,r3,rows,show,span
CHECKS=['ai_keys','tree_shape','tree_can_fail','goap_plans','nav_fits','links_valid','perception_valid'];NODES=20000
MANY=('selector','sequence','parallel');LEAF=('action','condition');DOES=('invert','force_success','force_failure','repeat','cooldown','guard');BODY=('radius_m','height_m','step_height_m','slope_max_deg')
T=lambda s:dict.fromkeys(s.split())
KEYS=dict(behavior_tree=dict(root=None,nodes=[T('id type children does always')]),goap=dict(facts=None,actions=[T('name cost needs gives')],goals=[T('name want start')]),agent=dict.fromkeys(BODY),level=dict(doorways_m=None,stairs=[T('rise_m run_m')],slopes_deg=None,links=[T('kind from to both_ways')]),perception=[T('name sense half_angle_deg range_m lose_range_m reaction_s')])
# ---- behavior tree
def shape(t):
 """What is wrong with a tree, and its nodes from the root down."""
 N={n['id']:n for n in rows(t,'nodes','id')};K={};up={};bad=[]
 for i,n in N.items():
  c=n.get('children') or [];k=n.get('type')
  if not isinstance(c,list) or not all(isinstance(x,str) for x in c):raise Unfit(f'{i}: children is not a list of ids')
  if k not in MANY+LEAF+('decorator',):bad.append(f'{i}: type {k!r}')
  if k in MANY and not c:bad.append(f'{i}: {k} without children')
  if k=='decorator' and len(c)!=1:bad.append(f'{i}: decorator with {len(c)} children')
  if k in LEAF and c:bad.append(f'{i}: {k} with children')
  bad+=[f'{i}: no node {x!r}' for x in c if x not in N];K[i]=[x for x in c if x in N]
  for x in K[i]:up.setdefault(x,[]).append(i)
 root=t.get('root')
 if root not in N:raise Unfit(f'nothing found: no node is the root {root!r}')
 if root in up:bad.append(f'the root {root} has a parent')
 bad+=[f'{x} has {len(p)} parents' for x,p in up.items() if len(p)>1]
 seen=[root];had={root}
 for i in seen:
  for x in K[i]:
   if x not in had:had.add(x);seen.append(x)
 lost=[i for i in N if i not in had];left={i:len(up.get(i,())) for i in N};free=[i for i in N if not left[i]] # nodes that no loop holds back
 for i in free:
  for x in K[i]:
   left[x]-=1
   if not left[x]:free.append(x)
 ring=set(N)-set(free);n=0
 while n!=len(ring):n=len(ring);ring={i for i in ring if any(x in ring for x in K[i])} # what only hangs below a loop is not part of it
 if ring:bad.append('a loop through '+', '.join([i for i in N if i in ring][:4]))
 if lost:bad.append('out of reach: '+', '.join(lost[:4]))
 return bad,seen,N,K
def certain(order,N,K):
 """Branches that can never run, and how many leaves and decorators say something certain."""
 A={};dead=[];marks=0;flip=dict(success='failure',failure='success')
 for i in reversed(order):
  k=N[i]['type'];c=[A[x] for x in K[i]];a=N[i].get('always');d=N[i].get('does')
  if a not in (None,'success','failure') or a and k not in LEAF:raise Unfit(f'{i}: always is {a!r}; success or failure, on actions and conditions')
  if d is not None and (k!='decorator' or d not in DOES):raise Unfit(f'{i}: does is {d!r}; one of {", ".join(DOES)}, on decorators')
  marks+=a is not None or d in('force_success','force_failure')
  if k in('selector','sequence'):
   stop='success' if k=='selector' else 'failure';j=c.index(stop) if stop in c else len(c);dead+=K[i][j+1:];a=stop if stop in c else c[0] if len(set(c))==1 else None
  elif k=='parallel':a=c[0] if len(set(c))==1 else None
  elif k=='decorator':a=flip.get(c[0]) if d=='invert' else d[6:] if d in('force_success','force_failure') else c[0] if d in('cooldown','guard') and c[0]=='failure' else None
  A[i]=a
 return dead,marks
# ---- planner
def loose(have,acts):
 """Facts that could become true or false when nothing is ever undone: a quick proof that something is out of reach. {(fact, value): rounds}"""
 H={x:0 for x in have.items()};n=0;more=True
 while more:
  n+=1;new=[y for _,_,q,g in acts if all(x in H for x in q.items()) for y in g.items() if y not in H];more=bool(new)
  for y in new:H.setdefault(y,n)
 return H
def plan(start,want,acts):
 """(names, cost, states looked at); names is None when no plan exists, 'open' when the limit came first. Only facts that matter for the goal are followed."""
 R=set(want);n=-1
 while n!=len(R):
  n=len(R);A=[a for a in acts if any(f in R for f in a[3])]
  for a in A:R|=set(a[2])
 F={f:1<<i for i,f in enumerate(sorted(R))};mask=lambda d:sum(F[f] for f in d if f in F);bits=lambda d:sum(F[f] for f,v in d.items() if v and f in F);C=[(n,c,mask(q),bits(q),~mask(g),bits(g)) for n,c,q,g in A];gm,gb=mask(want),bits(want);s0=bits(start);n=0
 for guided in(False,True):
  best={s0:0};came={};done=set();tie=itertools.count();Q=[(0,0,s0)]
  def rate(s):
   H=loose({f:bool(s&b) for f,b in F.items()},A);return sum(H.get(x,99) for x in want.items())
  while Q:
   *_,s=heapq.heappop(Q)
   if s in done:continue
   done.add(s);n+=1
   if s&gm==gb:
    P=[];z=s
    while z!=s0:z,a=came[z];P.append(a)
    return P[::-1],best[s],n
   if len(done)>=(NODES//20 if guided else NODES):break
   for a,c,qm,qb,gn,gv in C:
    if s&qm==qb:
     z=s&gn|gv
     if z not in done and best[s]+c<best.get(z,math.inf):best[z]=best[s]+c;came[z]=s,a;heapq.heappush(Q,(rate(z) if guided else best[z],next(tie),z))
  else:return None,None,n
 return 'open',None,n
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 try:S=plain(spec);S=S if isinstance(S,dict) else {};J=opened(path,'ai.json')
 except Exception as e:return broken(CHECKS,e,'a readable ai.json'),{}
 C=lambda k:need(S,'ai.'+k,'number');R=lambda k:span(S,'ai.'+k)
 def part(k,kind=dict):
  if k not in J or not isinstance(J[k],kind) or not J[k]:raise Unfit(f'nothing found: the file has no {k}')
  return J[k]
 def brain(k):
  if all(J.get(x) is None for x in('behavior_tree','goap')):raise Unfit('nothing found: neither a behavior tree nor a planner')
  if k in J and J[k] is None:raise Skip(f'not used: {k} is null')
  return part(k)
 def ai_keys():return keys(J,KEYS,('behavior_tree','goap'))
 tree=once(lambda:shape(brain('behavior_tree')))
 def tree_shape():bad,seen,N,_=tree();return dict(nodes=len(N),**(dict(problems=bad[:6]) if bad else {})),'one root, no loop, one parent each, all in reach, children where they belong',not bad
 def tree_can_fail():
  bad,seen,N,K=tree()
  if bad:raise Unfit('the tree has no clear shape: '+bad[0])
  dead,marks=certain(seen,N,K);return dict(marks=marks,**(dict(never_runs=dead[:6]) if dead else {})) if marks else 'nothing is marked as certain, so no branch can be called dead','no branch behind a certain sibling',not dead
 def goap_plans():
  g=brain('goap');F=g.get('facts');bad=[]
  if not isinstance(F,list) or not F or not all(isinstance(f,str) for f in F) or len(set(F))<len(F):raise Unfit('nothing found: facts is not a list of different names')
  def facts(d,k,w):
   x=d.get(k)
   if not isinstance(x,dict) or not all(f in F and type(v) is bool for f,v in x.items()):raise Unfit(f'{w}: {k} needs known facts with true or false')
   return x
  A=[]
  for a in rows(g,'actions'):
   n=a['name'];q,x=facts(a,'needs',n),facts(a,'gives',n);c=pick(a,'cost',n)
   if c<=0:bad.append(f'{n}: cost {c}')
   if not any(q.get(f)!=v for f,v in x.items()):bad.append(f'{n} changes nothing')
   A.append((n,max(c,0),q,x))
  V={};on=set()
  for z in rows(g,'goals'):
   n=z['name'];want=facts(z,'want',n);s={f:False for f in F}|facts(z,'start',n);H=loose(s,A);on|={a[0] for a in A if all(x in H for x in a[2].items())}
   if not want or all(s[f]==v for f,v in want.items()):bad.append(f'{n}: nothing to plan, the start already has it');continue
   miss=[f'{f} = {str(v).lower()}' for f,v in want.items() if (f,v) not in H]
   if miss:bad.append(f'{n}: no action leads to '+', '.join(miss[:3]));continue
   P,c,k=plan(s,want,A)
   if P is None:bad.append(f'{n}: no plan, all {k} states tried')
   elif P=='open':bad.append(f'{n}: not decided within {NODES} states')
   else:V[n]=dict(steps=len(P),cost=r3(c),plan=P[:8],states=k)
  bad+=[f'{a[0]} can never be used' for a in A if a[0] not in on];return dict(plans=dict(list(V.items())[:6]),**(dict(problems=bad[:6]) if bad else {})),f'every goal has a plan from its start within {NODES} states, costs above 0, every action usable',not bad
 def nav_fits():
  b=part('agent');l=part('level');B={k:pick(b,k,'agent') for k in BODY};bad=[f'agent {k} {v}, spec {w}' for k,v in B.items() for w in [C(k if k in('step_height_m','slope_max_deg') else 'agent_'+k)] if abs(v-w)>.001];r,h,up,steep=(C(k) for k in('agent_radius_m','agent_height_m','step_height_m','slope_max_deg'));w=2*r+C('doorway_clearance_m')
  low=need(S,'gameplay.doorway_min_m')
  if not isinstance(low,list) or len(low)!=2 or not all(map(number,low)):raise Unfit('gameplay.doorway_min_m is not two numbers')
  w,h=max(w,low[0]),max(h,low[1]);D,Z,P=(l.get(k) or [] for k in('doorways_m','stairs','slopes_deg'))
  if not all(isinstance(x,list) for x in(D,Z,P)) or not all(isinstance(d,list) and len(d)==2 and all(map(number,d)) for d in D) or not all(map(number,P)):raise Unfit('doorways need [width, height], slopes need numbers')
  if not D and not Z:raise Unfit('nothing found: the level has neither doorways nor stairs')
  bad+=[f'doorway {i}: {a} x {c}' for i,(a,c) in enumerate(D) if a<w-1e-6 or c<h-1e-6];top=0
  for i,z in enumerate(Z):
   a,c=(pick(z,k,f'stair {i}') for k in('rise_m','run_m'));g=math.degrees(math.atan2(a,c));top=max(top,a)
   if not (0<a<=up+1e-6 and c>0 and g<=steep+1e-6):bad.append(f'stair {i}: rise {a}, {r3(g)} degrees')
  bad+=[f'slope {i}: {x} degrees' for i,x in enumerate(P) if not 0<=x<=steep+1e-6];return dict(doorways=len(D),narrowest=min([d[0] for d in D],default=None),stairs=len(Z),highest_step=top,slopes=len(P),**(dict(problems=bad[:6]) if bad else {})),f'body as in the spec; doorways at least {r3(w)} x {r3(h)} m; steps at most {up} m; at most {steep} degrees',not bad
 def links_valid():
  l=part('level');up=C('step_height_m')
  if 'links' in l and l['links'] is None:raise Skip('switched off: links is null')
  L=l.get('links');bad=[]
  if not isinstance(L,list) or not L or not all(isinstance(x,dict) for x in L):raise Unfit('nothing found: links is missing or empty; null means none')
  for i,x in enumerate(L):
   k=x.get('kind');a,b=x.get('from'),x.get('to');w=f'link {i} ({k})'
   if not all(isinstance(p,list) and len(p)==3 and all(map(number,p)) for p in(a,b)):raise Unfit(f'{w}: from and to need three numbers')
   rise=b[1]-a[1];flat=math.hypot(b[0]-a[0],b[2]-a[2])
   if k not in('jump','ladder','drop'):bad.append(w+': unknown kind')
   if type(x.get('both_ways')) is not bool:bad.append(w+': both_ways not said')
   if math.dist(a,b)<.01:bad.append(w+': both ends in one place')
   if k=='drop' and rise>=0:bad.append(w+': does not go down')
   if k=='drop' and x.get('both_ways') is True:bad.append(w+': nobody drops up')
   if k=='ladder' and (abs(rise)<=up or abs(rise)<flat):bad.append(f'{w}: climbs {r3(rise)} m over {r3(flat)} m')
  return bad[:6] or f'{len(L)} links','known kinds, two places, drops go down one way, ladders climb',not bad
 def perception_valid():
  A,V,H,W=map(R,('vision_half_angle_deg','vision_range_m','hearing_range_m','reaction_s'));O={};bad=[];within=lambda x,s:s[0]-1e-9<=x<=s[1]+1e-9
  for p in rows(J,'perception'):
   n=p['name'];k=p.get('sense','sight');d,far,t=(pick(p,x,n) for x in('range_m','lose_range_m','reaction_s'));O[n]=[d,far,t]
   if k not in('sight','hearing'):bad.append(f'{n}: sense {k!r}');continue
   if k=='sight' and not within(pick(p,'half_angle_deg',n),A):bad.append(f"{n}: half angle {p['half_angle_deg']}")
   if k=='hearing' and p.get('half_angle_deg') not in(None,180):bad.append(f'{n}: hearing has no angle')
   if not within(d,V if k=='sight' else H):bad.append(f'{n}: range {d}')
   if not within(t,W):bad.append(f'{n}: reacts after {t} s')
   if far<d-1e-9:bad.append(f'{n}: lost at {far} m, found at {d} m')
  return dict(list(O.items())[:6],**(dict(problems=bad[:6]) if bad else {})),f'[range, lose range, reaction]: sight {A[0]} to {A[1]} degrees and {V[0]} to {V[1]} m, hearing {H[0]} to {H[1]} m, reaction {W[0]} to {W[1]} s, lost no nearer than found',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('ai_guard','ai_planner','ai_at_limits','ai_loops'),grade);EXT=dict.fromkeys(GRADE,'.json')
FAULTS=dict(
 ai_guard=dict(tree_with_a_loop='tree_shape',node_with_two_parents='tree_shape',branch_out_of_reach='tree_shape',empty_selector='tree_shape',decorator_with_two_children='tree_shape',dead_branch='tree_can_fail',dead_branch_behind_a_decorator='tree_can_fail',doorway_a_centimeter_too_narrow='nav_fits',step_too_high='nav_fits',stair_too_steep='nav_fits',body_thinner_than_the_spec='nav_fits',drop_that_goes_up='links_valid',lost_before_found='perception_valid',reacts_too_fast='perception_valid',key_misspelled='ai_keys'),
 ai_planner=dict(goal_out_of_reach='goap_plans',goal_keeps_what_the_plan_spends='goap_plans',action_never_usable='goap_plans',free_action='goap_plans',start_already_has_the_goal='goap_plans',ladder_that_lies_flat='links_valid',sees_too_far='perception_valid'),
 ai_at_limits={},ai_loops={})
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
