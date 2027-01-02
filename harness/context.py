#!/usr/bin/env python3
"""Context learning: find the few concepts and lessons a task needs, instead of loading the whole record.
Usage: context.py "make the character pick up a box" [-n 8]     print the context pack. Add technical words too: "feet skate, foot slide, root motion"
       context.py --learn                                       learn field weights on development tasks, choose on validation, score the sealed test once"""
import collections,hashlib,json,math,pathlib,re,sys
H=pathlib.Path(__file__).resolve().parent;R=H.parent;sys.path.insert(0,str(H));STOP=set('a an the of to in on for and or is it its my i with when that this be are so from as at by not do does how make want need should too game into but'.split())
from approval_state import inactive as inactive_record

def words(s):
 o=[]
 for w in re.findall(r'[a-z0-9]+',s.lower()):
  if w in STOP:continue
  for e in ('ing','ies','es','ed','s','ly'):
   if w.endswith(e) and len(w)-len(e)>=3:w=w[:-len(e)]+('y' if e=='ies' else '');break
  o.append(w[:-1] if len(w)>4 and w[-1]=='e' else w)
 return o
FIELDS=('name','path','concept','test','lesson','fails')
class Index:
 def __init__(s,record=None):
  c=json.loads(pathlib.Path(record or R/'training/suite/concepts.json').read_text(encoding='utf-8'));s.c=c;s.P=json.loads((H/'playbook.json').read_text(encoding='utf-8'))['lessons'];M=json.loads((R/'exams/map.json').read_text(encoding='utf-8'));L=collections.defaultdict(str)
  for l in s.P:
   for k in M.get(l['check'],{}).get('proves',[])+M.get(l['check'],{}).get('partly_tests',[]):L[k]+=f" {l['when']} {l['do']}"
  s.ids=list(c);s.F={};fails={n['id']:n.get('failure_mode','') for n in json.loads((R/'training/suite/tree.json').read_text(encoding='utf-8'))['nodes']} # how the mistake looks, plus the everyday words people use for it
  for f in FIELDS:
   T=[words({'name':i.split('/')[-1].replace('-',' '),'path':' '.join(i.split('/')[1:-1]).replace('-',' '),'concept':c[i]['concept'],'test':c[i]['test'],'lesson':next((v for k,v in L.items() if i.endswith('/'+k)),''),'fails':fails.get(i,'')+' '+c[i].get('said_as','')}[f]) for i in s.ids];D=collections.Counter(w for t in T for w in set(t));a=sum(map(len,T))/len(T) or 1;n=len(T);inv=collections.defaultdict(list)
   for j,t in enumerate(T):
    for w,k in collections.Counter(t).items():inv[w].append((j,math.log(1+(n-D[w]+.5)/(D[w]+.5))*k*2.2/(k+1.2*(.25+.75*len(t)/a))))
   s.F[f]=inv
 def rank(s,q,w,extra=None):return [i for i,_ in s.ranked(q,w,extra)]
 def ranked(s,q,w,extra=None):
  Q=collections.Counter(words(q))
  for t,k in (extra or {}).items():
   if t in Q:
    for u,v in k.items():Q[u]+=v
  o=collections.defaultdict(float)
  for f in FIELDS:
   if w[f]:
    for t,k in Q.items():
     for j,v in s.F[f].get(t,()):o[j]+=w[f]*k*v
  return [(s.ids[j],o[j]) for j in sorted(o,key=lambda j:(-o[j],s.ids[j]))]
