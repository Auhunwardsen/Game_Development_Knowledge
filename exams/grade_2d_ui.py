"""Grade sprite sheets, palettes, screen layouts and distance-field fonts against a resolved_spec.json. grade_2d_ui.py FILE.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails.
A folder holds any of atlas.json with sheet.png, palette.json with its pictures, ui_tree.json, font.json; one .json is recognized by its keys, and pictures are looked up beside it. What is not there is named ("not in this file"); a block set to null too; a missing or empty one fails. Engine files are "not checkable" and fail. Limits: art2d.* and ui.*.
ATLAS {"size", "padding_px", "extrude_px", "ppu"?, "sprites": [{"name", "rect": [x, y, w, h], "pivot", "border": [left, top, right, bottom] or null, "min_size"?: [w, h]}], "autotile": {"scheme", "tiles": {"MASK": "sprite"}} or null}
 atlas_inside: sheet and declared size agree and fit the limit, whole-pixel rects inside, own names, pivot 0 to 1, no blank sprite, pixels per unit when given.
 atlas_padding: exact gap between rects and to the border, at least the spec's and the declared one, and room for both extruded rings. Then the sheet is SAMPLED: bilinear lookups every quarter texel along the four edges of each sprite must give what the sprite alone would give (premultiplied, within 1 of 255). So the ring of extrude_px holds copies of the edge; with a spec of 0 it may be clear instead. All other padding pixels are clear or copies of the nearest edge.
 autotile_complete: every mask of the scheme, no other, one size, a picture of its own for each. wang_16: 0 to 15. blob_47: 8 neighbor bits, a corner only with both its sides; row order (NW 1, N 2, NE 4, W 8, E 16, SW 32, S 64, SE 128) or clockwise from N (N 1, NE 2, E 4 ... NW 128). nine_slice: whole borders that leave at least 1 pixel, and corners that fit in min_size and in every screen node that uses the sprite.
PALETTE {"colors": ["#rrggbb"], "levels": [{"name", "file"}], "silhouettes"?: ["file"]}
 palette_locked: size of the palette, every level against the same one: at most .5% of the visible pixels (own starting point, for blended edges) farther than the limit from the nearest color (CIEDE2000), and no more colors than the palette may have. value_keys: number of lightness groups at least 15 L* apart that hold 5% of the pixels each (own starting points).
SCREENS {"screens": [{"name", "aspect", "size", "nodes": [{"id", "parent", "rect", "kind", "critical", "focusable", "neighbors", "text": {"px", "width_px", "box_px", "chars"} or null, "sprite"?}], "start"}]}. Rects are absolute pixels from the top left. width_px is the whole text on one line.
 safe_zone: critical nodes inside the margins of their aspect (21:9: its own sides, top and bottom as 16:9), each screen on every aspect the file uses, size fits the aspect.
 focus_graph: neighbors exist and take focus, every one is reached from start and leads back to it, a move goes where its name says; it may wrap around when nothing lies there and the opposite move is set too; it does not skip a control in between; no two controls on one place, buttons and other controls take focus. text_expansion: box at least width times 1 + minimum, no wider than its node, and a believable width. text_size at 1080 lines. touch_target: handheld only.
FONT {"px_range", "glyph_px", "atlas": [w, h], "glyphs": [{"unicode", "advance", "plane": [l, b, r, t], "atlas": [l, b, r, t]}]}
 sdf_font: range and size, letters, digits, space and .,!?:;'"-() present once, glyph boxes inside, not over each other, larger than the range, drawn at glyph_px, and at least 1 screen pixel of range at the smallest text.
Cannot prove: how anything looks, bleeding on smaller mip levels or with straight-alpha filtering (dark fringes), that a tile shows the edges its mask names, that a real translation fits, that a font file has the declared range, that an engine or device uses these numbers. A look at a real screen is still needed. Reported only: silhouette fill, console text size. Not graded: 2D bones, icon masters, diegetic displays, required aspects."""
import json,math,pathlib,re,sys
import numpy as np
from PIL import Image
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain,lin
from grade_locomotion_camera import block,engine_file,keys,label,load,num,number,r3,rows,unknown
from grade_uv_forensics import Unfit,need,show
ATLAS=['atlas_inside','atlas_padding','autotile_complete','nine_slice'];ART=['palette_locked','value_keys'];UI=['safe_zone','focus_graph','text_expansion','text_size','touch_target'];CHECKS=['known_keys']+ATLAS+ART+UI+['sdf_font']
FORM=dict(atlas=dict(size=0,padding_px=0,extrude_px=0,ppu=0,sprites=[keys('name rect pivot border min_size')],autotile=dict(scheme=0,tiles=0)),palette=dict(colors=0,levels=[keys('name file')],silhouettes=0),
 ui_tree=dict(screens=[dict(name=0,aspect=0,size=0,nodes=[dict(id=0,parent=0,rect=0,kind=0,critical=0,focusable=0,neighbors=keys('up down left right'),text=keys('px width_px box_px chars'),sprite=0)],start=0)]),font=dict(px_range=0,glyph_px=0,atlas=0,glyphs=[keys('unicode advance plane atlas')]))
