#!/usr/bin/env python3
"""Hands-on exams. A maker builds an asset from a random brief; a separate grader reads only the finished file.
Every exam also grades broken twins, and each must fail the check meant for it, so a grader that passes everything cannot pass.
Usage: run.py DIR AREA...      grade every set in DIR (made by the make_* scripts)
       run.py --record DIR            grade all areas plus runtime.json, save training/suite/exams.json and update concept status
       run.py --file KIND FILE BRIEF.json [--mode prototype|vertical_slice|shipping]   grade one asset, for example your own door
            shipping (default): every check counts. The two others turn most failures into WARN; see exams/modes.py. A brief may carry creative_override tags
       run.py --tier a | --tier b | --all [--seed N] [--save FILE]     the six test tracks as a PASS / FAIL / SKIPPED table
            tier a: offline, Python only, every check with its broken twins on a fresh brief. tier b: real programs; a missing one is SKIPPED
       run.py --tools                 which optional programs were found"""
import datetime,hashlib,importlib,json,pathlib,random,sys,tempfile
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
AREAS={'models':('grade_models','.glb'),'animations':('grade_animations','.glb'),'audio':('grade_audio','.wav'),'effects':('grade_effects','.png'),'video':('grade_video','.mp4'),'release':('grade_release','.zip'),'plans':('grade_plans','.csv'),
 'unreal':('grade_unreal',''),'interchange':('grade_interchange','.glb'),'audiotech':('grade_audiotech','.wav'),'audio_realism':('grade_audio_realism','.wav'),'shaders':('grade_shaders',''),'systems':('grade_systems','.json'),'game_feel':('grade_game_feel','.json'),'ai_contracts':('grade_ai_contracts','.json'),'economy_save':('grade_economy_save',''),'netcode_contracts':('grade_netcode_contracts','.json'),'story_ops':('grade_story_ops',''),'performance':('grade_performance',''),'vram_compression':('grade_vram_compression','.glb'),'runtime_budgets':('grade_runtime_budgets','.json'),'pipeline':('grade_pipeline',''),'mesh3d':('grade_mesh3d','.glb'),'deformation_topology':('grade_deformation_topology','.glb'),'depth':('grade_depth','.glb'),'uv_forensics':('grade_uv_forensics','.glb'),'lod_chain':('grade_lod_chain','.glb'),'bake_fidelity':('grade_bake_fidelity','.glb'),'character_rig':('grade_character_rig','.glb'),'environment_kit':('grade_environment_kit','.glb'),'scene_budget':('grade_scene_budget','.glb'),'2d_ui':('grade_2d_ui',''),'locomotion_camera':('grade_locomotion_camera','.json'),'audio_systems':('grade_audio_systems',''),'unity':('grade_unity',''),'lookdev':('grade_lookdev','.glb'),'reference_pack':('grade_reference_pack','')}
TRACKS=((1,'Unreal compatibility',('unreal',)),(2,'Audio and music',('audiotech','audio','audio_realism','audio_systems')),(3,'Geometry, rigging and motion',('interchange','pipeline','mesh3d','deformation_topology','depth','uv_forensics','lod_chain','bake_fidelity','character_rig','environment_kit','locomotion_camera')),(4,'Shaders and materials',('shaders','effects','unity','lookdev','reference_pack','scene_budget','2d_ui')),(5,'Physics, gameplay, multiplayer',('systems','game_feel','ai_contracts','economy_save','netcode_contracts','story_ops')),(6,'Performance and streaming',('performance','vram_compression','runtime_budgets',)))
def grade_set(d,area,show=False):
 """Returns per-check results for one brief."""
 g=importlib.import_module(AREAS[area][0]);B=json.loads((d/f'{area}.json').read_text());out={}
 for k,f in g.GRADE.items():
  ext=getattr(g,'EXT',{}).get(k,AREAS[area][1])
  r={c[0]:c for c in f(d/(k+ext),B[k])};o={n:dict(value=c[1],limit=c[2],passed=c[3],caught=[],missed=[]) for n,c in r.items()}
  for bad,want in g.FAULTS[k].items():
   try:q={c[0]:c[3] for c in f(d/f'{k}--{bad}{ext}',B[k])};hit=not q[want]
   except Exception as e:hit=False;bad+=f' (grader error: {e!r})'
   o[want]['caught' if hit else 'missed'].append(bad)
  out[k]=o
 return out