class Everyday:
 """Everyday wording: requests already used in earlier tests, stored with their concepts, and a small list of everyday words with the technical words they stand for."""
 def __init__(s,x,d,skip=()):
  s.x,s.d=x,d;s.P=[(s.key(q),[i for i in x.ids if any(i.endswith('/'+g) for g in G)]) for q,G in d['phrases'] if q not in skip];s.df=collections.Counter(k for K,_ in s.P for k in K);s.W=collections.defaultdict(set)
  s.said=collections.defaultdict(set)
  for i in x.ids:
   for v in words(x.c[i].get('said_as','')):s.said[v[:5] if len(v)>5 else v].add(i)
  for a,b in d['words'].items():
   for w in words(a):s.W[w]|=set(words(b))
 def key(s,q):return frozenset((re.sub(r'(er|ly|ed|en|e)$','',w) if len(w)>5 else w)[:5] for w in (re.sub(r'(.)\1$',r'\1',v) for v in words(q)))
 def rank(s,q,w):
  o=collections.defaultdict(float);Q=collections.Counter(words(q));T={u for t in Q for u in s.W.get(t,())};x=s.x;I=lambda k:math.log(1+len(s.P)/(1+s.df[k]))
  for f in FIELDS:
   for t,k in Q.items():
    for j,v in x.F[f].get(t,()):o[x.ids[j]]+=w[f]*k*v
  for f in ('name','path','concept'):
   for t in T:
    for j,v in x.F[f].get(t,()):o[x.ids[j]]+=s.d['strength']['words']*v
  K=s.key(q);n=sum(I(k)**2 for k in K)
  for P,G in s.P:
   c=sum(I(k)**2 for k in K&P)
   if c:
    for i in G:o[i]+=s.d['strength']['phrases']*c/math.sqrt(n*sum(I(k)**2 for k in P))
  k=s.d['strength'].get('keep',0);first=x.rank(q,w)[:k];new=[i for i in sorted(o,key=lambda i:(-o[i],i)) if i not in first];r=sorted(new[:8-k]+first,key=lambda i:(-o[i],i))+new[8-k:];near=s.d['strength'].get('near',0) # the best plain matches always stay in the first eight, and those eight are in order of score
  if near:
   m=collections.Counter(i for b in {v[:5] if len(v)>5 else v for v in words(q)} for i in s.said.get(b,()));m=sorted((i for i in m if m[i]>=near and i not in r[:8]),key=lambda i:(-m[i],i))[:1];r=r[:8-len(m)]+m+[i for i in r[8-len(m):] if i not in m] # a skill whose everyday words share that many word beginnings takes the last of the eight places
  return r
def everyday(x):
 p=H/'phrases.json';d=json.loads(p.read_text(encoding='utf-8')) if p.exists() else {};return Everyday(x,d) if d.get('adopted') else None
def weights():p=H/'retrieval.json';return {**{f:1. for f in FIELDS},**(json.loads(p.read_text(encoding='utf-8'))['weights'] if p.exists() else {})}
def ref_words(text):
 return words(re.sub(r'(?<=[a-z0-9])(?=[A-Z])|[_.:/<>()]',' ',text))

class ReferenceIndex:
 """Same field weights as interactive retrieval, indexed once for bulk checks."""
 def __init__(self):
  self.rows=[]
  self.names=collections.defaultdict(list)
  self.postings=collections.defaultdict(list)
  for file in sorted((H/'datasets/items').glob('*.jsonl')):
   with file.open(encoding='utf8') as stream:
    for line in stream:
     self.rows.append(dict(json.loads(line),branch=file.stem))
  for row in self.rows:
   name=row['q'] if row['kind']=='fact' else row['answer']
   if name.strip():
    self.names[('ref:'+str(row['id'])).casefold()].append(row)
    self.names[name.casefold().strip()].append(row)
    self.names[(row['path']+' '+name).casefold().strip()].append(row)
  if not self.rows or not (H/'reference_finder.json').exists():return
  r=json.loads((H/'reference_finder.json').read_text(encoding='utf8'))
  s=r['settings'] if r['adopted'] else dict(w=dict(name=1.,owner=1.,text=1.),k1=1.2,b=.75)
  for f,g in (('name',lambda x:x['answer'] if x['kind']!='fact' else x['q'].split(' of ')[-1]),
              ('owner',lambda x:x['path']),('text',lambda x:x['text']+' '+(x['q'] if x['kind']!='fact' else ''))):
   docs=[ref_words(g(x)) for x in self.rows]
   df=collections.Counter(w for t in docs for w in set(t))
   avg=sum(map(len,docs))/len(docs) or 1
   for i,t in enumerate(docs):
    for w,k in collections.Counter(t).items():
     score=s['w'][f]*math.log(1+(len(docs)-df[w]+.5)/(df[w]+.5))*k*(s['k1']+1)/(k+s['k1']*(1-s['b']+s['b']*len(t)/avg))
     self.postings[w].append((i,score))

 def rank(self,q,n=8):
  import heapq
  exact=self.names.get(q.casefold().strip(),[])
  if len(exact)>=n:return exact[:n]
  scores=collections.defaultdict(float)
  for term in sorted(set(ref_words(q))):
   for i,v in self.postings.get(term,()):scores[i]+=v
  best=heapq.nsmallest(n,scores,key=lambda i:(-scores[i],self.rows[i]['id']))
  return (exact+[self.rows[i] for i in best if scores[i]>0 and self.rows[i] not in exact])[:n]

