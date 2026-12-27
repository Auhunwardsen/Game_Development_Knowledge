"""Grade the motion and camera numbers of a character against its resolved_spec.json. grade_locomotion_camera.py locomotion.json|camera.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails.
Reads neutral JSON only; a folder holds one of the files or both. A block that is null is reported as "not in this file"; a missing or empty block fails. Engine files are "not checkable" and fail. Limits: animation.blendspace, foot_ik, spring, ragdoll and camera.*.
LOCOMOTION {"dt", "blendspace": {"axes", "samples": [{"clip", "speed_mps", "direction_deg"}], "triangles": [[i, j, k]] or null}, "foot_ik": {"locks": [{"foot", "start_s", "end_s", "speed_mps", "release_s"?, "clip"?}]}, "springs": [{"name", "stiffness", "damping", "mass", "integrator"}], "ragdoll": [{"name", "parent", "mass_kg", "linear_damping", "angular_damping", "swing_deg", "twist_deg"}]}. Direction: 0 is forward, positive is right, -180 to 180. Direction does not matter at speed 0.
 known_keys: no unknown key, and at least one block. blendspace_quadrants: each pose the spec asks for exists, found by speed and direction, not by name (run: forward, at least 1.4 times the slowest forward clip); a clip named left or right goes that way.
 blendspace_no_holes: how far any reachable pose is from the nearest clip, speed as share of the top speed and direction as share of 180 degrees. Reachable: up to the top speed of the clips to its left and right. Declared triangles must cover the samples once, without gap, overlap or unused sample, on the speed-direction plane or on the plane of velocities.
 foot_locks: both feet, taking turns, one foot never locked twice at once, foot speed, release time where given and always the time until the same foot locks again.
 spring_stable: m x'' + c x' + k x = 0. Eigenvalues of one step of the named integrator (explicit: both from old values; semi_implicit: new speed moves the position; exact: closed form) inside the unit circle at dt AND at 2 dt, and sqrt(k/m) dt under step_factor_max (not for exact). spring_damping: c / (2 sqrt(k m)).
 ragdoll_limits: one tree of named bones, mass above 0, both dampings from the spec's minimum to below 1/dt, swing 0 to 180, twist low below high.
CAMERA {"arm": {"length_m", "probe_radius_m", "return_s", "collision_layers", "near_clip_m"}, "fov": {"base_deg", "kicks": [{"event", "add_deg", "in_s", "out_s"}], "axis"?, "aspect"?}, "dof": [{"from_m", "to_m", "pull_s", "aperture"}], "shake": [{"event", "pitch_deg", "yaw_deg", "roll_deg", "seconds"?, "hz"?}], "rails": [{"name"?, "points", "times"}]}
 arm_range: length, return time, near clip at most the spec's. arm_collision: layers named, probe at least the spec's and at least as far as the corner of the near plane at the widest FOV with its largest kick, 16:9 unless aspect says otherwise. fov_kick, dof_pull, shake_limit (each axis).
 rails_smooth: times rise, and the velocity changes by at most .4 of the top speed from one piece to the next (own starting point: a smooth start needs 8 pieces, a bend about 20 degrees a piece).
Cannot prove: that clips move at the declared speed or feet stay where declared (grade the .glb with the animation exams for that), that an engine uses this integrator, step or layer, how motion or a cut looks, comfort. A step that changes from frame to frame is only covered up to 2 dt. Not graded, handoff only: aim offsets, turn in place, motion matching, hit reactions, rail speed."""
import difflib,json,math,pathlib,sys
import numpy as np
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain
from grade_uv_forensics import Unfit,need,show
MOVE=['blendspace_quadrants','blendspace_no_holes','foot_locks','spring_stable','spring_damping','ragdoll_limits'];CAM=['arm_range','arm_collision','fov_kick','dof_pull','shake_limit','rails_smooth'];CHECKS=['known_keys']+MOVE+CAM
keys=lambda s:dict.fromkeys(s.split(),0)
LOCO=dict(dt=0,blendspace=dict(axes=0,samples=[keys('clip speed_mps direction_deg')],triangles=0),foot_ik=dict(locks=[keys('foot start_s end_s speed_mps release_s clip')]),springs=[keys('name stiffness damping mass integrator')],ragdoll=[keys('name parent mass_kg linear_damping angular_damping swing_deg twist_deg')])
RIG=dict(arm=keys('length_m probe_radius_m return_s collision_layers near_clip_m'),fov=dict(base_deg=0,kicks=[keys('event add_deg in_s out_s')],axis=0,aspect=0),dof=[keys('from_m to_m pull_s aperture')],shake=[keys('event pitch_deg yaw_deg roll_deg seconds hz')],rails=[keys('name points times')])
ENGINE={'.uasset','.umap','.tres','.tscn','.res','.scn','.prefab','.unity','.asset','.anim','.controller','.bank','.bnk','.fspro','.wproj','.wwu','.skel','.spine','.fbx','.blend','.ttf','.otf','.fnt'}
r3=lambda x:round(float(x),3);number=lambda x:type(x) in(int,float) and math.isfinite(x)
def unknown(J,T,w=''):
 """Keys that the format does not have, with a spelling hint. T: 0 is any value, a list holds the form of its items."""
 if T==0 or J is None:return []
 if type(J) is not type(T):return [f"{w or 'the file'} is not a {'list' if isinstance(T,list) else 'table'}"]
 if isinstance(T,list):return [m for i,x in enumerate(J) for m in (unknown(x,T[0],f'{w}[{i}]') if x is not None else [f'{w}[{i}] is null'])]
 o=[]
 for k,v in J.items():
  n=f'{w}.{k}' if w else k
  if k in T:o+=unknown(v,T[k],n)
  else:h=difflib.get_close_matches(str(k),list(T),1,.5);o.append(n+(f' (did you mean {h[0]}?)' if h else ''))
 return o
