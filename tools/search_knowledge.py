"""Dependency-free lexical retrieval for targeted agent context, not semantic inference."""
import argparse,re,pathlib,json
root=pathlib.Path(__file__).resolve().parent.parent
def search(query,limit=8):
 terms=[x.lower() for x in re.findall(r'[\w-]+',query) if len(x)>2]
 rows=[]
 for path in sorted(root.rglob('*.md')):
  if '.git' in path.parts:continue
  body=path.read_text(encoding='utf-8'); name=path.relative_to(root).as_posix()
  score=sum(5*name.lower().count(t)+min(12,body.lower().count(t)) for t in terms)
  if not score:continue
  lines=body.splitlines()
  best=max(range(len(lines)), key=lambda i:sum(t in lines[i].lower() for t in terms),default=0)
  rows.append(dict(path=name,score=score,excerpt='\n'.join(lines[max(0,best-1):best+2])))
 return sorted(rows,key=lambda x:(-x['score'],x['path']))[:limit]
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('query');p.add_argument('--limit',type=int,default=8);a=p.parse_args();print(json.dumps(search(a.query,a.limit),indent=2))
