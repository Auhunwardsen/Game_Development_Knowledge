#!/usr/bin/env python3
"""Checks behind skills from a real boss fight and from user requests. Each does the job the advised way and the common wrong way on random cases, and the wrong way must fail.
Usage: python3 lab/scene_checks.py OUT.json [SEED]   Needs NumPy only. Everything is simulated: no engine runs, and nothing here proves that a scene or a sound is good."""
import json,pathlib,sys
import numpy as np
N=200
def support(r):
 """Parts are boxes. Follow touching parts from the ground, and compare with a check that only looks for overlaps."""
 ok=wrong=0
 for _ in range(N):
  # a tower with a lamp on an arm, all touching, and one more part that hangs in the air by 1 to 30 cm
  boxes=[(np.r_[-5,-5,-1.],np.r_[5,5,0.])];top=0.
  for _ in range(int(r.integers(2,6))):h=r.uniform(.3,1);boxes.append((np.r_[-.4,-.4,top],np.r_[.4,.4,top+h]));top+=h
  boxes.append((np.r_[.4,-.1,top-.2],np.r_[1.2,.1,top-.1]))
  # Leave at least 1 cm below the loose box even on the shortest tower.
  gap=r.uniform(.01,min(.3,top-.4-.01))
  loose=len(boxes);boxes.append((np.r_[1.0,-.1,top-.4-gap],np.r_[1.2,.1,top-.2-gap]))
  between=lambda a,b:float(np.max(np.maximum(a[0]-b[1],b[0]-a[1]))) # over 0 is a gap, under 0 is how deep they overlap
  seen,todo={0},[0]
  while todo:
   i=todo.pop();new=[j for j in range(len(boxes)) if j not in seen and between(boxes[i],boxes[j])<=.002];seen|=set(new);todo+=new
  ok+=set(range(len(boxes)))-seen=={loose}
  wrong+=any(between(boxes[loose],b)<-.002 for b in boxes[:loose]) # the overlap check reports the loose part
 return ok==N,wrong==N,dict(cases=N,found_by_tracing=ok,found_by_overlap_check=wrong)
def coplanar(r):
 """Two surfaces cut into different triangles, 32-bit depth. One shares the wall's plane, the other sits 2 mm in front."""
 def depth(shift,cut):
  z=np.array([Z0,Z1,Z2],np.float32)-np.float32(shift);w=(W@cut).astype(np.float32);v=(np.linalg.inv(cut)@z.astype(np.float64)).astype(np.float32);return np.float32(.1)/(w*v).sum(1,dtype=np.float32)
 good=bad=0
 for _ in range(N):
  Z0,Z1,Z2=r.uniform(3,30,3);W=r.dirichlet(np.ones(3),4000);cut=np.eye(3)+r.uniform(0,.3,(3,3));wall=depth(0,np.eye(3))
  steady=lambda d:bool((d>wall).all() or (d<wall).all() or (d==wall).all()) # the same surface must win at every point
  good+=steady(depth(.002,cut));bad+=steady(depth(0,cut))
 return good==N,bad==N,dict(cases=N,steady_2_mm_apart=good,steady_on_one_plane=bad)
def identity(r):
 """Five takes for each of four characters, described by the level in eight bands and three timings. A take must be closest to a take of its own character."""
 def own(spread):
  hits=0
  for _ in range(N):
   base=r.normal(0,1,11);C=base+spread*r.normal(0,1,(4,11));X=(C[:,None]+.35*r.normal(0,1,(4,5,11))).reshape(20,11);who=np.repeat(np.arange(4),5);D=np.linalg.norm(X[:,None]-X[None],axis=2);np.fill_diagonal(D,np.inf);hits+=(who[D.argmin(1)]==who).mean()
  return hits/N
 a,b=own(1.5),own(.1);return a>=.9,b>=.9,dict(own_character_nearest=round(float(a),3),one_recipe_for_all=round(float(b),3))