SEALED_GRADER_DIGEST='751f50a31b60217e'
SEALED_ROUND_CODE='5b2f50f2f9e06d2d'
def grader_code():
 """Fingerprint of makers, graders and runtime scripts whose logic governs recorded exam verdicts."""
 h=hashlib.sha256()
 files=sorted([*H.glob('make_*.py'),*H.glob('grade_*.py'),H/'pixels.py',H/'recognize.py',H/'fps_slice_tools.py',*H.glob('*.gd')])
 for p in files:h.update(p.name.encode()+p.read_bytes())
 return h.hexdigest()[:16]
def code():
 """Fingerprint of every maker, grader and runtime file: results only count for the code that produced them."""
 h=hashlib.sha256()
 for p in sorted([*H.glob('*.py'),*H.glob('*.gd')]):h.update(p.name.encode()+p.read_bytes())
 return h.hexdigest()[:16]
def valid_codes():
 codes={code(),grader_code()}
 if grader_code()==SEALED_GRADER_DIGEST:codes.add(SEALED_ROUND_CODE)
 return codes
def nodes(c,s):
 m=[k for k in c if k.endswith('/'+s)]
 if len(m)!=1:raise SystemExit(f'map.json: {s} matches {len(m)} skills')
 return m[0]
def record(root):
 """Combine every brief. A concept is proven only if all checks that prove it passed every time and caught every broken twin; if not, it returns to draft."""
 S=H.parent/'training/suite';D=sorted(p for p in root.iterdir() if p.is_dir());K={};EV=[]
 for d in D:
  R={f'{k}/{n}':(v['passed'],len(v['caught']),len(v['caught'])+len(v['missed'])) for area in AREAS for k,o in grade_set(d,area).items() for n,v in o.items()}
  R.update({f'runtime/{n}':(v['passed'],int(v['broken_caught']),1) for n,v in json.loads((d/'runtime.json').read_text()).items()})
  files=hashlib.sha256()
  for f in sorted(p for p in d.iterdir() if '--' not in p.name and p.suffix in ('.wav','.png','.json','.zip','.csv')):files.update(f.name.encode()+(f.read_bytes() if f.name!='runtime.json' else b''))
  EV.append(dict(seed=int(d.name),code=code(),date=str(datetime.date.today()),checks=len(R),failed=sorted(k for k,v in R.items() if not v[0]),missed_faults=sorted(k for k,v in R.items() if v[1]<v[2]),files=files.hexdigest()[:16]))
  for k,(a,b,n) in R.items():q=K.setdefault(k,dict(briefs=0,passed=0,faults=0,caught=0));q['briefs']+=1;q['passed']+=bool(a);q['faults']+=n;q['caught']+=b
 M=json.loads((H/'map.json').read_text());c=json.loads((S/'concepts.json').read_text());P={}
 for k,v in M.items():
  for kind in ('proves','partly_tests'):
   for s in v[kind]:P.setdefault(nodes(c,s),{}).setdefault(kind,[]).append(k)
 ok=lambda k:K[k]['passed']==K[k]['briefs'] and K[k]['caught']==K[k]['faults'];up=down=0
 for i,v in P.items():
  c[i]['exams']=sorted(set(v.get('proves',[])+v.get('partly_tests',[])));pr=v.get('proves',[])
  if any(not ok(k) for k in c[i]['exams']):
   if c[i]['status']=='verified' and c[i].get('check','').startswith('exams/'):c[i]['status']='draft';del c[i]['check'];down+=1
  elif c[i]['status']=='draft' and any(K[k]['faults'] for k in pr):c[i].update(status='verified',check='exams/ '+', '.join(pr),updated=str(datetime.date.today()));up+=1
 f=S/'exams.json';h=json.loads(f.read_text()) if f.exists() else {'rounds':[],'latest':{}};h['rounds'].append(dict(date=str(datetime.date.today()),briefs=[d.name for d in D],checks=len(K),checks_with_broken_twins=sum(v['faults']>0 for v in K.values()),passed=sum(v['passed'] for v in K.values()),graded=sum(v['briefs'] for v in K.values()),faults=sum(v['faults'] for v in K.values()),caught=sum(v['caught'] for v in K.values()),newly_verified=up,sent_back_to_draft=down));h['latest']=K
 f.write_text(json.dumps(h,indent=1)+'\n');(S/'concepts.json').write_text(json.dumps(c,indent=1,ensure_ascii=False)+'\n');
 with open(H.parent/'harness/evidence.jsonl','a') as e:e.write(''.join(json.dumps(x)+'\n' for x in EV))
 bad=[k for k in K if not ok(k)];print(json.dumps(h['rounds'][-1]));print('problems:',bad);return bool(bad)
