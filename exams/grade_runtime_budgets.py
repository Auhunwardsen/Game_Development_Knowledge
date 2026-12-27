"""Grade the plan of a scene against the budgets of its hardware tier. grade_runtime_budgets.py SCENE.json SPEC.json [--save FILE]; exit 1 when a check fails.
All limits come from optimization.*; the overdraw limit from vfx.overdraw_layers_max. 1 MB is 1,048,576 bytes.
SCENE. {"tier", "assets": [{"name", "mesh", "material", "copies", "instanced", "draws", "triangles", "texture_mb", "mesh_mb"}], "passes": [{"name", "ms"}], "cpu": {"game_ms", "render_ms"}, "transparent": [{"name", "layers"}], "sounds": [{"name", "seconds", "channels", "sample_rate", "format", "streamed", "voices"}], "pso": {"used": [names], "prewarmed": [names]}, "hlod": optional, not judged here}
 draws and triangles are for one copy. Rows with the same material share its textures, rows with the same mesh share its geometry: both are counted once, however many copies there are. transparent and sounds may be empty lists, but not missing.
keys: no unknown key, no name twice, the tier of the spec. scene_memory: textures against texture_pool_mb, textures and meshes against vram_pool_mb; two rows may not state different sizes for one thing.
draw_calls: draws of one copy for an instanced row, draws times copies for any other. repeated_meshes: copies of one mesh with one material, added up over all rows that are not instanced, stay below instancing_min_copies. triangles_in_view: triangles times copies.
overdraw: layers of each transparent effect. Effects in front of each other add up on screen; the sum is shown, not judged, because the file does not say where they are.
frame_split: every pass of gpu_passes_ms by its name, each within its share and all within gpu_ms; cpu.game_ms and cpu.render_ms within theirs. The two processor threads and the graphics card work at the same time, so these three do not add up to one frame; each must fit into frame_ms.
audio_memory: seconds x rate x channels x 2 bytes of every sound that is not streamed, whatever its file format; sounds longer than stream_over_s must stream. voices: added up over all sounds. pso_coverage: every pipeline state in use is prewarmed; names nobody uses and names given twice fail too.
Every number in the file is declared by its author. A pass proves that the plan fits the budget. It cannot prove a frame rate, a real frame time, real memory in an engine, that the lists are complete, or that what is prewarmed is really compiled. Render targets, streaming buffers, and extra draws for shadows and depth are not in the file."""
import difflib,json,pathlib,sys
from collections import Counter
from grade_character_rig import Skip,broken,judge
from grade_lookdev import plain
from grade_scene_budget import number
from grade_uv_forensics import Unfit,need,show
CHECKS=['keys','scene_memory','draw_calls','repeated_meshes','triangles_in_view','overdraw','frame_split','audio_memory','voices','pso_coverage'];MB=1<<20
KEYS=dict(tier=None,assets=['name','mesh','material','copies','instanced','draws','triangles','texture_mb','mesh_mb'],passes=['name','ms'],cpu=['game_ms','render_ms'],transparent=['name','layers'],sounds=['name','seconds','channels','sample_rate','format','streamed','voices'],pso=['used','prewarmed'],hlod=None)
r3=lambda x:round(float(x),3)
def near(x,words):n=difflib.get_close_matches(str(x),[w for w in words if w!=x],1,.6);return f' (did you mean {n[0]}?)' if n else ''
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 try:S=plain(spec);S=S if isinstance(S,dict) else {};J=json.loads(pathlib.Path(path).read_text(encoding='utf-8'));assert isinstance(J,dict),'no table'
 except Exception as e:return broken(CHECKS,e,'a readable scene .json'),{}
 O=lambda k,*a:need(S,'optimization.'+k,*a)
 def rows(k,empty=False):
  x=J.get(k)
  if not isinstance(x,list) or not empty and not x:raise Unfit(f'nothing found: the scene has no {k}')
  if not all(isinstance(d,dict) for d in x):raise Unfit(f'{k} is not a list of tables')
  return x
 def at(d,k,what,least=0,whole=False):
  """A declared number of a row, at least least."""
  x=d.get(k) if isinstance(d,dict) else None
  if not number(x) or x<least or whole and x!=int(x):raise Unfit(f"{d.get('name',what) if isinstance(d,dict) else what}: {k} is {x!r}, not a {'whole ' if whole else ''}number from {least}")
  return x
 def word(d,k):
  if not isinstance(d.get(k),str) or not d[k]:raise Unfit(f"{d.get('name','an entry')}: {k} is {d.get(k)!r}, not a name")
  return d[k]
 def flag(d,k):
  if type(d.get(k)) is not bool:raise Unfit(f"{d.get('name','an entry')}: {k} is {d.get(k)!r}, not true or false")
  return d[k]
 def keys():
  bad=[]
  for k,v in J.items():
   if k not in KEYS:bad.append(k+near(k,KEYS));continue
   if not KEYS[k]:continue
   for i,d in enumerate(v if isinstance(v,list) else [v]):
    if isinstance(d,dict):bad+=[f"{k}{f'[{i}]' if isinstance(v,list) else ''}.{q}"+near(q,KEYS[k]) for q in d if q not in KEYS[k]]
   if isinstance(v,list):bad+=[f'{k}: {n!r} is there {c} times' for n,c in Counter(str(d.get('name')) for d in v if isinstance(d,dict)).items() if c>1]
  t=O('tier')
  if J.get('tier')!=t:bad.append(f"tier {J.get('tier')!r}")
  return bad[:8] or f"{len(J)} blocks, tier {t}",f'only known keys, each name once, tier {t}',not bad
 def scene_memory():
  D={}
  for d in rows('assets'):
   for k,by in (('texture_mb','material'),('mesh_mb','mesh')):D.setdefault((k,word(d,by)),set()).add(at(d,k,'asset'))
  bad=[f'{n}: {k} is {sorted(v)}' for (k,n),v in D.items() if len(v)>1];t,m=(sum(max(v) for (k,_),v in D.items() if k==x) for x in('texture_mb','mesh_mb'));a,b=O('texture_pool_mb','number'),O('vram_pool_mb','number')
  return dict(declared_texture_mb=r3(t),declared_mesh_mb=r3(m),together=r3(t+m),**({'one thing, two sizes':bad[:4]} if bad else {})),f'textures at most {a} MB, with meshes at most {b} MB, shared ones counted once; render targets are not in this file',t<=a+1e-6 and t+m<=b+1e-6 and not bad
 def draw_calls():
  n=sum(at(d,'draws','asset',1,True)*(1 if flag(d,'instanced') else at(d,'copies','asset',1,True)) for d in rows('assets'));m=O('draw_calls_max','number');return f'{n} declared',f'at most {m}; an instanced row counts once',n<=m
 def repeated_meshes():
  C=Counter();m=O('instancing_min_copies','number')
  for d in rows('assets'):
   n=at(d,'copies','asset',1,True)
   if not flag(d,'instanced'):C[word(d,'mesh'),word(d,'material')]+=n
  bad={f'{a} with {b}':n for (a,b),n in C.items() if n>=m};return dict(list(bad.items())[:6]) or f'at most {max(C.values(),default=0)} copies without instancing',f'fewer than {m} copies of one mesh and material without instancing',not bad
 def triangles_in_view():
  n=sum(at(d,'triangles','asset',1,True)*at(d,'copies','asset',1,True) for d in rows('assets'));m=O('triangles_in_view_max','number');return f'{n} declared',f'at most {m}, all copies',n<=m
 def overdraw():
  m=need(S,'vfx.overdraw_layers_max','number');V={word(d,'name'):at(d,'layers','effect',0) for d in rows('transparent',True)};bad=[k for k,v in V.items() if v>m];return dict(most=max(V.values(),default=0),all_in_front_of_each_other=sum(V.values()),**({'too many':bad[:6]} if bad else {})),f'each effect at most {m} layers (declared)',not bad
 def frame_split():
  W=O('gpu_passes_ms');bad=[]
  if not isinstance(W,dict) or not W or not all(map(number,W.values())):raise Unfit('optimization.gpu_passes_ms is not a table of numbers')
  G=O('gpu_ms','number');F=O('frame_ms','number');P=rows('passes');N=[word(d,'name') for d in P];M=[at(d,'ms','pass') for d in P];t=sum(M)
  bad+=[f'no pass {n!r}'+near(n,W) for n in N if n not in W]+[f'{n} is missing' for n in W if n not in N]+[f'{n} is there twice' for n,c in Counter(N).items() if c>1]+[f'{n}: {m} ms, its share is {W[n]}' for n,m in zip(N,M) if n in W and m>W[n]+1e-6]
  if t>min(G,F)+1e-6:bad.append(f'all passes: {r3(t)} ms')
  V=dict(gpu=r3(t))
  for k in('game','render'):
   x=at(J.get('cpu'),k+'_ms','cpu');m=min(O(f'cpu_{k}_ms','number'),F);V[k]=x
   if x>m+1e-6:bad.append(f'cpu {k}: {x} ms, at most {m}')
  return {'declared ms':V,**({'problems':bad[:8]} if bad else {})},f"passes {W}, together at most {G} ms; game thread {O('cpu_game_ms')}, render thread {O('cpu_render_ms')}; side by side inside {F} ms",not bad
 def audio_memory():
  lim=O('decompressed_audio_mb_max','number');far=O('stream_over_s','number');t=0;bad=[]
  for d in rows('sounds',True):
   n=word(d,'name');s=at(d,'seconds','sound');word(d,'format');b=s*at(d,'sample_rate','sound',1)*at(d,'channels','sound',1,True)*2
   if not flag(d,'streamed'):
    t+=b
    if s>far:bad.append(f'{n}: {s} s in memory ({b/MB:.1f} MB)')
  return dict(decompressed_mb=r3(t/MB),**({'must stream':bad[:6]} if bad else {})),f'at most {lim} MB unpacked (from declared lengths); sounds over {far} s stream',t<=lim*MB and not bad
 def voices():
  n=sum(at(d,'voices','sound',1,True) for d in rows('sounds',True));m=O('voices_max','number');return f'{n} declared',f'at most {m} at once',n<=m
 def pso_coverage():
  if not O('pso_manifest_required','bool'):raise Skip('not required: optimization.pso_manifest_required is false')
  p=J.get('pso');p=p if isinstance(p,dict) else {}
  U,W=p.get('used'),p.get('prewarmed');low=O('pso_coverage_min','number')
  if not isinstance(U,list) or not U or not isinstance(W,list) or not all(isinstance(x,str) and x for x in U+W):raise Unfit('nothing found: pso needs the lists used (not empty) and prewarmed')
  u,w=set(U),set(W);c=len(u&w)/len(u);bad=[f'{x} is not prewarmed'+near(x,w-u) for x in sorted(u-w)][:6] if c<low else [];bad+=[f'{x} is used by nothing' for x in sorted(w-u)][:4]+[f'{x} is listed twice' for L in(U,W) for x,n in Counter(L).items() if n>1][:4]
  return dict(used=len(u),prewarmed=r3(c),**({'problems':bad} if bad else {})),f'at least {low:g} of the used ones prewarmed, no other names, none twice',not bad
 loc=locals();return judge({c:loc[c] for c in CHECKS}),{}
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('runtime_scene','runtime_shared'),grade);EXT=dict.fromkeys(GRADE,'.json')
FAULTS=dict(
 runtime_scene=dict(key_misspelled='keys',other_tier='keys',textures_over_the_pool='scene_memory',meshes_over_the_card='scene_memory',one_draw_too_many='draw_calls',copies_not_instanced='repeated_meshes',copies_split_over_two_rows='repeated_meshes',one_triangle_too_many='triangles_in_view',one_layer_too_many='overdraw',pass_name_wrong='frame_split',passes_a_tenth_over='frame_split',game_thread_over='frame_split',long_music_in_memory='audio_memory',ambience_60_s_in_memory='audio_memory',many_short_sounds='audio_memory',one_voice_too_many='voices',prewarm_missing='pso_coverage',prewarm_typo='pso_coverage'),
 runtime_shared=dict(one_material_two_sizes='scene_memory',a_shared_set_too_many='scene_memory'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
