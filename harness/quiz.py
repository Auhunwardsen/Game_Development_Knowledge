#!/usr/bin/env python3
"""Exact-answer quiz from the checked example set. No partial credit.
  quiz.py make N DIR [SEED]                questions.txt without answers, and key.json (do not open before answering)
  quiz.py grade DIR ANSWERS.json LABEL     compare exactly, log to quiz_log.jsonl
  quiz.py finder DIR                       is the right answer in the first four references of the context pack?"""
import datetime,json,pathlib,random,sys
H=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(H),str(H/'datasets')]
import build
def same(a,b):
 a,b=(str(v).strip().strip('"&').lower() for v in (a,b))
 try:return abs(float(a)-float(b))<1e-6
 except ValueError:return a==b
def main(a):
 d=pathlib.Path(a[1] if a[0]!='make' else a[2])
 if a[0]=='make':
  r=random.Random(a[3] if len(a)>3 else None);D=build.load();F={b:[x for x in v if x['kind']=='fact' and x['answer'].lower() not in ('true','false','0','0.0','1','1.0')] for b,v in D.items()};B=[b for b in F if F[b]];K=[];n=int(a[1])
  while len(K)<n:
   for b in B:
    if len(K)<n and F[b]:K.append(F[b].pop(r.randrange(len(F[b]))))
  d.mkdir(parents=True,exist_ok=True);(d/'questions.txt').write_text(''.join(f"{i+1}. {x['q']} ({x['text']})\n" for i,x in enumerate(K)));(d/'key.json').write_text(json.dumps(K));print((d/'questions.txt').read_text())
 elif a[0]=='grade':
  K=json.loads((d/'key.json').read_text());A=json.loads(pathlib.Path(a[2]).read_text());R=[same(A.get(str(i+1),''),x['answer']) for i,x in enumerate(K)];o=dict(date=str(datetime.date.today()),label=a[3],right=sum(R),of=len(K),missed=[dict(q=x['q'],answered=A.get(str(i+1)),right=x['answer']) for i,(x,v) in enumerate(zip(K,R)) if not v],ids=[x['id'] for x in K],results=[int(v) for v in R])
  with open(H/'quiz_log.jsonl','a') as f:f.write(json.dumps(o,ensure_ascii=False)+'\n')
  print(o['right'],'/',o['of'])
 else:
  import context
  K=json.loads((d/'key.json').read_text());R=[any(z['id']==x['id'] for z in context.references(x['q'],4)) for x in K];print(sum(R),'/',len(K));(d/'found.json').write_text(json.dumps([int(v) for v in R]))
if __name__=='__main__':main(sys.argv[1:])
