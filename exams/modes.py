"""How strict a grade is, separating Tier 1 Hard Engine Invariants from Tier 2 Style-Profile Craft Advisories.
shipping is the default and changes nothing unless style_profile or creative_override is set.
prototype: only a file that cannot be read, a crash, or a size about 100 times wrong fails. Everything else is a WARN.
vertical_slice: also fails on what breaks in an engine: normals the wrong way, wrong color space, open meshes, broken rigs, wrong sample rate, clipping, memory over budget. The rest is a WARN.
engine_gate (Tier 1 Hard Engine Gate): fails on every Tier 1 engine, safety, compile, save, authority and determinism invariant; turns every Tier 2 aesthetic/genre/feel craft heuristic into a non-blocking WARN so game creativity is never restricted.
craft_advisory (Tier 2 Craft Lens): fails only on unreadable files, crashes or 50x unit mix-ups; reports every failed check as a non-blocking WARN annotated with its tier.
creative_override in a brief, [{"check":"roughness_level","reason":"wet look asked for by the art lead"}], turns a named failed check into OVERRIDE.
style_profile in a brief ("stylized", "npr_cel", "retro_lowpoly", "pixel_hd2d", "arcade_custom") automatically turns failed Tier 2 craft heuristics into OVERRIDE while keeping every Tier 1 hard invariant strictly enforced."""
import json,pathlib,re,wave,zipfile
import numpy as np
MODES=('prototype','vertical_slice','engine_gate','craft_advisory','shipping')
STYLE_PROFILES=('photoreal','stylized','npr_cel','retro_lowpoly','pixel_hd2d','arcade_custom')
NON_PHOTOREAL_PROFILES={'stylized','npr_cel','retro_lowpoly','pixel_hd2d','arcade_custom'}
ENGINE={ # vertical_slice and engine_gate fail on these
 'normals the wrong way':('normal_green_up','normal_y_direction','normals_outward','faces_point_outward','bumps_look_raised'),
 'wrong color space':('orm_packing','mask_map_channels'),
 'open or non-manifold mesh':('closed_and_clean','surface_closed','chunks_closed'),
 'broken rig':('bind_matches_rest','hierarchy_complete','weights_capped_and_whole','mesh_and_weights','bone_cap'),
 'sample rate or clipping':('sample_format','not_clipped','no_clipping','true_peak','true_peak_headroom','vo_levels'),
 'memory over budget':('texture_memory','scene_memory','texture_sizes_fit_the_gpu')}
NEVER_WAIVE={ # shipping & engine_gate: not a matter of taste, so no creative_override or style_profile waiver
 'does not compile':('syntax','uniforms_declared'),
 'photosensitivity safety':('no_strobing',),
 'privacy and consent':('no_personal_details','nothing_before_yes','quiet_after_opt_out','minors_send_only_crashes'),
 'save data':('corruption_found','round_trip','save_round_trip','migrates_forward'),
 'cheating':('server_owns_state',)}
RUNTIME_DETERMINISM={ # Tier 1 determinism & transform invariants enforced by engine_gate and protected from style_profile auto-waivers
 'frame-rate independence and determinism':('fixed_step_independent','hash_matches','no_tunneling'),
 'unapplied transform scale':('scale_applied',)}
KEEP={n:why for why,L in NEVER_WAIVE.items() for n in L}
BREAKS={n:why for why,L in ENGINE.items() for n in L}
RUNTIME={n:why for why,L in RUNTIME_DETERMINISM.items() for n in L}
SCALE=50 # a centimeter and meter mix-up is 100 times; half of that leaves room for a wrong shape
def breaks(c):
 """Why this failed check breaks in an engine, or None. A check that mixes engine and taste says which one failed."""
 n,v=c[0],c[1];why=BREAKS.get(n)
 if not why or str(v).startswith('unreadable'):return why
 if len(c)>4:return why if c[4] else None
 if n in ('true_peak','true_peak_headroom'):return why if not isinstance(v,(int,float)) or v>=0 or v<=-1 else None # -1 to 0 dBTP is thin headroom, not clipping
 if n=='no_clipping':return why if not isinstance(v,(int,float)) or v>=.999 else None
 if n=='vo_levels':return why if re.search(r'\d Hz|peak \d',str(v)) else None
 return why
def tier_reason(c):
 """Why c is a Tier 1 Hard Engine Invariant, or None when c is a Tier 2 Craft Advisory."""
 if str(c[1]).startswith('unreadable'):return 'unreadable input'
 return KEEP.get(c[0]) or breaks(c) or RUNTIME.get(c[0])
def tier_of(c):
 """1 for hard engine/safety/determinism invariants, 2 for creative/style/craft advisories."""
 return 1 if tier_reason(c) else 2
def files(path):
 p=pathlib.Path(path);return sorted(f for f in p.rglob('*') if f.is_file()) if p.is_dir() else [p]
