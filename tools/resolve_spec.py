"""Turn a short asset request into one full spec: every number a maker or grader needs, each with the rule it came from.
python3 tools/resolve_spec.py REQUEST.json|- [-o resolved_spec.json] [--mode prototype|vertical_slice|shipping]    exit 0 resolved (warnings on stderr), exit 2 invalid and nothing written
Request: asset (required), genre, style, reality real|toy|stylized, reference_brief {sizes in meters, references, traits}, kind, engine, parts [names], slots {name: class or {field: value}}, actions [names], sounds [names], hardware (a tier of optimization.json), shipping true|false, overrides {"dotted.path": value}, notes (ignored).
Order: request > style > genre profile > ontology > safe fallback. A style replaces the look only; budgets, blending, clips and sound stay with the genre.
Leaf: {"value", "source": explicit|inferred, "from": request:PATH | style:ID#RULE | profile:ID#RULE | ontology:FILE#RULE | assets:ID | fallback:RULE}. plain(spec) keeps the values only.
Frames are whole numbers from 0; windows include both ends. A clip runs from frame 0 to last_key_frame at its own fps.
The numbers live in harness/profiles/*.json and harness/ontologies/*.json. Every ontology file there is read:
 section: where its values go ("geometry" -> geometry.*, "" -> full paths); fields: PATH -> type and limits (left out: the type of the default value counts)
 defaults, by_profile.ID: {set, status, source}; rules: [{id, set, status, source, and conditions: match words of the asset, kinds, modes, profiles, tiers (hardware); or always true: a second block of defaults with its own source}]; later wins: defaults, always, rules in order, by_profile, genre profile
 match picks one rule per name: highest rank, then longest keyword, then furthest right; the same keyword in two rules is refused
 reality_alignment.json also has archetypes (one set of numbers per material, sound, motion and so on), picks (the first row that fits chooses one per slot, sound, clip and discipline) and under (values below the archetype)
 reality: request > toy word in the name > genre > real. A toy also gets the toy look; the toy look alone does not make a toy. Archetype null = no rule fits: not graded, never a pass. Another choice: overrides {"reality_alignment.audio.sounds.NAME.archetype": "toy_arcade_sfx"}
 hardware left out or null = the tier in the defaults of optimization.json, marked inferred. Only a request that names hardware or shipping lets the tier lower geometry.texture_px. Budgets are for plans and files, never a measured frame rate
 ingestion.* : meshes that come in and baking; bake_px, margin_px, silhouette_iou_min, bounds_max_percent and metallic_slots follow geometry.* and slots.*
 detail_maps.slots.SLOT: the tiling detail texture for the finest layer. micro_surface_class null = none, and reason says why. Without reference_brief.dimensions_m the layer counts as too fine; material_library.py measures it on the mesh. detail_documents(spec) gives what goes into material.extras.detail_maps
 check_document(value, 'reference_manifest' | 'detail_maps') checks a finished document against harness/schemas/NAME.schema.json and returns [{code, path, message}], empty when it fits
 reference_brief follows harness/schemas/reference_brief.schema.json; it is never opened or fetched. The command warns on stderr when a local reference is missing.
 characters.*, environment.* and rendering.* : null = not graded, and rendering declares settings, never a look. environment.piece, characters.face.standard under overrides bring their own numbers; a toy environment has no kit grid
 art2d, ui, animation, camera, audio, gameplay, ai, economy and netcode numbers belong to the whole game: they are the same for every asset (a vehicle only moves the camera back). Numbers that depend on each other follow the one you set; two you set that contradict are refused
 A field's "check": headless = a grader can read it from a file, reviewer = a person must look, handoff = only the engine shows it; the last two are never graded
 COLOR_0 has one meaning per asset: material masks, wind or cloth pins. Foliage is therefore single_asset_orm. A baked lightmap brings TEXCOORD_1, except on terrain
 materials, animation and audio match part, action and sound names instead of the asset; their class rules are used by name."""
import copy,difflib,functools,json,math,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;DATA=R/'harness'
KEYS=('asset','genre','style','style_profile','reality','reference_brief','kind','engine','parts','slots','actions','sounds','hardware','shipping','overrides','creative_override','notes');MODES=('prototype','vertical_slice','engine_gate','craft_advisory','shipping');STYLE_PROFILES=('photoreal','stylized','npr_cel','retro_lowpoly','pixel_hd2d','arcade_custom');TOP={'genre':'profile','reality':'reality_alignment.target','hardware':'optimization.tier','shipping':'optimization.shipping'} # request keys and the field each one sets
SAID={'profile':'genre','reality_alignment.target':'reality','optimization.tier':'hardware tier'} # how a message calls them
LOOK=('preset','roughness_rule','roughness_range','roughness_std_min','metallic','metal_share_max','f0_srgb_min','wear_exposes_metal','albedo_srgb','normal_required','bevel_mm','wear','grime','tint_srgb')
STATUS=('tested','documented','starting_point');DROP={'sk','sm','m','t','ucx','lod'};NAME=re.compile(r'[A-Za-z0-9][A-Za-z0-9_-]{0,79}')
PART=dict(fabrication='fabrication.slots.x.',audio='audio.sounds.x.',motion='motion.clips.x.') # archetypes chosen per name; the others are chosen once per spec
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
def near(x,names,most=14):
 m=difflib.get_close_matches(x[:200].lower(),sorted(names),1,.5) if isinstance(x,str) else [];return f'did you mean {m[0]}?' if m else 'use one of: '+', '.join(sorted(names)[:most])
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
 if t=='string':
  if not isinstance(v,str) or not v.strip():return 'type','needs a text that is not empty'
  try:return f.get('regex') and re.compile(v) and None
  except (re.error,OverflowError,RecursionError):return 'value','is not a pattern that can be read (a regular expression)'
 if t in('int','number'):
  if not num(v) or t=='int' and type(v) is not int:return 'type','needs a whole number' if t=='int' else 'needs a number'
  if not lo<=v<=hi:return 'range','must be from '+span
  return ('range','must be a power of two, such as 1024') if f.get('power_of_two') and v&(v-1) else None
 if t=='enum':return None if any(type(v) is type(x) and v==x for x in f['values']) else ('value',near(v,f['values']) if isinstance(f['values'][0],str) else 'must be '+' or '.join(map(str,f['values'])))
 if t=='list':
  if not isinstance(v,list) or not (v or f.get('empty')) or not all(isinstance(x,str) and x.strip() for x in v) or len(set(v))<len(v):return 'type','needs a list of different texts'+('' if f.get('empty') else ', at least one')
  bad=[x for x in v if x not in f.get('values',v)];return ('value',f'{bad[0][:80]!r} '+(f.get('why',{}).get(bad[0]) or 'is not allowed; '+near(bad[0],f['values']))) if bad else None
 if t=='names':return None if isinstance(v,dict) and set(v)==set(f['keys']) and all(x in f['values'] for x in v.values()) else ('type',f"needs {' and '.join(f['keys'])}, each one of: {', '.join(f['values'])}")
 if t in('range','window'):
  if not pair or (t=='window' or f.get('whole')) and any(type(x) is not int for x in v):return 'type','needs two numbers, low then high'+(' (whole)' if t=='window' or f.get('whole') else '')
  if not all(lo<=x<=hi for x in v):return 'range','both must be from '+span
  return ('range',f"high must be at least {f.get('span_min',0)} over low") if v[1]-v[0]<f.get('span_min',0)-1e-9 else None
 if t in('sizes','color'):
  n,lo,hi=(3,0,255) if t=='color' else (f['length'],lo,hi);return None if isinstance(v,list) and len(v)==n and all(num(x) and lo<=x<=hi and (t!='color' or type(x) is int) for x in v) else ('type',f'needs {n} numbers from {lo} to {hi}'+(' (whole)' if t=='color' else ''))
 return 'type',f'unknown field type {t}'
