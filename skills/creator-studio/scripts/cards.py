#!/usr/bin/env python3
"""Keep the Creator Studio cards short and stable.
Usage: cards.py check
       cards.py record --card model --discovery "what was learned" --fault "what people saw" --seen-on "asset one" --seen-on "asset two"
       (or --user-words "what the user said" in place of two --seen-on)
A card may change only together with a recorded discovery. SKILL.md counts as the card named "index"."""
import argparse,datetime,hashlib,json,pathlib,sys
SKILL=pathlib.Path(__file__).resolve().parent.parent
LIMIT=300;INDEX_LIMIT=400

def cards(root):return {'index':root/'SKILL.md',**{p.stem:p for p in sorted((root/'references').glob('*.md'))}}
def text(p):return p.read_text(encoding='utf-8') # newline style does not count as a change
def digest(p):return hashlib.sha256(text(p).encode('utf-8')).hexdigest()
def load(root):return json.loads(text(root/'discoveries.json'))
def too_long(name,p):
 n=len(text(p).split());m=INDEX_LIMIT if name=='index' else LIMIT
 return f'{name}: {n} words, limit {m}. Replace a line instead of adding one.' if n>m else None
def proven(e):return bool(str(e.get('user_words') or '').strip()) or len({s.strip().lower() for s in e.get('seen_on',[]) if s.strip()})>=2

def check(root=SKILL):
 """Every problem as one line; an empty list is a pass."""
 files=cards(root);last={};out=[]
 for n,e in enumerate(load(root)['entries']):
  if not (e.get('discovery','').strip() and e.get('fault','').strip() and proven(e)):out.append(f'entry {n}: needs a discovery, a fault, and two assets or the user\'s words')
  last.update(e['cards'])
 for name,p in files.items():
  if last.get(name)!=digest(p):out.append(f'{name}: changed without a recorded discovery')
  if too_long(name,p):out.append(too_long(name,p))
  if name!='index' and f'references/{name}.md' not in text(files['index']):out.append(f'{name}: not listed in SKILL.md')
 return out+[f'{name}: recorded card is missing' for name in last if name not in files]

def record(names,discovery,fault,seen_on=(),user_words='',root=SKILL,date=None):
 files=cards(root);e={'date':date or datetime.date.today().isoformat(),'discovery':discovery.strip(),'fault':fault.strip(),'seen_on':list(seen_on),'user_words':user_words.strip()}
 if not (e['discovery'] and e['fault'] and proven(e)):raise ValueError('not a big discovery yet: give the fault, and two different assets or the user\'s words')
 for name in names:
  if name not in files:raise ValueError('no such card: '+name)
  if too_long(name,files[name]):raise ValueError(too_long(name,files[name]))
 e['cards']={name:digest(files[name]) for name in names};d=load(root);d['entries'].append(e)
 (root/'discoveries.json').write_text(json.dumps(d,indent=1,ensure_ascii=False)+'\n',encoding='utf-8')

def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);s=a.add_subparsers(dest='do',required=True);s.add_parser('check');r=s.add_parser('record')
 r.add_argument('--card',action='append',required=True);r.add_argument('--discovery',required=True);r.add_argument('--fault',required=True);r.add_argument('--seen-on',action='append',default=[]);r.add_argument('--user-words',default='')
 o=a.parse_args(argv)
 if o.do=='record':
  try:record(o.card,o.discovery,o.fault,o.seen_on,o.user_words)
  except ValueError as e:print('REFUSED',e);return 1
 bad=check();print('\n'.join('FAIL '+b for b in bad) or 'PASS Creator Studio cards');return bool(bad)
if __name__=='__main__':sys.exit(main())
