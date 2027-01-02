#!/usr/bin/env python3
"""Mandatory skill check: work on a game is not finished until every skill has a verdict and every skill that applies has passed.
Usage: skill_gate.py new AUDIT.json --project NAME --made-by NAME      an empty audit; keep it with the game, not in this public repository
       skill_gate.py show AUDIT.json [--only PATH ...] [-n 10]         what is still open, with each skill's rule and test
       skill_gate.py check AUDIT.json [--only PATH ...] [--mode prototype|vertical_slice|shipping]     exit 0 only when the work may be called finished
--only limits the check to the tree branches a small task touches. Without it all skills count; use that before a milestone.
AUDIT.json: {"project", "made_by", "tree_version", "verdicts": {PATH: {"verdict", "why", "check", "checked_by"}}, "new_aspects"}. PATH is a skill ID without "game-dev/".
The points of docs/TECHNICAL_STANDARD.md and its additions need verdicts too: standard/1 to standard/5, standard/deep-1 to deep-6, standard/A01 and on, and standard/P01 and on from docs/PRODUCTION_STANDARD.md. "--only standard" shows them.
new_aspects closes a full audit: a list of {"aspect", "why", "check"} found missing from the standard, or one sentence on where you looked and found nothing.
 pass   why = the evidence that was seen or measured, check = how to repeat it, checked_by = a grader or a reviewer other than made_by
 fail   why = what is wrong, check = the test it must pass
 open   it applies and nobody has checked it yet
 later  why = the reason and the stage it waits for; refused in shipping mode
 no     why = the reason it does not apply. Only this one also covers every skill below it that has no verdict of its own
Marking everything 'no' is not a finished audit: at least one skill must pass. Only the points of the standard may all be 'no'.
For a linked game 'git gdk finish ID' decides; it also asks for the reviewer, the evidence and the current Git revision.
A skill or standard added later has no verdict, so an old audit stops passing until someone has judged it.
It checks that the judging was done and written down. It cannot check that a reason is true or that a reviewer really looked."""
import argparse,collections,json,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parent.parent;S=R/'training/suite'
VERDICTS=('pass','fail','open','later','no');MODES=('prototype','vertical_slice','engine_gate','shipping');KEYS={'verdict','why','check','checked_by'}
MERGED={'standard/P06':'standard/A01','standard/A21':'standard/P07','standard/A10':'standard/P05','standard/P10':'standard/P03'}
TIER_2_CRAFT_STANDARDS={'standard/P01','standard/P02','standard/P03','standard/P04','standard/P05','standard/P07','standard/P08','standard/P09','standard/A02','standard/A09','standard/A14'}
def skills():
 t=json.loads((S/'tree.json').read_text(encoding='utf-8'));cut=len(t['root'])+1
 return t['version'],{n['id'][cut:]:n for n in t['nodes'] if n['id']!=t['root']}
def standard():
 """Every point of the technical standard, read from its documents, so a new row makes old audits incomplete."""
 body,deep=(R/'docs/TECHNICAL_STANDARD.md').read_text(encoding='utf-8').split('# CRITICAL DIRECTIVE',1);out={}
 for i,t in re.findall(r'^## (\d+)\. (.+)$',body,re.M):out['standard/'+i]=dict(concept=t,verification_check='docs/TECHNICAL_STANDARD.md, section '+i)
 for i,t in re.findall(r'^(\d+)\. (\*\*.+)$',deep.split('# REQUIRED OUTPUT FORMAT')[0],re.M):out['standard/deep-'+i]=dict(concept=t,verification_check='docs/TECHNICAL_STANDARD.md, deep check '+i)
 rows=''.join((R/'docs'/f).read_text(encoding='utf-8') for f in('TECHNICAL_STANDARD_ADDITIONS.md','PRODUCTION_STANDARD.md'))
 for l in rows.splitlines():
  if re.match(r'\| [AP]\d+ \|',l):
   i,aspect,why,check,skill=(x.strip() for x in l.strip('|').split('|'))
   if 'standard/'+i in out:raise ValueError(f'row {i} is used twice; give the newer one the next free number')
   out['standard/'+i]=dict(concept=f'{aspect}. {why}.',verification_check=check,skill=skill)
 return out
def grown(a):
 """Did the audit look for technical aspects that nobody had listed?"""
 v=a.get('new_aspects')
 return len(v.split())>=6 if isinstance(v,str) else isinstance(v,list) and bool(v) and all(isinstance(x,dict) and set(x)=={'aspect','why','check'} and said(x,'aspect') and said(x,'why',3) and said(x,'check',3) for x in v)