def contrast(r):
 """Light text over a dark scene with a few lit windows: judge by the usual background or by the brightest one."""
 ratio=lambda a,b:(max(a,b)+.05)/(min(a,b)+.05);missed=caught=0
 for _ in range(N):
  bg=r.uniform(.01,.06,400);bg[r.choice(400,20,False)]=r.uniform(.5,1,20);text=r.uniform(.5,.9);truth=min(ratio(text,b) for b in bg)>=4.5
  missed+=int((ratio(text,np.median(bg))>=4.5)==truth);caught+=int((ratio(text,bg.max())>=4.5)==truth)
 return caught==N,missed==N,dict(cases=N,right_by_brightest=caught,right_by_usual=missed)
def verdicts(r):
 """One skill is left out of an otherwise finished audit. The gate walks the whole tree; a plain checklist only looks at the lines it has."""
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'));import skill_gate as g
 known=g.skills()[1];names=sorted(known);caught=missed=0
 for _ in range(20):
  V={p:dict(verdict='pass',why='seen in the test run',check='run the test again',checked_by='grader') for p in names};lost=names[int(r.integers(len(names)))];del V[lost];J=g.judge(dict(made_by='builder',verdicts=V),known)
  caught+=[p for p in J if J[p][0]!='pass']==[lost];missed+=any(v['verdict']!='pass' for v in V.values())
 return caught==20,missed==20,dict(cases=20,found_by_gate=caught,found_by_checklist=missed)
def clip(r,kind):
 """A thrown, cast, swung or returning move on random timing, already correct. 60 fps, body 1.8 m tall."""
 rel,fly,rest=int(r.integers(24,40)),int(r.integers(14,30)),int(r.integers(30,45));hit=rel+fly;n=hit+rest+1;goal=np.r_[r.uniform(4,8),r.uniform(-1,1),1.2];home=np.r_[.2,0,1.];out=np.r_[.8,0,1.4];wind=np.r_[-.3,0,1.3]
 ease=lambda t:t*t*(3-2*t);key=[(0,home),(rel-10,wind),(rel,out),(hit,out),(n-1,home)]
 if kind=='swung':goal=np.r_[1.5,0,1.4];hit=rel;key=[(0,home),(rel-10,wind),(rel,out),(rel+4,out),(n-1,home)]
 def hand(i):
  for (a,p),(b,q) in zip(key,key[1:]):
   if i<=b:return p+(q-p)*ease((i-a)/(b-a))
 S=[hand(i) for i in range(n)];O=[]
 for i in range(n):
  if kind=='swung' or (i<=rel and kind!='cast') or i==rel:O.append(S[i])
  elif i<rel:O.append(None)
  elif i<=hit:O.append(out+(goal-out)*(i-rel)/(hit-rel))
  elif kind=='returning':O.append(goal+(S[i]-goal)*min(1,(i-hit)/(rest*.8)))
  else:O.append(None)
 E=dict(start=0,contact=hit,end=n-1,**({} if kind=='swung' else dict(release=rel)));T=[dict(source=S[i].tolist(),object=None if O[i] is None else O[i].tolist(),target=goal.tolist(),**(dict(tip=(S[i]+np.r_[.7,0,0]).tolist()) if kind=='swung' else {})) for i in range(n)]
 return dict(fps=60,height=1.8,frames=T,events=E,cues=dict(effect=dict(event='contact',frame=hit+1),sound=dict(event='contact',frame=hit),camera=dict(event='contact',frame=hit+1),damage=dict(event='contact',frame=hit)),after='returns' if kind in('swung','returning') else 'gone',target_radius=.3)
