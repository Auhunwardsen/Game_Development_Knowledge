"""Grade a branching story and a play log from the finished files. The story is walked through every state it can reach; the log is read row by row.
It shows that the story holds together and the log keeps its promises, not that the story is good or that a privacy law is met. Returns (check, value, limit, passed).
story_graph (.json): start, scenes with sets, reads, end and next; each way on has to, needs, forbids, sets, choice.
event_log (.csv): day, player, session, step, event, detail. The brief gives today, keep_days, minors and the real names nobody may find in it."""
import collections,csv,json,re
FAULTS=dict(story_graph=dict(scene_nobody_reaches='every_scene_is_reached',locked_in_with_no_way_on='story_can_always_end',line_about_something_unseen='nothing_is_mentioned_too_early',choice_that_changes_nothing='every_choice_leaves_a_trace',clue_given_once='needed_clues_come_twice'),
 event_log=dict(logs_before_the_answer='nothing_before_yes',keeps_logging_after_opt_out='quiet_after_opt_out',mail_address_in_detail='no_personal_details',real_name_in_detail='no_personal_details',single_events_drawn='sessions_are_whole',old_days_kept='old_days_are_gone',child_tracked_by_default='minors_send_only_crashes'))
MAX=60000
def walk(S,start):
 """Every reachable (scene, known facts) with its ways on."""
 enter=lambda i,k:(i,frozenset(k|set(S[i].get('sets',[]))));a=enter(start,set());G={};Q=[a]
 while Q:
  q=Q.pop()
  if q in G:continue
  i,k=q;G[q]=[(enter(n['to'],k|set(n.get('sets',[]))),j) for j,n in enumerate(S[i].get('next',[])) if set(n.get('needs',[]))<=k and not set(n.get('forbids',[]))&k];Q+=[x for x,_ in G[q]]
  if len(G)>MAX:raise ValueError(f'over {MAX} states; split the story into chapters')
 return G
def story(p,b):
 J=json.loads(open(p).read());L=J['scenes'];S={s['id']:s for s in L};R=[];a=lambda n,v,l,ok:R.append((n,v,l,bool(ok)))
 if len(S)!=len(L) or J['start'] not in S or any(n['to'] not in S for s in L for n in s.get('next',[])):return [(n,'two scenes with one id, or a way to a scene that does not exist','a connected story',False) for n in dict.fromkeys(FAULTS['story_graph'].values())]
 G=walk(S,J['start']);seen={i for i,_ in G};a('every_scene_is_reached',sorted(set(S)-seen),'none left over',set(S)==seen)
 back=collections.defaultdict(list)
 for q,o in G.items():
  for x,_ in o:back[x].append(q)
 good=[q for q in G if S[q[0]].get('end')];done=set(good)
 while good:
  for x in back[good.pop()]:
   if x not in done:done.add(x);good.append(x)
 stuck=sorted({i for i,k in set(G)-done});a('story_can_always_end',stuck[:6] or f'{len(G)} states',"an end can be reached from every state",not stuck and bool(done))
 early=sorted({(i,f) for i,k in G for f in S[i].get('reads',[]) if f not in k});a('nothing_is_mentioned_too_early',early[:6],'every fact a scene mentions is known on every way there',not early)
 used={f for s in L for f in s.get('reads',[])}|{f for s in L for n in s.get('next',[]) for f in [*n.get('needs',[]),*n.get('forbids',[])]};flat=[]
 for s in L:
  C=[n for n in s.get('next',[]) if n.get('choice')];mark=lambda n:(n['to'],tuple(sorted(set(n.get('sets',[]))&used)))
  if C and (len(C)<2 or len({mark(n) for n in C})<len(C)):flat.append(s['id'])
 a('every_choice_leaves_a_trace',flat,'each option leads elsewhere or sets a fact that is used later',not flat)
 need={f for s in L for n in s.get('next',[]) for f in n.get('needs',[]) if not n.get('choice')};src={f:sorted({s['id'] for s in L if s['id'] in seen and (f in s.get('sets',[]) or any(f in n.get('sets',[]) for n in s.get('next',[])))}) for f in need};few={f:v for f,v in src.items() if len(v)<2};a('needed_clues_come_twice',few or f'{len(need)} needed facts','each fact that opens a way is found in at least 2 scenes',not few)
 return R
def log(p,b):
 X=list(csv.DictReader(open(p)));R=[];a=lambda n,v,l,ok:R.append((n,v,l,bool(ok)))
 if not X or set(X[0])!={'day','player','session','step','event','detail'}:return [(n,'empty, or other columns','day,player,session,step,event,detail',False) for n in dict.fromkeys(FAULTS['event_log'].values())]
 yes=set();out=set();E=[];O=[];W=collections.defaultdict(list)
 for x in X:
  p_,e=x['player'],x['event']
  if e=='consent_yes':yes.add(p_);out.discard(p_);continue
  if e in('consent_no','opt_out'):(out.add(p_) if p_ in yes else None);yes.discard(p_);continue
  if p_ not in yes:(O if p_ in out else E).append((p_,x['session'],e))
  if e!='crash':W[p_,x['session']].append((int(x['step']),e))
 a('nothing_before_yes',E[:4] or len(X),'no event of a player who has not said yes',not E);a('quiet_after_opt_out',O[:4],'none',not O)
 pat=re.compile(r'[\w.+-]+@[\w-]+\.\w+|\b(?:\d{1,3}\.){3}\d{1,3}\b');bad=[x['detail'] for x in X if pat.search(' '.join(x.values())) or any(re.search(rf'\b{re.escape(n)}\b',' '.join(x.values()),re.I) for n in b['real_names'])];a('no_personal_details',bad[:3],'no mail or network address and no real name',not bad)
 gap=[k for k,v in W.items() if [s for s,_ in v]!=list(range(len(v))) or v[0][1]!='session_start' or v[-1][1]!='session_end'];a('sessions_are_whole',gap[:4] or f'{len(W)} sessions','every kept session has all its steps in order, from start to end',not gap and bool(W))
 old=sorted({int(x['day']) for x in X if int(x['day'])<b['today']-b['keep_days']});a('old_days_are_gone',old[:4],f"nothing before day {b['today']-b['keep_days']}",not old)
 kid=[(x['player'],x['event']) for x in X if x['player'] in b['minors'] and x['event'] not in('consent_yes','consent_no','opt_out','crash')];a('minors_send_only_crashes',kid[:4],'optional events of players under 18 stay off',not kid)
 return R
def closed(k,f):
 """A file that cannot be read fails every check; it never stops the round."""
 def g(p,b):
  try:return f(p,b)
  except Exception as e:return [(n,repr(e)[:160],'a file that can be read',False) for n in dict.fromkeys(FAULTS[k].values())]
 return g
GRADE=dict(story_graph=closed('story_graph',story),event_log=closed('event_log',log));EXT=dict(story_graph='.json',event_log='.csv')