def damaged(path):
 """The first file that cannot be read, as text, or None. Only the file itself is judged, not what is in it."""
 p=pathlib.Path(path)
 if not p.exists():return f'{p.name}: missing'
 L=files(p)
 if not L:return f'{p.name}: empty folder'
 for f in L:
  x=f.suffix.lower()
  try:
   if x=='.glb':
    from glb import Glb
    g=Glb(f);[g.acc(i) for i in range(len(g.j.get('accessors',[])))];assert g.nodes and all(np.isfinite(g.acc(q['attributes']['POSITION'])).all() for m in g.j.get('meshes',[]) for q in m['primitives']),'no nodes or numbers that are not finite'
   elif x in ('.png','.jpg','.jpeg','.tga','.webp'):
    from PIL import Image
    with Image.open(f) as i:i.load()
   elif x=='.wav':
    b=f.read_bytes()[:12];assert b[:4] in (b'RIFF',b'RF64') and b[8:]==b'WAVE' and f.stat().st_size>44,'not a wave file'
    try:
     with wave.open(str(f)) as w:assert w.getnframes(),'no sound'
    except wave.Error as e:assert 'unknown format' in str(e),str(e) # float samples are fine
   elif x=='.json':json.loads(f.read_text(encoding='utf-8-sig'))
   elif x in ('.zip','.usdz'):
    with zipfile.ZipFile(f) as z:assert z.testzip() is None,'damaged member'
   else:assert f.stat().st_size or p.is_dir(),'empty file'
  except Exception as e:return f'{f.name}: {type(e).__name__} {e}'[:160]
def wanted(b):
 """Largest side in meters that the brief asks for, or None."""
 for k in ('size_m','dimensions_m','body_m'):
  v=b.get(k);v=list(v.values()) if isinstance(v,dict) else v if isinstance(v,list) else [v];v=[x for x in v if type(x) in (int,float) and x>0]
  if v:return max(v)
 v=[b[k] for k in ('width_m','height_m','length_m','depth_m') if type(b.get(k)) in (int,float)] or [b[k]/100 for k in ('width_cm','height_cm') if type(b.get(k)) in (int,float)]
 return max(v) if v else None
def scale(path,b):
 """How many times larger the model is than the brief asks, or None when there is nothing to compare."""
 want=wanted(b);G=[f for f in files(path) if f.suffix.lower()=='.glb']
 if not want or not G:return None
 from glb import Glb
 from grade_interchange import prims
 R=[]
 for f in G:v=np.concatenate([p['v'] for p in prims(Glb(f))]);R.append(float(np.ptp(v,axis=0).max())/want)
 return max(R,key=lambda r:abs(np.log(max(r,1e-9))))
def overrides(b,names):
 """{check: reason} from the brief. A tag without a reason or for an unknown check is an error, so nothing is waived by accident."""
 L=b.get('creative_override',[]);o={}
 if not isinstance(L,list):raise SystemExit('creative_override must be a list of {"check","reason"}')
 for x in L:
  if not isinstance(x,dict) or set(x)!={'check','reason'} or not isinstance(x['reason'],str) or len(x['reason'].split())<2:raise SystemExit(f'creative_override {x!r}: give exactly a check and a reason in words')
  if x['check'] not in names:raise SystemExit(f"creative_override: this grader has no check {x['check']!r}; it has {', '.join(names)}")
  o[x['check']]=x['reason']
 return o
def profile_of(brief):
 prof=brief.get('style_profile')
 if prof is None:return None
 if prof not in STYLE_PROFILES:raise SystemExit('style_profile must be one of '+', '.join(STYLE_PROFILES))
 return prof
def grade(f,path,brief,mode='shipping'):
 """[(state, name, value, limit, note)] with state PASS, FAIL, WARN or OVERRIDE. Only FAIL stops the work."""
 if mode not in MODES:raise SystemExit('--mode needs one of '+', '.join(MODES))
 prof=profile_of(brief)
 b={k:v for k,v in brief.items() if k not in ('creative_override','style_profile')};ship=mode=='shipping';out=[]
 if not ship:
  bad=damaged(path)
  if bad:return [('FAIL','file_readable',bad,'a complete, readable file','')]
  try:r=scale(path,b)
  except Exception:r=None
  if r is not None and not 1/SCALE<r<SCALE:out.append(('FAIL','extreme_scale',float(f'{r:.3g}'),f'less than {SCALE} times larger or smaller than the brief','unit mix-up'))
 try:C=f(path,b)
 except Exception as e:
  if ship:raise
  return out+[('FAIL','grader_crash',repr(e)[:200],'a check that finishes','')]
 tag=overrides(brief,[c[0] for c in C])
 try:r=scale(path,b) if ship and (tag or prof in NON_PHOTOREAL_PROFILES) else None
 except Exception:r=None
 mixed=r is not None and not 1/SCALE<r<SCALE;peak=any(c[0]=='true_peak' and c[3] for c in C)
 for c in C:
  why=breaks(c);t1=tier_reason(c);s,note='PASS',''
  if not c[3]:
   s='FAIL'
   if ship:
    hard='unit mix-up' if mixed else KEEP.get(c[0]) or (None if c[0]=='not_clipped' and peak else why) or RUNTIME.get(c[0]) # a square wave below full scale only looks clipped
    if c[0] in tag and not hard and not str(c[1]).startswith('unreadable'):s,note='OVERRIDE',tag[c[0]]
    elif c[0] in tag:note='creative_override refused: '+(hard or 'unreadable')
    elif prof in NON_PHOTOREAL_PROFILES and not mixed and not t1:
     s,note='OVERRIDE',f'style_profile:{prof} (tier 2 craft advisory)'
   elif mode=='engine_gate':
    if c[0] in tag and not t1:s,note='OVERRIDE',tag[c[0]]
    elif t1:note=t1
    else:s,note='WARN','tier 2 craft advisory (non-blocking)'
   elif mode=='craft_advisory':
    s,note='WARN',('tier 1 invariant: '+t1) if t1 else 'tier 2 craft advisory'
   elif mode=='prototype' or not why:s='WARN'
   else:note=why
  out.append((s,c[0],c[1],c[2],note))
 return out