MARK=dict(atlas='sprites',palette='colors',ui_tree='screens',font='glyphs');CONTROL={'button','toggle','checkbox','slider','dropdown','input','textbox','tab','list_item','menu_item','radio','stepper'};BASIC=[*range(48,58),*range(65,91),*range(97,123),*map(ord,' .,!?:;\'"-()')]
def masks(order):
 """The 47 masks of a blob set for one order of the bits."""
 b={k:1<<i for i,k in enumerate(order)};return {m for m in range(256) if all(not m&b[c] or m&b[c[0]] and m&b[c[1]] for c in('NW','NE','SW','SE'))}
SCHEME=dict(wang_16=[set(range(16))],blob_47=[masks(('NW','N','NE','W','E','SW','S','SE')),masks(('N','NE','E','SE','S','SW','W','NW'))])
whole=lambda x,n:isinstance(x,list) and len(x)==n and all(number(v) and v==int(v) for v in x)
def pixels(p):
 try:
  with Image.open(p) as i:return np.asarray(i.convert('RGBA'))
 except FileNotFoundError:raise Unfit(f'nothing found: no picture {pathlib.Path(p).name}')
def lab(c):
 """sRGB 0 to 255 to CIE L*a*b*, D65."""
 x=lin(np.asarray(c,float)/255)@np.array([[.4124564,.2126729,.0193339],[.3575761,.7151522,.119192],[.1804375,.072175,.9503041]])/[.95047,1,1.08883];f=np.where(x>216/24389,np.cbrt(x),(24389/27*x+16)/116);return np.stack([116*f[...,1]-16,500*(f[...,0]-f[...,1]),200*(f[...,1]-f[...,2])],-1)
def ciede(p,q):
 """CIEDE2000 color difference of L*a*b* values."""
 C=(np.hypot(p[...,1],p[...,2])+np.hypot(q[...,1],q[...,2]))/2;g=1.5-.5*np.sqrt(C**7/(C**7+25.**7));a1,a2=p[...,1]*g,q[...,1]*g;c1,c2=np.hypot(a1,p[...,2]),np.hypot(a2,q[...,2]);h1,h2=np.degrees(np.arctan2(p[...,2],a1))%360,np.degrees(np.arctan2(q[...,2],a2))%360
 z=c1*c2==0;d=np.where(z,0,(h2-h1+180)%360-180);H=np.where(z,h1+h2,np.where(abs(h1-h2)<=180,(h1+h2)/2,((h1+h2+360)/2)%360));L=(p[...,0]+q[...,0])/2;c=(c1+c2)/2;k=lambda a:np.cos(np.radians(a))
 T=1-.17*k(H-30)+.24*k(2*H)+.32*k(3*H+6)-.2*k(4*H-63);sl=1+.015*(L-50)**2/np.sqrt(20+(L-50)**2);sc=1+.045*c;sh=1+.015*c*T;R=-2*np.sqrt(c**7/(c**7+25.**7))*np.sin(np.radians(60*np.exp(-((H-275)/25)**2)))
 x,y,w=(q[...,0]-p[...,0])/sl,(c2-c1)/sc,2*np.sqrt(c1*c2)*np.sin(np.radians(d/2))/sh;return np.sqrt(np.maximum(x*x+y*y+w*w+R*y*w,0))
def steps(L,w,apart=15,share=.05):
 """Lightness groups at least `apart` from each other, each with `share` of the pixels within 5 of its center."""
 h=np.bincount(np.clip(np.round(L),0,100).astype(int),w,101)/w.sum();c=np.r_[0,np.cumsum(h)];g=np.r_[0,np.cumsum(h*np.arange(101))];o=[];at=-99
 for v in range(101):
  i,j=max(0,v-5),min(101,v+6);m=c[j]-c[i]
  if m>=share and (g[j]-g[i])/m-at>=apart:at=(g[j]-g[i])/m;o.append(round(at))
 return o
