"""Strict pass or fail. No judgment calls: every decision here is arithmetic on recorded results.
Usage: gate.py [--role ROLE] [--base GIT_REF | --staged]     repository gate: mirrors, schemas, neutrality, adopted lessons, and the write limits of the role (or AGENT_ROLE)"""
import math
def reliability(passes,conf=.95):
 """Lowest true pass rate still consistent with this many passes in a row and no failure (exact one-sided bound). 8 give 69%, 59 give 95%."""
 return (1-conf)**(1/passes) if passes else 0.
def better(before,after):
 """Exact paired test on the same briefs (one-sided McNemar): chance of this many fixes over breaks by luck."""
 fixed=sum(b<a for b,a in zip(before,after));broke=sum(b>a for b,a in zip(before,after));n=fixed+broke
 return dict(fixed=fixed,broke=broke,p=sum(math.comb(n,k) for k in range(fixed,n+1))/2**n if n else 1.)
def accept(dev,held,regressions,alpha=.05):
 """A change is accepted only if nothing that passed before fails on either split, and the gain on held-out briefs is unlikely to be luck."""
 if regressions:return False,f'{regressions} result(s) that passed before now fail'
 if dev['broke'] or held['broke']:return False,'breaks briefs that passed before'
 if held['p']>=alpha:return False,f"not proven on held-out briefs (p={held['p']:.3g})"
 return True,f"fixes {held['fixed']} held-out briefs, breaks 0 (p={held['p']:.2g})"
def two_groups(a,na,b,nb):
 """Fisher exact, one-sided: is a/na higher than b/nb? For agents working with and without the context pack."""
 t=a+b;return sum(math.comb(na,k)*math.comb(nb,t-k) for k in range(a,min(na,t)+1) if t-k<=nb)/math.comb(na+nb,t)
CURATOR=('training/','harness/','docs/RUN_LOG.md','docs/SCIENTIFIC_EVIDENCE.md','docs/FULL_SKILL_TREE.md','docs/CONCEPTS.md','docs/LEARNING_SCOPE.md','skills/game-development-systems/references/full-skill-tree.json','skills/game-development-systems/references/full-training-suite.md','skills/game-development-systems/scripts/suite_gate.py')
WORKERS=('game-specialist','asset-toolchain','human-animation')
def boundary(role,files):
 """Files this role may not change. Same limits as agents/roles/*.md."""
 if role in (None,'','retrain-curator'):return []
 if role=='qa-grader':return sorted(files)
 if role not in WORKERS:return ['unknown role '+role]
 return sorted(f for f in files if f.startswith(CURATOR) or f.rsplit('/',1)[-1] in ('tree.json','ledger.json'))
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
 C['adopted lessons']=[l['id'] for l in json.loads((R/'harness/playbook.json').read_text())['lessons'] if l.get('status')=='adopted' and not (l.get('evidence') and accept(l['evidence']['dev'],l['evidence']['held_out'],len(l['evidence']['regressions']))[0])]
 for k,v in C.items():print('FAIL' if v else 'PASS',k,*(['| '+'; '.join(v[:10])] if v else []))
 return any(C.values())
if __name__=='__main__':
 import sys
 raise SystemExit(main(sys.argv[1:]))
