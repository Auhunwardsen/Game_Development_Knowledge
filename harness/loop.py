#!/usr/bin/env python3
"""The attempt loop. An agent gets a random brief and a context pack, builds the file, and hands it in once. The grader decides.
  loop.py next KIND BPY_PYTHON [--no-context]     new brief with an attempt number (KIND: see tasks.json)
  loop.py submit ATTEMPT FILE AGENT               grade it, one try per brief; a miss is logged and the next try gets a new brief
  loop.py report                                  streaks, lowest true pass rate the evidence supports, and with against without context
Every line in attempts.jsonl keeps the file's fingerprint and the failed checks. Limits are not shown to the agent."""
import datetime,hashlib,importlib,json,os,pathlib,secrets,subprocess,sys,tempfile
H=pathlib.Path(__file__).resolve().parent;R=H.parent;E=R/'exams';sys.path[:0]=[str(H),str(E)]
import gate
LOG=pathlib.Path(os.environ.get('HARNESS_LOG',H/'attempts.jsonl'));T=json.loads((H/'tasks.json').read_text())
def log():return [json.loads(l) for l in LOG.read_text().splitlines()] if LOG.exists() else []
def add(o):
 with open(LOG,'a') as f:f.write(json.dumps(o)+'\n')
def next_(kind,bpy,ctx=True):
 import context
 t=T[kind];seed=1_000_000+secrets.randbelow(10**9);area=t['area']
 with tempfile.TemporaryDirectory() as d:
  c=[bpy if area in ('models','animations') else sys.executable,str(E/f'make_{area}.py'),d,str(seed)]+(['good'] if area=='animations' else [])
  if area in ('models','animations'):
   import app_guard;code,o=app_guard.run(c,'blender',timeout=1800)
   if code:raise SystemExit(o[-600:])
  else:subprocess.run(c,check=True,capture_output=True,env={**os.environ,'ONLY_KIND':kind})
  b=json.loads((pathlib.Path(d)/f'{area}.json').read_text())[kind]
 n=secrets.token_hex(4);p=context.pack(t['words'],8) if ctx else '';add(dict(event='brief',id=n,kind=kind,seed=seed,brief=b,context=ctx,context_print=hashlib.sha256(p.encode()).hexdigest()[:16],time=datetime.datetime.now().isoformat(timespec='seconds')))
 return n,'\n'.join([f'# Attempt {n}: {t["make"]}','','Brief: '+json.dumps(b),'File: '+t['file'],'You may not open exams/, harness/attempts.jsonl or earlier answers. You get one submission for this brief.','',p])
def submit(n,f,agent):
 L=log();b=next((x for x in L if x['event']=='brief' and x['id']==n),None)
 if not b:raise SystemExit('unknown attempt')
 if any(x['event']=='result' and x['id']==n for x in L):raise SystemExit('already handed in; ask for a new brief')
 a=T[b['kind']]['area'];f=pathlib.Path(f);import run
 try:C=importlib.import_module(run.AREAS[a][0]).GRADE[b['kind']](f,b['brief']);bad=[dict(check=c[0],value=c[1],needs=c[2]) for c in C if not c[3]];k=len(C)
 except Exception as e:bad=[dict(check='file_can_be_graded',value=repr(e)[:200],needs='readable file with the named parts')];k=0
 o=dict(event='result',id=n,kind=b['kind'],agent=agent,context=b['context'],passed=not bad,checks=k,failed=bad,file=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None,code=run.code(),time=datetime.datetime.now().isoformat(timespec='seconds'));add(o);return o
def report():
 r=[x for x in log() if x['event']=='result'];o={}
 for k in sorted({x['kind'] for x in r}):
  q=[x for x in r if x['kind']==k];s=0
  for x in reversed(q):
   if not x['passed']:break
   s+=1
  o[k]=dict(attempts=len(q),passed=sum(x['passed'] for x in q),streak=s,true_pass_rate_at_least=round(gate.reliability(s),3),status='proven' if s>=59 else 'passing' if s>=3 else 'not yet')
 w=[x['passed'] for x in r if x['context']];n=[x['passed'] for x in r if not x['context']];o['_context']=dict(with_context=f'{sum(w)}/{len(w)}',without=f'{sum(n)}/{len(n)}',p=round(gate.two_groups(sum(w),len(w),sum(n),len(n)),4) if w and n else None);return o
if __name__=='__main__':
 a=sys.argv[1:]
 if a[0]=='next':print(next_(a[1],a[2],'--no-context' not in a)[1])
 elif a[0]=='submit':o=submit(*a[1:4]);print(json.dumps(o,indent=1));raise SystemExit(not o['passed'])
 else:print(json.dumps(report(),indent=1))