def engine_file(path):
 """Names of engine or middleware files at a path; nothing in them can be read here."""
 path=pathlib.Path(path);return sorted(f.name for f in (path.rglob('*') if path.is_dir() else [path]) if f.suffix.lower() in ENGINE)
def load(path,names):
 """The neutral files of a folder, or one file, as {name: table}."""
 path=pathlib.Path(path);raw=engine_file(path)
 if not path.is_dir() and raw:raise Unfit(f'not checkable (SKIPPED): {raw[0]} is an engine or middleware file; export the neutral .json')
 F=[path/n for n in names if (path/n).is_file()] if path.is_dir() else [path]
 if not F:raise Unfit((f'not checkable (SKIPPED): only engine or middleware files here ({raw[0]}); ' if raw else 'nothing found: ')+'the folder needs '+' or '.join(names))
 O={f.name:json.loads(f.read_text(encoding='utf-8-sig')) for f in F}
 for n,j in O.items():
  if not isinstance(j,dict) or not j:raise Unfit(f'{n} is not a table')
 return O
def num(d,k,w,lo=-math.inf,hi=math.inf,above=None):
 """A finite number of a table inside lo to hi, both allowed, or strictly above a value."""
 v=d.get(k) if isinstance(d,dict) else None
 if not number(v):raise Unfit(f'{w}: {k} is {v!r}, not a number')
 if not lo<=v<=hi or above is not None and v<=above:raise Unfit(f'{w}: {k} is {v}')
 return v
def block(J,k,kind=dict,what='this file'):
 """A block of the file. null: Skip. Missing, empty or of another kind: a failure."""
 if k not in J:raise Unfit(f'nothing found: no {k} in the file (write null when there is none)')
 v=J[k]
 if v is None:raise Skip(f'not in {what}: {k} is null')
 if not isinstance(v,kind) or not v or kind is list and not all(isinstance(x,dict) for x in v):raise Unfit(f'nothing found: {k} is empty or not a {kind.__name__} of tables')
 return v