def choices(query,nodes,refs):
 """All exact homonyms remain addressable even when the ranked list is short."""
 needle=query.strip().casefold()
 matches=[k for k,node in nodes.items() if node['title'].casefold()==needle]
 items=refs.names.get(needle,[]) if refs else []
 out={k:nodes.get(nodes[k].get('parent'),{}).get('title','') for k in matches} if len(matches)>1 else {}
 if len(items)>1:out.update({'ref:'+str(r['id']):r['path'] for r in items})
 return out

def references(q,n=4):
 return ReferenceIndex().rank(q,n) if n else []

BASICS={'geometry-and-asset-modeling':['model'],'rigging-and-animation':['animate'],'materials-and-rendering':['look'],'audio-and-music':['audio'],
 'worlds-and-level-development':['world'],'single-player-narrative':['world'],'interfaces-and-accessibility':['ship'],'tools-and-content-pipeline':['ship'],'physics-and-vehicles':['props'],
 'skeletal-rigging':['rig'],'nonhuman-movement':['creatures','animate'],'creature-anatomy':['creatures','model'],'cloth-and-hair-secondary-motion':['loose-parts'],'secondary-motion':['loose-parts'],
 'soft-simulation':['loose-parts'],'camera-controls':['camera'],'camera-input':['camera'],'framing':['camera'],'motion-comfort':['camera'],'locomotion-and-traversal':['human-motion','animate'],'everyday-human-motion':['human-motion','animate'],'cinematic-stunts':['human-motion','animate'],
 'expressive-emotes':['human-motion','animate'],'object-manipulation':['human-motion','props'],'fictional-fighting-choreography':['human-motion','weapons'],'fictional-game-combat-animation':['weapons','human-motion'],
 'fictional-weapons-equipment':['weapons','props']}
def basics(skill):
 """Short Creator Studio cards for a skill; the deepest matching part of its path decides."""
 return next((BASICS[p] for p in reversed(skill.split('/')) if p in BASICS),[])

TRIGGERS=[(cards,set(words(w))) for cards,w in (
 (['body'],'anatomy muscle tissue finger thumb palm knuckle wrist elbow forearm shoulder knee'),
 (['abilities'],'magic spell fireball cast casting wizard mage summon ability power transform transformation shapeshift shapeshifter shapeshifting morph'),
 (['weapons','human-motion'],'weapon sword blade axe hammer mace club spear lance staff dagger knife whip flail bow archer arrow crossbow gun rifle pistol shield slash stab parry'),
 (['creatures'],'creature monster beast animal wolf dog cat horse bear dragon bird wing tail snake serpent fish spider insect quadruped paw golem giant robot mech machine'),
 (['loose-parts'],'chain rope strap cloth cape cloak scarf skirt hair braid fur ponytail bell pendulum tassel'),
 (['camera'],'camera shake zoom framing'),
 (['real-world'],'heavy mass material metal steel iron bronze stone rock wood wooden glass ice leather impact collide shatter realistic realism physics'),
 (['human-motion'],'human person people man woman men women boy girl kid child villager soldier'))]
NOT_MOTION=set(words('sound audio sfx model mesh sculpt texture material shader paint sprite palette icon ui menu level light rig export'))
def first_cards(q,paths):
 """Up to three card names for a request. Words that name a weapon, creature, power, loose part or camera put their own card first, unless the request is about another craft."""
 w=set(words(q))|({'morph'} if re.search(r'\b(turn|chang)\w* into\b',q.lower()) else set())|({'finger'} if re.search(r'\bhands?\b',q.lower()) else set());named=[c for cards,hit in TRIGGERS if w&hit and (cards in (['body'],['real-world']) or not w&NOT_MOTION) for c in cards]
 return list(dict.fromkeys(named+[p.rsplit('/',1)[1][:-3] for p in paths if p.startswith('skills/creator-studio/')]))[:3]

SHEETS=[(sheet,set(words(w))) for sheet,w in (
 ('control','ik fk kinematic fbik pole rig rigging armature skeleton skeletal'),
 ('motion-source','mocap keyframe ragdoll ragdolls'),
 ('runtime-blending','retarget retargeting blendspace montage'),
 ('skinning','skinning skinned lbs dqs'),
 ('cleanup','mixamo rigify autorig autorigged'))]
