#!/usr/bin/env python3
"""Research sheets: what a thing really looks like, how it moves, what goes wrong with it, and the check for each.
Usage: research_sheet.py find "a girl in a long skirt swings a sword"    saved sheets that fit a request
       research_sheet.py new ITEM FILE.json [--request "the user's words"] [--still]    start a sheet (--still: it never moves)
       research_sheet.py check FILE.json            may building start?
       research_sheet.py check FILE.json --built    may the user see the result? Every check needs a result with evidence
How to do the research: skills/research-first/SKILL.md. It checks that the looking was written down. It cannot check that it was done well."""
import argparse,json,pathlib,re,sys
ROOT=pathlib.Path(__file__).resolve().parent.parent;SHEETS=ROOT/'research/sheets'
KINDS={'real':'the real thing: photo, measurement or study','motion':'film of it moving, looked at frame by frame','made':'how a good game, film or saved workflow solved it','trouble':'people describing what went wrong'}
KEYS={'item','words','request','moves','sources','facts','faults','unknown','results'};LEAST=dict(facts=4,faults=3)

def stems(text):return {re.sub(r'(ing|es|s|e)$','',w) if len(w)>4 else re.sub(r's$','',w) for w in re.findall(r'[a-z0-9]+',text.lower())}
def load(path):return json.loads(pathlib.Path(path).read_text(encoding='utf-8'))
def saved():return {p.stem:load(p) for p in sorted(SHEETS.glob('*.json'))}
def find(request):
 """Names of the saved sheets whose words appear in the request, best match first."""
 asked=stems(request);hits={name:len(asked&stems(' '.join(s['words']))) for name,s in saved().items()}
 return sorted((n for n in hits if hits[n]),key=lambda n:(-hits[n],n))
def text(value,least=1):return isinstance(value,str) and len(value.split())>=least
def rows(sheet,key):return [r for r in sheet.get(key) or [] if isinstance(r,dict)]
def checks(sheet):return {f'{key}/{n}':r for key in LEAST for n,r in enumerate(rows(sheet,key),1)}

def problems(sheet,built=False):
 """Every reason the sheet is not ready, one line each; an empty list is a pass."""
 if not isinstance(sheet,dict):return ['the sheet is one JSON object']
 out=[f'unknown key: {k}' for k in sorted(set(sheet)-KEYS)]
 if not text(sheet.get('item')):out.append('item: name the thing')
 if not isinstance(sheet.get('moves'),bool):out.append('moves: true or false')
 sources=rows(sheet,'sources');ids=[s.get('id') for s in sources]
 if len(set(map(str,ids)))<len(ids):out.append('sources: every id is used once')
 for s in sources:
  kinds=s.get('kind')
  if not (isinstance(kinds,list) and kinds and set(kinds)<=set(KINDS)):out.append(f"source {s.get('id')}: kind is a list out of {', '.join(KINDS)}")
  if not text(s.get('id')) or not text(s.get('where')):out.append(f"source {s.get('id')}: needs an id and where it is")
  if not text(s.get('took'),4):out.append(f"source {s.get('id')}: say what you took from it")
 have={k for s in sources if isinstance(s.get('kind'),list) for k in s['kind']}
 for kind,meaning in KINDS.items():
  if kind not in have and (kind!='motion' or sheet.get('moves') is not False):out.append(f'no "{kind}" source: {meaning}')
 if len(sources)<3:out.append(f'{len(sources)} sources, at least 3')
 for key,least in LEAST.items():
  if len(rows(sheet,key))<least:out.append(f'{len(rows(sheet,key))} {key}, at least {least}')
 for name,r in checks(sheet).items():
  says='fact' if name.startswith('facts') else 'looks_like'
  if not text(r.get(says),3):out.append(f'{name}: needs "{says}"')
  if not text(r.get('check'),4):out.append(f'{name}: needs a check that can fail')
  if r.get('source') not in ids:out.append(f'{name}: source is not in the list')
 if not (isinstance(sheet.get('unknown'),list) and sheet['unknown'] and all(text(u,3) for u in sheet['unknown'])):out.append('unknown: list what you could not find or had to guess')
 if built:
  results=sheet.get('results') if isinstance(sheet.get('results'),dict) else {}
  for name in checks(sheet):
   r=results.get(name) if isinstance(results.get(name),dict) else {}
   if r.get('verdict') not in ('pass','fail','no'):out.append(f'{name}: no result yet (pass, fail, or no when it does not apply)')
   elif not text(r.get('evidence'),3):out.append(f'{name}: {r["verdict"]} needs evidence: a number, a frame or a picture')
   elif r['verdict']=='fail':out.append(f'{name}: FAILED, fix it before showing: {r["evidence"]}')
  out+=[f'results: {name} is not in the sheet' for name in results if name not in checks(sheet)]
 return out

def blank(item,request='',moves=True):
 return dict(item=item,words=item.split(),request=request,moves=moves,
  sources=[dict(id=k,kind=[k],where='',took='') for k in KINDS if moves or k!='motion'],
  facts=[dict(about='',fact='',check='',source='') for _ in range(LEAST['facts'])],
  faults=[dict(looks_like='',cause='',check='',source='') for _ in range(LEAST['faults'])],unknown=[],results={})

def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=a.add_subparsers(dest='do',required=True)
 f=s.add_parser('find');f.add_argument('request')
 n=s.add_parser('new');n.add_argument('item');n.add_argument('file',type=pathlib.Path);n.add_argument('--request',default='');n.add_argument('--still',action='store_true')
 c=s.add_parser('check');c.add_argument('file',type=pathlib.Path);c.add_argument('--built',action='store_true')
 o=a.parse_args(argv)
 if o.do=='find':
  names=find(o.request);print('\n'.join(f'research/sheets/{x}.json' for x in names) or 'No saved sheet fits. Start one: research_sheet.py new ITEM FILE.json');return 0
 if o.do=='new':
  if o.file.exists():print('REFUSED',o.file,'exists');return 1
  o.file.write_text(json.dumps(blank(o.item,o.request,not o.still),indent=1,ensure_ascii=False)+'\n',encoding='utf-8');print('started',o.file);return 0
 try:bad=problems(load(o.file),o.built)
 except (OSError,ValueError) as e:print('FAIL',e);return 1
 print('\n'.join('FAIL '+b for b in bad) or ('PASS every check has a result: show it' if o.built else 'PASS researched: start building'));return bool(bad)
if __name__=='__main__':sys.exit(main())
