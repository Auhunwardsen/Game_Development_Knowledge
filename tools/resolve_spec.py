"""Turn a short asset request into one full spec: every number a maker or grader needs, each with the rule it came from.
python3 tools/resolve_spec.py REQUEST.json|- [-o resolved_spec.json]    exit 0 resolved (warnings on stderr), exit 2 invalid and nothing written
Request: asset (required), genre, style, kind, engine, parts [names], slots {name: class or {field: value}}, actions [names], sounds [names], overrides {"dotted.path": value}, notes (ignored).
Order: request > style > genre profile > ontology > safe fallback. A style replaces the look only; budgets, blending, clips and sound stay with the genre.
Leaf: {"value", "source": explicit|inferred, "from": request:PATH | style:ID#RULE | profile:ID#RULE | ontology:FILE#RULE | assets:ID | fallback:RULE}. plain(spec) keeps the values only.
Frames are whole numbers from 0; windows include both ends. A clip runs from frame 0 to last_key_frame at its own fps.
The numbers live in harness/profiles/*.json and harness/ontologies/*.json. Every ontology file there is read:
 section: where its values go ("geometry" -> geometry.*, "" -> full paths); fields: PATH -> type and limits (left out: the type of the default value counts)
 defaults, by_profile.ID: {set, status, source}; rules: [{id, set, status, source, and conditions: match words of the asset, kinds, modes, profiles}]; later wins: defaults, rules in order, by_profile, genre profile
 match picks one rule per name: highest rank, then longest keyword, then furthest right; the same keyword in two rules is refused
 materials, animation and audio match part, action and sound names instead of the asset; their class rules are used by name."""
import copy,difflib,functools,json,math,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;DATA=R/'harness'
KEYS=('asset','genre','style','kind','engine','parts','slots','actions','sounds','overrides','notes');TOP={'genre':'profile'} # request keys and the field each one sets
LOOK=('preset','roughness_rule','roughness_range','roughness_std_min','metallic','metal_share_max','f0_srgb_min','wear_exposes_metal','albedo_srgb','normal_required','bevel_mm','wear','grime','tint_srgb')
STATUS=('tested','documented','starting_point');DROP={'sk','sm','m','t','ucx','lod'};NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}')
class SpecError(ValueError):
 """All problems at once in .errors: [{code, path, message}]."""
 def __init__(self,errors):self.errors=errors;super().__init__('; '.join(f"{e['path']}: {e['message']}" for e in errors))
# ---- names
def words(t):
 t=re.sub(r'(?<=[a-z0-9])(?=[A-Z])|(?<=[A-Z])(?=[A-Z][a-z])',' ',t);W=[w.rstrip('0123456789') for w in re.split(r'[\W_]+',t.lower())];return [w for w in W if w and w not in DROP]
def forms(phrase):
 """A keyword and its plurals, as word tuples."""
 *a,w=phrase.split();P={w,w+'s'}
 if re.search('(s|x|z|ch|sh)$',w):P=(P-{w+'s'})|{w+'es'}
 if re.search('[^aeiou]y$',w):P=(P-{w+'s'})|{w[:-1]+'ies'}
 if re.search('[^f]fe$',w):P.add(w[:-2]+'ves')
 return [(*a,p) for p in sorted(P)]
def match(name,o,kind=None):
 """The rule whose keyword is longest, then furthest right. Material words before a structural noun (frame, mount) do not count; a rule with a higher rank goes first."""
 W=words(name);H=[(r.get('rank',0),b-a,b,r) for a in range(len(W)) for b in range(a+1,min(len(W),a+o['longest'])+1) for r in [o['index'].get(tuple(W[a:b]))] if r and kind in (None,*r.get('kinds',[kind]))]
 wall=max([b for *_,b,r in H if r.get('structural')],default=0);H=[h for h in H if h[2]>=wall];return max(H,key=lambda h:h[:3])[3] if H else None
def near(x,names):
 m=difflib.get_close_matches(x[:200].lower(),sorted(names),1,.5) if isinstance(x,str) else [];return f'did you mean {m[0]}?' if m else 'use one of: '+', '.join(sorted(names)[:14])