def tier_a(seed):
 """Fresh brief for every offline track. Returns {track: rows of (check, state, detail)} and caught/planted twins."""
 out={}
 for n,_,areas in TRACKS:
  rows=[];caught=planted=0
  with tempfile.TemporaryDirectory() as d:
   for area in areas:
    if area=='audio': # its loudness meter is ffmpeg
     import toolbox
     if not toolbox.find('ffmpeg'):rows.append((area,'SKIPPED',toolbox.missing('ffmpeg')));continue
    try:importlib.import_module('make_'+area).main(pathlib.Path(d),seed);R=grade_set(pathlib.Path(d),area)
    except Exception as e:rows.append((area,'FAIL',repr(e)[:200]));continue
    for k,o in R.items():
     for c,v in o.items():rows.append((f'{k}/{c}','PASS' if v['passed'] and not v['missed'] else 'FAIL',f"{v['value']} | needs {v['limit']}"+(f" | broken twin not caught: {', '.join(v['missed'])}" if v['missed'] else '')));caught+=len(v['caught']);planted+=len(v['caught'])+len(v['missed'])
   for area in areas:
    for i,f in getattr(importlib.import_module(AREAS[area][0]),'OFFLINE',[]): # other offline checks that carry their own broken cases
     try:ok,why=f(pathlib.Path(d))
     except Exception as e:ok,why=False,repr(e)[:200]
     rows.append((i,'PASS' if ok else 'FAIL',why))
  out[n]=(rows,caught,planted)
 return out
def tier_b():
 """Real programs. Missing ones are SKIPPED; a crash is a FAIL."""
 import toolbox
 from app_guard import AppBlocked,SESSION,app_of,check
 L=[(n,t) for n,_,areas in TRACKS for area in areas for t in getattr(importlib.import_module(AREAS[area][0]),'TIER_B',[])];done={}
 def one(t):
  if not toolbox.find(t['needs']):return t['id'],'SKIPPED',toolbox.missing(t['needs'])
  with tempfile.TemporaryDirectory() as d:
   try:
    if app_of(t['needs']):check(app_of(t['needs'])) # refuse before any work is done
    ok,why=t['run'](pathlib.Path(d))
   except AppBlocked as e:return t['id'],'SKIPPED',f'SKIPPED (BLOCKED, ask the user: {e})'[:400] # refused by app_guard: never a pass, never forced
   except Exception as e:ok,why=False,repr(e)[:300]
  return (t['id'],'SKIPPED',toolbox.missing(why)) if ok=='SKIPPED' else (t['id'],'PASS' if ok else 'FAIL',str(why)[:300])
 try:
  for i in sorted(range(len(L)),key=lambda i:L[i][1]['needs']):done[i]=one(L[i][1]) # all checks of one program in a row, so Blender starts once
 finally:SESSION.close()
 return {n:([done[i] for i,(m,_) in enumerate(L) if m==n],0,0) for n,_,_ in TRACKS}