SHEET_PHRASES=(('motion-source',r'motion captur|active ragdoll|physical animation'),('runtime-blending',r'motion match|(motion|pose) warp|(animation|upper body|lower body) (layer|mask)|layered blend|bone mask|blend\w* (between )?(clips|animations)'),
 ('skinning',r'skin weight|(rig|bone|joint)\w* weight|weight paint|linear blend|dual quat|candy.?wrapper|corrective shape|twist bone'),('control',r'\bbones\b|control rig|foot (lock|plant)|feet (planted|lock)|inverse kinematic|forward kinematic'),
 ('cleanup',r'(import\w*|download\w*|generated|auto\w*|clean\w*)[ -](\w+ )?(rig|skeleton)|clean up\b.*\b(rig|skeleton|weights)'))
def rig_sheets(q):
 """Skeletal-rigging sheets a request needs, most specific first; empty when it is not about a skeleton."""
 w=set(words(q));low=q.lower()
 found=[s for s,p in SHEET_PHRASES if re.search(p,low)]+[s for s,hit in SHEETS if w&hit]
 return list(dict.fromkeys(found))[:3]
def rig_line(q):
 sheets=rig_sheets(q)
 return [f"Skeleton: skills/skeletal-rigging/SKILL.md, then references/{{{','.join(sheets)}}}.md. Check a .glb with tools/inspect_rig.py."] if sheets else []

G='game-dev/geometry-and-asset-modeling/';A='game-dev/rigging-and-animation/'
CLOTHING,CLOTH,SWAY=G+'character-and-creature-geometry/clothing','game-dev/physics-and-vehicles/soft-simulation/cloth',A+'motion-systems/cloth-and-hair-secondary-motion'
SKIN,TWIST=A+'skeletal-rigging/skin-weights',A+'skeletal-rigging/skin-weights/twist-volume-preservation'
HOLD=[A+'everyday-human-motion/grasp',G+'interactive-props/hinges-and-grips',A+'everyday-human-motion/object-manipulation',G+'interactive-props/attachment-points']
WORN,HANGS,SWINGS,HANDS,HOLDS,ELSEWHERE=(set(words(w)) for w in (
 'clothes clothing garment garments outfit costume skirt dress gown shirt tshirt sweatshirt sweater hoodie jacket coat tunic robe trousers pants sleeve sleeves collar hem glove gloves cape cloak scarf kilt',
 'cape cloak scarf','swing swings swaying sway flutter flap blow billow simulate simulation sim wind jiggle settle','hand hands glove gloves wrist wrists finger fingers thumb palm knuckle','grip grips grasp hold holds holding wield',
 'sound audio sfx music foley icon ui menu card cards deck tire tires tyre tyres wheel wheels road car vehicle traction shop store inventory'))
THROUGH=r'\bclipp(ing|s|ed)\b|\b(pok|stick|go|pass|cut|slic)\w* (right |straight )?through\b|\bsink\w* (in|into|through)\b|\bclips? (into|through)\b'
FEET=r'\b(feet|foot|boots?|shoes?|hoof|hooves|paws?)\b'
LANDS=r'\b(jump|jumps|jumping|leap\w*|land|lands|landing)\b';HEAVY=r'\b(weight|weighty|heavier|heavy(?= *($|[.,;!]|on|at|when|and|enough)\b|$)|floaty|floats?|light|impact|stiff|momentum|real|natural)\b'
NOT_BODY=r'\b(audio|sound|speaker|volume|loud\w*|music|camera|near|far|plane|text|font|label|button|menu|ui|wall ?run|buffer\w*|coyote|landing page|land (mass|scape)|bullets?|projectiles?)\b'
STUNT,FIGHT,CONTACT=A+'cinematic-stunts',A+'fictional-game-combat-animation/attack-obeys-the-body',A+'motion-systems/contact-detection'
def body_subjects(low):
 """Lessons for a body that goes through something, or a jump without weight. Word ranking gave text width for "fix clipping" and input timing for a landing."""
 if re.search(NOT_BODY,low):return []
 if re.search(THROUGH,low):return [CONTACT,A+'skeletal-rigging/fk-and-ik',FIGHT] if re.search(FEET,low) else [FIGHT,CLOTHING,SKIN]
 return [STUNT,STUNT+'/recovery',FIGHT] if re.search(LANDS,low) and re.search(HEAVY,low) else []