# ---- value checks
num=lambda v:type(v) in(int,float) and (type(v) is int or math.isfinite(v))
same=lambda a,b:json.dumps(a,sort_keys=True)==json.dumps(b,sort_keys=True) or num(a) and num(b) and a==b
def wrong(v,f):
 """(code, message) when v does not fit the field f, else None."""
 t=f.get('type');lo,hi=f.get('min',-math.inf),f.get('max',math.inf);span=f"{f.get('min')} to {f.get('max')}"
 if 'fixed' in f:return 'fixed','cannot be set: '+f['fixed']
 if v is None:return None if f.get('null') else ('type','null is not allowed here')
 pair=isinstance(v,list) and len(v)==2 and all(map(num,v))
 if t=='bool':return None if type(v) is bool else ('type','needs true or false')
 if t=='string':return None if isinstance(v,str) and v.strip() else ('type','needs a text that is not empty')
 if t in('int','number'):
  if not num(v) or t=='int' and type(v) is not int:return 'type','needs a whole number' if t=='int' else 'needs a number'
  if not lo<=v<=hi:return 'range','must be from '+span
  return ('range','must be a power of two, such as 1024') if f.get('power_of_two') and v&(v-1) else None
 if t=='enum':return None if any(type(v) is type(x) and v==x for x in f['values']) else ('value',near(v,f['values']) if isinstance(f['values'][0],str) else 'must be '+' or '.join(map(str,f['values'])))
 if t=='list':
  if not isinstance(v,list) or not v or not all(isinstance(x,str) and x.strip() for x in v) or len(set(v))<len(v):return 'type','needs a list of different texts, at least one'
  bad=[x for x in v if x not in f.get('values',v)];return ('value',f'{bad[0][:80]!r} is not allowed; '+near(bad[0],f['values'])) if bad else None
 if t=='names':return None if isinstance(v,dict) and set(v)==set(f['keys']) and all(x in f['values'] for x in v.values()) else ('type',f"needs {' and '.join(f['keys'])}, each one of: {', '.join(f['values'])}")
 if t in('range','window'):
  if not pair or (t=='window' or f.get('whole')) and any(type(x) is not int for x in v):return 'type','needs two numbers, low then high'+(' (whole)' if t=='window' or f.get('whole') else '')
  if not all(lo<=x<=hi for x in v):return 'range','both must be from '+span
  return ('range',f"high must be at least {f.get('span_min',0)} over low") if v[1]-v[0]<f.get('span_min',0)-1e-9 else None
 if t in('sizes','color'):
  n,lo,hi=(3,0,255) if t=='color' else (f['length'],lo,hi);return None if isinstance(v,list) and len(v)==n and all(num(x) and lo<=x<=hi and (t!='color' or type(x) is int) for x in v) else ('type',f'needs {n} numbers from {lo} to {hi}'+(' (whole)' if t=='color' else ''))
 return 'type',f'unknown field type {t}'
def like(d):
 """A field description guessed from its default value, for data files that give none."""
 if type(d) is bool:return dict(type='bool')
 if type(d) is int:return dict(type='int',min=0)
 if type(d) is float:return dict(type='number',min=min(0,d))
 if isinstance(d,str):return dict(type='string')
 if isinstance(d,list) and d and all(isinstance(x,str) for x in d):return dict(type='list')
 if isinstance(d,list) and len(d)==2 and all(map(num,d)) and d[0]<=d[1]:return dict(type='range')
 return dict(fixed='its data file gives it no type')
def field(D,path):
 """The declared field of a dotted path; one * in the data stands for one name."""
 if path in D['fields']:return D['fields'][path]
 p=path.split('.');n=1 if p[0]=='slots' else 2 if p[:2] in(['animation','clips'],['audio','sounds']) else 0;return D['fields'].get('.'.join([*p[:n],'*',*p[n+1:]])) if n and len(p)>n+1 else None
