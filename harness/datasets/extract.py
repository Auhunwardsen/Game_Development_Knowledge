"""Turn official docs into checkable examples. Nothing is written by a model: every question is the source's own sentence with the answer's name hidden,
or a question about an exact default value, so each answer can be traced to one place in one version of one source."""
import hashlib,html,json,pathlib,re
import xml.etree.ElementTree as ET
B={'prod':'production-and-design','geo':'geometry-and-asset-modeling','rig':'rigging-and-animation','world':'worlds-and-level-development','mat':'materials-and-rendering','audio':'audio-and-music','play':'gameplay-and-controls','story':'single-player-narrative','ai':'npc-ai-and-behavior','phys':'physics-and-vehicles','net':'multiplayer-and-online','ui':'interfaces-and-accessibility','core':'engine-architecture','perf':'performance-and-platforms','tools':'tools-and-content-pipeline','test':'testing-release-and-operations','ml':'research-and-model-training','apps':'application-toolchains'}
GODOT=[('audio','^Audio|Microphone|Vorbis|MP3|Interactive$'),('perf','Occlu|VisibleOnScreen|MultiMesh|Performance|Profil|WorkerThread|VisibilityNotif|^Thread|Mutex|Semaphore|RenderingDevice$|RDPipeline|^OS$'),('rig','Anim|Skelet|Bone|IK3D|^IK|Tween|Skin|LookAt|SpringBone|Retarget|Tweener|XRBody|XRHand'),('ai','Navig|NavMesh|NavigationMesh|AStar'),('phys','Physic|RigidBody|StaticBody|SoftBody|Joint|Collision|Shape[23]D|Shape$|^Area|Vehicle|Jolt|RayCast|ShapeCast|Kinematic|Broadphase|SpringArm'),
('net','Multiplayer|ENet|WebSocket|WebRTC|WebXR|HTTP|Packet|StreamPeer|UPNP|TLS|^TCP|^UDP|^IP$|DTLS|Crypto|X509|SceneReplic|RPC|Socket|JSONRPC'),('tools','^Editor|Export|Import|GDExt|ScriptEditor|FileSystemDock|GridMapEditor'),('play','^Input|CharacterBody|Timer|Joypad|Touch|Shortcut|OpenXR|^XR|Haptic|Camera2D|PathFollow|RemoteTransform|Marker|Randomn'),
('world','Tile|GridMap|Noise|^World|Parallax|^Path|^Sky|PhysicalSky|ProceduralSky|^Environment|FogVol|^Curve'),('geo','Mesh|CSG|SurfaceTool|Geometry|GLTF|FBX|Triangle|^AABB|^Plane|Polygon2D|^Line2D'),('story','Transl|Locale|Subtitle|RichText|VideoStream'),
('ui','Button|Label|Container|Theme|StyleBox|Font|Text(Edit|Line|Server|Paragraph)|^TextL|^Tree|ItemList|Popup|Dialog|Menu|^Tab|Slider|ScrollBar|^Range|Accessib|Graph(Edit|Node|Element|Frame)|Control$|Panel|SpinBox|Progress|LineEdit|CodeEdit|Window|DisplayServer|ColorPicker|Canvas(Layer|Group)|NinePatch|Separator|TextureRect|Syntax|CodeHigh'),
('mat','Material|Shader|Light|Render|Particle|Textur|Viewport|Camera|Decal|Fog|GI$|GIData|Reflection|Visual|Compositor|Image|Sprite|Canvas|RD|LUT|Gradient|Sky')]
DOCS=[('perf','performance|platform|/thread'),('audio','audio'),('rig','animation'),('phys','physics'),('ai','navigation'),('net','networking'),('ui','ui/|gui|accessib|internationali[sz]ation_right'),('story','i18n|dialog'),('mat','shader|rendering|lighting|particles|3d/(standard|sky|env|fog|decal|global|high|introduction|variable|volum|resolution|mesh_lod|using_multi|visib|occl|spatial)|2d/(2d_light|particle|canvas|custom)'),('world','tilemap|tileset|gridmap|parallax|level|noise'),('geo','3d/(procedural|csg|using_transf)|procedural_geometry|gltf|importing_3d'),('tools','assets_pipeline|editor|export|plugins|troubleshoot|migrat'),('play','inputs|xr|math|first_|kinematic|movement|2d/'),('test','debug|best_practices/(auto|version)|crash|unit')]
BLEND=[('rig','Armature|Bone|Constraint|Action|FCurve|Nla|Pose|Keyframe|Anim|Driver|FModif|ShapeKey|VertexGroup|ops\\.(pose|armature|anim|action|nla|graph|constraint)'),('phys','RigidBody|Cloth|Fluid|SoftBody|Collision|PointCache|Effector|FieldSett|Hair.*Dyn|ops\\.(rigidbody|fluid|ptcache|cloth|dpaint)|DynamicPaint'),('mat','Shader|Material|Light|World|Textur|Composit|EEVEE|Cycles|RenderS|ColorManaged|ImageUser|ViewLayer|Camera|Bake|ops\\.(material|render|image|texture)'),('audio','Sound|Speaker|ops\\.sound'),('world','GeometryNode.*(Distribut|Instance|Noise)|Particle|ops\\.particle'),('geo','Mesh|Curve|Sculpt|Modifier|Geometry|Meta(Ball|Elem)|Lattice|Volume|PointCloud|MultiRes|Grease|Surface|Brush|ops\\.(mesh|curve|sculpt|uv|curves|paint|geometry|transform|lattice)')]
BEVY={'audio':'bevy_audio','rig':'bevy_animation','ui':'bevy_ui|bevy_text|bevy_a11y|bevy_window|bevy_input_focus|bevy_feathers','mat':'bevy_pbr|bevy_render|bevy_core_pipeline|bevy_sprite|bevy_light|bevy_camera|bevy_anti|bevy_post|bevy_shader|bevy_material|bevy_image|bevy_color|bevy_solari','geo':'bevy_mesh|bevy_math|bevy_gizmos','play':'bevy_input|bevy_gilrs|bevy_time|bevy_picking','perf':'bevy_diagnostic|bevy_tasks|bevy_platform','tools':'bevy_gltf|bevy_asset|bevy_scene|bevy_settings','test':'bevy_dev_tools|bevy_log|bevy_remote|bevy_error|bevy_state'}
def first(t,R,d):return next((k for k,p in R if re.search(p,t)),d)
def clean(s):
 s=html.unescape(s or '');s=re.sub(r'\[(?:member|method|signal|constant|enum|param|annotation|theme_item|constructor|operator)\s+([^\]]+)\]',lambda m:m[1].split('.')[-1],s);s=re.sub(r'\[/?(?:b|i|u|code|codeblock|codeblocks|gdscript|csharp|kbd|lb|rb|url)[^\]]*\]','',s);s=re.sub(r'\[([A-Z@]\w+)\]',r'\1',s)
 s=re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',s);s=re.sub(r':[\w:+-]+:`~?([^`<]+?)(?:\s*<[^`]*>)?`',r'\1',s);s=re.sub(r'`([^`<]+?)\s*<[^>]*>`_+',r'\1',s);s=re.sub(r'@(?:var|code|option|command|samp|file|ref|emph|b|i|url|dfn)\{([^}]*)\}',r'\1',s);s=re.sub(r'\{%.*?%\}','',s);s=re.sub(r'\[`([^`\]]+)`\](?:\[[^\]]*\])?',r'\1',s);return re.sub(r'\s+',' ',s.replace('``','').replace('`','').replace('**','')).strip()
def sentences(t):return [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-Z0-9"(])',t) if x.strip()]
def hide(t,name):
 for w in sorted({name,name.split('.')[-1],name.split('.')[0],name.split('::')[-1]},key=len,reverse=True):
  if len(w)>2:t=re.sub(r'(?<!\w)'+re.escape(w)+r'(?:\(\))?(?!\w)','this',t)
 return t
POINTER=re.compile(r'(in this (example|lesson|guide|tutorial|section|article|step)|these examples|the (filter|following) (will|files|example)|edit the following)',re.I) # sentences that only point at something else on the page
def make(src,br,name,text,path,extra='',kind='lookup'):
 S=sentences(clean(text));
 if not S:return None
 q=hide(S[0],name);W=re.findall(r'[A-Za-z]{2,}',q)
 if not (40<=len(q)<=260 and len(W)>=7) or q.count('this')>3 or POINTER.match(q) or re.match(r'(deprecated|see also|see |note:|warning|returns this|for example|internal|todo)',q,re.I) or q.count('<')!=q.count('>') or re.search(r'https?://|\{\{|::$|[|{}<>]{2}|:$|AUTOTITLE|\{%|For more information',q):return None
 return dict(branch=B[br],kind=kind,q=q,answer=name,text=(extra+' '+' '.join(S[1:]))[:320].strip(),source=src,path=path)
def fact(src,br,owner,name,val,typ,path):
 v=str(val).strip()
 if not v or v in ('null','None','""','""""','[]','{}') or len(v)>60:return None
 return dict(branch=B[br],kind='fact',q=f"What is the default value of {owner}.{name} in {dict(godot='Godot',blender='Blender').get(src,src)}?",answer=v,text=f'type {typ}',source=src,path=path)
def godot(R,src='godot'):
 for f in sorted([*R.glob('**/doc_classes/*.xml'),*R.glob('doc/classes/*.xml')]):
  x=ET.parse(f).getroot();n=x.get('name')
  if not n:continue
  b=first(n,GODOT,'core') if src=='godot' else dict(terrain3d='world',limboai='ai')[src];p=f.relative_to(R).as_posix();yield make(src,b,n,(x.findtext('brief_description') or '')+' '+(x.findtext('description') or ''),p,'class inherits '+str(x.get('inherits')))
  for s,t in (('methods','method'),('members','member'),('signals','signal'),('constants','constant'),('theme_items','theme_item'),('annotations','annotation'),('constructors','')):
   for m in x.findall(f'{s}/{t}') if t else []:
    if m.get('deprecated') is not None:continue
    yield make(src,b,f"{n}.{m.get('name')}",(m.findtext('description') if m.find('description') is not None else m.text) or '',p,f"{t} {m.get('type') or ''}".strip())
    if t=='member' and m.get('default') is not None:yield fact(src,b,n,m.get('name'),m.get('default'),m.get('type'),p)
def sections(src,R,g,branch,rst):
 for pat in g:
  for f in sorted(R.glob(pat)):
   p=f.relative_to(R).as_posix();b=branch(p)
   if not b:continue
   t=f.read_text(errors='ignore');title='';H=[]
   if rst:
    L=t.split('\n')
    for i in range(1,len(L)):
     if re.fullmatch(r'([=\-~^"*+#`])\1{2,}\s*',L[i]) and L[i-1].strip() and not L[i-1].startswith((' ','.')) and len(L[i].strip())>=len(L[i-1].strip())-1:H.append((i+1,L[i-1].strip()))
    ends=[h[0]-2 for h in H[1:]]+[len(L)];parts=[(h,'\n'.join(L[a:e])) for (a,h),e in zip(H,ends)]
   else:
    m=re.search(r"^title:\s*'?\"?(.+?)'?\"?\s*$",t,re.M);title=m[1] if m else '';t=re.sub(r'\A---.*?\n---\n','',t,flags=re.S);t=re.sub(r'```.*?```','',t,flags=re.S);q=re.split(r'^#{1,4}\s+(.+?)\s*#*$',t,flags=re.M);parts=([(title,q[0])] if title else [])+list(zip(q[1::2],q[2::2]))
   for h,x in parts:
    P=[z for z in re.split(r'\n\s*\n',x) if z.strip() and not re.match(r'\s*(\.\.|[-*+|>#=:<!{\d]|\s{3,})',z)]
    if P:yield make(src,b,clean((title+': ' if title and h!=title else '')+h)[:120],' '.join(P[:3]),p,'','section')