def rows(V,bad):return {**V,**({'problems':bad[:6]} if bad else {})}
def label(d,i,k='name'):v=d.get(k);return v if isinstance(v,str) and v else f'number {i}'
def step(k,c,m,dt,how):
 """The matrix that takes (position, speed) one step on."""
 if how=='explicit':return np.array([[1,dt],[-k*dt/m,1-c*dt/m]])
 if how=='semi_implicit':return np.array([[1-k*dt*dt/m,dt*(1-c*dt/m)],[-k*dt/m,1-c*dt/m]])
 from scipy.linalg import expm
 return expm(np.array([[0,1],[-k/m,-c/m]])*dt)
def tiled(P,T):
 """What is wrong with triangles T as a cover of the hull of the points P, or None."""
 from scipy.spatial import ConvexHull
 u,at=np.unique(np.round(P,9),axis=0,return_inverse=True);at=at.ravel();F=at[T];cr=lambda a,b:a[...,0]*b[...,1]-a[...,1]*b[...,0]
 if set(range(len(u)))-set(F.ravel().tolist()):return 'a sample is in no triangle'
 A=cr(u[F[:,1]]-u[F[:,0]],u[F[:,2]]-u[F[:,0]])/2
 if (abs(A)<1e-9).any():return 'a triangle without area'
 F=np.where(A[:,None]<0,F[:,::-1],F);H=ConvexHull(u,qhull_options='Qt');E=[(int(t[i]),int(t[(i+1)%3])) for t in F for i in range(3)];S=set(E)
 if len(S)<len(E):return 'triangles lie over each other'
 for a,b in S:
  if (b,a) not in S and not (abs(H.equations[:,:2]@u[[a,b]].T+H.equations[:,2:])<1e-7).all(1).any():return 'a triangle is missing'
 return None if abs(abs(A).sum()-H.volume)<1e-6*H.volume else 'the triangles do not cover the samples once'
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 try:S=plain(spec);S=S if isinstance(S,dict) else {};D=load(path,['locomotion.json','camera.json'])
 except Unfit as e:return [(c,str(e)[:200],'a neutral locomotion or camera .json',False) for c in CHECKS],{}
 except Exception as e:return broken(CHECKS,e,'a readable locomotion or camera .json'),{}
 L=R=None
 for n,j in D.items():
  if n=='locomotion.json' or n!='camera.json' and len(set(j)&set(LOCO))>=len(set(j)&set(RIG)):L=j
  else:R=j
 A=lambda k,*a:need(S,'animation.'+k,*a);C=lambda k,*a:need(S,'camera.'+k,*a)
 def got(J,k,kind=dict):
  if J is None:raise Skip(f"not in this file: no {'locomotion' if J is L and k in LOCO else 'camera'}.json here")
  return block(J,k,kind)
 def known_keys():
  bad=[m for J,T in((L,LOCO),(R,RIG)) if J is not None for m in unknown(J,T)];n=sum(J[k] is not None for J,T in((L,LOCO),(R,RIG)) if J is not None for k in J if k in T and k!='dt');return bad[:8] or f'{n} blocks, all keys known','only known keys, at least one block',not bad and n>0
 @once
 def samples():
  b=got(L,'blendspace');X=b.get('samples');ax=A('blendspace.axes')
  if b.get('axes')!=ax:raise Unfit(f"axes {b.get('axes')}, the spec has {ax}")
  if not isinstance(X,list) or len(X)<3 or not all(isinstance(x,dict) for x in X):raise Unfit('nothing found: under 3 samples')
  N=[label(x,i,'clip') for i,x in enumerate(X)];return N,np.array([num(x,'speed_mps',n,0) for n,x in zip(N,X)],float),np.array([num(x,'direction_deg',n,-180,180) for n,x in zip(N,X)],float),b.get('triangles')
 def blendspace_quadrants():
  N,v,d,_=samples();a=abs(d);go=v>=.1;f=go&(a<=30);slow=v[f].min() if f.any() else 0
  P=dict(idle=v<.1,walk_f=f&(v<1.4*max(slow,1e-9)),run_f=f&(v>=1.4*slow),walk_b=go&(a>=150),strafe_l=go&(d<=-60)&(d>=-120),strafe_r=go&(d>=60)&(d<=120));Q=A('blendspace.required');Q=[Q] if isinstance(Q,str) else Q;odd=[q for q in Q if q not in P]
  if odd:raise Unfit(f'animation.blendspace.required has {odd}, only {list(P)} can be found by speed and direction')
  bad=[f'no {q}' for q in Q if not P[q].any()]
  for n,x,g in zip(N,d,go):
   w=set(n.lower().replace('-','_').replace(' ','_').replace('.','_').split('_'));s=bool(w&{'r','right'})-bool(w&{'l','left'})
   if g and 15<abs(x)<165 and s and s*x<0:bad.append(f'{n} is named for the other side ({x:g} degrees)')
  if len({(round(p,4),round(q,2)) for p,q in zip(v,d)})<len(N):bad.append('two samples at one place')
  return rows({q:[n for n,k in zip(N,P[q]) if k][:3] for q in Q if P[q].any()},bad),f'{Q}, clips on the side of their name',not bad
 def blendspace_no_holes():
  N,v,d,T=samples();gap=A('blendspace.gap_max','number');top=v.max();go=v>=.1
  if not go.any():raise Unfit('nothing found: no sample moves')
  far=np.unique(d[go]%360);cap=np.array([v[go&(d%360==x)].max() for x in far])
  def hole(q,s):
   y=np.interp(q,far,cap,period=360)*s;t=abs((q[...,None]-d+180)%360-180)/180;return np.hypot((y[...,None]-v)/top,np.where(v<.1,0,t)).min(-1)
  q,s=np.meshgrid(np.linspace(-180,180,145),np.linspace(0,1,25));h=hole(q,s);i=np.unravel_index(h.argmax(),h.shape);q,s=np.meshgrid(q[i]+np.linspace(-2.5,2.5,41),np.clip(s[i]+np.linspace(-.042,.042,41),0,1));k=hole(q,s);j=np.unravel_index(k.argmax(),k.shape);x=float(k[j]);bad=[]
  if x>gap+1e-6:bad.append('a hole')
  if T is not None:
   try:t=np.array(T);assert t.ndim==2 and t.shape[1]==3 and t.dtype.kind=='i' and t.min()>=0 and t.max()<len(N)
   except Exception:raise Unfit('triangles are not lists of three sample numbers')
   w=[tiled(np.c_[v/top,d/360],t),tiled(np.c_[v*np.sin(np.radians(d)),v*np.cos(np.radians(d))]/top,t)]
   if all(w):bad.append(w[1])
  return rows(dict(largest_hole=r3(x),at=f'{(q[j]+180)%360-180:.0f} degrees, {np.interp(q[j],far,cap,period=360)*s[j]:.1f} m/s',triangles='none declared' if T is None else len(T)),bad),f'every reachable pose within {gap} of a clip; triangles cover all samples once',not bad
 def foot_locks():
  X=got(L,'foot_ik').get('locks');most=A('foot_ik.lock_speed_max_mps','number');a,b=A('foot_ik.release_s')
  if not isinstance(X,list) or not X or not all(isinstance(x,dict) for x in X):raise Unfit('nothing found: foot_ik has no locks')
  G={};bad=[];top=0;rel=0
  for i,x in enumerate(X):
   w=f'lock {i}';f=x.get('foot');s,e=num(x,'start_s',w,0),num(x,'end_s',w);v=abs(num(x,'speed_mps',w));top=max(top,v)
   if not isinstance(f,str) or not f:raise Unfit(f'{w} names no foot')
   if e<=s:bad.append(f'{w} ends before it starts')
   if v>most+1e-9:bad.append(f'{w}: {f} moves at {v} m/s')
   if x.get('release_s') is not None:
    rel+=1
    if not a-1e-9<=num(x,'release_s',w)<=b+1e-9:bad.append(f"{w}: release {x['release_s']} s")
   G.setdefault(str(x.get('clip')),[]).append((s,e,f,x.get('release_s') or a,w))
  for c,q in G.items():
   q.sort();F={f for _,_,f,_,_ in q};n='' if c=='None' else c+': '
   if len(F)!=2:bad.append(f'{n}{len(F)} feet have locks, not 2')
   bad+=[f'{n}{y[4]}: {y[2]} locks twice in a row' for x,y in zip(q,q[1:]) if x[2]==y[2]]
   for f in F:
    o=[x for x in q if x[2]==f];bad+=[f'{n}{f}: '+('locks overlap' if y[0]<x[1] else f'only {y[0]-x[1]:.3f} s to let go')+f' before {y[4]}' for x,y in zip(o,o[1:]) if y[0]-x[1]<x[3]-1e-9]
  return rows(dict(locks=len(X),fastest_mps=r3(top),releases='not in this file' if not rel else rel),bad),f'two feet in turn, at most {most} m/s while locked, {a} to {b} s to let go',not bad
 @once
 def springs():
  X=got(L,'springs',list);dt=num(L,'dt','locomotion',above=0);O=[]
  if not 5e-4<=dt<=.1:raise Unfit(f'dt is {dt} s, not a step of a game (.0005 to .1)')
  for i,x in enumerate(X):
   n=label(x,i)
   if x.get('integrator') not in('explicit','semi_implicit','exact'):raise Unfit(f"{n}: integrator {x.get('integrator')!r}, not explicit, semi_implicit or exact")
   O.append((n,num(x,'stiffness',n,above=0),num(x,'damping',n,0),num(x,'mass',n,above=0),x['integrator']))
  return dt,O
 def spring_stable():
  dt,X=springs();lim=A('spring.step_factor_max','number');V={};bad=[]
  for n,k,c,m,how in X:
   z=[float(abs(np.linalg.eigvals(step(k,c,m,h,how))).max()) for h in(dt,2*dt)];s=math.sqrt(k/m)*dt;V[n]=[round(z[0],4),round(z[1],4),r3(s)]
   if z[0]>=1-1e-9:bad.append(f'{n}: grows at dt')
   elif z[1]>=1-1e-9:bad.append(f'{n}: grows at 2 dt')
   if how!='exact' and s>lim*(1+1e-9):bad.append(f'{n}: too stiff for the step')
  return rows(V,bad),f'[growth per step at {dt:.5g} s, at twice that, step factor]: both growths under 1, factor at most {lim} (not for exact)',not bad
 def spring_damping():
  _,X=springs();a,b=A('spring.damping_ratio');V={n:r3(c/(2*math.sqrt(k*m))) for n,k,c,m,_ in X};bad=[n for n,k,c,m,_ in X if not a*(1-1e-6)<=c/(2*math.sqrt(k*m))<=b*(1+1e-6)];return rows(V,bad),f'damping ratio {a} to {b}',not bad
 def ragdoll_limits():
  X=got(L,'ragdoll',list);low=A('ragdoll.damping_min','number');dt=num(L,'dt','locomotion',above=0);N=[x.get('name') for x in X];up={x.get('name'):x.get('parent') for x in X};bad=[];M={}
  if not all(isinstance(n,str) and n for n in N) or len(up)<len(N):raise Unfit('bones need names, each used once')
  if sum(p is None for p in up.values())!=1:bad.append(f'{sum(p is None for p in up.values())} roots')
  for x,n in zip(X,N):
   M[n]=num(x,'mass_kg',n,above=0);p=up[n];seen={n}
   if p is not None and p not in up:bad.append(f'{n}: no bone {p!r}')
   while p in up and p not in seen:seen.add(p);p=up[p]
   if p in seen:bad.append(f'{n} is in a loop')
   for k in('linear_damping','angular_damping'):
    q=num(x,k,n)
    if not low-1e-9<=q<1/dt:bad.append(f'{n}: {k} {q}')
   if up[n] is None and 'swing_deg' not in x and 'twist_deg' not in x:continue
   t=x.get('twist_deg')
   if not 0<num(x,'swing_deg',n)<180:bad.append(f"{n}: swing {x['swing_deg']}")
   if not isinstance(t,list) or len(t)!=2 or not all(map(number,t)) or not -180<=t[0]<t[1]<=180:bad.append(f'{n}: twist {t}')
  J=[max(M[n]/M[p],M[p]/M[n]) for n,p in up.items() if p in M];return rows(dict(bones=len(X),largest_mass_ratio=r3(max(J,default=1))),bad),f'one tree, damping at least {low}, limits set and in order',not bad
 # ---- camera
 def between(v,k):a,b=C(k);return a*(1-1e-9)<=v<=b*(1+1e-9)
 @once
 def lens():
  f=got(R,'fov');b=num(f,'base_deg','fov',above=0,hi=175);K=f.get('kicks');ax=C('fov_axis',('horizontal','vertical'));q=f.get('aspect',[16,9])
  if f.get('axis',ax)!=ax:raise Unfit(f"fov axis {f['axis']!r}, the spec has {ax!r}")
  if not isinstance(q,list) or len(q)!=2 or not all(number(x) and x>0 for x in q):raise Unfit('fov aspect is not two numbers')
  if not isinstance(K,list) or not all(isinstance(x,dict) for x in K):raise Unfit('fov has no list of kicks (an empty one is fine)')
  return b,K,ax,q[0]/q[1]
 def arm_range():
  a=got(R,'arm');V={k:num(a,k,'arm') for k in('length_m','return_s','near_clip_m')};n=C('near_clip_m','number');bad=[k for k,s in(('length_m','arm_length_m'),('return_s','arm_return_s')) if not between(V[k],s)]+(['near_clip_m'] if not 0<V['near_clip_m']<=n*(1+1e-9) else []);return rows(V,bad),f"length {C('arm_length_m')} m, return {C('arm_return_s')} s, near clip at most {n} m",not bad
 def arm_collision():
  a=got(R,'arm');b,K,ax,q=lens();r,n=num(a,'probe_radius_m','arm'),num(a,'near_clip_m','arm',above=0);y=a.get('collision_layers');low=C('arm_probe_radius_m','number');wide=b+max([0]+[num(x,'add_deg',label(x,i,'event')) for i,x in enumerate(K)]);bad=[]
  if wide>=179:raise Unfit(f'the widest FOV is {wide} degrees')
  t=math.tan(math.radians(wide/2));h,v=(t,t/q) if ax=='horizontal' else (t*q,t);c=n*math.sqrt(1+h*h+v*v)
  if r<low*(1-1e-9):bad.append('probe under the minimum of the spec')
  if r<c*(1-1e-9):bad.append('the near plane sticks out of the probe')
  if not isinstance(y,list) or not y or not all(isinstance(x,str) and x.strip() for x in y) or len(set(y))<len(y):bad.append('collision layers are not named')
  return rows(dict(probe_m=r,near_corner_m=round(c,4),widest_fov=wide,layers=y),bad),f'probe at least {low} m and not under the corner distance of the near plane; layers named',not bad
 def fov_kick():
  b,K,ax,_=lens();most,s=C('fov_kick_deg_max','number'),C('fov_kick_s_max','number');bad=[] if between(b,'fov_base_deg') else [f'base {b}'];V={}
  for i,x in enumerate(K):
   n=label(x,i,'event');d,u,o=num(x,'add_deg',n),num(x,'in_s',n),num(x,'out_s',n);V[n]=[d,u,o]
   if not isinstance(x.get('event'),str) or not x['event']:bad.append(f'{n} has no event')
   if abs(d)>most*(1+1e-9):bad.append(f'{n}: {d} degrees')
   if not (0<u<=s*(1+1e-9) and 0<o<=s*(1+1e-9)):bad.append(f'{n}: {u} s in, {o} s out')
  if len(V)<len(K):bad.append('an event has two kicks')
  return rows(dict(base=b,kicks=V or 'none'),bad),f"base {C('fov_base_deg')} degrees {ax}, kicks up to {most} degrees, above 0 to {s} s in and out",not bad
 def dof_pull():
  X=got(R,'dof',list);low=C('dof_pull_s_min','number');bad=[];T=[]
  for i,x in enumerate(X):
   w=f'pull {i}';t=num(x,'pull_s',w);num(x,'from_m',w,above=0),num(x,'to_m',w,above=0),num(x,'aperture',w,above=0);T.append(t)
   if t<low*(1-1e-9):bad.append(f'{w}: {t} s')
  return rows(dict(pulls=len(X),fastest_s=min(T)),bad),f'at least {low} s, distances and aperture above 0',not bad
 def shake_limit():
  X=got(R,'shake',list);most=C('shake_deg_max','number');bad=[];V={}
  for i,x in enumerate(X):
   n=label(x,i,'event');q=[num(x,k,n) for k in('pitch_deg','yaw_deg','roll_deg') if x.get(k) is not None]
   if not q:raise Unfit(f'{n} has no pitch_deg, yaw_deg or roll_deg')
   V[n]=m=max(map(abs,q));bad+=[f'{n}: {k} {x[k]}' for k in('seconds','hz') if x.get(k) is not None and not (number(x[k]) and x[k]>0)]
   if m>most*(1+1e-9):bad.append(f'{n}: {m} degrees')
  return rows(V,bad),f'at most {most} degrees on each axis',not bad
 def rails_smooth():
  X=got(R,'rails',list);bad=[];V={}
  for i,x in enumerate(X):
   n=label(x,i)
   try:p,t=np.array(x['points'],float),np.array(x['times'],float);assert p.ndim==2 and p.shape[1]==3 and t.shape==(len(p),) and len(p)>=3 and np.isfinite(p).all() and np.isfinite(t).all()
   except Exception:raise Unfit(f'{n}: needs at least 3 points of three numbers and as many times')
   if (np.diff(t)<=0).any():bad.append(f'{n}: times do not rise');continue
   v=np.diff(p,axis=0)/np.diff(t)[:,None];top=np.linalg.norm(v,axis=1).max()
   if top<=0:bad.append(f'{n} never moves');continue
   j=np.linalg.norm(np.diff(v,axis=0),axis=1)/top;V[n]=dict(top_mps=r3(top),largest_jump=r3(j.max()))
   if j.max()>.4+1e-9:bad.append(f'{n}: jumps at point {int(j.argmax())+1}')
  return rows(V,bad),'times rise, velocity changes by at most .4 of the top speed between pieces',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{k:v for k,v in (('engine files, not judged',engine_file(path)),) if v}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('locomotion','camera_rig','motion_pack'),grade);EXT=dict(locomotion='.json',camera_rig='.json',motion_pack='')