# ---- a small JSON Schema reader for the reference brief and the reference manifest
KIND=dict(object=dict,array=list,string=str,boolean=bool);SCHEMA={'$schema','$id','title','description','type','additionalProperties','properties','required','minProperties','items','minItems','maxItems','minLength','maxLength','pattern','minimum','maximum','enum','oneOf','anyOf'}
def types(s):
 """The type of a schema and whether null is allowed: "string" or ["string", "null"]."""
 t=s.get('type') if isinstance(s,dict) else None;n=isinstance(t,list) and len(t)==2 and t[1]=='null';t=t[0] if n else t;return (t if isinstance(t,str) and t in(*KIND,'number','integer') else None),n
def readable(s,at,bad):
 """Report every part of a schema that conform() would not check."""
 t,null=types(s)
 if not t:return bad(at,'needs a type: object, array, string, number, integer or boolean, or a list of one of them and null')
 if set(s)-SCHEMA:bad(at,'schema keywords that are not supported: '+', '.join(sorted(set(s)-SCHEMA)))
 if t=='object' and s.get('additionalProperties') is not False:bad(at,'an object needs additionalProperties false')
 for k in('oneOf','anyOf'):
  if any(set(x)!={'required'} for x in s.get(k,[])):bad(at,k+' may only hold {required: [...]}')
 try:re.compile(s.get('pattern',''))
 except re.error:bad(at,'the pattern cannot be read')
 for k,x in s.get('properties',{}).items():readable(x,f'{at}.{k}',bad)
 if t=='array':readable(s.get('items'),at+'[]',bad)
def conform(v,s,at,err):
 """Check v against a schema. Messages never repeat what was given: it may be a private path."""
 t,null=types(s);what=s.get('description','')
 if v is None and null:return
 if not(num(v) if t=='number' else type(v) is int if t=='integer' else isinstance(v,KIND[t])):return err('type',at,'needs '+dict(object='an object',array='a list',string='a text',number='a number',integer='a whole number',boolean='true or false')[t]+(' or null' if null else '')+(': '+what if what else ''))
 if t in('number','integer') and not s.get('minimum',-math.inf)<=v<=s.get('maximum',math.inf):err('range',at,f"must be from {s.get('minimum')} to {s.get('maximum')}")
 if t=='string':
  if not s.get('minLength',0)<=len(v)<=s.get('maxLength',math.inf):err('range',at,f"needs {s.get('minLength',0)} to {s.get('maxLength')} characters")
  elif 'enum' in s and v not in s['enum']:err('value',at,'use one of: '+', '.join(x for x in s['enum'] if x))
  elif 'pattern' in s and not re.fullmatch(s['pattern'],v):err('value',at,'needs '+what)
 if t=='array':
  if len(v)>s.get('maxItems',math.inf):return err('range',at,f"has more than {s['maxItems']} entries")
  if len(v)<s.get('minItems',0):return err('range',at,f"needs at least {s['minItems']} entries")
  for i,x in enumerate(v):conform(x,s['items'],f'{at}[{i}]',err)
 if t=='object':
  P=s['properties'];n=lambda G:', '.join(' and '.join(x['required']) for x in G);has=lambda G:sum(set(x['required'])<=set(v) for x in G)
  if set(v)-set(P):err('unknown_key',at,'has a key it does not know; allowed: '+', '.join(P))
  for k in s.get('required',[]):k in v or err('missing',f'{at}.{k}','is required')
  if len(v)<s.get('minProperties',0):err('missing',at,'needs at least one of: '+', '.join(P))
  if 'oneOf' in s and has(s['oneOf'])!=1:err('conflict' if has(s['oneOf']) else 'missing',at,'needs exactly one of: '+n(s['oneOf']))
  if 'anyOf' in s and not has(s['anyOf']):err('missing',at,'needs at least one of: '+n(s['anyOf']))
  for k in P:
   if k in v:conform(v[k],P[k],f'{at}.{k}',err)
@functools.lru_cache(8)
def schema(name):
 """harness/schemas/NAME.schema.json, refused when it uses a keyword that conform() would skip."""
 E=[];s=json.loads((DATA/f'schemas/{name}.schema.json').read_text(encoding='utf-8'));readable(s,name+'.schema',lambda at,m:E.append(dict(code='data',path=at,message=m)))
 if E:raise SpecError(E)
 return s
def check_document(value,name='reference_manifest'):
 """Every way a finished document breaks its schema: [{code, path, message}], empty when it fits. Messages never repeat a value. Read files with parse(), which also refuses a key given twice."""
 E=[];conform(value,schema(name),name,lambda c,p,m:E.append(dict(code=c,path=p,message=m)));return E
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
 p=path.split('.');n=1 if p[0]=='slots' else 2 if p[:2] in(['animation','clips'],['audio','sounds'],['detail_maps','slots']) else 3 if p[0]=='reality_alignment' and p[1:3] in(['fabrication','slots'],['audio','sounds'],['motion','clips']) else 0;return D['fields'].get('.'.join([*p[:n],'*',*p[n+1:]])) if n and len(p)>n+1 else None
