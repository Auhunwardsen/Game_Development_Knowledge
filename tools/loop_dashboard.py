#!/usr/bin/env python3
"""Show how the learning loop is doing. Read-only. Usage: loop_dashboard.py [--history FILE] [--json]
Reads logs/loop_history.jsonl, and the skills in training/suite/tree.json and concepts.json. No history yet is not an error.
fail = gate_fail, agent_error, violation or noop. other = rate_limited, quota or interrupted; these do not count for the pass rate or the average time."""
import argparse,collections,json,math,pathlib
from pick_random_prompt import HISTORY,MODES,S,UNCOUNTED,history
def number(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>=0
def group(o):return 'other' if o in UNCOUNTED else o if o in ('pass','timeout') else 'fail'
def report(path=HISTORY):
 H,skipped=history(path);n=collections.Counter(group(x['outcome']) for x in H);M={}
 for m in [*MODES,*sorted({x['mode'] for x in H}-set(MODES))]:
  X=[x for x in H if x['mode']==m and x['outcome'] not in UNCOUNTED];T=[x['duration_s'] for x in X if number(x.get('duration_s'))]
  M[m]=dict(runs=len(X),passed=sum(x['outcome']=='pass' for x in X),pass_rate=round(sum(x['outcome']=='pass' for x in X)/len(X),3) if X else None,average_s=round(sum(T)/len(T),1) if T else None)
 bad=collections.Counter(x['skill'] for x in H if group(x['outcome']) in ('fail','timeout'));t=json.loads((S/'tree.json').read_text());c=json.loads((S/'concepts.json').read_text());s=collections.Counter(v['status'] for v in c.values());counted=len(H)-n['other']
 return dict(history=str(path),found=pathlib.Path(path).is_file(),runs=len(H),**{k:n[k] for k in ('pass','fail','timeout','other')},pass_rate=round(n['pass']/counted,3) if counted else None,outcomes=dict(sorted(collections.Counter(x['outcome'] for x in H).items())),modes=M,
  failing_skills=[dict(skill=k,failures=v) for k,v in sorted(bad.items(),key=lambda x:(-x[1],x[0]))[:5]],skills=sum(x['parent'] is not None for x in t['nodes']),verified=s['verified'],draft=s['draft'],skipped_lines=skipped)
def show(r):
 rate=lambda x:'n/a' if x is None else f'{x:.0%}'
 L=[f"Runs {r['runs']}: pass {r['pass']}, fail {r['fail']}, timeout {r['timeout']}, other {r['other']}. Pass rate {rate(r['pass_rate'])}."] if r['found'] else [f"No history yet ({r['history']})."]
 if r['outcomes']:L.append('Outcomes: '+', '.join(f'{k} {v}' for k,v in r['outcomes'].items()))
 L+=['',f"{'Mode':<22}{'Runs':>5}{'Pass':>6}{'Rate':>6}{'Average':>10}"]+[f"{m:<22}{v['runs']:>5}{v['passed']:>6}{rate(v['pass_rate']):>6}{'n/a' if v['average_s'] is None else str(v['average_s'])+' s':>10}" for m,v in r['modes'].items()]
 L+=['','Skills that fail most:']+([f"  {x['failures']}  {x['skill']}" for x in r['failing_skills']] or ['  none']);L+=['',f"Skills {r['skills']}: verified {r['verified']}, draft {r['draft']}"]
 return '\n'.join(L+([f"Skipped {r['skipped_lines']} unusable lines"] if r['skipped_lines'] else []))
def main(a=None):
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('--history',type=pathlib.Path,default=HISTORY);p.add_argument('--json',action='store_true');a=p.parse_args(a);r=report(a.history);print(json.dumps(r,indent=1) if a.json else show(r))
if __name__=='__main__':main()
