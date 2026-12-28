#!/usr/bin/env python3
"""Short notes from real runs, one JSON line each, at the end of harness/evidence.jsonl. Exam rounds keep their own rows there (they have "code"); notes have "source".
Usage: evidence.py add --source ue59_run --kind real_failure --about props/ammo_crate --symptom "..." --cause "..." [--fix "..."] [--mode shipping] [--seen 1]
       evidence.py list [WORDS] [-n 10]      newest notes, one line each
       evidence.py clusters [--min 3]        for retrain runs: which notes repeat over enough assets to act on, and which are one-offs to leave alone
       evidence.py prune                     for retrain runs: lessons that say the same thing or whose check is gone
A normal build only adds and reads notes. Lessons, profiles and rubrics change only in a separate retrain run (agents/roles/retrain-curator.md)."""
import argparse,datetime,json,pathlib,re,sys
H=pathlib.Path(__file__).resolve().parent;F=H/'evidence.jsonl'
SOURCES=('ue59_run','cc0_extract','human_taste_check','tool_trial');KINDS=('real_failure','false_positive_grader','craft_pattern','toolbox_candidate');MODES=('prototype','vertical_slice','shipping')
KEYS=('date','source','kind','asset_or_domain','symptom','root_cause','verified_fix','mode','seen');TEXT=('asset_or_domain','symptom','root_cause');LONG=300
PRIVATE=re.compile(r'[A-Za-z]:\\|/home/|/Users/|\bsk-|[\w.]+@[\w-]+\.\w|sealed_requests|benchmarks\.json',re.I)
DOMAINS='gameplay physics_ai performance animation audio ui_accessibility pipeline architecture_saves visual'.split()
TAGS=('domain','project_profile')
def wrong(x):
 """What is wrong with one note; an empty list when it is fine."""
 e=[f'unknown field {k}' for k in x if k not in KEYS+TAGS]+[f'{k} missing' for k in KEYS if k not in x]
 if e:return e
 e=[f'{k} must be one of {", ".join(v)}' for k,v in (('source',SOURCES),('kind',KINDS),('mode',MODES)) if x[k] not in v]
 if 'domain' in x and x['domain'] not in DOMAINS:e.append('unknown domain')
 if 'project_profile' in x and (not isinstance(x['project_profile'],str) or not re.fullmatch('[A-Za-z0-9_-]{1,64}',x['project_profile'])):e.append('invalid project_profile')
 for k in TEXT+('verified_fix',):
  v=x[k]
  if k=='verified_fix' and v is None:continue # not fixed, or not checked yet
  if not isinstance(v,str) or not v.strip() or '\n' in v or len(v)>LONG:e.append(f'{k} is one line of 1 to {LONG} characters')
  elif PRIVATE.search(v):e.append(f'{k} holds a private path, an address, a key or a sealed file name')
 if type(x['seen']) is not int or x['seen']<1:e.append('seen is a whole number, 1 or more')
 if not re.fullmatch(r'\d{4}-\d\d-\d\d',str(x['date'])):e.append('date is YYYY-MM-DD')
 return e
def rows(path=F):return [json.loads(l) for l in pathlib.Path(path).read_text(encoding='utf-8').splitlines() if l]
def rounds(path=F):return [x for x in rows(path) if 'code' in x]
def notes(path=F):return [x for x in rows(path) if 'code' not in x]
def add(x,path=F):
 x={k:x.get(k) for k in KEYS+TAGS if k in KEYS or x.get(k) is not None};x['date']=x['date'] or str(datetime.date.today());x['seen']=x['seen'] or 1;e=wrong(x)
 if e:raise ValueError('; '.join(e))
 if any({k:v for k,v in y.items() if k!='date'}=={k:v for k,v in x.items() if k!='date'} for y in notes(path)):return False
 with open(path,'a',encoding='utf-8',newline='\n') as f:f.write(json.dumps(x,ensure_ascii=False)+'\n')
 return True
def same(a,b):
 import context;a,b=set(context.words(a)),set(context.words(b));return len(a&b)/len(a|b) if a|b else 0.
def clusters(N,least=3):
 """Notes about the same cause in the same area. Ready means enough separate assets, or enough assets behind one measured set."""
 G=[]
 for x in N:
  area=x['asset_or_domain'].split('/')[0]
  for g in G:
   if g['kind']==x['kind'] and g['area']==area and same(g['notes'][0]['root_cause'],x['root_cause'])>=.4:g['notes'].append(x);break
  else:G.append(dict(kind=x['kind'],area=area,notes=[x]))
 for g in G:
  best={}
  for x in g['notes']:best[x['asset_or_domain']]=max(best.get(x['asset_or_domain'],0),x['seen'] if x['source']=='cc0_extract' else 1)
  g.update(assets=sum(best.values()),cause=g['notes'][0]['root_cause'],ready=sum(best.values())>=least)
 return sorted(G,key=lambda g:-g['assets'])
def prune(L,M,near=.8):
 """[(lesson id, reason)] of lessons to retire: a twin of an earlier one, or tied to a check that no longer exists."""
 o=[]
 for i,l in enumerate(L):
  if l.get('status')=='retired':continue
  k=next((q['id'] for q in L[:i] if q.get('status')!='retired' and q['id']!=l['id'] and same(q['do'],l['do'])>=near),None)
  if k:o.append((l['id'],'says the same as '+k))
  c=str(l.get('check') or '');f=re.match(r'[\w./-]+\.py',c)
  if f and not (H.parent/f[0]).exists() or re.fullmatch(r'[a-z0-9_]+/[a-z0-9_]+',c) and c not in M and not (H.parent/c).exists():o.append((l['id'],'its check '+c+' is gone'))
 return o
def main(a=None):
 p=argparse.ArgumentParser(description=__doc__.split('\n')[0]);s=p.add_subparsers(dest='do',required=True);q=s.add_parser('add')
 for n,k,c in (('source','source',SOURCES),('kind','kind',KINDS),('about','asset_or_domain',None),('symptom','symptom',None),('cause','root_cause',None)):q.add_argument('--'+n,dest=k,choices=c,required=True)
 q.add_argument('--domain',choices=DOMAINS);q.add_argument('--project-profile',dest='project_profile')
 q.add_argument('--fix',dest='verified_fix');q.add_argument('--mode',choices=MODES,default='shipping');q.add_argument('--seen',type=int,default=1);q.add_argument('--date')
 q=s.add_parser('list');q.add_argument('words',nargs='*');q.add_argument('-n',type=int,default=10);q=s.add_parser('clusters');q.add_argument('--min',type=int,default=3);s.add_parser('prune');o=p.parse_args(a)
 if o.do=='add':
  try:print('added' if add(vars(o)) else 'already there')
  except ValueError as e:raise SystemExit(f'refused: {e}')
 elif o.do=='list':
  for x in [x for x in notes() if all(w.lower() in json.dumps(x).lower() for w in o.words)][-o.n:]:print(x['date'],x['kind'],x['asset_or_domain'],'|',x['symptom'],'| cause:',x['root_cause'],'| fix:',x['verified_fix'] or 'none yet')
 elif o.do=='clusters':
  for g in clusters(notes(),o.min):print('READY  ' if g['ready'] else 'ONE-OFF',g['kind'],g['area'],g['assets'],'asset(s) |',g['cause'])
 else:
  for i,w in prune(json.loads((H/'playbook.json').read_text(encoding='utf-8'))['lessons'],json.loads((H.parent/'exams/map.json').read_text(encoding='utf-8'))):print(i,'|',w)
if __name__=='__main__':sys.path.insert(0,str(H));main()