def subjects(q):
 """Skills a request about clothes or hands always needs, most useful first. Word ranking alone returned climbing and boats for a skirt, and nothing for a sweatshirt."""
 low=re.sub(r'clear ?coat\w*|\b(top|under|base|paint) ?coat\w*|\bhand[- ]?(paint|drawn|made|craft|written|key|anim|tun|held)\w*|\b(on the other|second|left|right)[- ]hand side|\bdress(es|ing)? (the |a )?(set|level|scene|room)\w*',' ',q.lower());w=set(words(low))
 if w&ELSEWHERE:return []
 found=[]
 if w&HANDS and w&HOLDS:found+=HOLD[:3]
 elif w&HANDS:found+=[G+'character-and-creature-geometry/anatomical-proportions',TWIST]
 if w&WORN:found+=[SWAY,CLOTH,CLOTHING] if w&SWINGS or w&HANGS else [CLOTHING,SKIN,SWAY]
 return list(dict.fromkeys(found or body_subjects(low)))[:4]
def subject_role(q):
 """The studio role for such a request: holding and swinging are animation, shape and fit are technical art."""
 found=subjects(q);return None if not found else 'animation' if found[0] in (HOLD[0],SWAY,STUNT,FIGHT,CONTACT) else 'technical-art'

CONTRACTS=[(sheet,set(words(w))) for sheet,w in (
 ('hd2d','sprite sprites hd2d pixel tilemap tileset billboard'),
 ('effects','vfx particle particles effect effects explosion'),
 ('sound','sound sounds audio sfx music footstep footsteps loudness'),
 ('physics','collision collider hitbox hurtbox ragdoll navmesh navigation cloth cape skirt clothes clothing outfit'),
 ('materials','material materials texture textures roughness albedo'),
 ('motion','animation animations animate clip clips walk run idle transition transitions locomotion swing'),
 ('inspection','model models mesh prop props character creature clothes clothing outfit'),
 ('later','multiplayer netcode replication certification localization localisation translation dialogue subtitle subtitles accessibility cutscene cinematic streaming pso'),
 ('later-genres','fighting shooter fps mmo racing platformer metroidvania roguelike rts strategy stealth horror puzzle vr'))]
def contract_line(q):
 """Handoff sheets a request needs, two at most; the parked ones only when the request names their area."""
 w=set(words(q))|({'hd2d'} if re.search(r'\bhd.?2d\b',q.lower()) else set());found=[s for s,hit in CONTRACTS if w&hit][:2]
 return [f"Handoff: gamedev-contracts {{{','.join(found)}}}"+(' (parked, partly unconfirmed: read one heading)' if any(s.startswith('later') for s in found) else '')] if found else []

def dossiers(skill):
 branch=skill.split('/')[1]
 module,guide='game-development-systems','integration'
 if branch=='rigging-and-animation':module,guide='human-animation','movement'
 elif branch in ('application-toolchains','tools-and-content-pipeline','testing-release-and-operations'):
  module,guide='game-creation-toolchain','workflows'
 elif branch in ('geometry-and-asset-modeling','audio-and-music'):
  module,guide='multimodal-modeling','mechanics'
 if skill=='game-dev/rigging-and-animation/skeletal-rigging/fk-and-ik':guide='pull-push-ik'
 paths=[f'skills/{module}/SKILL.md',f'skills/{module}/references/{guide}.md']
 paths+=[f'skills/creator-studio/references/{card}.md' for card in basics(skill)]
 for slug in skill.split('/')[2:]:
  if (R/'docs/domains'/f'{slug}.md').is_file():paths.append(f'docs/domains/{slug}.md')
 return paths

def lessons(book,q):
 terms=set(words(q))
 scored=sorted(((len(terms & set(words(l['when']+' '+l['do']))),l) for l in book
                if l.get('status') in ('adopted','candidate')),key=lambda z:-z[0])
 return [(m,l) for m,l in scored if m>=2 and m>=.6*scored[0][0]]

def profile_terms(name):
 if not re.fullmatch(r'[A-Za-z0-9_-]+',name):raise ValueError('invalid profile')
 path=H/'profiles'/(name+'.json')
 if not path.is_file():raise ValueError('unknown profile '+name)
 data=json.loads(path.read_text(encoding='utf8'))
 if data.get('id')!=name:raise ValueError('profile ID mismatch')
 fields={**data,**data.get('project',{})}
 return ' '.join(str(item) for key in ('engine','genre','pipeline','style','styles','combat','description')
                 for val in [fields.get(key,[])] for item in (val if isinstance(val,list) else [val]))

