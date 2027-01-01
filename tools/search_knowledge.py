"""Word search over the guides. Prints the best few passages with file and line, not whole files. Not semantic: use technical words.
Usage: search_knowledge.py "physics timestep" [--limit 6] [--json] [--include-archives]
The entry pages, training records, datasets, experiments, logs, binaries and generated pages are left out unless --include-archives is given (curator only).
For the rule and test of a skill use tools/concepts.py --brief."""
import argparse,json,math,os,pathlib,re
root=pathlib.Path(__file__).resolve().parent.parent
SKIP=('README.md','AGENTS.md','agents','training','harness/datasets','harness/experiments','assets','lab/previews','docs/FULL_SKILL_TREE.md','docs/CONCEPTS.md','docs/SCIENTIFIC_EVIDENCE.md','docs/RUN_LOG.md','docs/UPGRADE_CHECKPOINT.md','archive')
NEVER={'.git','.godot','__pycache__','node_modules','.venv','recordings','rerun','local-private'}
def files(archives=False):
 """Markdown everywhere allowed; with archives also the JSON, JSONL and CSV records."""
 for d,ds,fs in os.walk(root):
  r=pathlib.Path(d).relative_to(root).as_posix();ds[:]=sorted(x for x in ds if x not in NEVER and (archives or (x if r=='.' else r+'/'+x) not in SKIP))
  for f in sorted(fs):
   n=f if r=='.' else r+'/'+f
   if f.endswith(('.md','.json','.jsonl','.csv') if archives else '.md') and (archives or n not in SKIP):yield n
def search(query,limit=6,archives=False,width=240):
 terms=list(dict.fromkeys(x[:-1] if len(x)>4 and x.endswith('s') and not x.endswith('ss') else x for x in re.findall(r'[a-z0-9]+',query.lower()) if len(x)>2 or x.isdigit()));T=[];rows=[]
 for n in files(archives):
  L=(root/n).read_text(encoding='utf-8',errors='replace').splitlines();low=[x.lower() for x in L];T.append((n,L,low,{t:sum(t in x for x in low) for t in terms}))
 df={t:sum(bool(c[t]) for *_,c in T) for t in terms}
 idf={t:math.log(1+len(T)/(1+df[t])) for t in terms}
 for n,L,low,c in T:
  have=[t for t in terms if c[t] or t in n.lower()]
  if not have:continue
  hit=lambda i:sum(idf[t] for t in terms if t in low[i])/(1+len(L[i])/900);i=max(range(len(L)),key=hit) if L else 0
  score=sum(idf[t]*(min(c[t],6)/6+3*(t in n.lower())) for t in have)*(len(have)/len(terms))**2+2*(hit(i) if L else 0)
  s=L[i].strip() if L else ''
  if len(s)>width:
   k=min((x for t in terms if (x:=s.lower().find(t))>=0),default=0);a=max(0,min(k-width//3,len(s)-width));s=('...' if a else '')+s[a:a+width].strip()+('...' if a+width<len(s) else '')
  rows.append(dict(path=n,line=i+1,score=round(score,2),excerpt=s))
 return sorted(rows,key=lambda x:(-x['score'],x['path']))[:limit]
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('query');p.add_argument('--limit',type=int,default=6);p.add_argument('--json',action='store_true');p.add_argument('--include-archives',action='store_true');a=p.parse_args();R=search(a.query,a.limit,a.include_archives)
 print(json.dumps(R,indent=1) if a.json else '\n'.join(f"{r['path']}:{r['line']}  {r['excerpt']}" for r in R) or 'nothing found; try other technical words')