# ---- data files
@functools.lru_cache(8)
def _load(root):
 E=[];D=dict(onto={},prof={},fields={},rule={},home={},styles={},pick={});bad=lambda at,m:E.append(dict(code='data',path=at,message=m))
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
    if set(r.get('tiers',[]))-set(o.get('fields',{}).get('optimization.tier',{}).get('values',[])):bad(at,'names a hardware tier that optimization.tier does not have')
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
 RA=D['onto'].get('reality_alignment',{});tag='ontology:reality_alignment#' # archetypes, under and picks, grouped by discipline
 for i,r,g in [(a,r,'arch') for a,r in RA.get('archetypes',{}).items()]+[(r.get('id','?'),r,'under') for r in RA.get('under',[])]+[(r.get('id','?'),r|{'set':{}},'rows') for r in RA.get('picks',[])]:
  d,_,a=i.removeprefix('pick.').partition('.');at='reality_alignment.'+PART.get(d,d+'.')
  if not checked(tag+i,r):continue
  if tag+i in D['rule']:bad(tag+i,'this id is used twice')
  D['rule'][tag+i]=r;D['home'][tag+i]=at[:-1];P=D['pick'].setdefault(d,dict(arch={},under=[],rows=[],index={},longest=1,keys=[k[len(at)-('.x.' in at):].lstrip('.') for k in D['fields'] if k.startswith(at.replace('.x.','.*.')) and not k.endswith('.archetype')]))
  for k in r['set']:k in P['keys'] or bad(tag+i,k+' is not a declared field')
  if g=='arch':P[g][a]=r;continue
  P[g].append(r)
  if g=='rows' and r.get('archetype') not in P['arch']:bad(tag+i,'needs a known archetype')
  for w in r.get('match',[]):
   for k in forms(w):
    if P['index'].setdefault(k,r) is not r:bad(tag+i,f"keyword {' '.join(k)!r} is also in {P['index'][k]['id']}")
    P['longest']=max(P['longest'],len(k))
 for k,f in D['fields'].items():
  if k.startswith('reality_alignment.') and k.endswith('.archetype'):f['values']=sorted(D['pick'].get(k.split('.')[1],{'arch':()})['arch']) or [None]
 p=pathlib.Path(root)/'schemas/reference_brief.schema.json'
 try:D['brief']=json.loads((p if p.exists() else DATA/'schemas/reference_brief.schema.json').read_text());readable(D['brief'],'reference_brief.schema',bad)
 except ValueError as e:bad(p.name,f'not JSON: {e}')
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
  j=p.get('project',{})
  if not isinstance(j,dict) or j.get('default_mode') not in (None,*MODES):bad('profile:'+n,'project is an object, and its default_mode one of '+', '.join(MODES))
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
# ---- 2D, interface, camera, sound, feel, AI, economy and network numbers that must agree
SYSTEMS={'2d_art','camera','ai_nav','economy_persistence','netcode'}
def probe_min(near,fov,axis,aspect=16/9):
 """Radius of a ball around the camera that holds the near clip corners."""
 a=math.tan(math.radians(fov/2));b=a/aspect if axis=='horizontal' else a*aspect;return near*math.sqrt(1+a*a+b*b)