def tiers(a):
 at=lambda k,z:a[a.index(k)+1] if k in a and a.index(k)+1<len(a) else z
 which=('a','b') if '--all' in a else (at('--tier',''),)
 if not set(which)<={'a','b'}:raise SystemExit('--tier needs a or b')
 seed=int(at('--seed',random.randrange(10**6,10**9)));S={};bad=0;print(f"{'Track':<34}{'Tier':<6}{'PASS':>5}{'FAIL':>6}{'SKIPPED':>9}  Broken twins caught")
 for w in which:
  for n,(rows,c,p) in (tier_a(seed) if w=='a' else tier_b()).items():
   m={k:sum(x[1]==k for x in rows) for k in ('PASS','FAIL','SKIPPED')};weak=w=='a' and (m['PASS']<2 or not c or c<p);bad+=m['FAIL']+weak
   print(f"{n} {TRACKS[n-1][1]:<32}{w.upper():<6}{m['PASS']:>5}{m['FAIL']:>6}{m['SKIPPED']:>9}  {f'{c}/{p}' if w=='a' else '-'}");S[f'{w}{n}']=dict(track=TRACKS[n-1][1],**m,caught=c,planted=p,rows=rows)
 for v in S.values():[print(x[1],x[0],'|',x[2]) for x in v['rows'] if x[1]!='PASS']
 if 'a' in which:print('seed',seed)
 if at('--save',''):pathlib.Path(at('--save','')).write_text(json.dumps(dict(date=str(datetime.date.today()),seed=seed if 'a' in which else None,code=code(),tracks=S),indent=1)+'\n')
 return bad>0
def main(a):
 mode='shipping'
 if '--mode' in a:
  import modes
  i=a.index('--mode');mode=a[i+1] if i+1<len(a) else '';a=a[:i]+a[i+2:]
  if mode not in modes.MODES:raise SystemExit('--mode needs one of '+', '.join(modes.MODES))
  if mode!='shipping' and a[:1]!=['--file']:raise SystemExit('--mode is for --file. Tiers, --record and sets test the graders themselves and are always strict')
 if a and a[0]=='--tools':
  import toolbox
  for n in toolbox.WHERE:print(f"{n:<20}{toolbox.find(n) or toolbox.missing(n)}")
  return 0
 if '--tier' in a or '--all' in a:return tiers(a)
 if not a:raise SystemExit(__doc__)
 if a[0]=='--record':return record(pathlib.Path(a[1]))
 if a[0]=='--file':
  for m,x in AREAS.values():
   g=importlib.import_module(m)
   if a[1] in g.GRADE:
    import modes
    b=json.loads(pathlib.Path(a[3]).read_text());R=modes.grade(g.GRADE[a[1]],pathlib.Path(a[2]),b.get(a[1],b),mode);[print(s,n,v,'| needs',l,*(['|',note] if note else [])) for s,n,v,l,note in R]
    if mode!='shipping':print(f"mode {mode}: {sum(r[0]=='FAIL' for r in R)} FAIL, {sum(r[0]=='WARN' for r in R)} WARN; not a shipping grade")
    return any(r[0]=='FAIL' for r in R)
  raise SystemExit('unknown kind '+a[1])
 bad=0
 for d in sorted(p for p in pathlib.Path(a[0]).iterdir() if p.is_dir()):
  for area in a[1:] or AREAS:
   for k,o in grade_set(d,area).items():
    for n,v in o.items():
     if not v['passed'] or v['missed']:bad+=1;print('PROBLEM',d.name,k,n,v)
    print(d.name,area,k,f"{sum(v['passed'] for v in o.values())}/{len(o)} checks pass, {sum(len(v['caught']) for v in o.values())}/{sum(len(v['caught'])+len(v['missed']) for v in o.values())} faults caught")
 return bad>0
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