def bleed(P,x,y,w,h):
 """Largest difference, 0 to 255, between bilinear lookups on the edges of a sprite in the sheet and in the sprite alone: with its edge held, and with nothing around it."""
 q=P[max(y-1,0):y+h+1,max(x-1,0):x+w+1];q=np.pad(q,((int(y==0),int(y+h==P.shape[0])),(int(x==0),int(x+w==P.shape[1])),(0,0)),mode='edge');inner=q[1:-1,1:-1];O=[]
 u,v=np.arange(4*w+1)/4,np.arange(4*h+1)/4;X=np.r_[u,u,0*v,0*v+w];Y=np.r_[0*u,0*u+h,v,v] # a lookup at the edge is half inside, half outside
 for alone in(np.pad(inner,((1,1),(1,1),(0,0)),mode='edge'),np.pad(inner,((1,1),(1,1),(0,0)))):
  D=q-alone;a,b=X+.5,Y+.5;i,j=np.minimum(a.astype(int),w),np.minimum(b.astype(int),h);s,t=(a-i)[:,None],(b-j)[:,None];O.append(float(abs((D[j,i]*(1-s)+D[j,i+1]*s)*(1-t)+(D[j+1,i]*(1-s)+D[j+1,i+1]*s)*t).max()))
 return O
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);home=path if path.is_dir() else path.parent;rep={}
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};D={}
  for n,j in load(path,[k+'.json' for k in FORM]).items():
   k=n[:-5] if path.is_dir() else next((k for k,m in MARK.items() if m in j),None)
   if k is None:raise Unfit('nothing found: no sprites, colors, screens or glyphs in the file')
   D[k]=j
 except Unfit as e:return [(c,str(e)[:200],'a neutral atlas, palette, ui_tree or font .json',False) for c in CHECKS],{}
 except Exception as e:return broken(CHECKS,e,'a readable atlas, palette, ui_tree or font .json'),{}
 A=lambda k,*a:need(S,'art2d.'+k,*a);U=lambda k,*a:need(S,'ui.'+k,*a)
 def got(k):
  if k not in D:raise Skip(f'not in this file: no {k}.json here')
  return D[k]
 def known_keys():bad=[f'{k}: {m}' for k,j in D.items() for m in unknown(j,FORM[k])];return bad[:8] or f'{len(D)} files, all keys known','only known keys',not bad
 # ---- atlas
 @once
 def sheet():
  a=got('atlas');X=block(a,'sprites',list);P=pixels(home/'sheet.png');R=[]
  for i,x in enumerate(X):
   if not whole(x.get('rect'),4) or min(x['rect'][2:])<1:raise Unfit(f"{label(x,i)}: rect {x.get('rect')} is not four whole numbers with a size")
   R.append([int(v) for v in x['rect']])
  return a,X,np.array(R),P
 def outside():
  _,X,R,P=sheet();h,w=P.shape[:2];return [label(X[i],i) for i in np.flatnonzero((R[:,:2]<0).any(1)|(R[:,0]+R[:,2]>w)|(R[:,1]+R[:,3]>h))]
 def atlas_inside():
  a,X,R,P=sheet();h,w=P.shape[:2];most=A('atlas_max_px','number');out=outside();bad=[f'{n} leaves the sheet' for n in out];N=[x.get('name') for x in X];ppu=A('sprite_ppu','number',True)
  if a.get('size')!=[w,h]:bad.append(f"declared size {a.get('size')}")
  if max(w,h)>most:bad.append('sheet too large')
  if not all(isinstance(n,str) and n for n in N) or len(set(N))<len(N):bad.append('names missing or used twice')
  for i,x in enumerate(X):
   p=x.get('pivot')
   if not isinstance(p,list) or len(p)!=2 or not all(number(v) and 0<=v<=1 for v in p):bad.append(f'{label(x,i)}: pivot {p}')
   if label(x,i) not in out and not P[R[i,1]:R[i,1]+R[i,3],R[i,0]:R[i,0]+R[i,2],3].any():bad.append(f'{label(x,i)} is blank')
  if a.get('ppu') is not None and ppu is not None and a['ppu']!=ppu:bad.append(f"{a['ppu']} pixels per unit, not {ppu}")
  return rows(dict(sheet=[w,h],sprites=len(X)),bad),f'inside a sheet of at most {most}, declared size true, own names, pivots 0 to 1',not bad
 def atlas_padding():
  a,X,R,P=sheet();pad,ext=A('atlas_padding_px','number'),A('atlas_extrude_px','number');dp,de=num(a,'padding_px','atlas',0),num(a,'extrude_px','atlas',0);bad=[];h,w=P.shape[:2]
  if outside():raise Unfit('a sprite leaves the sheet')
  if dp<pad:bad.append(f'declares padding {dp}')
  if de<ext:bad.append(f'declares extrude {de}')
  ask=max(pad,dp,2*max(ext,de));e=int(max(ext,de));x0,y0=R[:,0],R[:,1];x1,y1=x0+R[:,2],y0+R[:,3];gx=np.maximum(x0[:,None]-x1,(x0[:,None]-x1).T);gy=np.maximum(y0[:,None]-y1,(y0[:,None]-y1).T);G=np.maximum(gx,gy);np.fill_diagonal(G,10**6);near=int(G.min());B=np.minimum.reduce([x0,y0,w-x1,h-y1]);n=lambda i:label(X[i],i)
  if near<ask:i,j=np.unravel_index(G.argmin(),G.shape);bad.append(f'{n(i)} and {n(j)}: gap {near}')
  if B.min()<max(pad,dp):bad.append(f'{n(int(B.argmin()))}: {int(B.min())} to the border')
  Q=P.astype(np.float32);Q[...,:3]*=Q[...,3:]/255;free=P[...,3]>0;worst=[0.,''];ring=int(max(ask,1))
  for i,(x,y,c,r) in enumerate(R):free[y:y+r,x:x+c]=False
  for i,(x,y,c,r) in enumerate(R):
   d=bleed(Q,x,y,c,r);d=d[0] if e else min(d)
   if d>worst[0]:worst=[d,n(i)]
   u,v,s,t=max(x-ring,0),max(y-ring,0),min(x+c+ring,w),min(y+r+ring,h)
   if e>1 or free[v:t,u:s].any():
    ix,iy=np.arange(u,s),np.arange(v,t);same=(abs(Q[v:t,u:s]-Q[np.clip(iy,y,y+r-1)][:,np.clip(ix,x,x+c-1)])<=1).all(2);free[v:t,u:s]&=~same;deep=np.maximum(np.maximum(x-ix,ix-x-c+1)[None],np.maximum(y-iy,iy-y-r+1)[:,None])
    if e>1 and (~same&(deep>0)&(deep<=e)).any():bad.append(f'{n(i)}: the edge is not repeated {e} times')
  k=int(free.sum())
  if worst[0]>1:bad.append(f'{worst[1]} bleeds')
  if k:bad.append(f'{k} stray pixels in the padding')
  return rows(dict(gap=None if len(X)<2 else near,to_border=int(B.min()),bleed_of_255=r3(worst[0])),bad),f'gap at least {ask:g}, border {max(pad,dp):g}, edges repeated {e} times, bilinear lookups on the edges change by at most 1',not bad
 def tiles():
  a=got('atlas')
  if 'autotile' not in a:raise Unfit('nothing found: no autotile in the atlas (write null when there is none)')
  if a['autotile'] is None:raise Skip('not in this file: autotile is null')
  t=a['autotile'].get('tiles') if isinstance(a['autotile'],dict) else None
  if not isinstance(t,dict) or not t:raise Unfit('nothing found: autotile has no tiles')
  return a['autotile'].get('scheme'),t
 def autotile_complete():
  how,T=tiles();want=A('autotile_scheme',(*SCHEME,None),True);_,X,R,P=sheet();at={x.get('name'):i for i,x in enumerate(X)};bad=[]
  if want is None:raise Skip('not required: art2d.autotile_scheme is null')
  if how!=want:raise Unfit(f'the set is {how!r}, the spec has {want!r}')
  odd=[k for k in T if not k.isdigit() or str(int(k))!=k]
  if odd:raise Unfit(f'masks are not plain numbers: {odd[:4]}')
  M={int(k) for k in T};W=min(SCHEME[how],key=lambda s:len(s^M))
  if W-M:bad.append(f'{len(W-M)} masks missing: {sorted(W-M)[:6]}')
  if M-W:bad.append(f'{len(M-W)} masks not in the scheme: {sorted(M-W)[:6]}')
  lost=[v for v in T.values() if not isinstance(v,str) or v not in at];bad+=[f'no sprite {v!r}' for v in lost[:3]];have={k:at[v] for k,v in T.items() if v not in lost} if all(isinstance(v,str) for v in T.values()) else {}
  if len({tuple(R[i,2:]) for i in have.values()})>1:bad.append('tiles of different sizes')
  if not outside():
   seen={}
   for k,i in have.items():
    x,y,w,h=R[i];b=(w,h,P[y:y+h,x:x+w].tobytes())
    if b in seen:bad.append(f'{seen[b]} and {k} show the same picture')
    seen.setdefault(b,k)
  return rows(dict(scheme=how,tiles=len(T)),bad),f'all {len(W)} masks of {want}, one size, a picture for each',not bad
 @once
 def nodes():
  """Screens with checked node lists: [(name, aspect, w, h, {id: node}, start)]."""
  O=[]
  for i,s in enumerate(block(got('ui_tree'),'screens',list)):
   n=label(s,i);z=s.get('size');X=s.get('nodes')
   if not isinstance(z,list) or len(z)!=2 or not all(number(v) and v>0 for v in z):raise Unfit(f'{n}: size {z}')
   if not isinstance(X,list) or not X or not all(isinstance(x,dict) for x in X):raise Unfit(f'nothing found: {n} has no nodes')
   N={x.get('id'):x for x in X if isinstance(x.get('id'),str)}
   if len(N)<len(X):raise Unfit(f'{n}: node ids missing or used twice')
   for k,x in N.items():
    r=x.get('rect')
    if not isinstance(r,list) or len(r)!=4 or not all(map(number,r)) or min(r[2:])<=0:raise Unfit(f'{n}.{k}: rect {r}')
    p=k;seen=set()
    while p is not None:
     if p in seen or p not in N:raise Unfit(f"{n}.{k}: parent {'loop' if p in seen else repr(p)+' does not exist'}")
     seen.add(p);p=N[p].get('parent')
   O.append((n,s.get('aspect'),*z,N,s.get('start')))
  return O
 def nine_slice():
  X=block(got('atlas'),'sprites',list);bad=[];V={};use={}
  if 'ui_tree' in D:
   for n,_,_,_,N,_ in nodes():
    for k,x in N.items():
     if x.get('sprite') is not None:use.setdefault(x['sprite'],[]).append((x['rect'][2:],f'{n}.{k}'))
   bad+=[f'{v[0][1]}: no sprite {s!r}' for s,v in use.items() if s not in {x.get('name') for x in X}]
  for i,x in enumerate(X):
   if 'border' not in x:raise Unfit(f'{label(x,i)} has no border (write null when it does not stretch)')
   b=x['border'];n=label(x,i);z=x.get('min_size')
   if b is None:continue
   if not whole(b,4) or min(b)<0 or not whole(x.get('rect'),4):bad.append(f'{n}: border {b}');continue
   l,t,r,d=b;w,h=x['rect'][2:];V[n]=[w-l-r,h-t-d]
   if max(b)==0:bad.append(f'{n}: a border of zeros')
   if min(V[n])<1:bad.append(f'{n}: no center left')
   if z is not None and (not isinstance(z,list) or len(z)!=2 or not all(map(number,z))):bad.append(f'{n}: min_size {z}');z=None
   small=([(z,'min_size')] if z is not None else [])+use.get(x.get('name'),[]);bad+=[f'{n}: corners overlap at {q} ({k})' for q,k in small if q[0]<l+r or q[1]<t+d]
   if not small:V[n].append('no smallest size in the file')
  if not V and not bad:raise Skip('not in this file: no sprite has a border')
  return rows(dict(centers=V),bad),'at least 1 pixel between the borders, corners fit at the smallest declared size',not bad
 # ---- palette
 @once
 def art():
  p=got('palette');C=p.get('colors')
  try:c=np.array([[int(x[i:i+2],16) for i in(1,3,5)] for x in C if x[0]=='#' and len(x)==7],float);assert len(c)==len(C)>1
  except Exception:raise Unfit('colors are not a list of "#rrggbb"')
  O={}
  for i,x in enumerate(block(p,'levels',list)):
   P=pixels(home/str(x.get('file'))).reshape(-1,4);P=P[P[:,3]>127][:,:3].astype(np.int64)
   if not len(P):raise Unfit(f'{label(x,i)}: nothing visible in the picture')
   u,k=np.unique(P[:,0]<<16|P[:,1]<<8|P[:,2],return_counts=True);O[label(x,i)]=(lab(np.stack([u>>16,u>>8&255,u&255],1)),k)
  if len(O)<len(p['levels']):raise Unfit('two levels have one name')
  for f in p.get('silhouettes') or []:q=pixels(home/str(f))[...,3]>127;y,x=np.flatnonzero(q.any(1)),np.flatnonzero(q.any(0));rep[f'silhouette fill of {f} (for a reviewer)']=r3(q[y[0]:y[-1]+1,x[0]:x[-1]+1].mean()) if len(y) else 0
  return lab(c),len({x.lower() for x in C}),O
 def palette_locked():
  C,n,O=art();most=A('palette_max_colors','number',True);far=A('palette_lock_delta_e_max','number');V={};bad=[]
  if n<len(C):bad.append('a color twice')
  if most and len(C)>most:bad.append(f'{len(C)} colors')
  for k,(L,c) in O.items():
   d=np.concatenate([ciede(L[i:i+4096,None],C[None]).min(1) for i in range(0,len(L),4096)]);s=float(c[d>far+1e-6].sum()/c.sum());V[k]=[round(s,4),r3(d.max())]
   if s>.005:bad.append(f'{k}: {s:.1%} off the palette')
   if most and len(L)>most:bad.append(f'{k}: {len(L)} colors')
  return rows(V,bad),f"[share off the palette, largest difference]: at most .005 farther than {far} from its nearest color{f'; at most {most} colors' if most else ''}",not bad
 def value_keys():
  _,_,O=art();low=A('value_steps_min','number');V={k:steps(L[:,0],c) for k,(L,c) in O.items()};bad=[k for k,v in V.items() if len(v)<low];return rows(V,bad),f'at least {low} lightness groups 15 apart in each level',not bad
 # ---- screens
 def safe_zone():
  X=nodes();V={};bad=[];y=U('safe_margin_16_9','number');M={'16:9':(y,y),'21:9':(U('safe_margin_21_9_x','number',True),y),'handheld':(U('safe_margin_handheld','number',True),)*2};on={}
  for n,a,w,h,N,_ in X:
   k=re.fullmatch(r'([1-9]\d?):([1-9]\d?)',str(a))
   if a not in M and not k:raise Unfit(f'{n}: aspect {a!r}, not W:H or handheld')
   M.setdefault(a,(y,y)) # any other shape, such as 4:3, keeps the 16:9 margin
   if a!='handheld' and abs(w/h/(2.37 if a=='21:9' else int(k[1])/int(k[2]))-1)>.03:bad.append(f'{n}: {w}x{h} is not {a}')
   if a in on.setdefault(n,[]):bad.append(f'{n}: two layouts for {a}')
   on[n].append(a);mx,my=M[a];q=[]
   if mx is None:V[f'{n} {a}']='not required';continue
   for k,x in N.items():
    if type(x.get('critical')) is not bool:raise Unfit(f'{n}.{k}: critical is not true or false')
    l,t,c,r=x['rect']
    if x['critical']:
     q.append(min(l/w-mx,1-mx-(l+c)/w,t/h-my,1-my-(t+r)/h))
     if q[-1]<-1e-6:bad.append(f'{n} {a}: {k} is outside')
   V[f'{n} {a}']=r3(min(q)) if q else 'nothing critical'
  if not any(x['critical'] for *_,N,_ in X for x in N.values() if 'critical' in x):raise Unfit('nothing found: no node is critical')
  use={a for v in on.values() for a in v};bad+=[f'{n}: no {a} layout' for n,v in on.items() for a in sorted(use-set(v))];return rows(V,bad),f"room left inside the margins, share of the screen, at least 0: {', '.join(f'{k} {v}' for k,v in M.items() if k in use)}; every screen on {sorted(use)}",not bad
 def focus_graph():
  X=nodes();req=U('focus_required','bool');V={};bad=[];OTHER=dict(left='right',right='left',up='down',down='up');AX=dict(left=(0,-1),right=(0,1),up=(1,-1),down=(1,1))
  if not req:raise Skip('not required: ui.focus_required is false')
  for n,a,_,_,N,start in X:
   s=f'{n} {a}: ';F={k for k,x in N.items() if x.get('focusable') is True};odd=[k for k,x in N.items() if type(x.get('focusable')) is not bool];bad+=[f'{s}{k} takes no focus' for k,x in N.items() if x.get('kind') in CONTROL and k not in F]
   if odd:raise Unfit(f'{s}{odd[0]}: focusable is not true or false')
   if not F:V[f'{n} {a}']='nothing takes focus';continue
   if start not in F:bad.append(f'{s}start is {start!r}');continue
   E={};mid={k:np.array(N[k]['rect'][:2])+np.array(N[k]['rect'][2:])/2 for k in F}
   for k in F:
    B=N[k].get('neighbors') or {};E[k]=set()
    for d,t in B.items():
     if d not in AX or t is None or t==k:continue
     if t not in N:bad.append(f'{s}{k}.{d}: no node {t!r}');continue
     if t not in F:bad.append(f'{s}{k}.{d}: {t} takes no focus');continue
     E[k].add(t);i,g=AX[d];o=N[k]['rect']
     def ahead(j,g=g):
      q=N[j]['rect'];shared=min(o[i]+o[i+2],q[i]+q[i+2])-max(o[i],q[i]);return (mid[j][i]-mid[k][i])*g>0 and shared<=.5*min(o[i+2],q[i+2])
     def straight(j):q=N[j]['rect'];c=1-i;return ahead(j) and min(o[c]+o[c+2],q[c]+q[c+2])>max(o[c],q[c])
     if not ahead(t) and (any(straight(j) for j in F if j!=k) or ahead(t,-g) and B.get(OTHER[d]) in(None,k)):bad.append(f'{s}{k}.{d} goes the wrong way, to {t}')
     elif straight(t):
      half=lambda p,q,c=1-i:min(p[c]+p[c+2],q[c]+q[c+2])-max(p[c],q[c])>=.5*min(p[c+2],q[c+2])
      over=[j for j in F if j not in(k,t) and straight(j) and (N[j]['rect'][i]-o[i])*g>0 and (N[t]['rect'][i]-N[j]['rect'][i])*g>=.5*N[j]['rect'][i+2] and half(o,N[j]['rect']) and half(N[j]['rect'],N[t]['rect'])]
      if over:bad.append(f'{s}{k}.{d} skips {over[0]}')
   Z=sorted(F)
   for q,k in enumerate(Z):
    for t in Z[q+1:]:
     m,o=N[k]['rect'],N[t]['rect'];w=[min(m[c]+m[c+2],o[c]+o[c+2])-max(m[c],o[c]) for c in(0,1)]
     if min(w)>0 and w[0]*w[1]>.5*min(m[2]*m[3],o[2]*o[3]) and N[t].get('parent')!=k and N[k].get('parent')!=t:bad.append(f'{s}{k} and {t} lie on one place')
   def reach(G):
    seen={start};q=[start]
    while q:
     for t in G.get(q.pop(),()):
      if t not in seen:seen.add(t);q.append(t)
    return seen
   back={k:{j for j in F if k in E[j]} for k in F};lost=sorted(F-reach(E));stuck=sorted(F-reach(back)-set(lost));V[f'{n} {a}']=len(F);bad+=[f'{s}{k} is never reached' for k in lost[:3]]+[f'{s}no way back from {k}' for k in stuck[:3]]
  return rows(V,bad),'nodes that take focus: all reached from start, all lead back to it, moves go where they say',not bad
 @once
 def texts():
  O=[(f'{n} {a}: {k}',a,h,x['text'],x['rect']) for n,a,_,h,N,_ in nodes() for k,x in N.items() if x.get('text') is not None]
  if not O:raise Unfit('nothing found: no node has a text')
  for n,_,_,t,_ in O:
   if not isinstance(t,dict):raise Unfit(f'{n}: text is not a table')
   for k in('px','width_px','box_px','chars'):num(t,k,n,above=0)
  return O
 def text_expansion():
  X=texts();low=U('text_expansion_min','number');bad=[];worst=min(t['box_px']/t['width_px']-1 for *_,t,_ in X)
  for n,_,_,t,r in X:
   if t['box_px']<t['width_px']*(1+low)-1e-6:bad.append(f"{n}: room {t['box_px']/t['width_px']-1:.0%}")
   if t['box_px']>r[2]+.5:bad.append(f'{n}: box wider than its node')
   if t['width_px']<.2*t['px']*t['chars']:bad.append(f"{n}: {t['chars']} characters cannot be {t['width_px']} px wide")
  return rows(dict(texts=len(X),least_room=r3(worst)),bad),f'box at least {1+low:g} times the text, inside its node',not bad
 def smallest():return min(((t['px']*1080/h,n) for n,_,h,t,_ in texts()))
 def text_size():low,big=U('text_px_min_1080p','number'),U('text_px_min_1080p_console','number');v,n=smallest();bad=[f'{m}: {t["px"]*1080/h:.1f}' for m,_,h,t,_ in texts() if t['px']*1080/h<low-1e-6];rep['smallest text fits a console across the room']=bool(v>=big);return rows(dict(smallest_at_1080=r3(v),at=n),bad),f'at least {low} px at 1080 lines',not bad
 def touch_target():
  X=[x for x in nodes() if x[1]=='handheld'];low=U('touch_target_px_min','number');bad=[];Q=[]
  if not X:raise Skip('not in this file: no handheld layout')
  for n,_,_,_,N,_ in X:
   for k,x in N.items():
    if x.get('focusable') is True or x.get('kind') in CONTROL:
     m=min(x['rect'][2:]);Q.append(m)
     if m<low-1e-6:bad.append(f'{n}: {k} is {m} px')
  return rows(dict(controls=len(Q),smallest=min(Q,default=None)),bad),f'both sides at least {low} px on handheld',not bad
 def sdf_font():
  f=got('font');X=block(f,'glyphs',list);rg,px=num(f,'px_range','font',above=0),num(f,'glyph_px','font',above=0);a,b=U('sdf_px_range_min','number'),U('sdf_glyph_px_min','number');z=f.get('atlas');bad=[];B=[]
  if not whole(z,2) or min(z)<1:raise Unfit(f'atlas size {z}')
  if max(z)>A('atlas_max_px','number'):bad.append('sheet too large')
  if rg<a:bad.append('range too small')
  if px<b:bad.append('glyphs too small')
  N=[x.get('unicode') for x in X]
  if not all(type(n) is int and n>0 for n in N):raise Unfit('unicode is not a whole number everywhere')
  if len(set(N))<len(N):bad.append('a character twice')
  miss=[chr(c) for c in BASIC if c not in N];name=lambda c:f'{chr(c)!r}'
  if miss:bad.append(f"{len(miss)} characters missing: {''.join(miss[:12])!r}")
  for x in X:
   n=name(x['unicode']);p,q=x.get('plane'),x.get('atlas');num(x,'advance',n,above=0)
   if p is None and q is None:
    if not chr(x['unicode']).isspace() and x['unicode'] not in(0x200b,0x200c,0x200d):bad.append(f'{n} has no picture')
    continue
   if not all(isinstance(v,list) and len(v)==4 and all(map(number,v)) and v[0]<v[2] and v[1]<v[3] for v in(p,q)):bad.append(f'{n}: plane {p}, atlas {q}');continue
   B.append((*q,n));w,h=q[2]-q[0],q[3]-q[1]
   if min(q)<0 or q[2]>z[0] or q[3]>z[1]:bad.append(f'{n} leaves the sheet')
   if min(w,h)<=rg:bad.append(f'{n}: no room for the range')
   if max(abs(w/(p[2]-p[0])/px-1),abs(h/(p[3]-p[1])/px-1))>.02:bad.append(f'{n} is not drawn at {px} px')
  Q=np.array([v[:4] for v in B])
  if len(Q):
   o=np.minimum(np.minimum(Q[:,None,2]-Q[None,:,0],(Q[:,None,2]-Q[None,:,0]).T),np.minimum(Q[:,None,3]-Q[None,:,1],(Q[:,None,3]-Q[None,:,1]).T));np.fill_diagonal(o,-1);i,j=np.unravel_index(o.argmax(),o.shape)
   if o[i,j]>1e-6:bad.append(f'{B[i][4]} and {B[j][4]} overlap')
  small=min((t['px'] for *_,t,_ in texts())) if 'ui_tree' in D else U('text_px_min_1080p','number');s=rg*small/px
  if s<1-1e-9:bad.append(f'blurred at {small} px')
  return rows(dict(range=rg,glyph_px=px,characters=len(X),screen_range=r3(s)),bad),f'range at least {a}, glyphs at least {b} px, basic characters, boxes apart; at least 1 pixel of range at {small} px',not bad
 loc=locals();O=judge({c:loc[c] for c in CHECKS});raw=engine_file(path);return O,{**rep,**({'engine files, not judged':raw} if raw else {})}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('sprite_atlas','tile_atlas','level_palette','ui_screens','ui_font','ui_pack'),grade);EXT=dict(sprite_atlas='',tile_atlas='',level_palette='',ui_screens='.json',ui_font='.json',ui_pack='')
