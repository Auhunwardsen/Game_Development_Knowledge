"""Grade baked-light UVs and the light, picture and streaming settings of a scene against its resolved_spec.json. grade_scene_budget.py FILE.glb|SCENE.json|FOLDER SPEC.json [--save FILE]; exit 1 when a check fails.
A .glb is judged for its lightmap, a .json for its settings, a folder needs scene.json and every .glb in it is judged too. What the file cannot hold is named in the value ("not in this file"). All limits come from rendering.*; the gap between lightmap islands from geometry.uv_padding_ratio and uv_padding_px_min at rendering.lightmap.size_px.
LIGHTMAP, per mesh node of the most detailed level, set rendering.lightmap.uv_set, only when rendering.lightmap.baked is true.
 lightmap_overlap: inside 0 to 1, no texel center used twice, no shared charts. lightmap_padding: exact distance between charts, half of it at the edge. lightmap_density: lowest chart in texels per meter; charts under 0.1% of the surface are left out.
SCENE. {"tonemap": {"operator"}, "exposure": {"unit": "EV100", "mode", "min", "max"}, "bloom": {"threshold", "intensity"} or null, "occlusion": {"radius_m", "intensity"} or null, "lut": {"size"} or null, "play_boxes": [{"name", "min", "max", "indoor"}], "probes": [{"name", "center", "half_size", "blend_m", "resolution", "box_projection"}], "shadows": {"cascades", "distance_m", "splits"}, "objects": [{"name", "min", "max", "occluder"}], "hlod": [{"name", "kind", "children", "distance_m", "min", "max"}]}
 scene_keys: no unknown key at any level. tone_mapping: the operator. exposure_clamp: mode, both ends inside ev100, no farther apart than span_max_ev, equal when fixed. post_budget: bloom, occlusion and LUT size; switched off is allowed.
 probe_cover: at least .95 of each play box inside a probe, blend in range and at most the smallest half size, resolution, box projection for probes that serve an indoor box. shadow_cascades: number, distance at most the spec's, splits that rise.
 hlod_tree: levels, allowed kinds, every object in exactly one cluster, no loop, a parent switches farther away than its children. hlod_bounds: a cluster holds its children. occluders: every object says true or false, at least one is true.
Cannot prove: any look, that light really is baked or bakes cleanly, that the scene in an engine follows the declaration, that a named tone curve is the same in two engines (each has its own version of ACES), that an occluder hides anything, what it costs in milliseconds or memory."""
import difflib,json,math,pathlib,sys
import numpy as np
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain
from grade_uv_forensics import Sheets,Unfit,charts,layout,need,nearest,scales,show
MAP=['lightmap_overlap','lightmap_padding','lightmap_density'];SCENE=['scene_keys','tone_mapping','exposure_clamp','post_budget','probe_cover','shadow_cascades','hlod_tree','hlod_bounds','occluders'];CHECKS=MAP+SCENE
KEYS=dict(tonemap=['operator'],exposure=['unit','mode','min','max'],bloom=['threshold','intensity'],occlusion=['radius_m','intensity'],lut=['size'],play_boxes=['name','min','max','indoor'],probes=['name','center','half_size','blend_m','resolution','box_projection'],shadows=['cascades','distance_m','splits'],objects=['name','min','max','occluder'],hlod=['name','kind','children','distance_m','min','max'])
r3=lambda x:round(float(x),3);number=lambda x:type(x) in(int,float) and math.isfinite(x)
def pick(d,k,w):
 """A finite number of a table."""
 if not isinstance(d,dict) or not number(d.get(k)):raise Unfit(f'{w}.{k} is {d.get(k) if isinstance(d,dict) else d!r}, not a number')
 return d[k]
def vec(d,k,w):
 x=d.get(k)
 if not isinstance(x,list) or len(x)!=3 or not all(map(number,x)):raise Unfit(f'{w}: {k} is not three numbers')
 return np.array(x,float)
