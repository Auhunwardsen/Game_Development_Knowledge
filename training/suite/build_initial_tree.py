"""Generate the initial taxonomy only; never overwrite a maintained tree."""
import json, pathlib, re
R=pathlib.Path(__file__).resolve().parents[2]
OUT=R/'training/suite/tree.json'
if OUT.exists(): raise SystemExit('Existing tree: expand it incrementally instead.')
# Main | branch | distinct competencies. Stable IDs derive from the initial hierarchy.
SPEC="""Production and design|Concept and research|genre analysis; player personas; design pillars; feasibility prototypes; scope and risk; original art direction
Production and design|Production management|roadmaps; task dependencies; milestone gates; budgeting; localization planning; change control
Production and design|Player experience design|core loops; progression loops; game feel; onboarding; difficulty curves; replayability
Geometry and asset modeling|Direct 3D modeling|blockout; hard-surface topology; organic sculpting; retopology; UV unwrapping; baking; modular design; scale and pivots
Geometry and asset modeling|Image referenced modeling|camera matching; proportions; multi-view consistency; silhouette reconstruction; texture estimation
Geometry and asset modeling|Video modeling|calibration; tracking; multi-view geometry; temporal consistency; mesh cleanup; occlusion
Geometry and asset modeling|Character and creature geometry|anatomical proportions; facial topology; hair and grooming; clothing; creature anatomy; rig-ready meshes
Geometry and asset modeling|Interactive props|affordances; hinges and grips; state variants; attachment points; collisions
Geometry and asset modeling|Fictional equipment|nonfunctional original prop silhouettes; virtual equipment attachment; game-only cooldown feedback; cosmetic effects
Rigging and animation|Skeletal rigging|joint orientation; skin weights; FK and IK; constraints; corrective shapes; retargeting; facial rigs
Rigging and animation|Locomotion and traversal|walk; jog; sprint; stop and turn; stairs and slopes; climb; crawl; terrain adaptation
Rigging and animation|Everyday human motion|reach; grasp; carry; sit and stand; object manipulation; gaze and posture; social interaction
Rigging and animation|Cinematic stunts|anticipation; balance; staged fall; safe fictional impact response; recovery; multi-phase transitions
Rigging and animation|Fictional fighting choreography|stage performance; readable poses; contact-free staging; timing; reactions; recovery
Rigging and animation|Fictional game combat animation|fictional equip and holster; windup and recovery; virtual effects synchronization; interruption; state transitions
Rigging and animation|Expressive emotes|facial expression; gaze; body language; gesture beats; secondary motion; lip sync
Rigging and animation|Motion systems|motion capture cleanup; contact detection; blending; root motion; motion matching; procedural animation; cloth and hair secondary motion
Rigging and animation|Nonhuman movement|quadruped gait; wing animation; aquatic movement; stylized creatures; robotic joints
Worlds and level development|Environments architecture terrain|terrain; architecture kits; roads; interiors; foliage; water; biomes; world partition
Worlds and level development|Level design puzzles|navigation layout; encounter pacing; puzzles; traversal; sightlines; landmarks; accessibility paths
Worlds and level development|Procedural generation|seeded generation; constraint solving; dungeon topology; terrain variation; placement rules; validation
Worlds and level development|World simulation persistence|weather; day night; ecosystem abstraction; persistent objects; chunk lifecycle; state migration
Materials and rendering|Materials shaders|PBR; texture maps; color space; normal basis; transparency; decals; procedural materials; shader variants
Materials and rendering|Rendering pipeline|rasterization; lighting buffers; shadows; global illumination; reflections; anti-aliasing; GPU compute
Materials and rendering|Lighting camera cinematics|exposure; light placement; camera controls; framing; cinematic cuts; motion comfort; cutscene transitions
Materials and rendering|VFX particles|emitter lifecycle; particle collisions; trails; volumetric effects; decals; effect readability; LOD
Audio and music|Sound modeling|original foley; material acoustics; synthesis; transient design; ambience; sound variation
Audio and music|Audio modeling|sampling; signal processing; edit and restore; mixing; dynamics; loudness; compression
Audio and music|Sound design spatial audio|3D attenuation; occlusion; reverb zones; positional cues; event routing; voice priority
Audio and music|Original adaptive music|original composition; interactive layers; beat transitions; looping; stems; adaptive score testing
Audio and music|Voice dialogue|consented speech; recording; dialogue editing; subtitle timing; localization; voice playback
Gameplay and controls|Player control|input abstraction; remapping; movement controllers; camera input; interactions; feedback
Gameplay and controls|Game mechanics|rules; state machines; abilities; fictional virtual combat systems; puzzles; resource loops; fail states
Gameplay and controls|Gameplay progression inventory|items; inventories; progression; crafting; rewards; game economy; balance simulation
Gameplay and controls|Game modes|campaign; sandbox; survival; racing; cooperative objectives; competitive objectives; custom modes
Single player narrative|Single player narrative|narrative structure; quest graphs; branching dialogue; objectives; consequences; companions; campaign persistence
Single player narrative|Story production|worldbuilding; character arcs; dialogue authoring; scripted scenes; dynamic events; localization
NPC AI and behavior|NPC AI navigation|goals; behavior trees; utility AI; navigation meshes; avoidance; perception; group behavior
NPC AI and behavior|Simulation intelligence|scheduling; social simulation; crowds; companions; enemy game difficulty; debugging
Physics and vehicles|Physics destruction|rigid bodies; contact; constraints; collision filtering; game-only breakage; stability; solver profiling
Physics and vehicles|Vehicles|ground handling; wheel suspension; fictional aircraft controls; boats; vehicle entry exit; damage visuals; arcade tuning
Physics and vehicles|Soft simulation|cloth; ropes; springs; fluids; ragdolls; physics animation blending
Multiplayer and online|Multiplayer networking|authority; replication; relevancy; interpolation; prediction; reconciliation; lag testing; snapshots
Multiplayer and online|Session lifecycle|lobbies; matchmaking; dedicated servers; peer coordination; reconnect; migration; crossplay
Multiplayer and online|Online safety and fairness|server validation; abuse reporting; moderation; privacy; rate limits; fair-play design
Multiplayer and online|Online persistence|account state; cloud saves; transactional inventory; conflict resolution; recovery; data migration
Interfaces and accessibility|UI UX accessibility|HUD; menus; navigation; controller focus; readable typography; color contrast; subtitles; alternative input; reduced motion
Interfaces and accessibility|UX testing|usability; accessibility review; tutorial comprehension; localization layouts; responsive layouts; assist settings
Engine architecture|Runtime systems|scene graphs; entity component systems; game loop; events; resource lifecycle; memory; job systems; scripting
Engine architecture|Data architecture|serialization; data driven design; schema versions; asset dependency graphs; save formats; configuration
Engine architecture|Engine interoperability|coordinate systems; units; asset import; shader conversion; skeletal exchange; format validation
Performance and platforms|Performance streaming LOD|CPU profiling; GPU profiling; memory budgets; bandwidth; batching; occlusion; streaming; LOD; frame pacing
Performance and platforms|Platform adaptation|PC; console; mobile; handheld; VR and AR; scalable settings; device capabilities
Tools and content pipeline|Capture workflow|camera tracking; motion capture; photogrammetry; video recording; scanning; consent and metadata
Tools and content pipeline|Asset pipeline|import automation; naming conventions; asset validation; version control; dependencies; build artifacts
Tools and content pipeline|Tooling build QA|CI; build systems; reproducible packaging; regression testing; automated validation; debugging; crash reporting
Tools and content pipeline|Editor tooling|custom editors; procedural tools; inspectors; batch operations; visual scripting; plugin integration
Testing release and operations|Quality assurance|unit tests; integration tests; playtests; multiplayer network simulation; save compatibility; visual regression; performance regression
Testing release and operations|Release engineering|platform packaging; store preparation; localization QA; patching; rollback; telemetry privacy
Testing release and operations|Live operations|service health; incident response; content scheduling; player support; version compatibility; community feedback
Research and model training|Data engineering|source catalog; consent and licensing; dataset normalization; deduplication; annotation; split isolation; provenance
Research and model training|Model families|motion models; geometry models; vision models; audio models; language models; gameplay agents; domain routing
Research and model training|Training and evaluation|pre-training; fine-tuning; post-tuning; transfer learning; holdouts; ablations; calibration; regression monitoring; reproducibility
Research and model training|Reference coverage|technical docs; research papers; open datasets; authorized video; authorized images; authorized mocap; open code; licensed audio; original experiments
"""
def slug(x):return re.sub(r'[^a-z0-9]+','-',x.lower()).strip('-')
nodes={}
def add(path,title,kind):
 p='/'.join(path); parent='/'.join(path[:-1]) or None
 if p not in nodes:
  nodes[p]={'id':p,'parent':parent,'title':title,'kind':kind,'status':'planned','reference_increment':10000 if parent else 0}
 return nodes[p]
