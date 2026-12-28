"""Strict pass or fail. No judgment calls: every decision here is arithmetic on recorded results.
Usage: gate.py [--role ROLE] [--base GIT_REF | --staged]     repository gate: mirrors, schemas, neutrality, adopted lessons, and the write limits of the role (or AGENT_ROLE)"""
import math,pathlib,sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
def reliability(passes,conf=.95):
 """Lowest true pass rate still consistent with this many passes in a row and no failure (exact one-sided bound). 8 give 69%, 59 give 95%."""
 return (1-conf)**(1/passes) if passes else 0.
def better(before,after):
 """Exact paired test on the same briefs (one-sided McNemar): chance of this many fixes over breaks by luck."""
 fixed=sum(b<a for b,a in zip(before,after));broke=sum(b>a for b,a in zip(before,after));n=fixed+broke
 return dict(fixed=fixed,broke=broke,p=sum(math.comb(n,k) for k in range(fixed,n+1))/2**n if n else 1.)
TOKENS_PER_FIX,TOKENS_MAX=10,120 # what a lesson may cost in every context pack that carries it
def tokens(lesson):return (len(lesson.get('when',''))+len(lesson.get('do','')))//4
def accept(dev,held,regressions,alpha=.05,cost=0):
 """A change is accepted only if nothing that passed before fails on either split, the gain on held-out briefs is unlikely to be luck, and it is worth the text it adds."""
 if regressions:return False,f'{regressions} result(s) that passed before now fail'
 if dev['broke'] or held['broke']:return False,'breaks briefs that passed before'
 if held['p']>=alpha:return False,f"not proven on held-out briefs (p={held['p']:.3g})"
 if cost>min(TOKENS_MAX,TOKENS_PER_FIX*held['fixed']):return False,f"adds about {cost} tokens for {held['fixed']} held-out fixes"
 return True,f"fixes {held['fixed']} held-out briefs, breaks 0 (p={held['p']:.2g})"
def two_groups(a,na,b,nb):
 """Fisher exact, one-sided: is a/na higher than b/nb? For agents working with and without the context pack."""
 t=a+b;return sum(math.comb(na,k)*math.comb(nb,t-k) for k in range(a,min(na,t)+1) if t-k<=nb)/math.comb(na+nb,t)
CURATOR=('training/','harness/','docs/RUN_LOG.md','docs/SCIENTIFIC_EVIDENCE.md','docs/FULL_SKILL_TREE.md','docs/CONCEPTS.md','docs/LEARNING_SCOPE.md','skills/game-development-systems/references/full-skill-tree.json','skills/game-development-systems/references/full-training-suite.md','skills/game-development-systems/scripts/suite_gate.py')
WORKERS=('game-specialist','asset-toolchain','human-animation','technical-artist')
def boundary(role,files):
 """Files this role may not change. Same limits as agents/roles/*.md."""
 if role in (None,'','retrain-curator'):return []
 if role=='qa-grader':return sorted(files)
 if role not in WORKERS:return ['unknown role '+role]
 return sorted(f for f in files if f!=NOTES and f.startswith(CURATOR) or f.rsplit('/',1)[-1] in ('tree.json','ledger.json'))
NOTES='harness/evidence.jsonl' # workers may add notes here, checked line by line in added_notes
def added_notes(old,new,role=None):
 """Problems in the evidence file: earlier lines changed, or a new line that is no valid note. Only the curator adds exam rounds."""
 import json,evidence
 if not new.startswith(old):return ['earlier lines were changed; notes are only added at the end']
 o=[]
 for i,l in enumerate(new[len(old):].splitlines(),1):
  try:x=json.loads(l)
  except ValueError:o.append(f'new line {i} is not JSON');continue
  if 'code' in x:o+=[f'new line {i}: only retrain-curator records exam rounds'] if role in WORKERS else []
  else:o+=[f'new line {i}: {w}' for w in evidence.wrong(x)]
 return o
def layers(lessons,graders):
 """Craft learned from reference models (layer B) advises. It never becomes a limit in a grader."""
 b=[l['id'] for l in lessons if l.get('layer')=='B'];o=[f'{i} is craft advice but {f} uses it' for i in b for f,t in graders.items() if i in t]
 return o+[f"{l['id']} is craft advice without a source" for l in lessons if l.get('layer')=='B' and not l.get('came_from')]
MINERS=('harness/brain_upgrade.py','harness/evidence.py','harness/ablate.py','harness/datasets/extract_blender.py','harness/datasets/fetch_cc0.py')
def sealed(texts):return [f'{f} names a sealed file' for f,t in texts.items() if 'sealed_requests_' in t or 'benchmarks.json' in t and not f.endswith('evidence.py')]
def changed(base=None,staged=False):
 import pathlib,subprocess
 R=pathlib.Path(__file__).resolve().parent.parent;g=lambda *a:subprocess.run(['git','-C',str(R),*a],capture_output=True,text=True,check=True).stdout.split('\0')
 if staged:return {f for f in g('diff','--cached','--name-only','--no-renames','-z') if f}
 if not base: # everything since the newest checked version, so work already committed is checked too
  for r in ('github/learned/latest','origin/learned/latest'):
   m=subprocess.run(['git','-C',str(R),'merge-base','HEAD',r],capture_output=True,text=True)
   if m.returncode==0:base=m.stdout.strip();break
 return {f for f in g('diff','--name-only','--no-renames','-z',base or 'HEAD')+g('ls-files','--others','--exclude-standard','-z') if f}
def main(a):
 import json,os,pathlib,sys
 R=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R/'tools'));import audit_repository as A
 at=lambda k:a[a.index(k)+1] if k in a else None;role=at('--role') or os.environ.get('AGENT_ROLE');C={'mirrors and tree page':A.mirrors(),'record schemas':A.schemas(),'vendor neutral':A.neutral()}
 try:C['write limits: '+(role or 'no role set')]=[f'{role} may not change {f}' for f in boundary(role,changed(at('--base'),'--staged' in a))]
 except Exception as e:C['write limits']=[f'cannot read Git: {e}'] if role else []
 import evidence,subprocess
 P=json.loads((R/'harness/playbook.json').read_text(encoding='utf-8'))['lessons'];C['adopted lessons']=[l['id'] for l in P if l.get('status')=='adopted' and not (l.get('evidence') and accept(l['evidence']['dev'],l['evidence']['held_out'],len(l['evidence']['regressions']),cost=tokens(l))[0])]
 C['no stale or double lessons']=[f'{i} {w}' for i,w in evidence.prune(P,json.loads((R/'exams/map.json').read_text(encoding='utf-8')))]
 C['craft stays advice']=layers(P,{'exams/'+p.name:p.read_text(encoding='utf-8') for p in (R/'exams').glob('grade_*.py')});C['mining leaves sealed files alone']=sealed({f:(R/f).read_text(encoding='utf-8') for f in MINERS})
 try:
  r=subprocess.run(['git','-C',str(R),'show',(at('--base') or 'HEAD')+':'+NOTES],capture_output=True);C['evidence only grows']=added_notes(r.stdout.decode('utf-8').replace('\r\n','\n') if r.returncode==0 else '',(R/NOTES).read_text(encoding='utf-8'),role)
 except OSError as e:C['evidence only grows']=[f'cannot read Git: {e}']
 for k,v in C.items():print('FAIL' if v else 'PASS',k,*(['| '+'; '.join(v[:10])] if v else []))
 return any(C.values())
if __name__=='__main__':
 import sys
 raise SystemExit(main(sys.argv[1:]))