def bounds(d,w):
 a,b=vec(d,'min',w),vec(d,'max',w)
 if (a>b).any() or not (b>a).any():raise Unfit(f'{w}: min is not below max')
 return a,b
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);kind='folder' if path.is_dir() else 'json' if path.suffix.lower()=='.json' else 'glb'
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};J=None;M={}
  if kind!='glb':J=json.loads((path/'scene.json' if kind=='folder' else path).read_text(encoding='utf-8'));assert isinstance(J,dict),'no table'
  if kind!='json':M={f.name:Sheets(f) for f in (sorted(path.glob('*.glb')) if kind=='folder' else [path])}
 except Exception as e:return broken(CHECKS,e,'a readable .glb, scene .json, or folder with scene.json'),{}
 C=lambda k,*a:need(S,'rendering.'+k,*a);G=lambda k,*a:need(S,'geometry.'+k,*a);names=lambda x:[x] if isinstance(x,str) else list(x or [])
 # ---- lightmap
 @once
 def sheets():
  if not C('lightmap.baked','bool'):raise Skip('not required: rendering.lightmap.baked is false')
  if kind=='json':raise Skip('not in this file: no mesh here; grade the .glb, or a folder with both')
  if not M:raise Unfit('nothing found: no .glb in the folder')
  t=C('lightmap.uv_set',('TEXCOORD_1',));O={}
  for f,L in M.items():
   T={}
   for p in L.P:T.setdefault(p['node'],[]).append(p)
   for i,P in T.items():n=L.g.nodes[i].get('name',f'node {i}');n=f'{f}: {n}' if len(M)>1 else n;v,u,q,_=L.join(P,int(t[-1]));O[n if n not in O else f'{n} ({i})']=(v,u,q,L.size)
  return O
 @once
 def maps():return {n:layout(v,u,f,s,False) for n,(v,u,f,s) in sheets().items()}
 def lightmap_overlap():
  V={};ok=True
  for n,l in maps().items():twice=l['partial']+l['shared_px'];good=twice==0 and l['shared']==0 and l['edge']>=-1e-6;ok&=good;V[n]=dict(texels_used_twice=twice,charts=l['charts'],**({'shared':l['shared']} if l['shared'] else {}),**({'outside':'leaves the 0 to 1 square'} if l['edge']<-1e-6 else {}))
  return V,f"{C('lightmap.uv_set')} without overlap, texels of a 2048 sheet used twice: 0",ok
 def lightmap_padding():
  sheets();px=C('lightmap.size_px','number');ask=max(G('uv_padding_px_min','number'),G('uv_padding_ratio','number')*px);V={};ok=True
  for n,l in maps().items():d=nearest(l['S'],l['L'],1.25*ask/px) if l['L'].any() else None;ok&=(d is None or d*px>=ask-.05) and l['edge']*px>=ask/2-.05;V[n]=['one chart' if not l['L'].any() else f'over {r3(1.25*ask)}' if d is None else r3(d*px),r3(l['edge']*px)]
  return V,f'[between charts, to the edge] in texels of a {px} lightmap: at least {r3(ask)} and half of it',ok
 def lightmap_density():
  sheets();px=C('lightmap.size_px','number');low=C('lightmap.texels_per_m_min','number');V={};ok=True
  for n,(v,u,f,s) in sheets().items():
   a,b,A=scales(v,u,f);lab,_=charts(v,u,f,s);z=lab>=0;flat=float(A[~z].sum()/max(A.sum(),1e-300))
   if not z.any():raise Unfit(f'{n}: the lightmap UVs cover no area')
   W=np.bincount(lab[z],A[z]);d=px*np.sqrt(np.bincount(lab[z],(a*b*A)[z])/np.maximum(W,1e-300));k=W>.001*A.sum();k=k if k.any() else W>0;x=float(d[k].min());ok&=x>=low*(1-1e-4) and flat<=.001;V[n]=[r3(x),r3(d[k].max())]+([f'{flat:.1%} of the surface has no lightmap area'] if flat>.001 else [])
  return V,f'[lowest, highest] chart in texels per meter at {px}: lowest at least {low}',ok
 # ---- scene
 def at(k,null=False):
  if J is None:raise Skip('not in this file: no scene settings here; grade the scene .json, or a folder with both')
  if k not in J or J[k] is None and not null:raise Unfit(f'nothing found: the scene has no {k}')
  x=J[k];want=list if isinstance(KEYS[k],list) and k in('play_boxes','probes','objects','hlod') else dict
  if x is not None and not isinstance(x,want):raise Unfit(f'{k} is not a {want.__name__}')
  if want is list and (not x or not all(isinstance(y,dict) for y in x)):raise Unfit(f'nothing found: {k} is empty or not a list of tables')
  return x
 def scene_keys():
  if J is None:at('tonemap')
  bad=[]
  def look(d,known,w):
   for k in d:
    if k not in known:n=difflib.get_close_matches(str(k),known,1,.5);bad.append(f'{w}{k}'+(f' (did you mean {n[0]}?)' if n else ''))
  look(J,list(KEYS),'')
  for k,v in J.items():
   if k in KEYS:
    for i,d in enumerate(v if isinstance(v,list) else [v]):
     if isinstance(d,dict):look(d,KEYS[k],f'{k}[{i}].' if isinstance(v,list) else k+'.')
     elif d is not None:bad.append(f'{k}: {str(d)[:20]!r} is not a table')
  return bad[:8] or f'{len(J)} blocks, all known','only known keys',not bad and bool(J)
 def tone_mapping():x=at('tonemap').get('operator');w=C('tonemapper');return x,f'operator {w!r}',isinstance(x,str) and x.lower()==w
 def exposure_clamp():
  e=at('exposure');lo,hi=C('exposure.ev100');span=C('exposure.span_max_ev','number');mode=C('exposure.mode',('fixed','clamped'));a,b=pick(e,'min','exposure'),pick(e,'max','exposure');bad=[]
  if e.get('unit')!='EV100':bad.append(f"unit {e.get('unit')!r}")
  if e.get('mode')!=mode:bad.append(f"mode {e.get('mode')!r}")
  if a>b:bad.append('min above max')
  if min(a,b)<lo-1e-6 or max(a,b)>hi+1e-6:bad.append('outside the range')
  if b-a>span+1e-6:bad.append('too far apart')
  if mode=='fixed' and abs(b-a)>1e-6:bad.append('fixed needs min = max')
  return [a,b]+bad,f'EV100, {mode}, min and max inside {lo} to {hi} and at most {span} apart'+(', both equal' if mode=='fixed' else ''),not bad
 def post_budget():
  if J is None:at('bloom')
  b,o,l=(at(k,True) if k in J else None for k in('bloom','occlusion','lut'));t,i=C('bloom.threshold_min','number'),C('bloom.intensity_max','number');r0,r1=C('occlusion.radius_m');q=C('occlusion.intensity_max','number');z=C('lut.size','number',True);V={};bad=[]
  if b is None:V['bloom']='off'
  else:
   x=pick(b,'intensity','bloom');V['bloom']=[b.get('threshold'),x]
   if x<0 or x>i+1e-9 or x>0 and pick(b,'threshold','bloom')<t-1e-9:bad.append('bloom')
  if o is None:V['occlusion']='off'
  else:
   x=pick(o,'intensity','occlusion');V['occlusion']=[o.get('radius_m'),x]
   if x<0 or x>q+1e-9 or x>0 and not r0-1e-9<=pick(o,'radius_m','occlusion')<=r1+1e-9:bad.append('occlusion')
  V['lut']='none' if l is None else l.get('size')
  if l is not None and (z is None or l.get('size')!=z):bad.append('lut')
  if bad:V['over']=bad
  return V,f"bloom threshold at least {t}, intensity at most {i}; occlusion radius {r0} to {r1} m, intensity at most {q}; LUT {z if z else 'not allowed'}; each may be off",not bad
 def probe_cover():
  if not C('probes.required','bool'):raise Skip('not required: rendering.probes.required is false')
  P=at('probes');B=at('play_boxes');px=C('probes.size_px','number');lo,hi=C('probes.blend_m');box=C('probes.box_projection_indoors','bool');bad=[];K=[]
  for i,p in enumerate(P):
   w=p.get('name',f'probe {i}');c,h=vec(p,'center',w),vec(p,'half_size',w);b=pick(p,'blend_m',w)
   if h.min()<=0:raise Unfit(f'{w}: half_size is not above 0')
   if not lo-1e-9<=b<=hi+1e-9 or b>h.min()+1e-9:bad.append(f'{w}: blend {b}')
   if p.get('resolution')!=px:bad.append(f"{w}: resolution {p.get('resolution')}")
   K.append((w,c,h,p))
  V={}
  for i,q in enumerate(B):
   w=q.get('name',f'play box {i}');a,b=bounds(q,w);g=np.stack(np.meshgrid(*[(np.arange(12)+.5)/12]*3,indexing='ij'),-1).reshape(-1,3)*(b-a)+a;on=[(abs(g-c)<=h+1e-9).all(1) for _,c,h,_ in K];s=float(np.any(on,0).mean());V[w]=r3(s)
   if s<.95:bad.append(f'{w}: {s:.0%} covered')
   if box and q.get('indoor') is True:bad+=[f'{n}: no box projection in {w}' for (n,c,h,p),o in zip(K,on) if o.any() and (c>=a).all() and (c<=b).all() and p.get('box_projection') is not True]
  return {**V,**({'problems':bad[:6]} if bad else {})},f'at least .95 of each play box inside a probe; blend {lo} to {hi} m and at most the smallest half size; resolution {px}'+('; box projection indoors' if box else ''),not bad
 def shadow_cascades():
  n=C('shadows.cascades','number');far=C('shadows.distance_m','number')
  if n==0:
   if J is None:at('shadows')
   s=J.get('shadows');x=(s or {}).get('cascades',0) if isinstance(s,dict) or s is None else 'broken';return x,'no cascades',x==0
  s=at('shadows');q=s.get('splits');q=[] if q is None else q;d=pick(s,'distance_m','shadows');bad=[]
  if s.get('cascades')!=n:bad.append('number of cascades')
  if not 0<d<=far*(1+1e-6):bad.append('distance')
  if not isinstance(q,list) or not all(map(number,q)) or len(q)!=n-1 or any(not 0<x<1 for x in q) or any(b<=a for a,b in zip(q,q[1:])):bad.append('splits')
  return dict(cascades=s.get('cascades'),distance_m=d,splits=q,**({'problems':bad} if bad else {})),f'{n} cascades, distance at most {far} m, {n-1} splits between 0 and 1 that rise',not bad
 @once
 def tree():
  n=C('hlod.levels','number')
  if n==0:raise Skip('not required: rendering.hlod.levels is 0')
  O=at('objects');H=at('hlod');X=[d.get('name') for d in O+H]
  if not all(isinstance(x,str) and x for x in X) or len(set(X))<len(X):raise Unfit('objects and clusters need names, each used once')
  if not all(isinstance(h.get('children'),list) and h['children'] and all(isinstance(c,str) for c in h['children']) for h in H):raise Unfit('a cluster has no list of children')
  return {o['name']:o for o in O},{h['name']:h for h in H}
 def hlod_tree():
  O,H=tree();n=C('hlod.levels','number');K=names(C('hlod.kinds',None,True));bad=[f"{k}: kind {h.get('kind')!r}" for k,h in H.items() if h.get('kind') not in K];up={}
  for k,h in H.items():
   far=pick(h,'distance_m',k)
   if far<=0:bad.append(f'{k}: distance {far}')
   for c in h['children']:
    if c not in O and c not in H:bad.append(f'{k}: no object {c!r}')
    up.setdefault(c,[]).append(k)
    if c in H and pick(H[c],'distance_m',c)>=far:bad.append(f'{k} does not switch farther away than {c}')
  bad+=[f'{c} is in {v}' for c,v in up.items() if len(v)>1]+[f'{o} is in no cluster' for o in O if o not in up];deep=0
  for k in H:
   s=[k]
   while s[-1] in up and len(s)<=len(H):s.append(up[s[-1]][0])
   if len(s)>len(H):bad.append(f'a loop through {k}');break
  if not any(len(v)>1 for v in up.values()) and not any('a loop' in x for x in bad):
   depth=lambda k:1+max([depth(c) for c in H[k]['children'] if c in H],default=0);deep=max(map(depth,H))
   if deep!=n:bad.append(f'{deep} levels')
  return dict(clusters=len(H),objects=len(O),levels=deep,**({'problems':bad[:6]} if bad else {})),f'{n} levels, kinds {K}, every object in exactly one cluster, parents switch farther away',not bad
 def hlod_bounds():
  O,H=tree();A={**O,**H};bad=[]
  for k,h in H.items():
   a,b=bounds(h,k)
   for c in h['children']:
    if c not in A:raise Unfit(f'{k}: no object {c!r}')
    p,q=bounds(A[c],c);d=max((a-p).max(),(q-b).max())
    if d>.001:bad.append(f'{c} is {d:.3f} m outside {k}')
  return bad[:6] or f'{len(H)} clusters','every child inside the box of its cluster (1 mm)',not bad
 def occluders():
  if not C('culling.occluders_flagged','bool'):raise Skip('not required: rendering.culling.occluders_flagged is false')
  O=at('objects');bad=[o.get('name','?') for o in O if type(o.get('occluder')) is not bool];n=sum(o.get('occluder') is True for o in O);return dict(occluders=n,objects=len(O),**({'without a flag':bad[:6]} if bad else {})),'every object says true or false, at least one is true',not bad and n>0
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('baked_asset','scene_look','baked_scene'),grade);EXT=dict(baked_asset='.glb',scene_look='.json',baked_scene='')
FAULTS=dict(
 baked_asset=dict(charts_overlap='lightmap_overlap',two_charts_in_one_place='lightmap_overlap',no_second_set='lightmap_overlap',gap_half_a_texel_short='lightmap_padding',border_too_near='lightmap_padding',one_chart_too_coarse='lightmap_density'),
 scene_look=dict(key_misspelled='scene_keys',darkest_above_brightest='exposure_clamp',brighter_than_allowed='exposure_clamp',splits_out_of_order='shadow_cascades',object_in_two_clusters='hlod_tree',object_in_no_cluster='hlod_tree',clusters_in_a_loop='hlod_tree',parent_switches_no_farther='hlod_tree',parent_box_too_small='hlod_bounds',bloom_too_strong='post_budget',occlusion_too_wide='post_budget',no_occluder='occluders'),
 baked_scene=dict(other_tone_curve='tone_mapping',probe_leaves_a_hole='probe_cover',blend_wider_than_the_probe='probe_cover',lightmap_overlaps='lightmap_overlap'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
