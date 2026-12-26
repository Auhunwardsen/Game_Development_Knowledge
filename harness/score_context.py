#!/usr/bin/env python3
"""Repeatable retrieval score, for comparing versions of the repository. Uses only requests that are already open, so it measures change and never proves a gain. Everyday wording is learned from these same requests, so those rows now show memory, not finding.
Usage: score_context.py [OUT.json]"""
import json,pathlib,sys
H=pathlib.Path(__file__).resolve().parent;R=H.parent;sys.path[:0]=[str(H),str(R/'tools')]
import concepts,context
def main(out=None):
 x=context.Index();w=context.weights();t,c,_=concepts.load();o={}
 for f in ('retrieval_tasks.json','sealed_requests_2.json'):
  T=json.loads((H/f).read_text());hit=context.score(context.everyday(x) or x,T,w);b=[]
  for q,G in T:
   s=concepts.brief(t,c,q);b.append(int(any('/'+g+')' in s or '/'+g+']' in s for g in G)))
  o[f]=dict(requests=len(T),context_top8=sum(hit),brief_finds_right_skill=sum(b),brief_average_characters=round(sum(len(concepts.brief(t,c,q)) for q,_ in T)/len(T)))
 s=json.dumps(o,indent=1);print(s)
 if out:pathlib.Path(out).write_text(s+'\n')
if __name__=='__main__':main(*sys.argv[1:2])
