#!/usr/bin/env python3
"""The technical standard for one job: rows that fit in full, every other row by title. Nothing is waived: an audit still judges them all (tools/skill_gate.py).
Usage: standards.py "fix clipping skirt on the archer" [-n 8]     standards.py A39 P03 4     standards.py --all"""
import argparse,collections,math,pathlib,re,sys
R=pathlib.Path(__file__).resolve().parents[1];sys.path[:0]=[str(R/'tools'),str(R/'harness')]
import context,skill_gate

def rows():
 """{ID: (title, full text)} for the numbered sections, the deep check, the additions and the production standard."""
 body,deep=(R/'docs/TECHNICAL_STANDARD.md').read_text(encoding='utf-8').split('# CRITICAL DIRECTIVE',1);S=skill_gate.standard();out={}
 text={m[1]:m[2].strip() for m in re.finditer(r'(?ms)^## (\d+)\. [^\n]+\n(.*?)(?=^## |\Z)',body)}
 for k,v in S.items():
  i=k.split('/',1)[1];c=v['concept']
  if i.isdigit():out[i]=(c,text[i])
  elif i.startswith('deep-'):t=re.match(r'\*\*(.+?):?\*\*:?\s*(.*)',c,re.S);out[i]=(t[1].rstrip(':'),t[2])
  else:
   title,why=(re.split(r'(?<=\w)\. ',c,maxsplit=1)+[''])[:2];out[i]=(title.rstrip('.'),f"{why} Check: {v['verification_check']}")
 return out
def rank(q,S):
 T={i:collections.Counter(context.words(t+' '+t+' '+t+' '+x)) for i,(t,x) in S.items()};D=collections.Counter(w for t in T.values() for w in t);Q=set(context.words(q));n=len(T)
 for k in context.subjects(q):Q|=set(context.words(k.rsplit('/',1)[1].replace('-',' ')))
 score={i:sum(math.log(1+n/D[w])*t[w]/(t[w]+1.2*(.25+.75*sum(t.values())/60)) for w in Q if w in t) for i,t in T.items()}
 return [i for i in sorted(score,key=lambda i:-score[i]) if score[i]>0]
def main(argv=None):
 a=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);a.add_argument('what',nargs='*');a.add_argument('-n',type=int,default=8);a.add_argument('--all',action='store_true');x=a.parse_args(argv);S=rows()
 if x.all:best=list(S)
 elif x.what and all(w in S for w in x.what):
  for i in x.what:print(f'{i}. {S[i][0]}\n{S[i][1]}')
  return 0
 elif not x.what:a.error('give a request, row IDs or --all')
 else:best=rank(' '.join(x.what),S)[:x.n]
 for i in best:print(f'{i}. {S[i][0]}\n{S[i][1]}')
 rest=[i for i in S if i not in best]
 if rest:print('\nThe other rows by title. Read one that touches your work with standards.py ID:\n'+'\n'.join(f'{i} {S[i][0]}' for i in rest))
 return 0
if __name__=='__main__':sys.exit(main())