def project_context(directory):
 root=pathlib.Path(directory)
 if not root.is_dir():raise ValueError('invalid project directory')
 lines=['## Project context (local data only)']
 style=root/'STYLE_GUIDE.md'
 if style.is_file():
  skip=False
  for line in style.read_text(encoding='utf-8-sig').splitlines():
   inactive=bool(re.search(r'\b(rejected|stale)\b',line,re.I))
   if line.startswith('#'):skip=inactive
   if line.strip() and not skip and not inactive:lines.append(line)
 for file in ('approvals.json','visual_approval.json','ArtSource/Staging/jobs.json'):
  path=root/file
  if not path.is_file():continue
  data=json.loads(path.read_text(encoding='utf-8-sig'))
  if isinstance(data,dict):data=data.get('approvals',data.get('jobs',[data]))
  for entry in data:
   if not isinstance(entry,dict) or inactive_record(entry):continue
   if file.endswith('jobs.json') and entry.get('status')!='approved':continue
   if 'prompt' in entry and entry.get('status')!='approved':continue
   lines.append(json.dumps({k:entry[k] for k in ('id','status','stage','approved','asset_hash','reviewer','prompt') if k in entry},ensure_ascii=False))
 return lines

PLAIN=((r'\b(health|stamina|mana|boss)[- ]?bars?\b','game-dev/interfaces-and-accessibility/ui-ux-accessibility/hud'), # "bar" alone is a word from music
 (r'\b(enem(y|ies)|monsters?|zombies?|npcs?|guards?)\b.*\b(chas(e|es|ing)|follow(s|ing)?|hunt(s|ing)?)\b','game-dev/npc-ai-and-behavior/npc-ai-navigation/navigation-meshes'))
def plain_words(q):return [k for rx,k in PLAIN if re.search(rx,q.lower())]
def select(ranker,query,settings,nodes,profile=None,n=8):
 """Preserve exact title lookups and reserve one slot for the requested engine."""
 terms=profile_terms(profile) if profile else ''
 ranked=ranker.rank(' '.join([query]*3+[terms]) if terms else query,settings)
 indexed=set(getattr(ranker,'x',ranker).ids)
 needle=query.strip().casefold()
 exact=[]
 for key,node in nodes.items():
  if key not in indexed:continue
  if needle==key.casefold():exact.insert(0,key);continue
  if not node.get('parent'):continue
  parent=nodes.get(node['parent'],{}).get('title','')
  if needle in (node['title'].casefold(),(parent+' '+node['title']).casefold()):exact.append(key)
 sure=list(dict.fromkeys(exact+[k for k in subjects(query)+plain_words(query) if k in indexed]))
 result=list(dict.fromkeys(sure+ranked))[:min(n,len(sure)+2) if len(sure)>len(exact) else n] # the word match is weak here, so only two of its guesses
 if profile and n>1:
  engine=json.loads((H/'profiles'/(profile+'.json')).read_text(encoding='utf8')).get('project',{}).get('engine','')
  if engine:
   tag=engine.split()[0].lower()
   tag='unreal' if tag=='ue' else tag
   if not any('/'+tag in k for k in result):
    match=next((k for k in ranked if '/'+tag in k),None)
    if match:result=result[:n-1]+[match]
 return result

def catalog():
 """List entry points relative to the hub without loading skill contents."""
 lines=['## Agent routing','agents/ROUTING.md']
 for heading,pattern in (('Role guides','agents/roles/*.md'),('Specialists','agents/specialists/*.md'),
                         ('Agent definitions','.claude/agents/*.md'),('Skill packages','skills/*/SKILL.md'),
                         ('Combined package entry point','skills-combined/SKILL.md')):
  lines.append('## '+heading)
  lines.extend(p.relative_to(R).as_posix() for p in sorted(R.glob(pattern)) if p.name!='ROLE_TEMPLATE.md')
 spec=json.loads((H/'studio.json').read_text(encoding='utf8'))
 lines.append('## Studio roles (choose one or two per task)')
 lines.extend(name+' — '+rule for name,rule in spec['roles'].items())
 return '\n'.join(lines)

LIMIT=6999 # characters of one briefing
def fit(text,limit=LIMIT):
 """Shorten a briefing that is too long: first the excerpts of outside references (name and source stay), then unproven hints, then the names of less likely skills. Rules, tests, cards and project lines are never cut, and a briefing that is still too long says so."""
 def excerpts(s):
  head,mark,tail=s.partition('## Official references');return head+mark+re.sub(r'(?m)^(- .{3,}?): .*( \[[^\]\n]+\])$',r'\1\2',tail)
 for cut in (excerpts,lambda s:re.sub(r'## Hints, not proven yet\n(- .*\n)*\n?','',s),lambda s:re.sub(r'Less likely, open one with [^\n]*\n(- .*\n)*','',s)):
  if len(text)<=limit:return text
  text=cut(text)
 return text if len(text)<=limit else text+f'\nThis briefing is {len(text)} characters, over the limit of {limit}: split the task, or name fewer subjects.'

