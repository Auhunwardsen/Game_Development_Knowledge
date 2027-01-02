#!/usr/bin/env python3
"""Pull first, push last. Usage: sync.py start NEW_GIT_BRANCH   |   sync.py finish "commit message"
start: needs a clean copy, fetches, and uses the descendant of main and learned/latest.
finish: runs every check, commits, fetches again, merges learned/latest if another run moved it, re-checks, then pushes the branch and moves learned/latest forward.
It never forces, never touches main and never deletes. If any check fails, only the new Git branch is pushed and learned/latest stays put."""
import os,pathlib,re,subprocess,sys
R=pathlib.Path(__file__).resolve().parent.parent
def g(*a,ok=True):
 r=subprocess.run(['git','-C',str(R),*a],capture_output=True,text=True,encoding='utf-8',errors='replace')
 if ok and r.returncode:raise SystemExit(f"git {' '.join(a)} failed: {(r.stderr or r.stdout).strip()}")
 return r
def identity():
 """Who commits: AGENT_GIT_NAME and AGENT_GIT_EMAIL, else this copy's Git settings, else a neutral name."""
 o=[]
 for k,v,d in (('user.name','AGENT_GIT_NAME','GameDev-Agent'),('user.email','AGENT_GIT_EMAIL','agent@localhost')):o+=['-c',f"{k}={os.environ.get(v) or g('config','--get',k,ok=False).stdout.strip() or d}"]
 return o
def remote():
 n=g('remote').stdout.split();return 'github' if 'github' in n else 'origin' if 'origin' in n else (_ for _ in ()).throw(SystemExit('no remote'))
def current_base(remote):
 """Do not lose reviewed harness changes while learning promotion is pending."""
 learned,main=f'{remote}/learned/latest',f'{remote}/main'
 if g('merge-base','--is-ancestor',learned,main,ok=False).returncode==0:return main
 if g('merge-base','--is-ancestor',main,learned,ok=False).returncode==0:return learned
 raise SystemExit('main and learned/latest diverged or are missing. Reconcile before starting a curator run.')

def checks():
 bad=[]
 for c in (['-m','unittest','discover','-s','tests'],['tools/audit_repository.py'],['harness/verify.py'],['harness/gate.py']):
  r=subprocess.run([sys.executable,*c],cwd=R,capture_output=True,text=True,errors='replace')
  if c[0]=='-m':
   for line in r.stderr.splitlines():
    if line.startswith(('Ran ', 'OK', 'FAILED', 'FAIL:', 'ERROR:')):print(line[:220],flush=True)
  if r.returncode:bad.append(' '.join(c));L=(r.stdout+r.stderr).splitlines();print('failed:',' '.join(c),*([l[:300] for l in L if re.match(r'(FAIL|ERROR)\b|\w*(Error|Exception):',l)] or L[-5:])[:10],sep='\n  ',flush=True) # say which test failed, so a chance failure can be traced
 return bad
def main(a):
 if not a or len(a)!={'start':2,'review':1,'finish':2}.get(a[0]):
  raise SystemExit('usage: sync.py start NEW_BRANCH | review | finish "commit message"')
 role=os.environ.get('AGENT_ROLE','')
 if not role:raise SystemExit('set AGENT_ROLE=retrain-curator for a curator run; without a role nothing is started or pushed (agents/ROUTING.md)')
 if role!='retrain-curator':raise SystemExit(f'{role} may not start or push a run; only retrain-curator does (agents/ROUTING.md)')
 o=remote();latest=f'{o}/learned/latest'
 if a[0]=='start':
  if g('status','--porcelain').stdout.strip():raise SystemExit('uncommitted work here; finish or commit it first')
  g('fetch',o);g('switch','-c',a[1],'--no-track',current_base(o));print('started from',g('log','--oneline','-1').stdout.strip());return
 b=g('branch','--show-current').stdout.strip()
 if b in ('main','learned/latest',''):raise SystemExit('work on a run branch, not '+(b or 'a detached commit'))
 if a[0]=='review':
  # The cloud runner checks this branch. Never promote pending work.
  if not b.startswith('curator/'):raise SystemExit('review requires a curator branch')
  if g('status','--porcelain').stdout.strip():raise SystemExit('commit reviewed files first')
  g('push',o,f'HEAD:refs/heads/{b}');print('review branch only:',b);return
 if a[0]!='finish':raise SystemExit('expected start, review or finish')
 bad=checks();g('add','-A')
 if g('diff','--cached','--quiet',ok=False).returncode:g(*identity(),'commit','-qm',a[1])
 g('fetch',o)
 latest=current_base(o)
 if g('merge-base','--is-ancestor',latest,'HEAD',ok=False).returncode:
  m=g(*identity(),'merge','--no-edit',latest,ok=False)
  if m.returncode:g('merge','--abort',ok=False);bad.append('merge with newer remote work needs a person or agent to resolve')
  else:bad=checks()
 g('push',o,f'HEAD:refs/heads/{b}');print('pushed',b)
 if bad:print('NOT promoted, failing:',bad);raise SystemExit(1)
 g('push',o,'HEAD:refs/heads/learned/latest');print('learned/latest is now',g('rev-parse','--short','HEAD').stdout.strip())
if __name__=='__main__':main(sys.argv[1:])
