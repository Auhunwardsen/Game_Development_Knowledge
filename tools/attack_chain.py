#!/usr/bin/env python3
"""Follow one attack or ability frame by frame: is the chain unbroken, and does the body obey collision, gravity and weight? Exit 0 only if every link and every body check passes.
A pass means these faults were not found. It never means that the attack is good, has a theme or suits the character: a person decides that.
Usage: attack_chain.py CLIP.json     Export the positions from the engine or read them off the frames. Python only.
CLIP.json: {"fps": 60, "height": 1.8, "frames": [FRAME ...], "events": {...}, "cues": {...}, "after": "...", "target_radius": 0.3}
 height  of the character, in the unit of the positions. All distances are judged against it, so meters, centimeters and pixels all work.
 FRAME   {"source": the point on the character it comes from (hand, mouth, staff tip, back), "object": grip of the weapon or center of the projectile or beam head, null while not visible,
          "tip": striking point if it is not the object, "target": point that should be hit, "root": feet of the character, if it moves,
          "second": the other hand and "second_grip": the place on the weapon it should hold, for two-handed weapons, plus the body fields below}. Points are 2D or 3D.
          2D means the picture plane, so parts that pass in front of each other look as if they touch: export 3D for the solid check, or name those parts in "overlaps".
 events  frame numbers: start, release (leave out if the weapon stays in the hand), contact (leave out for a planned miss), end
 cues    effect, sound, camera and damage, each {"event": one of the events, "frame": number} or "none: reason"
 after   returns = back in the hand, gone = visibly used up, stays = lies or sticks where it landed
 body    "none: reason" only if no body is seen, such as a trap. Otherwise {"up": index of the up axis, "up_sign": -1 for pictures with y down, "ground": height of the floor, "height_m": real height of the character,
          "weapon": {"mass_kg", "length_m", "radius"} or "none: reason", "gravity": 1, "overlaps": {"part name": "reason"}, "strength": 1,
          "loose": ["cloak", "scarf", "hair"], every loose thing the character wears, each also in "parts", or "none: reason", "target_mass_kg": 80, or "none: reason" if the target cannot move}. Leave out what is 1 or empty. All parts are checked against each other, except those that already touch on the first frame; name a wanted overlap as "a+b" in overlaps.
          In every FRAME: "parts": {name: [end, end, radius]} for torso, head, legs, cloak and so on, without the arm that holds the weapon; "feet": {name: {"at": point under the foot, "planted": true}}; "com": center of mass, weapon included
Links: origin, grip, release, path, contact, return, cues. Body: solid (weapon, parts, target and floor do not pass through each other), footing, balance, gravity (also no sudden lift), weight (speed, build-up, stopping), reaction (the target moves with the hit, so let "target" follow the struck point). Without the fields a body check reports NOT CHECKED and the exit code is 1.
Contact of a held weapon must fall on a drawn frame, so give the lead-in a whole number of frames."""
import json,math,pathlib,sys
BODY=('solid','footing','balance','gravity','weight','reaction');LINKS=('origin','grip','release','path','contact','return','cues');CUES=('effect','sound','camera','damage');NEAR=.03;LATE=.035;TURN=60
sub=lambda a,b:[x-y for x,y in zip(a,b)];size=lambda a:math.sqrt(sum(x*x for x in a));gap=lambda a,b:size(sub(a,b))
def reach(p,a,b):
 """Distance from point p to the line from a to b."""
 d=sub(b,a);n=sum(x*x for x in d);t=max(0,min(1,sum(x*y for x,y in zip(sub(p,a),d))/n)) if n else 0;return gap(p,[x+t*y for x,y in zip(a,d)])
