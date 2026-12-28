#!/usr/bin/env python3
"""Check a battle area before it is built: is there room, is the path of each attack free, does the camera see the fighters, and do they stand out?
Usage: battle_area.py layout LAYOUT.json              positions and sizes, from a blockout or from paper
       battle_area.py picture SHOT.png MASK.png       a picture from the fight camera without interface; MASK is white where a fighter is, black elsewhere
Exit 0 when nothing is wrong, 1 when something is, 2 when the input cannot be used.

LAYOUT.json, in one unit of your choice, Z up, floor at the height of each fighter's feet:
{"floor": [[x,y], ...],                                                 outline of the ground that may be fought on, at least 3 corners
 "fighters": [{"name","feet":[x,y,z],"width","height"}],                width covers the widest idle pose, not the shoulders
 "props": [{"name","min":[x,y,z],"max":[x,y,z],"landmark":true}],       one box each; an arch is several boxes with one name. landmark is optional
 "joined": [[name,name], ...],                                          optional: props that are meant to go into each other, such as a post set in a wall
 "attacks": [{"name","from","to","width"}],                             the longest and widest ones; a straight path between two fighters
 "cameras": [{"name","at":[x,y,z],"look":[x,y,z],"fov","aspect","shows":[names]}]}   fov is the horizontal angle in degrees

Props are compared as upright boxes, so a slanted or hollow one can be reported without touching: split it into smaller boxes with one name,
or test the real meshes. Two props with one name are never compared with each other.
A pass means that nothing is in the way. It does not say that the place is interesting, or that the fight is good.
The limits below are starting values chosen here, not research results."""
import json,math,pathlib,sys
import numpy as np
STEP=.02      # attacks: ground bumps up to 2% of the smaller fighter's height are ignored
SEEN=.8       # cameras: share of a fighter that must be visible
MARGIN=.03    # cameras: free edge around every fighter, as a share of the picture
CLIP=.005     # props: how deep one may sit in another, as a share of the smallest fighter's height
OVERLAP=.25   # cameras: how much of the smaller fighter another one may cover
OUTLINE=12    # picture: difference in lightness (0 to 100) that separates two areas
SEPARATE=.6   # picture: share of the outline that must reach it

def inside(p,poly):
 """Is the point in the outline? Corners in either direction."""
 hit=False
 for (x1,y1),(x2,y2) in zip(poly,poly[1:]+poly[:1]):
  if (y1>p[1])!=(y2>p[1]) and p[0]<(x2-x1)*(p[1]-y1)/(y2-y1)+x1:hit=not hit
 return hit
def crosses(a,b,lo,hi):
 """Does the line from a to b pass through the box?"""
 d=b-a;t0,t1=0.,1.
 for k in range(3):
  if abs(d[k])<1e-12:
   if not lo[k]<a[k]<hi[k]:return False
   continue
  u,v=sorted(((lo[k]-a[k])/d[k],(hi[k]-a[k])/d[k]));t0,t1=max(t0,u),min(t1,v)
 return t0<t1-1e-9
def meets(o,E,lo,hi):
 """Does the slanted block that starts at o with edges E share space with the box? Exact: two solids are apart only if some axis separates them."""
 X=np.eye(3);A=[*X,np.cross(E[0],E[1]),np.cross(E[1],E[2]),np.cross(E[0],E[2]),*(np.cross(e,x) for e in E for x in X)];m,h=(lo+hi)/2,(hi-lo)/2;c=o+E.sum(0)/2
 return all(abs(a@(c-m))<(abs(E@a).sum()/2+abs(a)@h)-1e-9 for a in A if np.linalg.norm(a)>1e-9)
def body(f,side,rows=9,cols=5):
 """Points over the upright rectangle that a fighter fills, facing the camera."""
 u=np.linspace(-.5,.5,cols)*f['width'];h=np.linspace(.02,1,rows)*f['height'];return np.array([f['feet']+side*a+np.r_[0,0,b] for b in h for a in u])
def view(c):
 """Camera axes: forward, right, up. The camera is level."""
 f=c['look']-c['at'];f/=np.linalg.norm(f);r=np.cross(f,[0,0,1.]);r/=np.linalg.norm(r);return f,r,np.cross(r,f)
def project(P,c):
 """Points to picture coordinates, 0 to 1 from the lower left. Points behind the camera become nan."""
 f,r,u=view(c);q=P-c['at'];z=q@f;half=math.tan(math.radians(c['fov'])/2);z=np.where(z>1e-9,z,np.nan)
 return np.stack([.5+q@r/z/half/2,.5+q@u/z/half/2*c['aspect']],1)