def said(v,k,least=1):return isinstance(v.get(k),str) and len(v[k].split())>=least
def wrong(v,maker,mode='shipping',path=''):
 """Why one verdict does not count, or None."""
 if not isinstance(v,dict) or v.get('verdict') not in VERDICTS:return 'verdict is one of '+', '.join(VERDICTS)
 if set(v)-KEYS:return f'unknown keys {sorted(set(v)-KEYS)}'
 k=v['verdict']
 if k!='open' and not said(v,'why',3):return f'{k} needs a why of three words or more'
 if k in('pass','fail') and not said(v,'check',3):return f'{k} needs a check that can be repeated'
 if k=='pass' and not said(v,'checked_by'):return 'pass needs checked_by'
 if k=='pass' and v['checked_by'].strip().lower()==maker.strip().lower():return 'the maker cannot pass their own work'
 if k=='later' and (mode=='shipping' or mode=='engine_gate' and path not in TIER_2_CRAFT_STANDARDS):return f'nothing in tier 1 may wait for later in {mode} mode'
def normalize_verdicts(raw_verdicts,known):
 resolved={}
 for p,v in raw_verdicts.items():
  target=MERGED.get(p)
  if target and target in known:
   if target not in raw_verdicts and target not in resolved:resolved[target]=v
   continue
  resolved[p]=v
 return resolved
def judge(audit,known,only=(),mode='shipping'):
 """{path: (state, reason)} for every skill asked for. States: the verdicts, plus missing and invalid. Unknown paths come back as invalid."""
 raw=audit.get('verdicts');maker=audit.get('made_by')
 if not isinstance(raw,dict) or not isinstance(maker,str) or not maker.strip():raise ValueError('an audit needs made_by and verdicts')
 V=normalize_verdicts(raw,known)
 only=[MERGED.get(o,o) if MERGED.get(o) in known else o for o in only]
 inside=lambda p:not only or any(p==o or p.startswith(o+'/') for o in only);out={}
 for p in V:
  if p not in known and inside(p):out[p]=('invalid','no such skill')
 for p in filter(inside,known):
  v=V.get(p);q=p
  while v is None and '/' in q:
   q=q.rsplit('/',1)[0];a=V.get(q)
   if isinstance(a,dict) and a.get('verdict')=='no':v=a
   elif a is not None:break # a nearer verdict of another kind stops the search
  if v is None:
   out[p]=('advisory','tier 2 craft advisory (non-blocking in engine_gate)') if mode=='engine_gate' and p in TIER_2_CRAFT_STANDARDS else ('missing','nobody has judged it')
   continue
  e=wrong(v,maker,mode,p)
  if not e and mode=='engine_gate' and p in TIER_2_CRAFT_STANDARDS and v['verdict'] in('open','fail'):out[p]=('advisory',f"tier 2 craft advisory ({v['verdict']})"+(': '+v['why'] if v.get('why') else ''))
  else:out[p]=('invalid',e) if e else (v['verdict'],v.get('why',''))
 return out
def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('do',choices=('new','show','check'));a.add_argument('audit',type=pathlib.Path)
 a.add_argument('--project');a.add_argument('--made-by');a.add_argument('--only',nargs='+',default=[]);a.add_argument('--mode',choices=MODES,default='shipping');a.add_argument('-n',type=int,default=10);x=a.parse_args(argv)
 version,known=skills();skilled=len(known);known.update(standard())
 if x.do=='new':
  if not x.project or not x.made_by:a.error('new needs --project and --made-by')
  if x.audit.exists():a.error(f'{x.audit} exists; edit it instead')
  x.audit.write_text(json.dumps(dict(project=x.project,made_by=x.made_by,tree_version=version,verdicts={},new_aspects=''),indent=1)+'\n',encoding='utf-8');print('new audit,',skilled,'skills and',len(known)-skilled,'technical standards to judge');return 0
 only=[MERGED.get(c,c) if MERGED.get(c) in known else c for c in (o.strip('/').removeprefix('game-dev/') for o in x.only)];bad=[o for o in only if o not in known and o!='standard']
 if bad:print('no such skill:',', '.join(bad));return 2
 try:A=json.loads(x.audit.read_text(encoding='utf-8'));J=judge(A,known,only,x.mode)
 except (OSError,ValueError,AttributeError) as e:print('not an audit:',e);return 2
 n=collections.Counter(s for s,_ in J.values());stop=[(p,*J[p]) for s in('invalid','fail','open','missing') for p in J if J[p][0]==s]
 judged=[s for p,(s,_) in J.items() if not p.startswith('standard/')]
 if judged and 'pass' not in judged:stop.insert(0,('skills','missing','nothing was passed, so nothing was checked; at least one skill must apply and pass'))
 if not only and not grown(A):stop.insert(0,('new_aspects','missing','name what the technical standard lacks, or say where you looked'))
 for p,s,why in stop[:x.n]:
  print(f'{s.upper()} {p}: {why}')
  if x.do=='show' and p in known:c=known[p];print(f"  Rule: {c.get('concept','')}\n  Test: {c.get('verification_check') or c.get('scope','')}")
 if len(stop)>x.n:print(f'... and {len(stop)-x.n} more')
 print('NOT FINISHED' if stop else 'FINISHED',' '.join(f'{k} {n[k]}' for k in(*VERDICTS,'advisory','missing','invalid') if n[k]));return int(bool(stop))
if __name__=='__main__':sys.exit(main())