def check(c):
 """{link: [what is wrong]}; an empty dict means the chain holds. ValueError for a clip that cannot be judged."""
 try:
  F=c['frames'];E=c['events'];S=[f['source'] for f in F];O=[f.get('object') for f in F];n=len(F);tol=NEAR*c['height'];fps=c['fps'];after=c['after'];cues=c['cues'];start,end,rel,hit=E['start'],E['end'],E.get('release'),E.get('contact')
  if n<3 or not tol>0 or not fps>0 or after not in('returns','gone','stays') or set(E)-{'start','release','contact','end'} or set(cues)-set(CUES):raise ValueError('wrong value or unknown key')
  order=[x for x in(start,rel,hit,end) if x is not None]
  if any(type(x) is not int or not 0<=x<n for x in order) or order!=sorted(order):raise ValueError('events must be frame numbers in the order start, release, contact, end')
  if any(len(p)!=len(S[0]) or not all(math.isfinite(v) for v in p) for f in F for p in(f['source'],f.get('object'),f.get('tip'),f.get('target'),f.get('root'),f.get('second'),f.get('second_grip')) if p is not None):raise ValueError('every point needs the same number of finite values')
  if hit is not None and F[hit].get('target') is None:raise ValueError('contact needs a target point')
 except (KeyError,TypeError,AttributeError) as e:raise ValueError(f'clip is missing or misuses {e}') from None
 bad={};say=lambda k,m:bad.setdefault(k,[]).append(m);seen=[i for i in range(n) if O[i] is not None]
 if not seen:return {'origin':['the weapon or projectile is never visible']}
 step=lambda i:gap(O[i],O[i-1]) if 0<i<n and O[i] is not None and O[i-1] is not None else 0
 first=seen[0];d=gap(O[first],S[first]);free=min(step(first+1),step(first+2)) if rel is not None and first>=rel else 0
 if d>tol+free:say('origin',f'first seen at frame {first}, {d/c["height"]:.0%} of body height from its starting point')
 if rel is not None:
  out=next((i for i in seen if i>=rel),n)
  if out>rel+1:say('release',f'not visible for {out-rel} frames from the release on')
 held=range(first,(rel if rel is not None else n))
 slips=[i for i in held if O[i] is not None and gap(O[i],S[i])>tol]
 if slips and slips!=[first]:say('grip',f'leaves the hand at frame {slips[0]} although it is held, {len(slips)} frames in all')
 loose=[i for i in range(n) if F[i].get('second') and F[i].get('second_grip') and gap(F[i]['second'],F[i]['second_grip'])>tol]
 if loose:say('grip',f'the second hand is off its grip at frame {loose[0]}, {len(loose)} frames in all')
 if rel is not None and O[rel] is not None:
  if first<rel and gap(O[rel],S[rel])>tol+step(rel):say('release',f'not at the hand on release frame {rel}')
  if rel>=3 and rel+1<n and O[rel+1] is not None:
   h=sub(S[rel],S[rel-3]);f=sub(O[rel+1],O[rel])
   if size(h)*fps/3>.5*c['height'] and size(f):
    a=math.degrees(math.acos(max(-1,min(1,sum(x*y for x,y in zip(h,f))/size(h)/size(f)))))
    if a>TURN:say('release',f'flies {a:.0f} degrees away from the way the hand moves')
 for i in range(1,n):
  if step(i)>2*max(step(i-1),step(i+1))+tol:say('path',f'jumps between frames {i-1} and {i}')
  if first<i<=seen[-1] and O[i] is None:say('path',f'invisible at frame {i}')
 if hit is not None:
  tip=lambda i:F[i].get('tip') or O[i];r=c.get('target_radius',0)+tol
  if O[hit] is None:say('contact','not visible on the contact frame')
  else:
   T=F[hit]['target'];near=min([reach(T,O[hit],tip(hit))]+([reach(T,tip(hit-1),tip(hit))] if rel is not None and hit>rel and O[hit-1] is not None else []))
   if near>r:say('contact',f'misses the target by {(near-r)/c["height"]:.0%} of body height on contact frame {hit}')
 last=O[-1]
 if after=='returns' and (last is None or gap(last,S[-1])>tol):say('return','is not back in the hand at the end')
 if after=='gone':
  if last is not None:say('return','is still there at the end')
  elif hit is not None and seen[-1]<hit:say('return','vanishes before it arrives')
 if after=='stays' and (last is None or step(n-1)>tol/4):say('return','does not come to rest')
 base=lambda i:sub(S[i],F[i]['root']) if F[i].get('root') else S[i]
 if gap(base(0),base(-1))>2*tol:say('return','the character does not return to its starting pose')
 for k in CUES:
  v=cues.get(k)
  if isinstance(v,str) and v.startswith('none:') and len(v)>8:continue
  if not isinstance(v,dict) or v.get('event') not in E or type(v.get('frame')) is not int:say('cues',f'{k} needs an event and a frame, or "none: reason"');continue
  off=(v['frame']-E[v['event']])/fps
  if abs(off)>LATE:say('cues',f'{k} is {abs(off)*1000:.0f} ms {"after" if off>0 else "before"} its {v["event"]}')
  if k=='damage' and hit is not None and v['frame']<hit:say('cues','damage lands before contact')
 return bad