def load(D):
 """Read and refuse. Returns the same layout with number arrays."""
 def vec(v,n,what):
  a=np.array(v,float)
  if a.shape!=(n,) or not np.isfinite(a).all():raise ValueError(f'{what} needs {n} numbers')
  return a
 def size(v,what):
  if isinstance(v,bool) or not isinstance(v,(int,float)) or not 0<v<math.inf:raise ValueError(f'{what} must be a number over 0')
  return float(v)
 try:
  floor=[tuple(vec(p,2,'a floor corner')) for p in D['floor']]
  F=[dict(name=x['name'],feet=vec(x['feet'],3,'feet'),width=size(x['width'],'width'),height=size(x['height'],'height')) for x in D['fighters']]
  P=[dict(name=x['name'],min=vec(x['min'],3,'min'),max=vec(x['max'],3,'max'),landmark=x.get('landmark') is True) for x in D.get('props',[])]
  A=[dict(name=x['name'],a=x['from'],b=x['to'],width=size(x['width'],'width')) for x in D['attacks']]
  C=[dict(name=x['name'],at=vec(x['at'],3,'at'),look=vec(x['look'],3,'look'),fov=size(x['fov'],'fov'),aspect=size(x['aspect'],'aspect'),shows=list(x['shows'])) for x in D['cameras']]
  J={frozenset(x) for x in D.get('joined',[])}
 except (KeyError,TypeError) as e:raise ValueError(f'missing or unreadable: {e}') from e
 names=[f['name'] for f in F]
 if len(floor)<3 or len(F)<2 or not A or not C:raise ValueError('needs a floor of 3 corners, 2 fighters, 1 attack and 1 camera')
 if len(set(names))<len(names):raise ValueError('two fighters share a name')
 for p in P:
  if (p['max']<=p['min']).any():raise ValueError(f"{p['name']}: max must be larger than min")
 for n in [n for a in A for n in(a['a'],a['b'])]+[n for c in C for n in c['shows']]:
  if n not in names:raise ValueError(f'no fighter called {n}')
 for x in J:
  if len(x)!=2 or not x<={p['name'] for p in P}:raise ValueError(f'joined needs two different props that exist: {sorted(map(str,x))}')
 for a in A:
  if a['a']==a['b']:raise ValueError(f"{a['name']}: from and to are the same fighter")
 for c in C:
  if not c['fov']<180:raise ValueError(f"{c['name']}: fov must be under 180")
  if not c['shows']:raise ValueError(f"{c['name']}: shows nobody")
  if np.linalg.norm((c['look']-c['at'])[:2])<1e-9:raise ValueError(f"{c['name']}: looks straight up or down")
 return floor,{f['name']:f for f in F},P,A,C,J
def layout(D):
 """Everything that is wrong, as (kind, sentence)."""
 floor,F,P,A,C,J=load(D);bad=[];most=CLIP*min(f['height'] for f in F.values());deep={}
 for i,p in enumerate(P):
  for q in P[i+1:]:
   k=tuple(sorted((p['name'],q['name'])));d=float((np.minimum(p['max'],q['max'])-np.maximum(p['min'],q['min'])).min())
   if k[0]!=k[1] and frozenset(k) not in J and d>most:deep[k]=max(d,deep.get(k,0))
 bad+=[('clip',f'{a} and {b} go into each other by {d:.3g}') for (a,b),d in deep.items()]
 for f in F.values():
  if not all(inside(f['feet'][:2]+f['width']/2*np.r_[math.cos(t),math.sin(t)],floor) for t in np.linspace(0,2*math.pi,16,False)):bad.append(('floor',f"{f['name']} does not fit on the floor"))
  r=np.r_[f['width'],f['width'],0]/2
  for p in P:
   if (np.minimum(f['feet']+r+np.r_[0,0,f['height']],p['max'])-np.maximum(f['feet']-r+np.r_[0,0,STEP*f['height']],p['min'])>1e-9).all():bad.append(('floor',f"{p['name']} stands inside {f['name']}"))
 for a in A:
  s,e=F[a['a']],F[a['b']];low=STEP*min(s['height'],e['height']);d=(e['feet']-s['feet'])[:2];n=np.linalg.norm(d)
  if n<1e-9:bad.append(('path',f"{a['name']}: both fighters stand on the same spot"));continue
  side=np.r_[-d[1],d[0],0]/n*a['width'];top=min(s['height'],e['height']);E=np.array([e['feet']-s['feet'],side,[0,0,top-low]])
  for p in P:
   if meets(s['feet']-side/2+np.r_[0,0,low],E,p['min'],p['max']):bad.append(('path',f"{a['name']}: {p['name']} is in the way"))
 landmarks=[p for p in P if p['landmark']];found=False
 for c in C:
  _,right,_=view(c);boxes={}
  for n in c['shows']:
   B=body(F[n],right);S=project(B,c)
   if np.isnan(S).any() or (S<MARGIN).any() or (S>1-MARGIN).any():bad.append(('frame',f"{c['name']}: {n} is cut off or touches the edge"));continue
   boxes[n]=(S.min(0),S.max(0));hidden=[any(crosses(c['at'],q,p['min'],p['max']) for p in P) for q in B]
   if 1-np.mean(hidden)<SEEN:bad.append(('view',f"{c['name']}: {np.mean(hidden):.0%} of {n} is hidden behind props"))
  L=list(boxes)
  for i,m in enumerate(L):
   for n in L[i+1:]:
    (a0,a1),(b0,b1)=boxes[m],boxes[n];o=np.prod(np.clip(np.minimum(a1,b1)-np.maximum(a0,b0),0,None))/min(np.prod(a1-a0),np.prod(b1-b0))
    if o>OVERLAP:bad.append(('overlap',f"{c['name']}: {m} and {n} cover each other by {o:.0%}"))
  for p in landmarks:
   m=(p['min']+p['max'])/2;s=project(m[None],c)[0];found|=bool(((s>0)&(s<1)).all()) and not any(crosses(c['at'],m,q['min'],q['max']) for q in P if q['name']!=p['name'])
 if not found:bad.append(('landmark','no camera shows a landmark'))
 return bad
