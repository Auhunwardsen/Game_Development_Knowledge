#!/usr/bin/env python3
"""Do the recorded results still hold? Usage: verify.py                       fast: records agree with each other and with the current code
                                       verify.py --replay BPY_PYTHON N   rebuild N recorded briefs at random and require the same outcome"""
import json,pathlib,random,subprocess,sys,tempfile
H=pathlib.Path(__file__).resolve().parent;R=H.parent;sys.path[:0]=[str(H),str(R/'exams')]
import evidence,gate,run
def problems():
 valid=run.valid_codes();e=[];E=evidence.rounds();now=[x for x in E if x['code'] in valid];P=json.loads((H/'playbook.json').read_text(encoding='utf-8'))['lessons']
 if len(now)<8:e.append(f'only {len(now)} briefs recorded for the current exam code; run exams/run_all.sh')
 if len({x['seed'] for x in now})!=len(now):e.append('a seed was counted twice')
 for x in now[-8:]:
  if x['failed'] or x['missed_faults']:e.append(f"seed {x['seed']} failed {x['failed']+x['missed_faults']}")
 for l in P:
  v=l.get('evidence')
  if l.get('status')=='adopted':
   if not v or not gate.accept(v['dev'],v['held_out'],len(v['regressions']),cost=gate.tokens(l))[0]:e.append(l['id']+' is adopted without passing the gate')
 return e
def replay(bpy,n):
 import json as J
 valid=run.valid_codes();E=evidence.rounds();E=[x for x in E if x['code'] in valid];bad=0
 for x in random.sample(E,min(n,len(E))):
  with tempfile.TemporaryDirectory() as d:
   d=pathlib.Path(d)/str(x['seed'])
   for a in run.AREAS:
    c=[str(R/f'exams/make_{a}.py'),str(d),str(x['seed'])]
    if a in ('models','animations'): # all of them in one background Blender
     import app_guard;code,o=app_guard.run([bpy,*c],'blender',timeout=1800);assert code==0,o[-600:]
    else:subprocess.run([sys.executable,*c],check=True,capture_output=True)
   f=sorted(f'{k}/{n_}' for a in run.AREAS for k,o in run.grade_set(d,a).items() for n_,v in o.items() if not v['passed']);same=f==[k for k in x['failed'] if not k.startswith('runtime/')];bad+=not same;print('seed',x['seed'],'same outcome' if same else f'DIFFERENT {f}')
 return bad>0
if __name__=='__main__':
 if '--replay' in sys.argv:raise SystemExit(replay(sys.argv[2],int(sys.argv[3])))
 p=problems();print('OK' if not p else '\n'.join(p));raise SystemExit(bool(p))
