#!/usr/bin/env python3
"""Does each lesson earn its place? Build the same briefs with and without one lesson and compare every check.
Usage: ablate.py BPY_PYTHON WORK FIRST_SEED COUNT      first half is development, second half held out; writes lesson status to playbook.json
       ... FIRST_SEED COUNT KIND LESSON...      many more briefs of one kind, for rare failures"""
import json,multiprocessing,os,pathlib,shutil,subprocess,sys
H=pathlib.Path(__file__).resolve().parent;E=H.parent/'exams';sys.path[:0]=[str(H),str(E)]
import gate
ONLY=sys.argv[5] if len(sys.argv)>5 else None;PICK=sys.argv[6:]
KINDS={'animations':('biped','quadruped','swimmer','robot'),'audio':('impact','footsteps','music','mix','spatial','voice'),'plans':('plan',)}
def one(j):
 """All checks of one area for one seed, with a lesson removed or not."""
 import run
 bpy,work,area,lesson,seed=j;c=pathlib.Path(work)/f'{run.code()}_{ONLY}_{area}_{lesson}_{seed}.json'
 if c.exists():return json.loads(c.read_text())
 d=pathlib.Path(work)/f'{area}_{lesson}_{seed}';d.mkdir(parents=True,exist_ok=True);env=dict(os.environ,DROP_LESSON=lesson if lesson!='all' else '',ONLY_KIND=ONLY or '',OPENBLAS_NUM_THREADS='1')
 if area=='animations':
  import app_guard
  c,o=app_guard.run([bpy,str(E/'make_animations.py'),str(d),str(seed),'good'],'blender',timeout=1800,env=env) # own process: the dropped lesson is an environment variable
  assert c==0,o[-600:]
  import grade_animations as G;x='.glb'
 elif area=='plans':
  subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{str(E)!r});import make_plans as A,grade_plans as G,pathlib;[v.clear() for v in G.FAULTS.values()];A.main(pathlib.Path({str(d)!r}),{seed})"],env=env,check=True,capture_output=True);import grade_plans as G;x='.csv'
 else:
  subprocess.run([sys.executable,'-c',f"import sys;sys.path.insert(0,{str(E)!r});import make_audio as A,grade_audio as G,pathlib;[v.clear() for v in G.FAULTS.values()];A.main(pathlib.Path({str(d)!r}),{seed})"],env=env,check=True,capture_output=True);import grade_audio as G;x='.wav'
 b=json.loads((d/f'{area}.json').read_text());o={f'{k}/{c[0]}':bool(c[3]) for k in ([ONLY] if ONLY else KINDS[area]) for c in G.GRADE[k](d/(k+x),b[k])};shutil.rmtree(d);c.write_text(json.dumps(o));return o
def main(a):
 bpy,work,s0,n=a[0],a[1],int(a[2]),int(a[3]);P=json.loads((H/'playbook.json').read_text());S=range(s0,s0+n);L=[(l['area'],l['id']) for l in P['lessons'] if l.get('switch') and (not PICK or l['id'] in PICK)];J=[(bpy,work,ar,l,s) for ar,l in [(x,'all') for x in sorted({q[0] for q in L})]+L for s in S]
 with multiprocessing.Pool() as p:R=dict(zip([j[2:] for j in J],p.map(one,J,1)))
 for l in P['lessons']:
  if (l['area'],l['id']) not in L:continue
  on=[R[l['area'],'all',s] for s in S];off=[R[l['area'],l['id'],s] for s in S];k=l['check'];h=n//2;v=lambda q:[x[k] for x in q];dev,held=gate.better(v(off)[:h],v(on)[:h]),gate.better(v(off)[h:],v(on)[h:])
  reg=sorted({c for x,y in zip(off,on) for c in x if x[c] and not y[c]});ok,why=gate.accept(dev,held,len(reg),cost=gate.tokens(l));l.update(status='adopted' if ok else 'candidate',decision=why,evidence=dict(seeds=[s0,s0+n-1],without=f'{sum(v(off))}/{n}',with_lesson=f'{sum(v(on))}/{n}',dev=dev,held_out=held,regressions=reg));print(l['status'].upper(),l['id'],l['evidence']['without'],'->',l['evidence']['with_lesson'],why)
 (H/'playbook.json').write_text(json.dumps(P,indent=1,ensure_ascii=False)+'\n')
if __name__=='__main__':main(sys.argv[1:])
