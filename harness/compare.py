#!/usr/bin/env python3
"""Does the context pack help agents? Same briefs, two groups, one submission each, strict grader. The plan is saved before any result.
  compare.py prepare NAME WORK REPEATS      writes plan.json in harness/experiments/NAME and one folder per agent in WORK
  compare.py score NAME WORK                grades every file and writes results.json
Each agent gets every kind of task once. Agents are paired: both of a pair get identical briefs, only one also gets the context packs."""
import datetime,hashlib,importlib,json,pathlib,random,secrets,subprocess,sys,tempfile
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'exams';sys.path[:0]=[str(H),str(E)]
import gate
T=json.loads((H/'tasks.json').read_text());KINDS=('impact','footsteps','mix','explosion','telegraph','material')
def prepare(name,work,n):
 import context
 X=H/'experiments'/name;X.mkdir(parents=True);W=pathlib.Path(work);W.mkdir(parents=True);A=[];P={k:context.pack(T[k]['words'],8) for k in KINDS}
 for p in range(n):
  B={}
  with tempfile.TemporaryDirectory() as d:
   seed=1_000_000+secrets.randbelow(10**9)
   for a in {T[k]['area'] for k in KINDS}:subprocess.run([sys.executable,str(E/f'make_{a}.py'),d,str(seed)],check=True,capture_output=True);j=json.loads((pathlib.Path(d)/f'{a}.json').read_text());B.update({k:j[k] for k in KINDS if T[k]['area']==a})
  for ctx in (True,False):
   c=secrets.token_hex(3);f=W/c;f.mkdir();L=['# Six small game assets','','Make each file below in this folder with your own Python code (numpy, scipy and Pillow are installed). Everything must be game-ready and original. A strict automatic grader measures each finished file against professional standards you are not shown; one failed check fails the file, and you hand in once.','']
   for k in KINDS:
    L+=[f"## {k}{'.wav' if T[k]['area']=='audio' else '.png'}",f"Make: {T[k]['make']}",f"File: {T[k]['file']}",'Brief: '+json.dumps(B[k]),'']
    if ctx:L+=['<notes>',P[k],'</notes>','']
   (f/'TASK.md').write_text('\n'.join(L));A.append(dict(agent=c,pair=p,context=ctx,seed=seed,briefs=B))
 random.shuffle(A);plan=dict(name=name,written=datetime.datetime.now().isoformat(timespec='seconds'),question='Do agents pass more strict checks with the context pack than without it?',main_measure='files that pass every check, paired by brief, exact one-sided test, p < 0.05 needed',second_measure='share of single checks passed, reported but never decides',rules=['one submission per file','no result is dropped','a missing or unreadable file counts as failed','an agent that opened the graders or this repository is reported and its pair is shown separately'],kinds=KINDS,packs={k:hashlib.sha256(v.encode()).hexdigest()[:16] for k,v in P.items()},agents=A);(X/'plan.json').write_text(json.dumps(plan,indent=1)+'\n');(X/'packs.json').write_text(json.dumps(P,indent=1,ensure_ascii=False)+'\n')
 print(' '.join(a['agent'] for a in A))
def score(name,work):
 import run
 X=H/'experiments'/name;P=json.loads((X/'plan.json').read_text());R=[]
 for a in P['agents']:
  for k in P['kinds']:
   ar=T[k]['area'];f=pathlib.Path(work)/a['agent']/(k+('.wav' if ar=='audio' else '.png'))
   try:C=[dict(check=c[0],value=c[1],needs=c[2],passed=bool(c[3])) for c in importlib.import_module(run.AREAS[ar][0]).GRADE[k](f,a['briefs'][k])];err=None
   except Exception as e:C=[];err=repr(e)[:300]
   R.append(dict(agent=a['agent'],pair=a['pair'],context=a['context'],kind=k,passed=bool(C) and all(c['passed'] for c in C),checks=C,error=err,file=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else None))
 g=lambda c:{(r['pair'],r['kind']):r for r in R if r['context']==c};w,o=g(True),g(False);K=sorted(w);sh=lambda q:[sum(c['passed'] for c in r['checks'])/len(r['checks']) if r['checks'] else 0. for r in q];per={}
 for k in P['kinds']:
  N={c['check'] for r in R if r['kind']==k for c in r['checks']};per[k]=dict(with_context=sum(w[x]['passed'] for x in K if x[1]==k),without=sum(o[x]['passed'] for x in K if x[1]==k),of=sum(x[1]==k for x in K),checks={n:[sum(c['passed'] for x in K if x[1]==k for c in s[x]['checks'] if c['check']==n) for s in (w,o)] for n in sorted(N)})
 b=gate.better([o[x]['passed'] for x in K],[w[x]['passed'] for x in K]);res=dict(name=name,scored=datetime.datetime.now().isoformat(timespec='seconds'),code=run.code(),with_context=sum(w[x]['passed'] for x in K),without=sum(o[x]['passed'] for x in K),of=len(K),**b,proven=b['p']<.05,single_checks=dict(with_context=round(sum(sh([w[x] for x in K]))/len(K),4),without=round(sum(sh([o[x] for x in K]))/len(K),4)),per_kind=per)
 (X/'results.json').write_text(json.dumps(dict(summary=res,files=R),indent=1)+'\n');print(json.dumps(res,indent=1))
if __name__=='__main__':
 a=sys.argv[1:];prepare(a[1],a[2],int(a[3])) if a[0]=='prepare' else score(a[1],a[2])