# ---- data files
@functools.lru_cache(8)
def _load(root):
 E=[];D=dict(onto={},prof={},fields={},rule={},home={},styles={});bad=lambda at,m:E.append(dict(code='data',path=at,message=m))
 def checked(at,r):
  if not isinstance(r,dict) or not isinstance(r.get('set'),dict) or r.get('status') not in STATUS or not isinstance(r.get('source'),str) or not r['source'].strip():bad(at,'a rule needs set, a source and a status: '+', '.join(STATUS));return False
  return True
 def files(d):
  for p in sorted((pathlib.Path(root)/d).glob('*.json')):
   try:x=json.loads(p.read_text())
   except ValueError as e:bad(p.name,f'not JSON: {e}');continue
   if not isinstance(x,dict) or x.get('id')!=p.stem:bad(p.name,'needs an id equal to its file name');continue
   yield p.stem,x
 for n,o in files('ontologies'):
  D['onto'][n]=o;o['index']={};o['longest']=1;ids=set();o.setdefault('rules',[]);o.setdefault('fallback',[]);o.setdefault('by_profile',{});o.setdefault('defaults',dict(set={},status='starting_point',source='none'))
  if not isinstance(o.get('section'),str):bad(n,'needs a section');o['section']=n
  for k,f in o.get('fields',{}).items():
   if k in D['fields']:bad(f'{n}.fields',k+' is declared twice')
   D['fields'][k]=f
  if checked(n+'#defaults',o['defaults']):D['rule'][f'ontology:{n}#defaults']=o['defaults']
  for k,r in o['by_profile'].items():
   if checked(f'{n}#by_profile.{k}',r):D['rule'][f'ontology:{n}#by_profile.{k}']=r
  for g,tag in((o['rules'],f'ontology:{n}#'),(o['fallback'],'fallback:')):
   for r in g:
    at=tag+str(r.get('id') if isinstance(r,dict) else r)
    if not checked(at,r):continue
    if r.get('id') in ids or at in D['rule']:bad(at,'this id is used twice')
    ids.add(r.get('id'));D['rule'][at]=r;D['home'][at]=o['section']
    if 'modes' in r and 'material_mode' in r['set']:bad(at,'a rule that depends on the mode cannot set it')
    for w in r.get('match',[]):
     for k in forms(w):
      if k in o['index'] and o['index'][k] is not r:bad(at,f"keyword {' '.join(k)!r} is also in rule {o['index'][k]['id']}")
      o['index'][k]=r;o['longest']=max(o['longest'],len(k))
  for a in o.get('assets',[]):
   D['rule']['assets:'+a['id']]=a
   for w in a['aliases']:
    for k in forms(w):
     if D.setdefault('known',{}).setdefault(k,a) is not a:bad('assets:'+a['id'],f"alias {' '.join(k)!r} is also in {D['known'][k]['id']}")
 for n,p in files('profiles'):
  D['prof'][n]=p;ids=set()
  for g in('rules','by_class'):
   for r in p.setdefault(g,[]):
    at=f"profile:{n}#{r.get('id') if isinstance(r,dict) else r}"
    if not checked(at,r):continue
    if r['id'] in ids:bad(at,'this id is used twice')
    ids.add(r['id']);D['rule'][at]=r
    if g=='rules':
     for k in r['set']:
      if k.split('.')[-1] in LOOK or k.startswith('slots'):bad(at,k+' is a look value: set it under by_class, for named classes')
    else:
     x=[c for c in r.get('classes',[]) if 'ontology:materials#class.'+c not in D['rule'] and 'fallback:class.'+c not in D['rule']]
     if x or not r.get('classes'):bad(at,'needs known classes, not '+str(x))
     for k in r['set']:
      if k not in LOOK:bad(at,k+' is not a look value')
  for s in p.get('styles',[]):
   if s in D['styles']:bad('profile:'+n,f'style {s} is used twice')
   D['styles'][s]=n
 D['fields'].update(profile=dict(type='enum',values=sorted(D['prof'])),style=dict(type='enum',values=sorted(D['styles'])))
 for at,r in D['rule'].items():
  sec=D['home'].get(at) or (D['onto'][at[9:].split('#')[0]]['section'] if at.startswith('ontology:') else '')
  for k,v in r.get('set',{}).items():
   f=field(D,'slots.x.'+k) if k in LOOK else field(D,sec+'.'*bool(sec)+k)
   m=f and 'fixed' not in f and wrong(v,f)
   if m and not (at=='fallback:no_genre' and v is None):bad(at,f'{k} {m[1]}')
  s=r.get('set',{});lim=D['onto'].get('materials',{}).get('limits',{}).get('set')
  if lim and 'roughness_range' in s and s.get('roughness_std_min',0)>(s['roughness_range'][1]-s['roughness_range'][0])*lim['std_per_span']+1e-9:bad(at,'roughness_std_min is out of reach inside roughness_range')
 if E:raise SpecError(E)
 return D
