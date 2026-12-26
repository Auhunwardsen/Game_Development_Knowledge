#!/usr/bin/env python3
"""Hands-on exams. A maker builds an asset from a random brief; a separate grader reads only the finished file.
Every exam also grades broken twins, and each must fail the check meant for it, so a grader that passes everything cannot pass.
Usage: run.py DIR AREA...      grade every set in DIR (made by the make_* scripts)
       run.py --record DIR            grade all areas plus runtime.json, save training/suite/exams.json and update concept status
       run.py --file KIND FILE BRIEF.json   grade one asset, for example your own door"""
import datetime,hashlib,importlib,json,pathlib,sys
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
AREAS={'models':('grade_models','.glb'),'animations':('grade_animations','.glb'),'audio':('grade_audio','.wav'),'effects':('grade_effects','.png'),'video':('grade_video','.mp4'),'release':('grade_release','.zip'),'plans':('grade_plans','.csv')}
def grade_set(d,area,show=False):
 """Returns per-check results for one brief."""
 g=importlib.import_module(AREAS[area][0]);ext=AREAS[area][1];B=json.loads((d/f'{area}.json').read_text());out={}
 for k,f in g.GRADE.items():
  r={c[0]:c for c in f(d/(k+ext),B[k])};o={n:dict(value=c[1],limit=c[2],passed=c[3],caught=[],missed=[]) for n,c in r.items()}
  for bad,want in g.FAULTS[k].items():
   try:q={c[0]:c[3] for c in f(d/f'{k}--{bad}{ext}',B[k])};hit=not q[want]
   except Exception as e:hit=False;bad+=f' (grader error: {e!r})'
   o[want]['caught' if hit else 'missed'].append(bad)
  out[k]=o
 return out
def code():
 """Fingerprint of every maker, grader and runtime file: results only count for the code that produced them."""
 h=hashlib.sha256()
 for p in sorted([*H.glob('*.py'),*H.glob('*.gd')]):h.update(p.name.encode()+p.read_bytes())
 return h.hexdigest()[:16]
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
def main(a):
 if a[0]=='--record':return record(pathlib.Path(a[1]))
 if a[0]=='--file':
  for m,x in AREAS.values():
   g=importlib.import_module(m)
   if a[1] in g.GRADE:
    b=json.loads(pathlib.Path(a[3]).read_text());R=g.GRADE[a[1]](pathlib.Path(a[2]),b.get(a[1],b));[print('PASS' if c[3] else 'FAIL',c[0],c[1],'| needs',c[2]) for c in R];return not all(c[3] for c in R)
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