def rust(R,src='bevy',pat=('crates/*/src/**/*.rs',),br=None):
 for f in sorted(q for p in pat for q in R.glob(p)):
  p=f.relative_to(R).as_posix();c=p.split('/')[1] if src!='bevy-replicon' else f.stem;b=br or next((k for k,v in BEVY.items() if re.match(f'({v})$|({v})_',c)),'core');d=[]
  for l in f.read_text(errors='ignore').split('\n'):
   s=l.strip()
   if s.startswith('///'):d.append(s[3:].strip());continue
   if s.startswith('#['):continue
   m=re.match(r'pub (?:const |async |unsafe )*(struct|enum|trait|fn|type|const)\s+(\w+)',s)
   if m and d:yield make(src,b,f"{c}::{m[2]}",' '.join(d).split('```')[0].split('# Example')[0],p,m[1])
   d=[]
def headers(src,R,pats,br):
 for f in sorted(q for p in pats for q in R.glob(p)):
  d=[];p=f.relative_to(R).as_posix();own=f.stem;blk=False;raw=f.read_text(errors='ignore')
  if src=='cesium-unreal':raw=re.sub(r'\bU(?:PROPERTY|FUNCTION|CLASS|STRUCT|ENUM|INTERFACE)\s*\((?:[^()]|\((?:[^()]|\([^()]*\))*\))*\)','',raw) # Unreal's markup sits between a comment and the thing it describes
  for l in raw.split('\n'):
   s=l.strip()
   if s.startswith('/**') or s.startswith('/*!'):blk=True;d=[]
   if blk or s.startswith('///'):
    z=re.sub(r'^(///<?|/\*\*?!?|\*/?|)\s?','',s);z=z.replace('*/','')
    if not re.match(r'\s*[@\\](param|return|see|ingroup|note|warning|tparam|name|\{|\}|struct|class|par|defgroup|typedef|var)',z):d.append(re.sub(r'[@\\](brief|p|a|c|ref|link|endlink)\s*','',z))
    if '*/' in s:blk=False
    continue
   m=re.match(r'(?:class|struct)\s+(?:\w+_(?:EXPORT|API)\s+)?(\w+)',s)
   if m:own=m[1];nm=own
   else:m=re.search(r'(\w+)\s*(?:\(|=|;|\[)',s);nm=f'{own}::{m[1]}' if m else None
   if d and s:
    if nm and not s.startswith(('#','//','return','if')):yield make(src,br,nm,' '.join(d),p,'declaration '+s[:100])
    d=[]
