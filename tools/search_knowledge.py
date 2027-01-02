"""Word search over the guides. Prints the best few passages with file and line, not whole files. Not semantic: use technical words.
Usage: search_knowledge.py "physics timestep" [--limit 6] [--json] [--include-archives]
       search_knowledge.py "export glb from blender" --in docs/INDEX.md    only the matching parts of one long guide; the other headings by name
The entry pages, training records, datasets, experiments, logs, binaries and generated pages are left out unless --include-archives is given (curator only).
For the rule and test of a skill use tools/concepts.py --brief."""
import argparse,collections,json,math,os,pathlib,re
root=pathlib.Path(__file__).resolve().parent.parent
SKIP=('README.md','AGENTS.md','agents/DEPARTMENTS.md','agents/ROUTING.md','agents/roles','training','harness/datasets','harness/experiments','lab/batches','lab/previews','docs/FULL_SKILL_TREE.md','docs/CONCEPTS.md','docs/SCIENTIFIC_EVIDENCE.md','docs/RUN_LOG.md')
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
SAME=(('sound','audio'),('animation','motion'),('cloth','garment')) # craft words the guides use for each other
def parts(text):
 """[(heading, line number, text)]. Long sections are cut at paragraphs, list items and table rows, so one hit does not bring the whole table."""
 out=[];head='';at=0;fence=False;L=text.splitlines();block=[]
 def close():
  if any(x.strip() for x in block):out.append((head,at+1,'\n'.join(block).strip('\n')))
  block.clear()
 for i,x in enumerate(L):
  if x.startswith('```'):fence=not fence
  title=None if fence else re.match(r'#{1,6} (.+)',x)
  if title:close();head=title[1].strip();at=i+1;continue
  if not fence and (not x.strip() or re.match(r'([-*|]|\d+\.) ?',x)):close()
  if not block:at=i
  if x.strip() and not re.fullmatch(r'[|:\- ]+',x):block.append(x)
 close();return out
def inside(path,query,size=2500):
 """The best parts of one guide up to about `size` characters, in their own order, and the headings that were left out."""
 import sys;sys.path.insert(0,str(root/'harness'));import context
 P=parts(pathlib.Path(path).read_text(encoding='utf-8'));T=[collections.Counter(context.words(h+' '+x)) for h,_,x in P];everyday=json.loads((root/'harness/phrases.json').read_text(encoding='utf-8'))['words'];D=collections.Counter(w for t in T for w in t);Q=set(context.words(query));Q|={u for a,b in everyday.items() if Q&set(context.words(a)) for u in context.words(b)};Q|={v for u in Q for pair in SAME if u in pair for v in pair};n=len(T)
 score=[sum(math.log(1+n/D[w])*t[w]/(t[w]+1.2*(.25+.75*sum(t.values())/40)) for w in Q if w in t) for t in T];best=max(score,default=0);used=0;keep=set()
 for i in sorted(range(n),key=lambda i:-score[i]):
  if score[i]<=0 or score[i]<.25*best or keep and used+len(P[i][2])>size:continue
  keep.add(i);used+=len(P[i][2])
 return [P[i] for i in sorted(keep)],list(dict.fromkeys(h for h,*_ in P if h and h not in {P[i][0] for i in keep}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('query');p.add_argument('--limit',type=int,default=6);p.add_argument('--json',action='store_true');p.add_argument('--include-archives',action='store_true');p.add_argument('--in',dest='file');a=p.parse_args()
 if a.file:
  if not pathlib.Path(a.file).is_file():p.error(f'no file {a.file}')
  found,rest=inside(a.file,a.query);last=None
  for h,line,x in found:
   if h!=last:print(f'\n## {h}  ({a.file}:{line})' if h else f'({a.file}:{line})')
   last=h;print(x)
  if not found:print('nothing in this guide matches; try a heading below as the words')
  if rest:print('\nNot shown: '+'; '.join(rest))
  raise SystemExit
 R=search(a.query,a.limit,a.include_archives)
 print(json.dumps(R,indent=1) if a.json else '\n'.join(f"{r['path']}:{r['line']}  {r['excerpt']}" for r in R) or 'nothing found; try other technical words')