FAULTS=dict(
 locomotion=dict(no_left_strafe='blendspace_quadrants',strafes_swapped='blendspace_quadrants',run_at_walking_speed='blendspace_quadrants',run_far_from_every_clip='blendspace_no_holes',triangle_missing='blendspace_no_holes',same_foot_twice='foot_locks',locked_foot_slides='foot_locks',lets_go_too_late='foot_locks',spring_blows_up='spring_stable',stable_only_at_the_full_rate='spring_stable',step_too_long_for_the_spring='spring_stable',spring_never_settles='spring_damping',ragdoll_without_damping='ragdoll_limits',twist_limits_swapped='ragdoll_limits',ragdoll_in_two_parts='ragdoll_limits'),
 camera_rig=dict(probe_smaller_than_the_near_plane='arm_collision',no_collision_layer='arm_collision',arm_too_long='arm_range',arm_snaps_back='arm_range',kick_too_strong='fov_kick',kick_too_slow='fov_kick',focus_jumps='dof_pull',shake_too_strong='shake_limit',rail_time_runs_back='rails_smooth',rail_speed_doubles='rails_smooth',key_misspelled='known_keys'),
 motion_pack=dict(no_strafe_at_all='blendspace_quadrants',unstable_spring='spring_stable',probe_forgets_the_kick='arm_collision'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