def gdscript(src,R,g,br):
 for f in sorted(R.glob(g)):
  d=[];p=f.relative_to(R).as_posix()
  for l in f.read_text(errors='ignore').split('\n'):
   s=l.strip()
   if s.startswith('##'):d.append(s[2:].strip());continue
   m=re.match(r'(?:static )?(func|var|signal|const|enum|class_name)\s+(\w+)',s)
   if m and d and not m[2].startswith('_'):yield make(src,br,f"{f.stem}.{m[2]}",' '.join(x for x in d if not x.startswith(('@','p_','['))),p,m[1])
   d=[]
def python(R):
 import ast
 for f in sorted(R.glob('sklearn/**/*.py')):
  p=f.relative_to(R).as_posix()
  if '/tests/' in p or '/externals/' in p:continue
  try:t=ast.parse(f.read_text())
  except SyntaxError:continue
  for n in ast.walk(t):
   if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and not n.name.startswith('_') and ast.get_docstring(n):
    q=ast.get_docstring(n).split('\n\n');yield make('scikit-learn','ml',f"{p[:-3].replace('/','.')}.{n.name}",' '.join(x for x in q[:3] if not re.search(r'^\s*-{3,}',x,re.M)),p)
WHEELS={ # published Python packages: (tree branch by module path, first match wins; None leaves the module out)
 'arcade':[(None,r'/(examples|experimental|future|resources|tests|perf_graph|__)|/gl/enums'),('ui','/gui/|/text|/shape_list'),('audio','/sound|/audio'),('world','/tilemap|/path|/hitbox'),('phys','/physics|/pymunk'),('play','/input|/controller|/joystick|/camera|/window|/view|/application'),('mat','/gl/|/sprite|/texture|/particles|/draw|/color|/types|/shadertoy|/atlas'),('core','')],
 'librosa':[(None,'/(util/exceptions|_cache|_typing|version)'),('audio','')],
 'tcod':[(None,'/(cffi|_internal|libtcodpy|constants|tcod)[^/]*$'),('ai','/path'),('world','/(noise|bsp|map|random|heightmap)'),('audio','/sdl/audio'),('play','/event|/sdl/(joystick|mouse)'),('ui','')],
 'locust':[(None,'/(test|debug|util/deprec|webui)'),('perf','')],
 'pytest':[(None,'/(py|_pytest/(_|compat|deprecated|config/(compat|exc)))'),('test','')],
 'textual':[(None,'/(demo|_tree_sitter|_xterm|drivers|rlock|_[a-z])'),('ui','')],
 'pymunk':[(None,'/(tests|examples|_|vec2d|cp)'),('phys','')],
 'trimesh':[(None,'/(resources|util|viewer|scene/lighting)'),('geo','')],
 'pettingzoo':[(None,'/(test|classic|atari|butterfly|__)'),('ai','')],
 'jira':[(None,'/(jirashell|config|utils)'),('prod','')],
 'python-gitlab':[(None,'/(_backends|cli|const|exceptions)|/v4/cli'),('prod','/objects/(issue|milestone|epic|board|label|project|group|member|event|todo|user|note|award|iteration|invit)'),(None,'')],
 'evennia':[(None,'/(migrations|tests?|game_template|verb_conjugation|idmapper|web|locale|settings|picklefield|contrib/base_systems|contrib/utils)|/__|/test_|/commands/(cmd|default/(tests|unl|sys|adm|bat|build))|evmenu|ansi|/utils/'),('net','/server/|/comms/'),('world','/grid/|/ingame_map|/xyzgrid'),('play','/commands/|/game_systems/|/turnbattle|/objects/'),('story','')],
 'textworld':[(None,'/(tests|version|helpers|gym/)'),('story','')],
 'gymnasium':[(None,'/(tests|envs/mujoco|error|logger|deprecated|__)'),('ml','')],
 'optuna':[(None,'/(logging|tests|testing|integration|_deprecated|_experimental|alembic|_gp|__)'),('ml','')],
 'doit':[(None,'/(cmd_(zsh|tabcompletion)|_tabcompletion|__)'),('tools','')],
 'watchdog':[(None,'/(tests|_watchdog|__)'),('tools','')],
 'ue4-docker':[(None,'/(tests|dockerfiles|__)|Logger|PrettyPrint'),('tools','')],
 'ue4cli':[(None,'/__'),('tools','')],
 'websockets':[(None,'/(legacy|cli|version|__)'),('net','')],
 'aioquic':[(None,'/(h0|__|tls)'),('net','')],
 'py-trees':[(None,'/(demos|programs|tests|version|logging|__)'),('ai','')],
 'networkx':[(None,'/(tests|drawing|readwrite|testing|utils|conftest|__)'),('prod','/dag[.]py'),('ai','/(shortest_paths|traversal|components|matching|coloring|centrality|flow|approximation)')],
 'psutil':[(None,'/(tests|_compat|_ps)'),('perf','')],
 'pyinstrument':[(None,'/(vendor|magic|middleware|__)'),('perf','')],
 'opentelemetry-sdk':[(None,'/(version|environment|__|_configuration|_logs)'),('perf','')],
 'esper':[('core','')],
 'pyglet':[(None,'/(libs|extlibs|experimental|com|lib[.]py|customtypes|info)|headless|cocoa|win32|xlib|wayland|directsound|pulse|xaudio|openal'),('audio','/media/'),('ui','/(gui|text|font)/'),('play','/input/'),('mat','/(image|gl|sprite|shapes|graphics)'),('core','')],
 'mido':[(None,'/(scripts|version|__)'),('audio','')],
 'audiomentations':[(None,'/(version|__)'),('audio','')],
 'music21':[('audio','/(midi/(__init__|realtime|percussion|channels)|scale/|key|tempo|meter/base|dynamics|harmony|roman|interval|instrument|pitch|duration|chord/__init__|voiceLeading|articulations|volume)')],
 'hypothesis':[(None,'/(vendor|internal|extra|_internal|version|__|_hypothesis)'),('test','')],
 'simpy':[(None,'/__'),('prod','')]}