def lightness(rgb):
 """sRGB from 0 to 1 to CIE L*, the gray that the eye sees."""
 c=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)@[.2126,.7152,.0722];return np.where(c>.008856,116*np.cbrt(c)-16,903.3*c)
def blur(x,r):
 """Mean over a square of 2r+1 pixels."""
 for k in(0,1):
  p=np.cumsum(np.pad(x,[(r+1,r) if a==k else (0,0) for a in(0,1)]),axis=k);n=x.shape[k];p=np.moveaxis(p,k,0);x=np.moveaxis(p[2*r+1:2*r+1+n]-p[:n],0,k)
 return x
def picture(rgb,mask):
 """Do the fighters separate from what is behind them without color? rgb from 0 to 1, mask true on fighters."""
 if rgb.shape[:2]!=mask.shape:raise ValueError('picture and mask differ in size')
 if not .002<mask.mean()<.9:raise ValueError('the mask must cover between 0.2% and 90% of the picture')
 L=lightness(rgb);m=mask.astype(float);r=max(2,round(min(mask.shape)/150));near=blur(m,r);n=(2*r+1)**2
 edge=mask&(near<n-.5)&(blur(m,1)<8.5);own=blur(L*m,r)/np.maximum(near,1e-9);area=blur(np.ones_like(m),r);out=area-near
 edge&=out>.5
 if not edge.any():raise ValueError('the mask has no outline')
 gap=abs(own-blur(L*(1-m),r)/np.maximum(out,1e-9))[edge];zone=~mask&(blur(m,8*r)>.5)
 spread=lambda v:float(np.subtract(*np.percentile(v,[95,5])));a,b=spread(L[mask]),spread(L[zone]);share=float((gap>=OUTLINE).mean());bad=[]
 if share<SEPARATE:bad.append(('outline',f'only {share:.0%} of the outline stands out in gray, {SEPARATE:.0%} wanted'))
 if b>a:bad.append(('background',f'behind the fighters light and dark differ more ({b:.0f}) than on them ({a:.0f}), so the background pulls the eye'))
 top=L>=np.percentile(L,99) # not a failure: a landmark may shine, as long as someone decided it
 return bad,dict(outline=round(share,3),range_on_fighters=round(a,1),range_behind=round(b,1),brightest_spots_elsewhere=round(float((top&~mask).sum()/top.sum()),3))
def main(argv):
 if len(argv)==2 and argv[0]=='layout' or len(argv)==3 and argv[0]=='picture':
  try:
   if argv[0]=='layout':bad=layout(json.loads(pathlib.Path(argv[1]).read_text(encoding='utf-8')))
   else:
    try:from PIL import Image
    except ImportError:print('SKIPPED (Pillow not available)');return 2
    bad,seen=picture(np.asarray(Image.open(argv[1]).convert('RGB'),float)/255,np.asarray(Image.open(argv[2]).convert('L'))>127);print(json.dumps(seen))
  except (OSError,ValueError,AttributeError) as e:print('cannot be used:',e);return 2
  for k,s in bad:print('FAIL',k+':',s)
  print('FAIL' if bad else 'PASS');return int(bool(bad))
 print(__doc__);return 2
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