def systems(L,X,leaf,err):
 """A number nobody asked for follows the one that was asked for; two asked for that contradict are an error."""
 V=lambda k:L[k]['value'];at=lambda *K:next((X[k][1][8:] for k in K if k in X),K[0]);up=lambda v:math.ceil(v*1e4-1e-6)/1e4;down=lambda v:math.floor(v*1e4+1e-6)/1e4
 def follow(k,v,by):leaf(k,v,L[by]['from'])
 a,b='ui.safe_margin_fraction','ui.safe_margin_16_9' # one number under two names
 if a in X and b not in X:follow(b,V(a),a)
 elif b in X and a not in X:follow(a,V(b),b)
 elif V(a)!=V(b):err('conflict',at(b),f'is the same margin as {a} ({V(a):g}); keep one, or give both the same value')
 asp='ui.aspects_required'
 for n,k in(('21:9','ui.safe_margin_21_9_x'),('handheld','ui.safe_margin_handheld')):
  if V(k) is None and n in V(asp):
   if asp in X:err('conflict',at(k,asp),f'{asp} asks for {n} screens, so {k} needs a number, such as 0.05')
   else:follow(asp,[x for x in V(asp) if x!=n],k)
 a,b='ui.sdf_px_range_min','ui.sdf_glyph_px_min'
 if 2*V(a)>V(b):err('conflict',at(a,b),f'a distance range of {V(a):g} px does not fit in glyphs of {V(b)} px; use at most {V(b)/2:g}, or raise {b}')
 a,b='art2d.atlas_extrude_px','art2d.atlas_padding_px'
 if 2*V(a)>V(b):
  if a not in X:follow(a,V(b)//2,b)
  elif b not in X:follow(b,2*V(a),a)
  else:err('conflict',at(a),f'{V(a)} px on both sides do not fit in a gap of {V(b)} px; use at most {V(b)//2}, or raise {b} to {2*V(a)}')
 b='art2d.atlas_max_px'
 if 2*V('art2d.atlas_padding_px')>=V(b):err('conflict',at('art2d.atlas_padding_px',b),f'the border alone fills a sheet of {V(b)} px')
 n,f,k,p='camera.near_clip_m','camera.fov_base_deg','camera.fov_kick_deg_max','camera.arm_probe_radius_m';fov=V(f)[1]+V(k)
 if fov>=179:err('range',at(f,k),f'the widest view with its kick is {fov:g} degrees; it must stay under 179')
 else:
  need=up(probe_min(V(n),fov,V('camera.fov_axis')))
  if V(p)<need:
   if p in X or need>10:err('conflict',at(p,n,f,k),f'a probe of {V(p):g} m lets walls cut the view: near clip {V(n):g} m at {fov:g} degrees needs at least {need:g} m; raise {p}, or lower {n}')
   else:follow(p,need,next((x for x in(n,f,k,'camera.fov_axis') if x in X),f))
 a='camera.arm_length_m'
 if V(p)>=V(a)[0]:err('conflict',at(p,a,n,f,k),f'a probe of {V(p):g} m does not fit in an arm of {V(a)[0]:g} m; lower {p} or {n}, or raise {a}')
 r,c,d,h,s='ai.agent_radius_m','ai.doorway_clearance_m','gameplay.doorway_nav_min_m','ai.agent_height_m','ai.step_height_m';w,t=V(d);wide=2*V(r)+V(c)
 if wide>w+1e-9:
  if r in X or c in X:err('conflict',at(r,c),f'an agent {2*V(r):g} m wide with {V(c):g} m of room does not pass {d} ({w:g} m wide); use a radius of at most {max(0,down((w-V(c))/2)):g}, or raise {d}')
  else:x=w/wide;follow(r,down(V(r)*x),d);follow(c,down(V(c)*x),d)
 if V(h)>t:
  if h in X:err('conflict',at(h),f'an agent {V(h):g} m tall does not pass {d} ({t:g} m high); lower it, or raise {d}')
  else:follow(h,t,d)
 if V(s)>=V(h):
  if s in X:err('conflict',at(s,h),f'a step of {V(s):g} m must be lower than the agent, {h} ({V(h):g} m)')
  else:follow(s,down(V(h)/4),h)
 t,s,i,m,l='netcode.tick_hz','netcode.snapshot_hz','netcode.reconcile_history_ticks_min','netcode.history_margin_ms','netcode.lag_compensation_ms_max'
 if V(s)>V(t):
  if s in X:err('conflict',at(s),f'{V(s)} snapshots a second need at least as many steps, but {t} is {V(t)}; raise {t}, or lower {s}')
  else:follow(s,V(t),t)
 need=max(1,-(-(V(l)+V(m))*V(t)//1000))
 if V(i)<need and i in X:err('conflict',at(i),f'{V(i)} steps are {1000*V(i)/V(t):.0f} ms, but {l} and {m} together need {V(l)+V(m)} ms: at least {need} at {V(t)} steps a second')
 elif V(i)!=need and i not in X:follow(i,need,next((x for x in(t,l,m) if x in X),t))
 a,b='netcode.payload_max_bytes','netcode.header_bytes'
 if V(a)+V(b)>1500:err('conflict',at(b,a),f'{V(a)} bytes and a header of {V(b)} are over the 1500 bytes of one Ethernet packet; use a payload of at most {1500-V(b)}')
 for k,rate in(('netcode.bytes_down_per_s_max',s),('netcode.bytes_up_per_s_max',t)):
  if V(rate)*(V(b)+1)>V(k):err('conflict',at(k,rate,b,t),f'{V(rate)} packets a second carry {V(rate)*V(b)} bytes of headers alone, over {k} ({V(k)}); raise it, or lower {rate}')
# ---- hardware budgets and reference intake: numbers that must agree
def budgets(L,X,D,leaf,err,warn):
 """As in systems(): what nobody asked for follows, two that were asked for and contradict are an error."""
 o='optimization.';V=lambda k:L[k]['value'];at=lambda *K:next((X[k][1][8:] for k in K if k in X),K[0]);down=lambda v:math.floor(v*1000+1e-6)/1000;asked=o+'tier' in X or o+'shipping' in X;tier=V(o+'tier')
 def follow(k,v,by):leaf(k,v,L[by]['from'])
 fps,fr=o+'fps_target',o+'frame_ms';old=1000/D['rule']['ontology:optimization#tier.'+tier]['set']['fps_target'];ms=1000/V(fps);T=[o+'cpu_game_ms',o+'cpu_render_ms',o+'gpu_ms'];P=[k for k in L if k.startswith(o+'gpu_passes_ms.')];g=T[2]
 if fps in X:
  follow(fr,round(ms,3),fps)
  for k in T+P:k in X or follow(k,down(V(k)*ms/old),fps)
 for k in T:
  if V(k)>ms+1e-3:err('conflict',at(k,fps),f'{V(k):g} ms is longer than one frame at {V(fps)} frames a second ({ms:.3f} ms); lower it, or lower {fps}')
 mine=sum(V(k) for k in P if k in X);rest=[k for k in P if k not in X];need=sum(V(k) for k in rest)
 if mine+need>V(g)+1e-6:
  if mine>V(g)+1e-6 or mine and rest and V(g)-mine<1e-3:err('conflict',at(*[k for k in P if k in X],g),f'the GPU passes add up to {mine:g} ms and leave no room inside {g} ({V(g):g} ms); lower a pass, or raise {g}')
  else:
   for k in rest:follow(k,down(V(k)*(V(g)-mine)/need),g if g in X else next((x for x in P if x in X),g))
 v,t,a,c=o+'vram_pool_mb',o+'texture_pool_mb',o+'asset_texture_mb_max',V(o+'card_memory_mb')
 if c and V(v)>c:err('conflict',at(v),f'{V(v)} MB is more than the {c} MB of the smallest card in {tier}; lower it, or choose a larger tier')
 for big,small,what in((v,t,'textures are a part of that pool'),(t,a,'one asset cannot fill more than the whole texture pool')):
  if V(small)>V(big):
   if small in X:err('conflict',at(small),f'{V(small):g} MB is over {big} ({V(big):g} MB); {what}: lower it, or raise {big}')
   else:follow(small,max(8,V(big)//2) if small==t else V(big),big)
 can=D['rule']['ontology:optimization#tier.'+tier]['set']['formats_allowed'];f,n,c=o+'formats_allowed',o+'normal_format',o+'transcode_format';bad=[x for x in V(f) if x not in can]
 if bad:err('conflict',at(f,o+'tier'),f"{tier} cannot read {', '.join(bad)} on its GPU; use {', '.join(can)}, or choose another hardware tier")
 else:
  for k,what in((n,'normal maps'),(c,'KTX2 transfer files')):
   if V(k) not in can:err('conflict',at(k),f'{tier} cannot read {V(k)} on its GPU; use {", ".join(x for x in D["fields"][k]["values"] if x in can)}')
   elif V(k) not in V(f) and (k==n or V(o+'transfer_formats')):
    err('conflict',at(f,k),f'{what} become {V(k)}, which is not in {f}; add it'+('' if k==n else f', or set {o}transfer_formats to null'))
 s,m='optimization.stream_over_s','optimization.decompressed_audio_mb_max';rate=V('audio.sample_rate_hz')*4/2**20 # two channels of 16 bit
 if V(s)*rate>V(m):
  if s in X:err('conflict',at(s),f'one stereo sound of {V(s):g} s takes {V(s)*rate:.1f} MB in memory, over {m} ({V(m):g} MB); stream sooner, or raise it')
  else:follow(s,math.floor(V(m)/rate*10)/10,m)
 p,q='geometry.texture_px',o+'texture_px_max';A,B='geometry.triangles_max',o+'triangles_in_view_max';three=lambda px:3*sum(max(1,-(-(px>>i)//4))**2*16 for i in range(px.bit_length()))/2**20 # color, normal and ORM with mips, 16 bytes a block
 if p in L and (asked or q in X or a in X):
  if p in X and V(p)>V(q):err('conflict',at(p),f'{V(p)} px is over {q} ({V(q)} px); lower it, or raise {q}')
  elif p in X:three(V(p))>V(a) and warn('texture_memory',at(p),f'one color, normal and ORM set of {V(p)} px takes {three(V(p)):.1f} MB, over {a} ({V(a):g} MB); use smaller maps for some of them')
  else:
   px=min(V(p),V(q))
   while px>16 and three(px)>V(a):px//=2
   if px<V(p):warn('texture_lowered',p,f'{V(p)} px of the genre drops to {px}: {q} is {V(q)} and one color, normal and ORM set must fit in {V(a):g} MB');follow(p,px,next(x for x in(q,a,o+'tier',o+'shipping') if x in X))
 if A in L and V(A)>V(B):
  if A in X and B in X:err('conflict',at(A),f'{V(A)} triangles for one asset are over {B} ({V(B)}) for everything in view; keep it lower')
  elif asked or B in X:warn('triangles_in_view',at(A),f'one asset may have {V(A)} triangles, but {tier} plans {V(B)} for everything in view; lower {A}')
def intake(L,X,leaf,err):
 r='reference.';V=lambda k:L[r+k]['value'];at=lambda *K:next((X[r+k][1][8:] for k in K if r+k in X),r+K[0]);a,b,w='core_views_min','core_views_max','core_angles_wanted'
 if V(a)>V(b):
  if r+a in X:err('conflict',at(a),f'{V(a)} views are more than {r}{b} allows ({V(b)})')
  else:leaf(r+a,V(b),L[r+b]['from'])
 if len(V(w))>V(b):
  if r+w in X:err('conflict',at(w),f'{len(V(w))} angles do not fit in {V(b)} core views; name fewer, or raise {r}{b} (at most 4)')
  else:leaf(r+w,V(w)[:V(b)],L[r+b]['from'])
# ---- ingested meshes, baking and detail maps
def detail(L,X,D,s,z):
 """The first rule of ingestion.json that fits a slot: (values, reason, from). z: longest side in meters or None."""
 P=f'detail_maps.slots.{s}.';V=lambda k:L[k]['value'];o='ontology:ingestion#';F=f'reality_alignment.fabrication.slots.{s}.';G=[r for r in D['onto']['ingestion']['rules'] if r['id'].startswith('detail.')];said=P+'micro_surface_class' in X;c=V(P+'micro_surface_class') if said else None
 if said and not c:return None,'turned off by the request',X[P+'micro_surface_class'][1]
 r=next((r for r in G if (r['id'][7:]==c if said else V(F+'archetype') in r['archetypes'] and V(f'slots.{s}.class') in r.get('classes',[V(f'slots.{s}.class')]) and ('names' not in r or any((w,) in forms(n) for w in words(s) for n in r['names'])))),None)
 if not r:return None,'no class fits',o+'defaults'
 S=dict(r['set']);y=S['layer']=(P+'layer' in X and V(P+'layer')) or S['layer'];w=V(f'{F}breakup_{y}_m');f=D['fields']['detail_maps.slots.*.tile_size_meters'];lo,hi=V(f'slots.{s}.roughness_range')
 if not said:
  if V('material_mode')=='master_material_blend':return None,'the blended material of the engine already repeats its textures',L['material_mode']['from']
  if V(f'slots.{s}.roughness_rule')=='smooth_intentional':return None,'smooth on purpose',L[f'slots.{s}.roughness_rule']['from']
  if w is None:return None,f'the slot has no {y} layer',L[f'{F}breakup_{y}_m']['from']
  if z and w*V('ingestion.texel_share')*V('geometry.texture_px')/z>=V('reality_alignment.fabrication.breakup_min_texels'):return None,f'the baked texture can hold the {y} layer',o+'defaults'
 S['detail_roughness_delta']=min(S['detail_roughness_delta'],math.floor((hi-lo)*5e3+1e-6)/1e4) # stays inside the roughness band of the slot
 return S|dict(micro_surface_class=r['id'][7:],tile_size_meters=w and min(f['max'],max(f['min'],float(f"{w*V('ingestion.detail_tile_widths'):.3g}")))),None,o+r['id']
def refine(L,X,D,slots,z,leaf,err):
 """As in systems(): fills what follows from geometry.*, slots.* and the size, and explains what contradicts."""
 g='ingestion.';o='ontology:ingestion#';V=lambda k:L[k]['value'];at=lambda *K:next((X[k][1][8:] for k in K if k in X),K[0]);px,pad,least='geometry.texture_px','geometry.uv_padding_ratio','geometry.uv_padding_px_min'
 def follow(k,v,by):k in X or leaf(k,v,L[by]['from'])
 follow(g+'bake_px',V(px),px);m=math.ceil(V(pad)*V(px)-1e-6),math.ceil(V(least));follow(g+'margin_px',max(m),pad if m[0]>=m[1] else least);follow(g+'silhouette_iou_min',V('geometry.lod_outline_min')[0],'geometry.lod_outline_min');follow(g+'bounds_max_percent',V('geometry.lod_bounds_max_percent'),'geometry.lod_bounds_max_percent')
 c,r=g+'cage_extrusion_ratio',g+'ray_distance_ratio';std=D['rule'][o+'defaults']['set'];n=std['ray_distance_ratio']/std['cage_extrusion_ratio']
 if V(r)<1e-4:err('range',at(r),'0 means no limit in the baker, so rays would hit far parts of the mesh; use a share of the bounding diagonal of at least 0.0001, such as 0.05')
 elif V(r)<=V(c):
  if r not in X:follow(r,round(V(c)*n,6),c)
  elif c not in X:follow(c,round(V(r)/n,6),r)
  else:err('conflict',at(r),f'rays start on the cage, {V(c):g} outside, so {V(r):g} does not reach the surface; use more than {c}, such as {V(c)*n:g}')
 a,p=g+'origin','environment.pivot';w=dict(base_center='ground_center').get(L[p]['value'],L[p]['value']) if p in L else None
 if w and a in X and V(a)!=w:err('conflict',at(a),f'{p} is {V(p)}, which is origin {w}; set {p} as well, or leave origin out')
 elif w:follow(a,w,p)
 k=g+'metallic_slots'
 if k not in X:leaf(k,[s for s in slots if V(f'slots.{s}.metallic')==1],o+'derived')
 for s in V(k) if k in X else []:
  if s not in slots:err('value',at(k),f'{s[:80]!r} is not a slot of this asset; '+near(s,slots))
  elif V(f'slots.{s}.metal_share_max')<=.01:err('conflict',at(k),f'slot {s} may show no metal (slots.{s}.metal_share_max is {V(f"slots.{s}.metal_share_max"):g}); set slots.{s}.metallic to 1, or raise that share')
 for s in slots:
  P=f'detail_maps.slots.{s}.';S,why,src=detail(L,X,D,s,z);own=[P+x for x in('tile_size_meters','detail_normal_strength','detail_roughness_delta','layer') if P+x in X and V(P+x) is not None];leaf(P+'reason',why,src)
  if not S and own:err('conflict',at(*own),f'slot {s} has no detail map ({why}); set {P}micro_surface_class, or leave this out')
  for x in('micro_surface_class','tile_size_meters','detail_normal_strength','detail_roughness_delta','layer'):
   P+x in X or leaf(P+x,S and S[x],src)
   if S and V(P+x) is None:err('conflict',at(P+x,P+'micro_surface_class'),f'{x} needs a value while {P}micro_surface_class is {V(P+"micro_surface_class")}'+(f'; the slot has no width for its {S["layer"]} layer' if x[:4]=='tile' and P+x not in X else ''))
def detail_documents(spec):
 """{slot: document} for material.extras.detail_maps, only for slots that need one. spec: tagged or plain. Each fits check_document(document,'detail_maps')."""
 return {s:dict(schema_version='1.0',**{k:v for k,v in plain(d).items() if k!='reason'}) for s,d in (spec.get('detail_maps') or {}).get('slots',{}).items() if plain(d).get('micro_surface_class')}
# ---- resolving
def resolve(request,data=None,grading=None):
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
  if m:return err(m[0],at,(f"unknown {SAID.get(path,path.split('.')[-1])} {json.dumps(v)[:80]}; " if m[0]=='value' else '')+m[1])
  if path.startswith('slots.') and path.endswith('.roughness_range') and not wide:smooth(at,v[0])
  X[path]=(v,'request:'+at)
 def names(key):
  v=q.get(key,[])
  if not isinstance(v,list) or not all(isinstance(x,str) and NAME.fullmatch(x) for x in v):err('type',key,'needs a list of names made of letters, digits, _ and -');return []
  if len(set(v))<len(v):err('conflict',key,'has the same name twice')
  if key=='parts' and key in q and not v:err('type',key,'needs at least one part, or leave it out')
  return sorted(set(v))
 for k in sorted(set(q)-set(KEYS)):err('unknown_key',k,'unknown request key; '+near(k,KEYS,99)+(' (or put a dotted path under overrides)' if '.' in k else ''))
 for i,x in enumerate(q['creative_override'] if isinstance(q.get('creative_override'),list) else [None] if 'creative_override' in q else []):
  if not isinstance(x,dict) or set(x)!={'check','reason'} or not all(isinstance(v,str) and v.strip() for v in x.values()) or len(x['reason'].split())<2:err('type',f'creative_override[{i}]','needs exactly a check name and a reason in words: {"check":"roughness_level","reason":"wet look asked for"}')
 if 'style_profile' in q and q['style_profile'] not in STYLE_PROFILES:err('value','style_profile','use one of: '+', '.join(STYLE_PROFILES))
 name=q.get('asset')
 if 'asset' not in q:err('missing','asset','name the asset to make, such as "tactical_truck"');name=''
 elif not isinstance(name,str) or len(name)>200 or not re.search('[A-Za-z0-9]',name):err('type','asset','needs a name with letters or digits, at most 200 characters');name=''
 else:X['asset']=(name,'request:asset')
 for k in('genre','style','reality','kind','engine','hardware','shipping'):
  if k in q and (k!='hardware' or q[k] is not None):give(k,q[k],k)
 bf=q.get('reference_brief',{});BL=D['rule']['ontology:reality_alignment#brief']['set'];n=len(E)
 if isinstance(bf,dict) and len(json.dumps(bf,ensure_ascii=False).encode('utf-8','surrogatepass'))>BL['brief_bytes_max']:err('range','reference_brief',f"is larger than {BL['brief_bytes_max']} bytes; keep it to short notes and links")
 else:conform(bf,D['brief'],'reference_brief',err)
 if len(E)>n:bf={}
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
 modes+=[(r['set']['material_mode'],f"profile:{prof}#{r['id']}") for r in (P or {}).get('rules',[]) if 'material_mode' in r['set'] and kind in r.get('kinds',[kind])]
 EN=D['onto'].get('environments') if {'characters','environments','rendering'}<=set(D['onto']) else None;piece=X.get('environment.piece');said=lambda k:X[k][0] if k in X else None;toyish=said('reality_alignment.target') or (match(name,D['onto']['reality_alignment'],kind) or {'set':{}})['set'].get('target')
 leafy=piece[0]=='foliage' if piece else EN and toyish!='toy' and (match(name,EN,kind) or {}).get('id')=='piece.foliage'
 if leafy and modes[-1][0]=='master_material_blend' and said('geometry.mask_source')!='texture':modes.append(('single_asset_orm','ontology:environments#piece.foliage')) # COLOR_0 holds the wind, so no masks
 mode=own('material_mode',*modes[-1])
 hw=said('optimization.tier') or D['onto'].get('optimization',{'defaults':{'set':{}}})['defaults']['set'].get('tier')
 def fits(r,o=None):return kind in r.get('kinds',[kind]) and mode in r.get('modes',[mode]) and ('profiles' not in r or prof in r['profiles']) and ('tiers' not in r or hw in r['tiers']) and ('match' not in r or o is not None and match(name,o,kind) is r)
 def put(st,src,sec=''):
  for k,v in st.items():
   if k not in('kind','material_mode','default_slots'):leaf(sec+'.'*bool(sec)+k,v,src)
 put({k:v for k,v in base.items() if k!='profile'},bsrc) # a new project profile only names what differs
 for n,o in D['onto'].items():
  if o['section']=='slots':continue
  put(o['defaults']['set'],f'ontology:{n}#defaults',o['section'])
  for r in o['rules']:
   if r.get('always'):put(r['set'],f"ontology:{n}#{r['id']}",o['section'])
  if o.get('matches','asset')=='asset':
   for r in o['rules']:
    if any(k in r for k in('match','kinds','modes','profiles','tiers')) and fits(r,o):put(r['set'],f"ontology:{n}#{r['id']}",o['section'])
  if prof in o['by_profile']:put(o['by_profile'][prof]['set'],f'ontology:{n}#by_profile.{prof}',o['section'])
 for r in (P or {}).get('rules',[]):
  if fits(r):put(r['set'],f"profile:{prof}#{r['id']}")
 for path in ('style','animation.fps','geometry.nanite','geometry.blend_modes_allowed','reality_alignment.target'):
  if path in X:own(path)
 # ---- real, toy or stylized: one toy word makes this asset a toy, not the world around it
 RT='reality_alignment.';FB=RT+'fabrication.';F0='ontology:reality_alignment#';none=F0+'defaults';toy,tsrc_=rule('reality_alignment','toy');target,tsrc=L[RT+'target']['value'],L[RT+'target']['from'];stated=RT+'target' in X
 gt=next((r['set']['target'] for r in D['onto']['reality_alignment']['rules'] if prof in r.get('profiles',[]) and 'target' in r['set']),'real');world=gt if tsrc==F0+'target.toy_word' else target;molded=target=='toy' and 'style' not in X and L['style']['value']!=toy['style']
 if molded:leaf('style',toy['style'],tsrc,stated)
 # ---- a piece or face standard asked for by name brings its numbers; a toy environment has no kit grid
 if EN:
  if piece or target=='toy' and kind=='environment':
   for i in('piece.none',*['pivot.prop']*(kind=='prop'),*['piece.'+str(said('environment.piece'))]*bool(said('environment.piece')),*['kit.toy']*(target=='toy')):put(*rule('environments',i),'environment')
  if L['environment.piece']['value']=='terrain':put(*rule('rendering','baked.terrain'),'rendering')
  if 'characters.face.standard' in X:
   for i in dict(arkit_52=('face.simple','face.arkit','face.arkit_mouths'),simple_17=('face.simple',)).get(said('characters.face.standard'),('face.not_human',)):t=rule('characters',i);put({k:v for k,v in t[0].items() if k.startswith(('face.','eyes.')[:1+bool(said('characters.face.standard'))])},t[1],'characters')
 # ---- slots
 K=dict(known['slots']) if known else {};fresh={}
 if not known and not parts:
  d,dsrc=rule('assets','slots.'+kind)
  for s,c in d['default_slots'].items():
   if (kind=='prop' or kind=='environment') and mm:fresh[s]=mm['set']['class'],'ontology:materials#'+mm['id']
   elif c:fresh[s]=c,dsrc
   else:fresh[s]=None
 slots=sorted(set(parts or [*K,*fresh])|{s for s in given if NAME.fullmatch(s)});slug=re.sub(r'^(SK|SM|M|T)_','',re.sub(r'\W+','_',name).strip('_')) or 'asset';style=X.get('style') or ((toy['style'],'') if molded else None)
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
 # ---- reality alignment: one archetype per slot, clip, sound and shared discipline
 def lay(d,at,name=None,tgt=world,asked=None,**has):
  g=D['pick'][d];at=RT+at;has|=dict(targets=tgt,kinds=kind,profiles=prof);hit=match(name,g,kind) if name else None;ok=lambda r:all(v in r[k] for k,v in has.items() if k in r) and ('match' not in r or r is hit) and (stated or not r.get('stated')) and ('names' not in r or any((w,) in forms(n) for w in words(name) for n in r['names']))
  a=next(((r['archetype'],F0+r['id']) for r in g['rows'] if ok(r)),(None,none));S={k:(v,F0+r['id']) for r in g['under'] if ok(r) for k,v in r['set'].items()}
  if asked:leaf(at+'archetype',*asked,True);a=asked[0]
  else:a=own(at+'archetype',*a)
  if a:S|={k:(v,F0+d+'.'+a) for k,v in g['arch'][a]['set'].items()}
  for k in g['keys']:own(at+k,*S.get(k,(None,none)))
  return a
 up=own(FB+'up_axis',L[FB+'up_axis']['value'],L[FB+'up_axis']['from']);first=next((s for w in('hull','body','receiver','surface') for s in slots if w in words(s)),slots[0]);asked=X.get(FB+'archetype');mold='miniature_injection_molded'
 for s in slots:
  p=f'{FB}slots.{s}.';mine=X.get(p+'archetype');both=asked and s==first
  if both and mine and mine[0]!=asked[0]:err('conflict',mine[1][8:],f'differs from {FB}archetype, which names the material of slot {s}; keep one')
  a=lay('fabrication',p[len(RT):],s,target,asked if both and not mine else None,classes=L[f'slots.{s}.class']['value']);b=f'slots.{s}.bevel_mm'
  if s==first:m=L[p+'archetype'];own(FB+'archetype',m['value'],m['from']);small=target=='toy' or a==mold
  if target=='toy' or a==mold:leaf(b,toy['bevel_mm'],tsrc_)
  elif a=='full_scale_stamped_metal' and kind=='vehicle' and target=='real' and L[b]['from']=='ontology:materials#class.painted':t=rule('reality_alignment','vehicle_bevel');leaf(b,t[0]['bevel_mm'],t[1])
  if up is None:
   for k in('wear_bottom','wear_top','grime_height_m'):
    if X.get(p+k,(0,))[0]:err('conflict',X[p+k][1][8:],f'needs an up side: set {FB}up_axis to "+Y", or leave it out')
    else:leaf(p+k,None if k=='grime_height_m' else 0,L[FB+'up_axis']['from'],FB+'up_axis' in X)
  lo,hi=L[f'slots.{s}.roughness_range']['value'];Z=[k for k in(p+'zone_'+z for z in('tread','sidewall','shoulder','hub')) if L[k]['value'] is not None];out_=[k for k in Z if not lo<=L[k]['value']<=hi]
  for k in out_:
   if k in X:err('range',X[k][1][8:],f'is a roughness and must lie inside the band of the slot, {lo:g} to {hi:g}')
  if out_:
   for k in Z:k in X or leaf(k,None,none)
 if small:
  for k,v in toy.items():k.startswith('fabrication.') and leaf(RT+k,v,tsrc_)
 for a in sorted({*C,*actions}):lay('motion',f'motion.clips.{a}.',a,target)
 for a in sorted({*(known['sounds'] if known else []),*sounds}):lay('audio',f'audio.sounds.{a}.',a,target,delivery=L[f'audio.sounds.{a}.kind']['value'])
 for d in('vfx','lighting','ui','level','dialogue'):
  a=lay(d,d+'.',None,target if d=='vfx' else world)
  if d=='lighting' and a and (RT+'lighting.archetype' in X or world=='toy' and gt!='toy'):
   for k,v in D['pick'][d]['arch'][a]['scene'].items():leaf('scene_lookdev.'+k,v,F0+d+'.'+a)
 if target!='toy' and L['style']['value']==toy['style']:warn('look_only','style',f'the toy look alone does not make a toy: size, sound and motion stay {target}; add "reality": "toy" to make one')
 for k in('length','width','height'):v=bf.get('dimensions_m',{}).get(k);k='reference_brief.dimensions_m.'+k;leaf(k,v,'request:'+k if v else none,bool(v))
 for k in('references','functional_anchors','must_have','must_avoid'):leaf('reference_brief.'+k,bf.get(k,[]),'request:reference_brief.'+k if k in bf else none,k in bf)
 ING='ingestion' in D['onto'] and 'geometry.uv_padding_ratio' in L
 if ING: # places for what is worked out at the end
  for k in D['onto']['ingestion']['fields']:
   for p in[k.replace('*',s) for s in slots] if '*' in k else [k]:p in L or leaf(p,None,'ontology:ingestion#derived')
 # ---- the request wins, then everything must fit together
 for path,(v,at) in X.items():
  if path in L:
   m=None if field(D,path) else wrong(v,like(L[path]['value']))
   if m:err(m[0],at[8:],m[1])
   else:leaf(path,v,at,True)
  else:g=[k for k in L if k.startswith(path+'.')];err('unknown_path',at[8:][:200],'is a group, set one field, such as '+g[0] if g else 'no such field in this spec; '+(near(path,L).split(' use one')[0] if difflib.get_close_matches(path[:200].lower(),L,1,.5) else 'fields start with '+', '.join(sorted({k.split('.')[0] for k in L if '.' in k})))+(' (add a new slot under slots or parts first)' if path.startswith('slots.') else ''))
 # ---- the brief against the spec
 z=max(bf.get('dimensions_m',{}).values(),default=None);lo,hi=L[FB+'size_m']['value']
 if z and not lo<=z<=hi:err('scale','reference_brief.dimensions_m',f"the longest side is {z:g} m, but a {target} {kind} is {lo:g} to {hi:g} m; dimensions are in meters, so check the unit"+(', add "reality": "toy" for a toy' if z<lo and target!='toy' else ', or leave out the toy reality' if z>hi and target=='toy' else '')+f', or set {FB}size_m under overrides')
 norm=lambda t:' '.join(t.casefold().split());avoid=bf.get('must_avoid',[]);A_=[norm(t) for t in avoid]
 for k in('must_have','functional_anchors'):
  for i,t in enumerate(bf.get(k,[])):
   if norm(t) in A_:err('conflict',f'reference_brief.{k}[{i}]',f'is also in must_avoid[{A_.index(norm(t))}]; keep one')
 W_=[set(words(t)) for t in avoid]
 for path in sorted(k for k in L if k.startswith(RT) and k.endswith('.traits')) if avoid else []:
  T=L[path]['value'] or [];hit=[t for t in T if any(w and (w<=set(words(t)) or w>=set(words(t))) for w in W_)]
  if hit and path not in X:warn('brief_wins',path,'left out because the brief avoids it: '+', '.join(hit));leaf(path,[t for t in T if t not in hit] or None,'request:reference_brief.must_avoid',True)
 h,m=L[RT+'level.doorway_height_m']['value'],L['gameplay.doorway_min_m']['value'][1]
 if h is not None and h<m and RT+'level.doorway_height_m' not in X:leaf(RT+'level.doorway_height_m',m,L['gameplay.doorway_min_m']['from']) # a game with taller doors gets taller doors
 elif h is not None and h<m:err('conflict',RT+'level.doorway_height_m',f'{h:g} m is lower than the smallest doorway the game allows, gameplay.doorway_min_m ({m:g} m)')
 # ---- lightmap UVs, vertex colors, face names and shadow splits
 if EN:
  V=lambda k:L[k]['value'];at=lambda *K:next((X[k][1][8:] for k in K if k in X),K[0]);bake,uv,std,req='rendering.lightmap.baked','geometry.uv_sets_required','characters.face.standard','characters.face.shapes_required';cas,spl='rendering.shadows.cascades','rendering.shadows.splits'
  if V(bake) and 'TEXCOORD_1' not in V(uv):
   if uv not in X:leaf(uv,V(uv)+['TEXCOORD_1'],L[bake]['from'])
   elif bake in X:err('conflict',at(uv),f'a baked lightmap needs TEXCOORD_1: add it, or set {bake} to false')
   else:leaf(bake,False,L[uv]['from'])
  use=[k for k,on in(('geometry.mask_source (material masks)',V('geometry.mask_channels_required') and V('geometry.mask_source')=='COLOR_0'),('environment.foliage.wind_channels (wind)',V('environment.piece')=='foliage'),('characters.cloth.pin_channel (cloth pins)',V('characters.cloth.required'))) if on]
  if len(use)>1:err('conflict',at('material_mode','geometry.mask_source','geometry.mask_channels_required','environment.piece','characters.cloth.required'),f"COLOR_0 can hold one meaning, but is asked for by {' and '.join(use)}; use material_mode single_asset_orm, put the masks in a texture (geometry.mask_source \"texture\"), or make two assets")
  names_=V(req) or []
  if V(std) and not names_:err('conflict',at(req,std),f'{std} {V(std)} needs its list of names; leave {req} out, or set {std} to null')
  elif V(std)=='arkit_52' and len(names_)<52:err('conflict',at(req,std),f'arkit_52 needs all 52 names, not {len(names_)}; leave {req} out, or set {std} to "simple_17" for a shorter list')
  for k in[k for k in L if k.startswith('characters.face.visemes.') and not set(V(k) or [])<=set(names_)]: # a mouth can only use shapes the face must have
   if k in X:err('conflict',at(k),f'uses shapes that are not in {req}')
   else:leaf(k,None,L[req]['from'])
  for k in('characters.hair.alpha_modes','environment.foliage.alpha_modes'):
   ok=[x for x in V(k) if x in V('geometry.blend_modes_allowed')]
   if k not in X and ok and ok!=V(k):leaf(k,ok,L['geometry.blend_modes_allowed']['from'])
  if spl not in X and V(cas)!=4:leaf(spl,None,L[cas]['from'])
  elif V(spl) and V(cas)!=4:err('conflict',at(spl),f'three splits belong to 4 cascades, not {V(cas)}')
  elif V(spl) and V(spl)!=sorted(set(V(spl))):err('conflict',at(spl),'splits must rise')
 if SYSTEMS<=set(D['onto']) and 'ui.safe_margin_16_9' in L:systems(L,X,leaf,err)
 if 'optimization.tier' in L and 'audio.sample_rate_hz' in L:budgets(L,X,D,leaf,err,warn)
 if 'reference.core_views_min' in L:intake(L,X,leaf,err)
 if ING:refine(L,X,D,slots,z,leaf,err)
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
 out=dict(schema_version='1.0',request=q,warnings=W,slots={});out['animation']={'clips':{}};out['audio']={'sounds':{}};out['reality_alignment']={'audio':{'sounds':{}},'motion':{'clips':{}}}
 grading=grading or ((P or {}).get('project') or {}).get('default_mode') or 'shipping' # named by the caller, else by the project, else shipping
 if grading!='shipping':out['grading_mode']=grading # how strictly to grade, never which numbers to aim for; absent means shipping
 if q.get('creative_override'):out['creative_override']=copy.deepcopy(q['creative_override'])
 if q.get('style_profile'):out['style_profile']=q['style_profile']
 for path,v in L.items():
  *a,z=path.split('.');d=out
  for k in a:d=d.setdefault(k,{})
  d[z]=v
 return out
def is_leaf(x):return isinstance(x,dict) and set(x)=={'value','source','from'} and x['source'] in('explicit','inferred')
def plain(spec):
 """The spec with bare values in place of tagged leaves."""
 f=lambda x:copy.deepcopy(x['value']) if is_leaf(x) else {k:f(v) for k,v in x.items()} if isinstance(x,dict) else x
 return {k:copy.deepcopy(v) if k in('schema_version','request','warnings','grading_mode','creative_override','style_profile') else f(v) for k,v in spec.items()}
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
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('request',help='a JSON file, or - for standard input');p.add_argument('-o',dest='out',help='write the spec here instead of printing it');p.add_argument('--mode',choices=MODES,default=None,help='written into the spec so that the grader is run with the same --mode; targets stay the same and contradictory requests are still refused');o=p.parse_args(a)
 try:
  t=sys.stdin.read() if o.request=='-' else pathlib.Path(o.request).read_text(encoding='utf-8');s=resolve(parse(t),grading=o.mode)
  text=json.dumps(s,sort_keys=True,indent=1)+'\n'
  if o.out:pathlib.Path(o.out).write_text(text)
  else:sys.stdout.write(text)
 except SpecError as e:print(*(f"ERROR {x['code']} {x['path']}: {x['message']}" for x in e.errors),sep='\n',file=sys.stderr);return 2
 except (OSError,UnicodeDecodeError) as e:print(f'ERROR file: {e}',file=sys.stderr);return 2
 at=pathlib.Path('.') if o.request=='-' else pathlib.Path(o.request).parent
 for i,x in enumerate(s['reference_brief']['references']['value']):
  if 'path' in x:
   try:n=(at/x['path']).stat().st_size
   except OSError:n=None
   big=load()['rule']['ontology:reality_alignment#brief']['set']['reference_bytes_warn']
   if n is None or n>big:print(f"WARNING reference_{'missing' if n is None else 'large'} reference_brief.references[{i}].path: "+('no such file next to the request' if n is None else f'over {big//10**6} MB'),file=sys.stderr)
 for x in s['warnings']:print(f"WARNING {x['code']} {x['path']}: {x['message']}",file=sys.stderr)
 return 0
if __name__=='__main__':sys.exit(main(sys.argv[1:]))