def pack(q,n=8,refs=4,profile=None,project_dir=None,deep=False,roles=None,retrieval=None):
 import studio,rigging
 link=studio.linked(project_dir) if project_dir else None
 if roles is not None:
  if not link:raise ValueError('--roles requires an attached game via --project-dir')
  link=studio.validate(dict(link,roles=roles))
 if link:
  if profile and link.get('profile') and profile!=link['profile']:raise ValueError('conflicting game profile')
  profile=profile or link.get('profile')
 title=q;header=[]
 if profile:
  terms=profile_terms(profile)
  header=['## Active Profile',profile+' '+terms,'']
  q=' '.join([q]*3+[terms])
 header+=studio.applicable(link,title)
 procedural=rigging.applies(title)
 if procedural:header+=rigging.instructions(link,project_dir)
 if link:q+=' '+('unreal' if link['engine']=='ue5' else link['engine'])+' '+link['style']+' '+link['genre']
 import tool_registry
 header+=tool_registry.section(q,deep)
 if project_dir:header+=project_context(project_dir)+['']
 sys.path.insert(0,str(R/'tools'));import concepts # same tree layout as tools/concepts.py --brief
 x=Index();tree=json.loads((R/'training/suite/tree.json').read_text(encoding='utf8'))
 nodes={node['id']:node for node in tree['nodes']}
 ids=select(everyday(x) or x,title,weights(),nodes,profile,n)
 if procedural:
  ids=list(dict.fromkeys([rigging.SKILL,rigging.CONTACT,rigging.TWIST]+ids))[:n]
 if retrieval is not None:
  # Generic request verbs alone must not turn a missing skill into a match.
  subject=re.sub(r'(?i)\b(please|build|make|create|add|implement|help|test|fix|my|our|game|feature|system|using|with|this|can|you|me)\b',' ',title)
  retrieval['matches']=ids.copy() if subjects(title) or x.rank(subject,weights()) else ([title] if title in x.c else []) # the audit starts from the lessons that are shown
  if procedural:retrieval['matches']=ids.copy()
 if link and not profile and n>1:
  tag='unreal' if link['engine']=='ue5' else link['engine']
  match=next((key for key in x.rank(q,weights()) if '/'+tag in key),None)
  if match and match not in ids:ids=ids[:n-1]+[match]
 index=ReferenceIndex() if refs else None
 menu=choices(title,nodes,index)
 if menu:header+=['## Shared title — use an exact ID as the next query',*[f'- {key} ({label})' for key,label in menu.items()],'']
 sources=index.rank(title if title.strip().casefold() in index.names else q,refs) if index else []
 L=lessons(x.P,q)
 guides={i:list(dict.fromkeys(dossiers(i)+x.c[i].get('dossiers',[]))) for i in ids}
 paths=list(dict.fromkeys(path for i in ids for path in guides[i]))
 header+=rig_line(title)
 header+=['Check scale, gravity, collision, timing, readability and cost in play: docs/PRACTICE.md','']
 cards=first_cards(q,paths)
 header+=['## Detailed guides',*([f"Basics first: skills/creator-studio/references/{{{','.join(cards)}}}.md"] if cards else []),*contract_line(title),*[p for p in paths if deep or p.endswith('/SKILL.md')],'']
 import research_sheet # facts, known faults and checks gathered for earlier work
 found=research_sheet.find(title)[:3]
 if found:header[-1:]=[f"Research: research/sheets/{{{','.join(found)}}}.json",'']
 import game_terms # the list of game dev terms: only the few that fit
 header+=[*game_terms.lines(title,covered=[nodes[i]['title'] for i in ids[:4] if i in nodes and x.c[i].get('status')=='verified']),'']
 if deep:
  for i in ids:header.append(i+' -> '+', '.join(guides[i]))
 o=[f'# Context for: {title}','',*header]
 for st,ti in (('adopted','Rules proven on held-out tests'),('candidate','Hints, not proven yet')):
  k=[l for m,l in L if m and l['status']==st][:4]
  if k:o+=[f'## {ti}',*[f"- {l['do']} ({l['came_from']})" for l in k],'']
 whole=ids if deep else ids[:4];rest=ids[len(whole):] # the first four hold the right skill for 136 of 150 stored requests, all eight for 145, so the others keep their names
 o+=['## Concepts',*concepts.outline(tree,x.c,whole),*(['Less likely, open one with `tools/concepts.py --brief "its name"`:',*(f'- {i}' for i in rest)] if rest else []),'',*(['## Official references (check the version you use)'] if sources else []),*[(f"- {r['q']} {r['answer']}" if r['kind']=='fact' else f"- {r['answer']}: {r['q']} {r['text'][:160 if deep else 115]}")+f" [{r['source']}: {r['path']}]" for r in sources],'','A separate grader decides. Do not grade your own work as passed. Unsure of a draft concept? Test it.']
 return '\n'.join(o) if deep else fit('\n'.join(o))