def apart(p,q,a,b):
 """Shortest distance between the lines p-q and a-b."""
 d1,d2,r=sub(q,p),sub(b,a),sub(p,a);dot=lambda x,y:sum(i*j for i,j in zip(x,y));A,E,B,C,F=dot(d1,d1),dot(d2,d2),dot(d1,d2),dot(d1,r),dot(d2,r);den=A*E-B*B
 best=min(reach(p,a,b),reach(q,a,b),reach(a,p,q),reach(b,p,q))
 if den>1e-9*A*E and den:
  s,t=(B*F-C*E)/den,(A*F-B*C)/den
  if 0<=s<=1 and 0<=t<=1:best=min(best,size([x+s*u-t*v for x,u,v in zip(r,d1,d2)]))
 return best
def runs(ok):
 """[first, last] of each stretch where ok is true."""
 out=[]
 for i,x in enumerate(ok):
  if x:out[-1:]=[[out[-1][0],i]] if out and out[-1][1]==i-1 else [*out[-1:],[i,i]]
 return out
def body(c):
 """({check: [what is wrong]}, {check: why it was not judged}). The limits are explained in docs/ATTACK_COHESION.md."""
 b=c.get('body');F=c['frames'];H=c['height'];n=len(F);dt=1/c['fps']
 if isinstance(b,str) and b.startswith('none:') and len(b)>8:return {},{}
 if not isinstance(b,dict) or not {'up','ground','height_m','weapon'}<=set(b):return {},{k:'clip has no body with up, ground, height_m and weapon' for k in BODY}
 try:
  U,sg,G=b['up'],b.get('up_sign',1),b['ground'];m=b['height_m']/H;W=b['weapon'];armed=isinstance(W,dict);skip=b.get('overlaps',{});high=lambda p:sg*(p[U]-G);flat=lambda p:[x for i,x in enumerate(p) if i!=U];E=c['events'];rel=E.get('release');held=lambda i:F[i].get('object') is not None and (rel is None or i<=rel)
  bad={};no={};say=lambda k,t:bad.setdefault(k,[]).append(t);tip=lambda f:f.get('tip') or f['object'];thin=.01*H
  if sg not in(1,-1) or not m>0 or not isinstance(skip,dict) or any(not str(v).strip() for v in skip.values()):raise ValueError('body has a wrong value')
  # solid
  loose=b.get('loose')
  if not all(f.get('parts') for f in F):no['solid']='every frame needs parts'
  elif not(isinstance(loose,str) and loose.startswith('none:') and len(loose)>8) and not(isinstance(loose,list) and loose and all(isinstance(k,str) and any(q==k or q.startswith(k+'_') for q in F[0]['parts']) for k in loose)):no['solid']='name cloth, hair and straps in loose and give each in parts, or "none: reason"'
  else:
   deep={};inside=lambda f,x,y:(lambda P,Q:P[2]+Q[2]-apart(P[0],P[1],Q[0],Q[1]))(f['parts'][x],f['parts'][y]);names=sorted(F[0]['parts']);pairs=[(x,y) for i,x in enumerate(names) for y in names[i+1:] if inside(F[0],x,y)<=0 and x+'+'+y not in skip and y+'+'+x not in skip]
   for i,f in enumerate(F):
    for k,(p,q,r) in f['parts'].items():
     low=r-min(high(p),high(q))
     if low>thin and k+' and floor' not in skip:deep.setdefault((k,'the floor'),[]).append((low,i))
     if armed and held(i) and k not in skip:
      d=r+W['radius']-apart(f['object'],tip(f),p,q)
      if d>thin:deep.setdefault(('the weapon',k),[]).append((d,i))
    if armed and f.get('object') is not None and 'floor' not in skip:
     d=-min(high(f['object']),high(tip(f)))
     if d>thin:deep.setdefault(('the weapon','the floor'),[]).append((d,i))
    for x,y in pairs:
     d=inside(f,x,y)
     if d>thin:deep.setdefault((x,y),[]).append((d,i))
    if f.get('target') and c.get('target_radius'):
     for k,(p,q,r) in f['parts'].items():
      d=r+c['target_radius']-reach(f['target'],p,q)
      if d>thin and k+'+target' not in skip:deep.setdefault((k,'the target'),[]).append((d,i))
   for (x,y),v in deep.items():d,i=max(v);say('solid',f'{x} goes {d/H:.0%} of body height into {y}, worst at frame {i}, {len(v)} frames in all')
  # footing: a planted foot stays where it is and on the floor
  feet=all(f.get('feet') for f in F);down=lambda i:[v['at'] for v in F[i]['feet'].values() if v.get('planted')]
  if not feet:no['footing']='every frame needs feet'
  else:
   for k in F[0]['feet']:
    for a,z in runs([bool(f['feet'][k].get('planted')) for f in F]):
     P=[F[i]['feet'][k]['at'] for i in range(a,z+1)];slide=max(gap(flat(p),flat(P[0])) for p in P)*m;off=max(abs(high(p)) for p in P)*m
     if slide>.02:say('footing',f'{k} slides {slide*100:.0f} cm while planted, frames {a} to {z}')
     if off>.02:say('footing',f'{k} is {off*100:.0f} cm off the floor while planted, frames {a} to {z}')
  com=all(f.get('com') for f in F)
  if not (feet and com):no['balance']=no['gravity']='every frame needs feet and com'
  else:
   C=[f['com'] for f in F];g=9.81*b.get('gravity',1);out=[]
   for i in range(n):
    P=down(i);j,k=max(0,i-1),min(n-1,i+1);v=[(y-x)*m/((k-j)*dt) for x,y in zip(flat(C[j]),flat(C[k]))];L=max(high(C[i])*m,.1)
    if P:q=[x*m+y/math.sqrt(9.81/L) for x,y in zip(flat(C[i]),v)];S=[[x*m for x in flat(p)] for p in P];out.append(min(reach(q,x,y) for x in S for y in S)>.13*b['height_m'])
    else:out.append(False)
   # falling is fine for a moment if a foot catches it: no foot may land later than half a second
   for a,z in runs(out):
    if (z-a+1)*dt>.5 or z==n-1:say('balance',f'the body would fall over: its center runs outside the feet from frame {a} to {z}')
   up=[high(p)*m for p in C];e=max(1,round(.03/dt));lift=[(up[i+e]-2*up[i]+up[i-e])/(e*dt)**2 for i in range(e,n-e)]
   if lift and max(map(abs,lift))>4*9.81:i=max(range(len(lift)),key=lambda j:abs(lift[j]));say('gravity',f'the body is thrown {"up" if lift[i]>0 else "down"} with {abs(lift[i])/9.81:.0f} g at frame {i+e}, more than legs can do')
   for a,z in runs([not down(i) for i in range(n)]):
    k=z-a
    if k*dt<.08 or k<4:continue
    t=[(i-k/2)*dt for i in range(k+1)];y=up[a:z+1];M=lambda e:sum(x**e for x in t)/len(t);Y=lambda e:sum(x**e*w for x,w in zip(t,y))/len(t);acc=-2*(Y(2)-M(2)*Y(0))/(M(4)-M(2)**2)
    if not .75*g<=acc<=1.25*g:say('gravity',f'in the air from frame {a} to {z} the body falls with {acc/9.81:.1f} g instead of {g/9.81:.1f} g')
  # weight
  if not armed:
   if not(isinstance(W,str) and W.startswith('none:') and len(W)>8):raise ValueError('weapon needs mass_kg, length_m and radius, or "none: reason"')
  else:
   D=[sub(tip(f),f['object']) if held(i) else None for i,f in enumerate(F)]
   if not any(d and size(d)>.05*H for d in D):no['weight']='a held weapon needs a tip in the frames'
   else:
    w=[0.]*n
    for i in range(1,n):
     if D[i] and D[i-1] and size(D[i]) and size(D[i-1]):w[i]=math.acos(max(-1,min(1,sum(x*y for x,y in zip(D[i],D[i-1]))/size(D[i])/size(D[i-1]))))/dt
    top=max(w);inertia=W['mass_kg']*W['length_m']**2/3;most=31.1*inertia**-.28*b.get('strength',1);at=w.index(top);hit=E.get('contact')
    if top>most:say('weight',f'turns at {top:.0f} rad/s at frame {at}; a strong person reaches about {most:.0f} with this weapon')
    if top>3:
     lead=max(1,round(.025/dt))
     for i in range(lead,n):
      if abs(w[i]-w[i-lead])>.6*top and not(hit is not None and w[i]<w[i-lead] and hit-lead<=i<=hit+lead):say('weight',f'{"starts" if w[i]>w[i-lead] else "stops"} within {lead*dt*1000:.0f} ms at frame {i}, as if it had no mass');break
     if hit is not None and held(hit):
      still=next((i for i in range(hit+1,n) if not held(i) or gap(tip(F[i]),tip(F[min(hit+1,n-1)]))>.005*H),n)-hit-1
      if still*dt>.15:say('weight',f'freezes for {still*dt:.1f} s after the hit instead of bouncing, bending or settling')
     tail=max(2,round(.05/dt))
     if held(n-1) and max(w[-tail:])>.1*top:say('weight','is still swinging on the last frame')
  # reaction
  hit=E.get('contact');M=b.get('target_mass_kg')
  if hit is None or(isinstance(M,str) and M.startswith('none:') and len(M)>8):pass
  elif not isinstance(M,(int,float)) or M<=0 or not all(f.get('target') for f in F[hit:]):no['reaction']='give target_mass_kg, or "none: reason", and the struck point in every frame from contact on'
  elif armed and F[hit].get('object') is not None and hit:
   lead=max(1,round(.05/dt));speed=max(gap(tip(F[i]),tip(F[i-1]))*m/dt for i in range(max(1,hit-lead),hit+1) if F[i].get('object') is not None and F[i-1].get('object') is not None);load=W['mass_kg']/3
   need=.5*speed*load/(load+M);after=F[hit:min(n,hit+1+round(.25/dt))];moved=max(gap(f['target'],F[hit]['target']) for f in after)*m;fast=max([gap(y['target'],x['target'])*m/dt for x,y in zip(after,after[1:])] or [0])
   if fast<need:say('reaction',f'the target moves at {fast:.1f} m/s after a hit that should give it at least {need:.1f}')
   elif moved<.01*b['height_m']:say('reaction',f'the target moves only {moved*100:.1f} cm; if it is that heavy, show the hit another way and write target_mass_kg as "none: reason"')
  elif not armed:no['reaction']='without a weapon mass, judge the reaction by eye and write target_mass_kg as "none: reason"'
  return bad,no
 except (KeyError,TypeError,AttributeError,IndexError) as e:raise ValueError(f'body is missing or misuses {e}') from None
def main(argv):
 if len(argv)!=1 or argv[0] in('-h','--help'):print(__doc__);return 2*(len(argv)!=1)
 try:c=json.loads(pathlib.Path(argv[0]).read_text(encoding='utf-8'));bad=check(c);more,no=body(c);bad.update(more)
 except (OSError,ValueError) as e:print('not a clip:',e);return 2
 for k in LINKS+BODY:
  m=bad.get(k,[])
  if k in no:print('NOT CHECKED',k+':',no[k]);continue
  print('FAIL' if m else 'PASS',k,'; '.join(m[:3])+(f' and {len(m)-3} more' if len(m)>3 else ''))
 b=c.get('body','not given')
 if isinstance(b,dict):print('Parts compared:',', '.join(sorted(c['frames'][0].get('parts') or {})) or 'none','| loose:',b.get('loose','not given'),'| wanted overlaps:',b.get('overlaps') or 'none')
 else:print('Body:',b)
 print('This tool cannot judge theme, appeal or whether the move fits the character. A person has to.')
 print('FAULTS FOUND' if bad else 'NOT FINISHED: some checks had no data' if no else 'NO FAULT FOUND, which is not approval');return int(bool(bad or no))
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