def load(root=DATA):return _load(str(root))
# ---- resolving
def resolve(request,data=None):
 """Pure: the same request always gives the same spec, and the request is not changed. data: load(folder) to use other files."""
 E=[];W=[];X={};L={};D=data or load();err=lambda c,p,m:E.append(dict(code=c,path=p,message=m));warn=lambda c,p,m:W.append(dict(code=c,path=p,message=m))
 try:q=json.loads(json.dumps(request,allow_nan=False));ok=isinstance(q,dict) and q==request
 except (TypeError,ValueError,RecursionError,OverflowError):ok=False
 if not ok:raise SpecError([dict(code='type',path='request',message='needs a JSON object with text keys and finite numbers')])
 A,M,N,S=(D['onto'][k] for k in('assets','materials','animation','audio'));rule=lambda o,i:(D['rule'][f'ontology:{o}#{i}']['set'],f'ontology:{o}#{i}');fall=lambda i:(D['rule']['fallback:'+i]['set'],'fallback:'+i)
 lim=M['limits']['set'];smooth=lambda p,r:r<lim['smooth_warning'] and warn('very_smooth',p,f"roughness {r:g} is close to a mirror; most real surfaces are over {lim['smooth_warning']:g}")
 def give(path,v,at):
  path=TOP.get(path,path)
  if path.startswith('slots.') and path.endswith('.roughness'):path+='_range'
  wide=path.startswith('slots.') and path.endswith('.roughness_range') and num(v)
  if wide:
   if not 0<=v<=1:return err('range',at,'roughness must be from 0 to 1')
   smooth(at,v);v=[round(max(0,v-lim['scalar_spread']),4),round(min(1,v+lim['scalar_spread']),4)]
  if path in X:return None if same(X[path][0],v) else err('conflict',at,f'{path} is also given as {json.dumps(X[path][0])[:80]} by {X[path][1][8:]}; keep one')
  f=field(D,path);m=wrong(v,f) if f else None
  if m:return err(m[0],at,(f"unknown {'genre' if path=='profile' else path.split('.')[-1]} {json.dumps(v)[:80]}; " if m[0]=='value' else '')+m[1])
  if path.startswith('slots.') and path.endswith('.roughness_range') and not wide:smooth(at,v[0])
  X[path]=(v,'request:'+at)
 def names(key):
  v=q.get(key,[])
  if not isinstance(v,list) or not all(isinstance(x,str) and NAME.fullmatch(x) for x in v):err('type',key,'needs a list of names made of letters, digits, _ and -');return []
  if len(set(v))<len(v):err('conflict',key,'has the same name twice')
  if key=='parts' and key in q and not v:err('type',key,'needs at least one part, or leave it out')
  return sorted(set(v))
 for k in sorted(set(q)-set(KEYS)):err('unknown_key',k,'unknown request key; '+near(k,KEYS)+(' (or put a dotted path under overrides)' if '.' in k else ''))
 name=q.get('asset')
 if 'asset' not in q:err('missing','asset','name the asset to make, such as "tactical_truck"');name=''
 elif not isinstance(name,str) or len(name)>200 or not re.search('[A-Za-z0-9]',name):err('type','asset','needs a name with letters or digits, at most 200 characters');name=''
 else:X['asset']=(name,'request:asset')
 for k in('genre','style','kind','engine'):
  if k in q:give(k,q[k],k)
 parts,actions,sounds=map(names,('parts','actions','sounds'));given=q.get('slots',{});ov=q.get('overrides',{})
 if not isinstance(given,dict):err('type','slots','needs {name: class or {field: value}}');given={}
 if not isinstance(ov,dict):err('type','overrides','needs {"dotted.path": value}');ov={}
 for s in sorted(given):
  v=given[s]
  if not NAME.fullmatch(s):err('type','slots.'+s[:80],'a slot name has only letters, digits, _ and -')
  elif isinstance(v,str):give(f'slots.{s}.class',v,'slots.'+s)
  elif not isinstance(v,dict):err('type','slots.'+s,'needs a class name or {field: value}')
  else:
   for k in sorted(v):
    if field(D,f'slots.{s}.{k}') or k=='roughness':give(f'slots.{s}.{k}',v[k],f'slots.{s}.{k}')
    else:err('unknown_key',f'slots.{s}.{k}'[:160],'unknown slot field; '+near(k,[*(x[8:] for x in D['fields'] if x.startswith('slots.*.')),'roughness']))
 for k in sorted(ov):give(k,ov[k],'overrides.'+k)
 # ---- tiers
 def leaf(path,v,src,explicit=False):L[path]=dict(value=copy.deepcopy(v),source='explicit' if explicit else 'inferred')|{'from':src}
 def own(path,v=None,src=None):
  """The request's value for a path, or the given one."""
  if path in X:leaf(path,*X[path],True)
  else:leaf(path,v,src)
  return L[path]['value']
 own('asset',name,'request:asset');known=D.get('known',{}).get(tuple(words(name)));km=match(name,A);prof=X['profile'][0] if 'profile' in X else None;P=D['prof'].get(prof);base,bsrc=fall('no_genre')
 if known:kind=known['kind'],'assets:'+known['id']
 elif km and 'kind' in km['set']:kind=km['set']['kind'],'ontology:assets#'+km['id']
 else:kind=fall('unknown_asset');kind=kind[0]['kind'],kind[1]
 kind=own('kind',*kind);ksrc='assets:'+known['id'] if known else None
 if name and not known:warn('unknown_asset','asset',f'{name!r} is not in the asset list, so its kind is taken as {kind}; check its slots')
 if not P:own('profile',None,bsrc)
 else:own('profile')
 if not P and 'genre' not in q and 'profile' not in X:warn('no_genre','genre','no genre given, so budgets are general; use one of: '+', '.join(sorted(D['prof'])))
 mm=match(name,M,kind);modes=[(A['defaults']['set']['material_mode'],'ontology:assets#defaults')]+[(r['set']['material_mode'],'ontology:assets#'+r['id']) for r in A['rules'] if 'material_mode' in r['set'] and kind in r.get('kinds',[kind])]
 if mm and 'material_mode' in mm['set'] and kind=='environment':modes.append((mm['set']['material_mode'],'ontology:materials#'+mm['id']))
 modes+=[(r['set']['material_mode'],f"profile:{prof}#{r['id']}") for r in (P or {}).get('rules',[]) if 'material_mode' in r['set'] and kind in r.get('kinds',[kind])];mode=own('material_mode',*modes[-1])
 def fits(r,o=None):return kind in r.get('kinds',[kind]) and mode in r.get('modes',[mode]) and ('profiles' not in r or prof in r['profiles']) and ('match' not in r or o is not None and match(name,o,kind) is r)
 def put(st,src,sec=''):
  for k,v in st.items():
   if k not in('kind','material_mode','default_slots'):leaf(sec+'.'*bool(sec)+k,v,src)
 if not P:put({k:v for k,v in base.items() if k!='profile'},bsrc)
 for n,o in D['onto'].items():
  if o['section']=='slots':continue
  put(o['defaults']['set'],f'ontology:{n}#defaults',o['section'])
  if o.get('matches','asset')=='asset':
   for r in o['rules']:
    if any(k in r for k in('match','kinds','modes','profiles')) and fits(r,o):put(r['set'],f"ontology:{n}#{r['id']}",o['section'])
  if prof in o['by_profile']:put(o['by_profile'][prof]['set'],f'ontology:{n}#by_profile.{prof}',o['section'])
 for r in (P or {}).get('rules',[]):
  if fits(r):put(r['set'],f"profile:{prof}#{r['id']}")
 for path in ('style','animation.fps','geometry.nanite','geometry.blend_modes_allowed'):
  if path in X:own(path)
 # ---- slots
 K=dict(known['slots']) if known else {};fresh={}
 if not known and not parts:
  d,dsrc=rule('assets','slots.'+kind)
  for s,c in d['default_slots'].items():
   if (kind=='prop' or kind=='environment') and mm:fresh[s]=mm['set']['class'],'ontology:materials#'+mm['id']
   elif c:fresh[s]=c,dsrc
   else:fresh[s]=None
 slots=sorted(set(parts or [*K,*fresh])|{s for s in given if NAME.fullmatch(s)});slug=re.sub(r'^(SK|SM|M|T)_','',re.sub(r'\W+','_',name).strip('_')) or 'asset';style=X.get('style')
 for s in slots:
  p=f'slots.{s}.';x=lambda k:X[p+k][0] if p+k in X else None;pre=x('preset');pr=rule('materials','preset.'+pre) if pre else ({},'')
  if s in K:c=K[s]['class'],ksrc
  elif s in fresh:c=fresh[s] or (fall('unknown_part')[0]['class'],'fallback:unknown_part')
  else:r=match(s,M,kind);c=(r['set']['class'],'ontology:materials#'+r['id']) if r and 'class' in r['set'] else (fall('unknown_part')[0]['class'],'fallback:unknown_part')
  if 'class' in pr[0]:
   if x('class') not in(None,pr[0]['class']):err('conflict',p+'preset',f"{pre} is a {pr[0]['class']} preset, but the class is given as {x('class')}")
   c=pr[0]['class'],pr[1]
  cls=own(p+'class',*c)
  if L[p+'class']['from']=='fallback:unknown_part':warn('unknown_part','slots.'+s,f"no material rule fits {s!r}, so it gets the safe matte look; give a class: "+', '.join(D['fields']['slots.*.class']['values']))
  cr=fall('class.'+cls) if 'fallback:class.'+cls in D['rule'] else rule('materials','class.'+cls)
  put(M['defaults']['set'],'ontology:materials#defaults',p[:-1]);put(cr[0],cr[1],p[:-1]);leaf(p+'material_name',f'M_{slug}_{s}','request:asset' if name else 'fallback:unknown_asset')
  if s in K:put({k:v for k,v in K[s].items() if k!='class'},ksrc,p[:-1])
  # A preset on the slot beats the style; a style beats the genre's own look.
  st,asked=(pr[0]['style'],'') if 'style' in pr[0] else (None,'') if pre else (style[0],style[1]) if style else (None,None);g=D['styles'][st] if st else prof if asked is None else None
  for r in D['prof'][g]['by_class'] if g else []:
   if cls in r['classes']:
    put(r['set'],f"{'style:' if st else 'profile:'}{g}#{r['id']}",p[:-1])
    if asked and 'preset' in r['set']:leaf(p+'preset',r['set']['preset'],asked,True)
  for r in M['rules']:
   if 'classes' in r and cls in r['classes'] and mode in r.get('modes',[mode]):put(r['set'],'ontology:materials#'+r['id'],p[:-1])
  if D['rule'][cr[1]].get('warn') and not pre and L[p+'preset']['from']==cr[1]:warn('no_preset','slots.'+s,D['rule'][cr[1]]['warn'])
  if x('metallic') not in(None,L[p+'metallic']['value']):t=rule('materials',f"metallic.{x('metallic')}");put(t[0],t[1],p[:-1])
  rr,sd=x('roughness_rule'),x('roughness_std_min');v=own(p+'roughness_range',L[p+'roughness_range']['value'],L[p+'roughness_range']['from']);cap=math.floor((v[1]-v[0])*lim['std_per_span']*1e4+1e-6)/1e4
  if rr and sd is not None and (rr=='varied')!=(sd>0):err('conflict',p+'roughness_std_min','varied needs a spread over 0, and smooth_intentional needs 0')
  elif sd is not None and not rr:leaf(p+'roughness_rule','varied' if sd>0 else 'smooth_intentional',X[p+'roughness_std_min'][1])
  elif rr=='varied' and L[p+'roughness_std_min']['value']==0:t=rule('materials','varied_floor');put(t[0],t[1],p[:-1])
  elif rr=='smooth_intentional':t=rule('materials','smooth_floor');put(t[0],t[1],p[:-1])
  if sd is not None and sd>cap:err('range',p+'roughness_std_min',f'{sd:g} is out of reach inside roughness {v[0]:g} to {v[1]:g}; use at most {cap:g} or a wider roughness_range')
  elif sd is None and L[p+'roughness_std_min']['value']>cap:warn('std_lowered',p+'roughness_std_min',f"the band {v[0]:g} to {v[1]:g} is narrow, so the asked spread drops from {L[p+'roughness_std_min']['value']:g} to {cap:g}");leaf(p+'roughness_std_min',cap,'ontology:materials#limits')
  b=x('blend_mode') or L[p+'blend_mode']['value'];okb=L['geometry.blend_modes_allowed']['value']
  if b=='BLEND' and L['geometry.nanite']['value']:err('blend',p+'blend_mode','Nanite draws opaque and masked materials only; use a separate non-Nanite mesh for see-through parts')
  elif b not in okb:err('blend',p+'blend_mode',f"{b} is not in geometry.blend_modes_allowed ({', '.join(okb)})")
 # ---- clips
 fps=L['animation.fps']['value'];C=dict(known['clips']) if known else {}
 for a in sorted({*C,*actions}):
  p=f'animation.clips.{a}.';r=match(a,N)
  if a in C:d,src=C[a],ksrc
  elif r:d,src=r['set'],'ontology:animation#'+r['id']
  else:d,src=fall('unknown_action');warn('unknown_action','actions',f'no animation rule knows {a!r}, so it is a plain clip that plays once; set its frames under overrides')
  own(p+'loop',d['loop'],src)
  if 'frame_data' not in d:leaf(p+'fps',fps,L['animation.fps']['from']);own(p+'root_motion',d.get('root_motion',False),src);own(p+'last_key_frame',max(1,round(d['seconds']*fps)),src);leaf(p+'frame_data',None,src);continue
  F=d['frame_data'];f=p+'frame_data.';fr,s0,ac,re_=(own(f+k,F[k],src) for k in('fps','startup','active','recovery'));total=s0+ac+re_;root=own(p+'root_motion',d['root_motion'],src);leaf(p+'fps',fr,L[f+'fps']['from']);leaf(f+'total',total,src);leaf(f+'contact_frame',s0,src);own(f+'sfx_sync',F['sfx_sync'],src)
  if own(p+'last_key_frame',total,src)!=total:err('conflict',p+'last_key_frame',f'must equal startup + active + recovery ({total})')
  c0=s0+ac+F['cancel_after_active'];late=c0>=total;c=own(f+'cancel_window',None if late else [c0,total-1],src)
  if late and f+'cancel_window' not in X:warn('no_cancel',f+'cancel_window','the recovery is too short for the usual cancel window, so there is none')
  if c and not s0<=c[0]<=c[1]<total:err('range',f+'cancel_window',f'must lie from frame {s0} (first active) to {total-1} (last)')
  m=own(f+'root_motion_window',[0,s0+ac-1] if root else None,src)
  if m and (not root or m[1]>=total):err('range',f+'root_motion_window',f'must end by frame {total-1}, and needs root_motion true')
 # ---- sounds
 for a in sorted({*(known['sounds'] if known else []),*sounds}):
  p=f'audio.sounds.{a}.';r=match(a,S);k=(r['set']['kind'],'ontology:audio#'+r['id']) if r else (fall('unknown_sound')[0]['kind'],'fallback:unknown_sound')
  if not r and p+'kind' not in X:warn('unknown_sound','sounds',f'no audio rule knows {a!r}, so it is a mono one shot; set audio.sounds.{a}.kind if that is wrong')
  t=rule('audio','class.'+own(p+'kind',*k));put(t[0],t[1],p[:-1])
 # ---- the request wins, then everything must fit together
 for path,(v,at) in X.items():
  if path in L:
   m=None if field(D,path) else wrong(v,like(L[path]['value']))
   if m:err(m[0],at[8:],m[1])
   else:leaf(path,v,at,True)
  else:g=[k for k in L if k.startswith(path+'.')];err('unknown_path',at[8:][:200],'is a group, set one field, such as '+g[0] if g else 'no such field in this spec; '+(near(path,L).split(' use one')[0] if difflib.get_close_matches(path[:200].lower(),L,1,.5) else 'fields start with '+', '.join(sorted({k.split('.')[0] for k in L if '.' in k})))+(' (add a new slot under slots or parts first)' if path.startswith('slots.') else ''))
 G=lambda k:L['geometry.'+k]['value'];need=len(G('uv_sets_required'))
 if need>G('uv_sets_max') and 'geometry.uv_sets_max' not in X:leaf('geometry.uv_sets_max',need,L['geometry.uv_sets_required']['from']) # a mode asked for by name brings its UV sets
 if need>G('uv_sets_max'):err('conflict','geometry.uv_sets_max',f"{need} UV sets are required but only {G('uv_sets_max')} allowed")
 if G('mask_channels_required') and not G('mask_source'):err('conflict','geometry.mask_source','mask channels are required, so say where they are: COLOR_0 or texture')
 if G('nanite') and 'BLEND' in G('blend_modes_allowed'):err('blend','geometry.blend_modes_allowed','Nanite draws opaque and masked materials only; leave BLEND out and use a separate non-Nanite mesh')
 if G('nanite') and L['engine']['value'] not in(None,'unreal'):warn('engine','engine',f"Nanite exists only in Unreal, not in {L['engine']['value']}")
 seen={}
 for s in slots:
  n=L[f'slots.{s}.material_name']['value']
  if n in seen:err('conflict',f'slots.{s}.material_name',f'{n!r} is already the material of slot {seen[n]}')
  seen[n]=s
  if L[f'slots.{s}.metallic']['value']==1 and f'slots.{s}.albedo_srgb' in X and X[f'slots.{s}.albedo_srgb'][0]:warn('metal_albedo',f'slots.{s}.albedo_srgb','this slot is metal: f0_srgb_min is the rule that counts')
 if E:raise SpecError(E)
 out=dict(schema_version='1.0',request=q,warnings=W,slots={});out['animation']={'clips':{}};out['audio']={'sounds':{}}
 for path,v in L.items():
  *a,z=path.split('.');d=out
  for k in a:d=d.setdefault(k,{})
  d[z]=v
 return out