def wheel(src,R):
 """Docstrings of a published Python package. The files are only parsed, never imported or run."""
 import ast
 for f in sorted(R.glob('**/*.py')):
  p=f.relative_to(R).as_posix();b=next((k for k,z in WHEELS[src] if re.search(z,'/'+p)),None)
  if not b or '.dist-info' in p:continue
  try:t=ast.parse(f.read_text(errors='ignore'))
  except SyntaxError:continue
  def visit(n,own):
   for c in n.body:
    if isinstance(c,(ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and not c.name.startswith('_'):
     d=ast.get_docstring(c);nm=f'{own}.{c.name}'
     if d:yield make(src,b,nm,re.sub(r':(?:py:)?\w+:`~?\.?([^`]+)`',lambda m:m[1].split('.')[-1],d.split('\n\n')[0]),p,'class' if isinstance(c,ast.ClassDef) else 'function')
     if isinstance(c,ast.ClassDef):yield from visit(c,nm)
  yield from visit(t,p[:-3].replace('/','.').removesuffix('.__init__'))
def texi(R):
 for f in ('filters.texi','codecs.texi','encoders.texi','formats.texi','muxers.texi','demuxers.texi','protocols.texi','ffmpeg.texi','bitstream_filters.texi','resampler.texi'):
  z=R/'doc'/f
  if not z.exists():continue
  a='apps';sec=item='';buf=[]
  for l in z.read_text(errors='ignore').split('\n')+['@section end']:
   m=re.match(r'@(chapter|section|subsection|item|itemx)\s+(.*)',l)
   if m or re.match(r'@(end|table|example|itemize)',l):
    if buf and (item or sec):yield make('ffmpeg',a,(sec+(' '+item if item else '')).strip(),' '.join(buf),'doc/'+f,'option' if item else 'section')
    buf=[]
    if m:
     v=clean(m[2])
     if m[1]=='chapter':a='audio' if 'Audio' in v else 'apps';sec=item='';
     elif m[1]=='section':sec=v;item=''
     elif m[1]=='subsection':item=''
     else:item=v
    elif l.startswith('@end table'):item=''
   elif l.strip() and not l.startswith('@'):buf.append(l.strip())
  if f=='resampler.texi':a='audio'
def blender(p):
 L=p.read_text().splitlines()
 for l in L[1:]:
  x=json.loads(l);b=first(x['owner'],BLEND,'apps');t=x['text'].rstrip('.')+'.';yield make('blender',b,f"{x['owner']}.{x['name']}",t,x['owner'],f"{x['type']} shown as \"{x['label']}\"")
  if x['default'] is not None and not isinstance(x['default'],list):yield fact('blender',b,x['owner'],x['name'],x['default'],x['type'],x['owner'])
def cards(R):
 """18F method cards: the card's own description and reason, with the method's name hidden."""
 for f in sorted(R.glob('_methods/*.md')):
  h=f.read_text(errors='ignore').split('\n---')[0];g=lambda k:(re.search(r'^'+k+r':\s*(.+)$',h,re.M) or ['',''])[1].strip().strip('"\'')
  if f.name.startswith('_') or not g('title'):continue
  for k in ('what','description','why'):yield make('18f-methods','prod',g('title'),g(k),f.relative_to(R).as_posix(),g('category')+' method, '+g('timeRequired'),'section')
def everything(S):
 S=pathlib.Path(S);gh=lambda p:None if 'codeql-cli' in p or 'query-help' in p else 'prod' if re.search(r'content/(issues|discussions|communities|organizations/(collab|organizing|managing-(org|mem|user|peop)|creat)|education|contributing|get-started/(using-github|writing|learning-about|exploring-p))/|/projects?/|planning-and-tracking|roadmap|milestone',p) and not re.search('credential|ssh|codespace|billing',p) else 'test' if re.search(r'content/(actions|code-security|pull-requests)|releas|depend',p) else 'tools' if re.search(r'content/(repositories|packages|github-cli|codespaces|webhooks|apps|migrations|integrations|desktop|get-started)',p) else None
 yield from godot(S/'godot');yield from godot(S/'terrain3d','terrain3d');yield from sections('godot-docs',S/'godot-docs',['tutorials/**/*.rst','getting_started/**/*.rst'],lambda p:first(p,DOCS,'core'),True)
 yield from blender(S/'blender.jsonl');yield from rust(S/'bevy');yield from headers('jolt',S/'jolt',['Jolt/Physics/**/*.h'],'phys');yield from sections('jolt',S/'jolt',['Docs/*.md'],lambda p:'phys',False)
 yield from headers('recast',S/'recast',['**/*.h'],'ai');yield from sections('recast',S/'recast',['Docs/*.md'],lambda p:'ai',False);yield from headers('behaviortree',S/'btcpp',['include/**/*.h'],'ai');yield from sections('behaviortree',S/'btcpp',['docs/**/*.md'],lambda p:'ai',False)
 yield from headers('yojimbo',S/'yojimbo',['include/*.h'],'net');yield from headers('enet',S/'enet',['include/enet/*.h'],'net');yield from rust(S/'lightyear','lightyear',('crates/**/*.rs','lightyear/**/*.rs'),'net');yield from sections('lightyear',S/'lightyear',['book/src/**/*.md'],lambda p:'net',False);yield from rust(S/'replicon','bevy-replicon',('src/**/*.rs',),'net');yield from gdscript('nakama-godot',S/'nakama','addons/**/*.gd','net')
 yield from godot(S/'limboai','limboai');yield from sections('limboai',S/'limboai',['doc/source/**/*.rst'],lambda p:None if '/classes/' in p else 'ai',True);yield from sections('beehave',S/'beehave',['docs/**/*.md'],lambda p:'ai',False)
 yield from headers('gamenetworkingsockets',S/'gns',['include/steam/*.h'],'net')
 yield from sections('renpy',S/'renpy',['sphinx/source/*.rst'],lambda p:None if re.search('change|incompat|license|credits|translating_renpy',p) else 'story',True);yield from sections('ink',S/'ink',['Documentation/*.md'],lambda p:'story',False);yield from sections('dialogue-manager',S/'dlg',['docs/**/*.md'],lambda p:'story',False)
 yield from sections('gut',S/'gut',['documentation/**/*.md'],lambda p:'test',False);yield from sections('github-docs',S/'ghdocs',['content/**/*.md'],gh,False);yield from python(S/'sklearn');yield from sections('scikit-learn',S/'sklearn',['doc/modules/*.rst'],lambda p:'ml',True)
 yield from sections('terrain3d',S/'terrain3d',['doc/**/*.md'],lambda p:'world',False);yield from texi(S/'ffmpeg');yield from sections('obs',S/'obs',['docs/sphinx/*.rst'],lambda p:'apps',True)
 yield from cards(S/'methods18f');yield from sections('opensource-guide',S/'osguide',['_articles/*.md'],lambda p:None if 'getting-paid' in p else 'test' if 'security' in p else 'ui' if 'accessib' in p else 'prod',False)
 for k in WHEELS:yield from wheel(k,S/k)
 yield from headers('cesium-unreal',S/'cesiumue',['Source/CesiumRuntime/Public/*.h'],'world');yield from sections('cesium-unreal',S/'cesiumue',['Documentation/*.md'],lambda p:'perf' if 'perf' in p else 'apps',False);yield from sections('ue-style-guide',S/'uestyle',['README.md'],lambda p:'tools',False)
def pool(S):
 """All usable examples: exact repeats and questions with two different answers are dropped."""
 D={}
 for x in everything(S):
  if x:D.setdefault(re.sub(r'\W+',' ',x['q'].lower()).strip(),[]).append(x)
 o=[]
 for v in D.values():
  if len({(x['source'],x['answer']) for x in v})==1:
   x=v[0];x['id']=hashlib.sha256('|'.join((x['source'],x['kind'],x['answer'] if x['kind']!='fact' else x['q'],x['q'])).encode()).hexdigest()[:16];o.append(x)
 return o