add(['game-dev'],'3D Game Development','root')
for line in SPEC.splitlines():
 if not line:continue
 a,b,ls=line.split('|'); p=['game-dev',slug(a)];add(p,a,'main');p+=[slug(b)];add(p,b,'category')
 for l in ls.split('; '):add(p+[slug(l)],l.title(),'competency')
# Include every previously named tool as its own explicit node; no unsupported license assertions.
toolreg=json.loads((R/'research/toolchain-registry.json').read_text())
base=['game-dev','application-toolchains'];add(base,'Application Toolchains','main')
aliases={}
for t in toolreg['tracks']:
 p=base+[t['id']];n=add(p,t['id'].replace('-',' ').title(),'category'); n['legacy_tool_track']=t['id'];n['source_lead']=t['source'];n['role']=t['role'];n['classification']=t['classification']
 aliases['toolchain:'+t['id']]=n['id']
 for tool in t['tools']:
  q=p+[slug(tool)]
  n=add(q,tool,'application');n['scope']='Verify available version, rights, workflows, export/import and reproducible tests.'
  for k,label in [('workflow','Authoring workflow'),('interoperability','Interoperability'),('validation','Validation and performance')]:add(q+[k],label,'competency')
# Map legacy identifiers by canonical branch.
legacy_map={'cinematic-stunts':'cinematic-stunts','fictional-fighting-choreography':'fictional-fighting-choreography','locomotion-traversal':'locomotion-and-traversal','expressive-emotes':'expressive-emotes','fictional-game-combat-animation':'fictional-game-combat-animation','everyday-human-motion':'everyday-human-motion','vehicles':'vehicles','fictional-weapons-equipment':'fictional-equipment','environments-architecture-terrain':'environments-architecture-terrain','interactive-props':'interactive-props','creatures-character-rigs':'skeletal-rigging','vfx-particles':'vfx-particles','materials-shaders':'materials-shaders','sound-design-spatial-audio':'sound-design-spatial-audio','lighting-camera-cinematics':'lighting-camera-cinematics','npc-ai-navigation':'npc-ai-navigation','physics-destruction':'physics-destruction','procedural-generation':'procedural-generation','multiplayer-networking':'multiplayer-networking','single-player-narrative':'single-player-narrative','gameplay-progression-inventory':'gameplay-progression-inventory','ui-ux-accessibility':'ui-ux-accessibility','level-design-puzzles':'level-design-puzzles','performance-streaming-lod':'performance-streaming-lod','tooling-build-qa':'tooling-build-qa','world-simulation-persistence':'world-simulation-persistence'}
branch={n['id'].split('/')[-1]:n['id'] for n in nodes.values() if n['kind']=='category'}
for c in json.loads((R/'research/category-registry.json').read_text())['categories']:aliases['legacy:'+c['id']]=branch[legacy_map[c['id']]]
for c in json.loads((R/'research/multimodal-training-plan.json').read_text())['specialties']:aliases['specialty:'+c]=branch[c]
# Explicit integration relationships; not additional categories/credit.
links=[]
for a,b,why in [('locomotion-and-traversal','physics-destruction','contact and support'),('vehicles','multiplayer-networking','networked authority'),('interactive-props','sound-design-spatial-audio','interaction feedback'),('direct-3d-modeling','materials-shaders','mesh material contract'),('video-modeling','capture-workflow','calibration and sources'),('multiplayer-networking','online-persistence','state consistency'),('gameplay-progression-inventory','ui-ux-accessibility','accessible feedback'),('cinematic-stunts','lighting-camera-cinematics','staging and shot continuity')]:
 links.append({'a':branch[a],'b':branch[b],'contract':why})
# One unique validated end-to-end model retraining session counts at most once, across all three phases.
active=sorted(n['id'] for n in nodes.values() if n['parent'])
q,r=divmod(5100000,len(active))
for i,k in enumerate(active):
 nodes[k]['session_target']=q+(i<r)
 nodes[k]['reference_wave']=1
result={'version':1,'root':'game-dev','target_sessions_minimum':5100000,'new_node_minimum_sessions':1000,'reference_increment_per_category':10000,'nodes':list(nodes.values()),'legacy_mapping':aliases,'integration_links':links,'note':'Initial proposed taxonomy, not learned capability. Every active non-root node has its own target. Existing quotas never decrease on expansion. Global unique source counts separate from category assignments.'}
OUT.write_text(json.dumps(result,indent=2)+'\n')
print(len(active), 'non-root nodes; reference assignments', len(active)*10000)