def is_leaf(x):return isinstance(x,dict) and set(x)=={'value','source','from'} and x['source'] in('explicit','inferred')
def plain(spec):
 """The spec with bare values in place of tagged leaves."""
 f=lambda x:copy.deepcopy(x['value']) if is_leaf(x) else {k:f(v) for k,v in x.items()} if isinstance(x,dict) else x
 return {k:copy.deepcopy(v) if k in('schema_version','request','warnings') else f(v) for k,v in spec.items()}
def parse(text):
 """JSON that refuses a key given twice and numbers that are not finite."""
 def pairs(p):
  twice=sorted({k for i,(k,_) in enumerate(p) if k in [x for x,_ in p[:i]]})
  if twice:raise SpecError([dict(code='conflict',path=k,message='is written twice in the request; keep one') for k in twice])
  return dict(p)
 try:return json.loads(text,object_pairs_hook=pairs)
 except SpecError:raise
 except (ValueError,RecursionError) as e:raise SpecError([dict(code='json',path='request',message=f'not readable JSON: {e}')])
def main(a):
 import argparse
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('request',help='a JSON file, or - for standard input');p.add_argument('-o',dest='out',help='write the spec here instead of printing it');o=p.parse_args(a)
 try:
  t=sys.stdin.read() if o.request=='-' else pathlib.Path(o.request).read_text(encoding='utf-8');s=resolve(parse(t))
  text=json.dumps(s,sort_keys=True,indent=1)+'\n'
  if o.out:pathlib.Path(o.out).write_text(text)
  else:sys.stdout.write(text)
 except SpecError as e:print(*(f"ERROR {x['code']} {x['path']}: {x['message']}" for x in e.errors),sep='\n',file=sys.stderr);return 2
 except (OSError,UnicodeDecodeError) as e:print(f'ERROR file: {e}',file=sys.stderr);return 2
 for x in s['warnings']:print(f"WARNING {x['code']} {x['path']}: {x['message']}",file=sys.stderr)
 return 0
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
