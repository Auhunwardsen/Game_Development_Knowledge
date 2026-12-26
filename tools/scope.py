"""How deeply each part of the skill tree has been tested. Usage: python3 tools/scope.py [--write]
Depth of a skill is the strongest evidence it has: written, read (a source), practiced (a drill or lab check), made (an asset exam), in engine, combined (several concepts in one result)."""
import json,pathlib,sys
R=pathlib.Path(__file__).resolve().parent.parent;S=R/'training/suite';LEVELS=['written','read','practiced','made','in engine','combined']
def depth(c,drills):
 o={}
 for i,v in c.items():
  e=v.get('exams',[]);ok=v['status']=='verified';k={x.split('/')[0] for x in e}
  o[i]=5 if ok and k&{'walking','blast'} else 4 if ok and 'runtime' in k else 3 if ok and e else 2 if i in drills or (ok and v.get('check')) else 1 if v.get('sources') else 0
 return o
def render():
 t=json.loads((S/'tree.json').read_text());c=json.loads((S/'concepts.json').read_text());d=depth(c,json.loads((S/'drills.json').read_text())['latest']);B=[n for n in t['nodes'] if n['parent']==t['root']];rows=[]
 L=['# Learning scope','','Each skill is counted once, at the deepest level it has reached. The aim is to move skills to the right. Engine checks run in Godot. For Unreal, only file conventions are checked, offline (`ue_pack/...`); nothing has run in the Unreal editor yet.','','| Tree branch | Skills | '+' | '.join(x.capitalize() for x in LEVELS)+' |','|---|'+'---|'*(len(LEVELS)+1)]
 for b in B:
  k=[i for i in c if i==b['id'] or i.startswith(b['id']+'/')];n=[sum(d[i]==x for i in k) for x in range(6)];rows.append((sum(n[2:])/len(k),b['title']));L.append(f"| {b['title']} | {len(k)} | "+' | '.join(map(str,n))+' |')
 n=[sum(v==x for v in d.values()) for x in range(6)];L+=[f"| **Total** | {len(d)} | "+' | '.join(map(str,n))+' |','','Hard floors for each retraining run, and the higher targets for local machines with 8 or more cores, are in agents/roles/retrain-curator.md.','','Next: the tree branches with the smallest share practiced or better are '+', '.join(x for _,x in sorted(rows)[:4])+'.','']
 return '\n'.join(L)
if __name__=='__main__':
 x=render()
 if '--write' in sys.argv:(R/'docs/LEARNING_SCOPE.md').write_text(x)
 print(x)