def broken(r,c,link):
 """Break exactly one link of a correct move."""
 F=c['frames'];E=c['events'];rel=E.get('release');hit=E['contact'];move=lambda i,v:F[i].update(object=(np.array(F[i]['object'])+v).tolist())
 if link=='origin':
  first=next(i for i,f in enumerate(F) if f['object']);[move(i,np.r_[0,0,.9]) for i in range(first,rel+1)]
 elif link=='grip':[move(i,np.r_[0,.25,0]) for i in range(4,(rel or hit)-4)]
 elif link=='release':
  for i in range(rel,rel+6):F[i]['object']=None
 elif link=='path':[move(i,np.r_[0,0,1.2]) for i in range((rel+hit)//2,(rel+hit)//2+3)]
 elif link=='contact':[f.update(target=(np.array(f['target'])+np.r_[0,1.5,0]).tolist()) for f in F]
 elif link=='return':F[-1]['object']=F[hit]['object'] if c['after']=='gone' else None
 else:c['cues'][str(r.choice(['effect','sound','camera','damage']))]['frame']=hit+int(r.integers(6,20))*int(r.choice([-1,1]))
 return c
def chain(r):
 """Four kinds of move, each correct and with one link broken. Following every frame must name the link; looking only at the first, contact and last picture misses most."""
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'));import attack_chain as t
 clean=named=few=total=0;kinds=('thrown','cast','swung','returning')
 for k in range(N):
  kind=kinds[k%4];clean+=not t.check(clip(r,kind));links=[l for l in t.LINKS if not(kind=='swung' and l in('origin','release','path')) and not(kind=='cast' and l=='grip')]
  for link in links:
   c=broken(r,clip(r,kind),link);total+=1;named+=link in t.check(c);F=c['frames'];h=c['events']['contact'];o=F[h]['object'];tip=F[h].get('tip') or o
   few+=o is None or np.linalg.norm(np.array(tip)-F[h]['target'])>.4 or (F[-1]['object'] is None)!=(c['after']=='gone')
 return clean==N and named==total,few>=.9*total,dict(correct_moves_passed=clean,broken_moves=total,link_named=named,seen_in_three_pictures=int(few))
def rings(r):
 """A camera moves over random hills with one detail ring under it. Snapped to its spacing, with points morphing onto the coarser grid, the drawn ground keeps still and meets the next ring; a ring that slides with the camera does neither."""
 good=bad=0
 for _ in range(N):
  a,f,p=r.uniform(.3,1,6),r.uniform(.2,2,6),r.uniform(0,6.28,6);h=lambda x:(a*np.sin(np.outer(np.atleast_1d(x),f)+p)).sum(1);d=2.**int(r.integers(-1,2));n=32;half=n*d/2;probe=np.linspace(-d,d,41);coarse=lambda x:np.interp(x,g:=np.arange(-40,41)*2*d,h(g))
  def ring(cam,snap):
   c=np.round(cam/(2*d))*2*d if snap else cam;x=c+np.arange(-n//2,n//2+1)*d;y=h(x)
   if snap:t=np.clip((abs(x-cam)/half-.7)/.15,0,1);y=(1-t)*y+t*coarse(x) # full morph at 85% leaves room for the snapping step
   return x,y
  def steady(snap):
   cams=np.linspace(0,1.7*d,12);seen=[np.interp(probe,*ring(c,snap)) for c in cams];still=max(np.ptp(np.array(seen),axis=0))<1e-9
   joints=max(abs(y[i]-coarse(x[i])) for c in cams for x,y in[ring(c,snap)] for i in(0,-1));return still and joints<1e-9
  good+=steady(True);bad+=steady(False)
 return good==N,bad==N,dict(cases=N,still_and_joined_when_snapped=int(good),when_sliding=int(bad))
def leap(r,fault=None):
 """A short leap, then a heavy swing at chest height, 60 fps, 1.8 m tall. Everything obeys physics unless one fault is asked for."""
 dt=1/60;air=int(r.integers(16,26));turn=int(r.integers(20,28));rest=30;a=20;b=a+air;s=b+20;e=s+turn;n=e+rest;L=r.uniform(1.1,1.4);side=int(r.choice([-1,1]));ease=lambda t:np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
 g=9.81*(.35 if fault=='gravity' else 1);F=[]
 for i in range(n):
  t=(i-a)*dt;z=max(0,g/2*t*(air*dt-t)) if a<=i<=b else 0.;ang=side*(-1.7+3.4*ease((i-s)/turn))
  if fault=='weight' and i>s+.7*turn:ang=side*(-1.7+3.4*ease(.7))
  hand=np.r_[.45*np.cos(.5*ang),.45*np.sin(.5*ang),1.2+z];tip=hand+L*np.r_[np.cos(ang),np.sin(ang),0];feet={k:np.r_[0,y,z] for k,y in dict(left=.25,right=-.25).items()};v0=g/2*air*dt;dip=lambda x:20*dt*v0*(x**3-x**2) if 0<x<1 else 0.;com=np.r_[.03,0,1.+z+dip(i/a)+dip((s-i)/20)];bodyx=0.
  if fault=='footing' and i>=s:feet['left']=feet['left']+np.r_[.2*ease((i-s)/turn),0,0]
  if fault=='balance' and i>=s:com=com+np.r_[.6*ease((i-s)/turn),0,0]
  if fault=='solid' and i>=s:bodyx=.75
  F.append(dict(source=hand.tolist(),object=hand.tolist(),tip=tip.tolist(),com=com.tolist(),root=[0,0,float(z)],parts=dict(torso=[[bodyx,0,.95+z],[bodyx,0,1.45+z],.15],head=[[bodyx,0,1.6+z],[bodyx,0,1.7+z],.1],left_leg=[[0,.12,.9+z],[0,.25,.08+z],.07],right_leg=[[0,-.12,.9+z],[0,-.25,.08+z],.07]),feet={k:dict(at=v.tolist(),planted=not a<i<b) for k,v in feet.items()}))
 hit=(s+e)//2
 for i,f in enumerate(F):f['target']=(np.array(F[hit]['tip'])+np.r_[0,side*(.004 if fault=='reaction' else .25)*ease((i-hit)/12),0]).tolist()
 c=dict(fps=60,height=1.8,frames=F,events=dict(start=0,contact=hit,end=n-1),cues={k:dict(event='contact',frame=hit) for k in('effect','sound','camera','damage')},after='returns',target_radius=.2,body=dict(up=2,ground=0,height_m=1.8,weapon=dict(mass_kg=float(r.uniform(2,4)),length_m=float(L),radius=.03),loose='none: bare test figure',target_mass_kg=float(r.uniform(20,60))))
 for f in F[e:]:f['source']=f['object']=F[-1]['object']
 # the hand comes home so that the chain itself holds
 back=np.array(F[0]['source'])-F[-1]['source']
 for i in range(e,n):k=ease((i-e)/(rest-6));[F[i].update({q:(np.array(F[i][q])+back*k).tolist()}) for q in('source','object','tip')]
 return c
def physical(r):
 """The same leap and swing, correct or with one body fault. The body checks must name the fault; the seven links alone call every one of them fine."""
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'));import attack_chain as t
 clean=named=blind=total=0
 for _ in range(N//4):
  c=leap(r);clean+=not t.check(c) and t.body(c)==({},{})
  for k in t.BODY:c=leap(r,k);total+=1;named+=k in t.body(c)[0];blind+=not t.check(c)
 return clean==N//4 and named==total,blind==0,dict(correct_moves_passed=clean,broken_moves=total,fault_named=named,called_fine_by_the_links_alone=blind)
def areas(r):
 """A random fight that has room, then one thing goes wrong. tools/battle_area.py must name it. Judging by free floor alone does not notice."""
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'));import battle_area as t
 clean=named=total=space=0
 def fight():
  g=r.uniform(5,8);w=r.uniform(8,10);k=g+r.uniform(3,4)
  return dict(floor=[[-w,-3],[w,-3],[w,3],[-w,3]],fighters=[dict(name='hero',feet=[-g/2,0,0],width=1,height=1.8),dict(name='boss',feet=[g/2,0,0],width=2.4,height=r.uniform(3,4))],
   props=[dict(name='wall',min=[-w,3,0],max=[w,3.5,1.]),dict(name='tower',min=[-1,8,0],max=[1,10,r.uniform(7,9)],landmark=True)],attacks=[dict(name='slam',**{'from':'boss','to':'hero'},width=1.2)],cameras=[dict(name='wide',at=[0,-k*1.3,2.2],look=[0,0,1.8],fov=60,aspect=16/9,shows=['hero','boss'])])
 for _ in range(N):
  D=fight();clean+=t.layout(D)==[];f=D['fighters'];x=float(r.uniform(-1,1));cam=D['cameras'][0]['at']
  for kind in('floor','path','view','frame','overlap','landmark','clip'):
   B=json.loads(json.dumps(D))
   if kind=='floor':B['floor']=[[-20,-3],[f[1]['feet'][0]+.6,-3],[f[1]['feet'][0]+.6,3],[-20,3]]
   elif kind=='path':B['props'].append(dict(name='crate',min=[x-.3,-.3,0],max=[x+.3,.3,.8]))
   elif kind=='view':m=(np.array(cam)*.4+np.array(f[0]['feet'])*.6);B['props'].append(dict(name='pillar',min=[m[0]-.5,m[1]-.2,0],max=[m[0]+.5,m[1]+.2,5]))
   elif kind=='frame':B['cameras'][0]['fov']=28
   elif kind=='overlap':B['cameras'][0].update(at=[-14,-.6,2.2],look=[0,0,1.5])
   elif kind=='clip':B['props'].append(dict(name='stone',min=[x-.3,2.6,.2],max=[x+.3,3.05,.7]))
   else:B['props'][1]['landmark']=False
   total+=1;named+=kind in{k for k,_ in t.layout(B)};area=np.prod(np.ptp(np.array(B['floor']),axis=0));used=sum(np.prod(np.subtract(p['max'],p['min'])[:2]) for p in B['props'] if p['max'][1]<=3);space+=used/area<.1
 return clean==N and named==total,space<.5*total,dict(correct_areas_passed=clean,broken_areas=total,fault_named=named,free_floor_said_fine=int(space))
def figures(r):
 """A fighter in a color that differs from the background, half of them equally light. Judge by lightness or by color."""
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent/'tools'));import battle_area as t
 right=color=0;n=100;mask=np.zeros((120,160),bool);mask[30:100,60:95]=True
 def paint(L,hue):
  c=.5+.35*np.cos(hue+np.r_[0,2.094,4.189]);lo,hi=0.,3.
  for _ in range(40):k=(lo+hi)/2;v=float(t.lightness(np.clip(c*k,0,1)));lo,hi=(k,hi) if v<L else (lo,k)
  return np.clip(c*(lo+hi)/2,0,1)
 for i in range(n):
  hue=r.uniform(0,6.28);L=r.uniform(35,60);same=i%2==0;a=paint(L,hue);b=paint(L if same else L-r.uniform(22,30),hue+np.pi);pic=np.where(mask[...,None],a,b);kinds={k for k,_ in t.picture(pic,mask)[0]}
  right+=('outline' in kinds)==same;color+=(np.linalg.norm(a-b)<.15)==same
 return right==n,color==n,dict(cases=n,right_by_lightness=right,right_by_color=int(color))
CHECKS=dict(every_part_reaches_the_ground=support,no_two_surfaces_share_a_plane=coplanar,each_character_has_its_own_sound=identity,contrast_against_the_brightest=contrast,no_skill_is_left_unjudged=verdicts,an_attack_is_one_unbroken_chain=chain,terrain_rings_snap_and_morph=rings,an_attack_obeys_the_body=physical,a_battle_area_has_room_and_a_view=areas,fighters_stand_out_in_gray=figures)
def main(out,seed=1):
 rep={}
 for i,(k,f) in enumerate(CHECKS.items()):a,b,x=f(np.random.default_rng([seed,i]));rep[k]=dict(recommended=bool(a),wrong_way=bool(b),measured=x);print('PASS' if a and not b else 'FAIL',k,x)
 bad=[k for k,v in rep.items() if not v['recommended'] or v['wrong_way']];pathlib.Path(out).write_text(json.dumps(dict(seed=seed,checks=rep,failures=bad),indent=1)+'\n');return bool(bad)
if __name__=='__main__':raise SystemExit(main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 1))