FAULTS=dict(
 sprite_atlas=dict(no_padding='atlas_padding',one_gap_a_pixel_short='atlas_padding',edges_not_repeated='atlas_padding',rect_one_pixel_off='atlas_padding',neighbor_in_one_corner='atlas_padding',sprite_over_the_border='atlas_inside',declared_size_is_old='atlas_inside',borders_meet_in_the_middle='nine_slice',corners_overlap_when_small='nine_slice'),
 tile_atlas=dict(one_mask_missing='autotile_complete',corner_without_its_sides='autotile_complete',two_masks_share_a_picture='autotile_complete',tile_name_unknown='autotile_complete',tiles_without_padding='atlas_padding'),
 level_palette=dict(one_level_shifted_in_hue='palette_locked',one_percent_off_the_palette='palette_locked',one_level_all_mid_tones='value_keys'),
 ui_screens=dict(broken_focus_cycle='focus_graph',focus_trap='focus_graph',button_never_reached='focus_graph',left_and_right_swapped='focus_graph',neighbor_is_a_label='focus_graph',badge_outside_on_ultrawide='safe_zone',one_pixel_outside='safe_zone',no_room_to_translate='text_expansion',box_wider_than_its_node='text_expansion',text_too_small='text_size',small_touch_target='touch_target',key_misspelled='known_keys'),
 ui_font=dict(range_too_small='sdf_font',letter_missing='sdf_font',glyphs_overlap='sdf_font',glyphs_low_resolution='sdf_font',one_glyph_at_another_scale='sdf_font'),
 ui_pack=dict(atlas_without_padding='atlas_padding',focus_trap='focus_graph',panel_smaller_than_its_corners='nine_slice',font_blurred_at_the_smallest_text='sdf_font'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