def score(x,T,w,n=8):return [int(any(i.endswith('/'+g) for i in x.rank(q,w)[:n] for g in G)) for q,G in T]
def split(q):return ('dev','dev','val','test')[int(hashlib.sha256(q.encode()).hexdigest(),16)%4]
def learn(output=None):
 import gate,itertools
 x=Index();A=json.loads((H/'retrieval_tasks.json').read_text(encoding='utf-8'));bad=[g for _,G in A for g in G if sum(i.endswith('/'+g) for i in x.ids)!=1]
 if bad:raise SystemExit(f'unknown or unclear skills: {bad}')
 S={k:[t for t in A if split(t[0])==k] for k in ('dev','val','test')};flat={f:1. for f in FIELDS};C=[flat];W=dict(flat)
 mr=lambda T,w:sum(1/(1+next((k for k,i in enumerate(x.rank(q,w)) if any(i.endswith('/'+g) for g in G)),999)) for q,G in T)/len(T)
 for _ in range(3): # coordinate search on development tasks only
  for f in FIELDS:W=max((dict(W,**{f:v}) for v in (0,.25,.5,1,1.5,2,3)),key=lambda w:(sum(score(x,S['dev'],w)),mr(S['dev'],w)));C.append(W)
 best=max(C,key=lambda w:(sum(score(x,S['val'],w)),mr(S['val'],w)))
 def old(q): # the previous way: concepts containing every word of the request
  z=q.lower().split();return [i for i in x.ids if all(k in i.replace('-',' ') for k in z)][:8]
 T=S['test'];new=score(x,T,best);base=score(x,T,flat);prev=[int(any(i.endswith('/'+g) for i in old(q) for g in G)) for q,G in T];r=dict(tasks_sha256=hashlib.sha256((H/'retrieval_tasks.json').read_text(encoding='utf8').encode()).hexdigest(),tasks={k:len(v) for k,v in S.items()},weights=best,validation=dict(learned=sum(score(x,S['val'],best)),equal_weights=sum(score(x,S['val'],flat)),of=len(S['val'])),sealed_test=dict(learned=sum(new),equal_weights=sum(base),previous_word_match=sum(prev),of=len(T)),learned_vs_previous=gate.better(prev,new),learned_vs_equal=gate.better(base,new))
 ok=r['learned_vs_equal']['fixed']>=r['learned_vs_equal']['broke'] and r['learned_vs_equal']['p']<.05;r['learned_weights_adopted']=ok
 if not ok:r['weights']=flat
 r['misses']=[q for (q,_),v in zip(T,new if ok else base) if not v];(output or H/'retrieval.json').write_text(json.dumps(r,indent=1)+'\n');print(json.dumps(r,indent=1))
if __name__=='__main__':
 import argparse
 for _stream in (sys.stdout,sys.stderr):
  try:_stream.reconfigure(encoding='utf-8',errors='replace')
  except (AttributeError,ValueError):pass # a StringIO in tests, or a stream without reconfiguration
 parser=argparse.ArgumentParser()
 mode=parser.add_mutually_exclusive_group(required=True)
 mode.add_argument('task',nargs='?')
 mode.add_argument('--catalog',action='store_true',help='list agent, role and skill paths relative to the hub')
 parser.add_argument('--roles',nargs='+',help='override attached roles for this task only')
 mode.add_argument('--learn',action='store_true')
 parser.add_argument('-n',type=int,default=8)
 parser.add_argument('--output',type=pathlib.Path,help='write an isolated learning report')
 parser.add_argument('--deep',action='store_true')
 parser.add_argument('--profile')
 parser.add_argument('--project-dir')
 args=parser.parse_args()
 if args.roles and not args.task:parser.error('--roles requires a task')
 if args.catalog:print(catalog())
 elif args.learn:learn(args.output)
 else:
  try:print(pack(args.task,args.n,profile=args.profile,project_dir=args.project_dir,deep=args.deep,roles=args.roles))
  except (OSError,ValueError) as exc:parser.error(str(exc))
