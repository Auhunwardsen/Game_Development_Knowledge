#!/usr/bin/env python3
"""Follow one attack or ability frame by frame, from where it starts on the character to where it ends. Exit 0 only if no link is broken.
Usage: attack_chain.py CLIP.json     Export the positions from the engine or read them off the frames. Python only.
CLIP.json: {"fps": 60, "height": 1.8, "frames": [FRAME ...], "events": {...}, "cues": {...}, "after": "...", "target_radius": 0.3}
 height  of the character, in the unit of the positions. All distances are judged against it, so meters, centimeters and pixels all work.
 FRAME   {"source": the point on the character it comes from (hand, mouth, staff tip, back), "object": grip of the weapon or center of the projectile or beam head, null while not visible,
          "tip": striking point if it is not the object, "target": point that should be hit, "root": feet of the character, if it moves}. Points are 2D or 3D.
 events  frame numbers: start, release (leave out if the weapon stays in the hand), contact (leave out for a planned miss), end
 cues    effect, sound, camera and damage, each {"event": one of the events, "frame": number} or "none: reason"
 after   returns = back in the hand, gone = visibly used up, stays = lies or sticks where it landed
Links: origin, grip, release, path, contact, return, cues. It cannot see whether the move looks good or suits the character; look at the frames for that."""
import json,math,pathlib,sys
LINKS=('origin','grip','release','path','contact','return','cues');CUES=('effect','sound','camera','damage');NEAR=.03;LATE=.035;TURN=60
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
  if any(len(p)!=len(S[0]) or not all(math.isfinite(v) for v in p) for f in F for p in(f['source'],f.get('object'),f.get('tip'),f.get('target'),f.get('root')) if p is not None):raise ValueError('every point needs the same number of finite values')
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
   T=F[hit]['target'];near=min([reach(T,O[hit],tip(hit))]+([reach(T,tip(hit-1),tip(hit))] if hit and O[hit-1] is not None else []))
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
def main(argv):
 if len(argv)!=1 or argv[0] in('-h','--help'):print(__doc__);return 2*(len(argv)!=1)
 try:bad=check(json.loads(pathlib.Path(argv[0]).read_text(encoding='utf-8')))
 except (OSError,ValueError) as e:print('not a clip:',e);return 2
 for k in LINKS:
  m=bad.get(k,[]);print('FAIL' if m else 'PASS',k,'; '.join(m[:3])+(f' and {len(m)-3} more' if len(m)>3 else ''))
 return int(bool(bad))
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
