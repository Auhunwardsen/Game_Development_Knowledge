#!/usr/bin/env python3
"""The checked example set. Every example comes word for word from an openly licensed official source and can be traced to it.
  build.py fetch SRC [--newest]     download the sources at their pinned versions (--newest: move the pins forward; --packages: published packages only, for a session that may not read other Git repositories)
  build.py init SRC PER_BRANCH      first balanced set
  build.py grow SRC [PERCENT]       add at least PERCENT (default 2) new examples, in every tree branch that still has some
  build.py check                    rules that must always hold
  build.py audit SRC N              pick N examples at random and require the same question and answer in the source"""
import collections,datetime,hashlib,json,math,pathlib,random,re,shutil,subprocess,sys,zipfile
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H));I=H/'items';G=H/'growth.json';SO=H/'sources.json'
MIN_TOTAL,MIN_BRANCH,MIN_GROWTH,FACTS=10000,500,2.,.25
def load():return {p.stem:[json.loads(l) for l in p.read_text(encoding='utf-8').splitlines()] for p in sorted(I.glob('*.jsonl'))}
def split(x):
 """Whole classes, pages or modules go to one side, so near-twins never sit in both training and test."""
 o=x['answer'].rsplit('.',1)[0] if x['kind']=='lookup' and '.' in x['answer'] else x['q'].split(' of ')[-1].rsplit('.',1)[0] if x['kind']=='fact' else x['path'];k=int(hashlib.sha256((x['source']+'|'+o).encode()).hexdigest(),16)%10;return 'train' if k<5 else 'val' if k<7 else 'test'
def order(P):
 """Take turns between sources, so no single manual dominates a branch."""
 S=collections.defaultdict(list)
 for x in sorted(P,key=lambda x:x['id']):S[x['source'],x['kind']=='fact'].append(x)
 o=[];n=0
 while any(S.values()):
  for k in sorted(S):
   if not S[k]:continue
   if k[1] and n+1>FACTS*(len(o)+1) and any(v for q,v in S.items() if not q[1]):continue
   o.append(S[k].pop(0));n+=k[1]
 return o
def save(D):
 I.mkdir(exist_ok=True)
 for b,v in D.items():(I/(b+'.jsonl')).write_text(''.join(json.dumps({k:x[k] for k in ('id','kind','q','answer','text','source','path')},ensure_ascii=False)+'\n' for x in v),encoding='utf-8')
def pools(S,have):
 import extract
 P=collections.defaultdict(list)
 for x in extract.pool(S):
  if x['id'] not in have and not re.search(r'this this|\b(the|a|an|its|return|base|task.s) this\b|deprecated|removed in v|internal use|internal version|twisted|@ivar|override (this|in)',x['q'],re.I):P[x['branch']].append(x) # junk seen in samples of new examples
 return {b:order(v) for b,v in P.items()}
def note(before,D,left,missing=()):
 g=json.loads(G.read_text(encoding='utf-8')) if G.exists() else [];n=sum(map(len,D.values()));g.append(dict(date=str(datetime.date.today()),total=n,added=n-before,percent=round(100*(n-before)/before,3) if before else None,per_branch={b:len(v) for b,v in D.items()},still_available=left,**({'not_downloaded':sorted(missing)} if missing else {}),sources={k:v['version'] for k,v in json.loads(SO.read_text(encoding='utf-8')).items()}));G.write_text(json.dumps(g,indent=1)+'\n',encoding='utf-8');print(json.dumps({k:g[-1][k] for k in ('total','added','percent')}))
def absent(S):
 return [k for k,v in json.loads(SO.read_text(encoding='utf-8')).items() if not (pathlib.Path(S)/('blender.jsonl' if k=='blender' else v['folder'])).exists()]
def grow(S,pc):
 D=load();n=sum(map(len,D.values()));P=pools(S,{x['id'] for v in D.values() for x in v});seen={x['q'] for v in D.values() for x in v};add=0
 for b,v in D.items():
  t=[x for x in P.get(b,[]) if x['q'] not in seen][:math.ceil(len(v)*pc/100)];v+=t;add+=len(t);P[b]=[x for x in P.get(b,[]) if x not in t] if t else P.get(b,[])
  if len(P[b])<len(v)*.1:print('SOON EMPTY',b,len(P[b]),'left: add a new openly licensed source')
 for b in sorted(P,key=lambda b:-len(P[b])): # a branch that ran out is made up elsewhere, and named above
  while add<math.ceil(n*pc/100) and P[b]:D[b].append(P[b].pop(0));add+=1
 if add<math.ceil(n*pc/100):raise SystemExit(f'only {add} new examples left; add sources before this run can count')
 save(D);note(n,D,{b:len(P.get(b,[])) for b in D},absent(S))
def check():
 e=[];D=load();S=json.loads(SO.read_text(encoding='utf-8'));g=json.loads(G.read_text(encoding='utf-8'));n=sum(map(len,D.values()));A=[x for v in D.values() for x in v]
 import extract
 if str(H.parent) not in sys.path:sys.path.insert(0,str(H.parent))
 import training_guard
 e+=training_guard.check_dataset_sources(S)+training_guard.check_dataset_items(D)
 if set(D)!=set(extract.B.values()):e.append('a tree branch has no examples')
 if n<MIN_TOTAL:e.append(f'only {n} examples')
 e+=[f'{b} has only {len(v)}' for b,v in D.items() if len(v)<MIN_BRANCH];e+=[f'{b} is over {FACTS:.0%} default-value questions' for b,v in D.items() if sum(x['kind']=='fact' for x in v)>FACTS*len(v)+1]
 if len({x['id'] for x in A})!=n or len({x['q'].lower() for x in A})!=n:e.append('repeated example')
 if any(x['source'] not in S or not x['answer'] or not x['path'] for x in A):e.append('example without source, place or answer')
 if any(not v.get('license') or not v.get('version') or not v.get('credit') for v in S.values()):e.append('source without license, version or credit')
 if g[-1]['total']!=n:e.append('growth log does not match the files')
 e+=[f"run {i+1} grew only {x['percent']}%" for i,x in enumerate(g) if i and x['percent']<MIN_GROWTH];return e
def fetch(S,newest,packages=False):
 S=pathlib.Path(S);S.mkdir(parents=True,exist_ok=True);J=json.loads(SO.read_text())
 for k,v in J.items():
  if packages and not v['repo'].startswith('pip:'):continue
  if k=='blender':print('blender: run BPY_PYTHON harness/datasets/extract_blender.py',S/'blender.jsonl');continue
  if v['repo'].startswith('pip:'): # a published package: unpacked and parsed, never installed or run
   n=v['repo'][4:].split('==')[0];w=S/'wheels'/n;w.mkdir(parents=True,exist_ok=True);subprocess.run([sys.executable,'-m','pip','download','-q','--no-deps','--only-binary',':all:','-d',str(w),n if newest else f"{n}=={v['version']}"],check=True)
   f=max(w.glob('*.whl'),key=lambda f:f.stat().st_mtime);v['version']=f.name.split('-')[1];v['repo']=f"pip:{n}=={v['version']}";shutil.rmtree(S/v['folder'],ignore_errors=True);zipfile.ZipFile(f).extractall(S/v['folder']);print(k,v['version']);continue
  d=S/v['folder'];r=lambda *a:subprocess.run(['git','-C',str(d),*a],check=True,capture_output=True,text=True,encoding='utf-8',errors='replace').stdout.strip()
  if not d.exists():
   d.mkdir();r('init','-q');r('config','gc.auto','0');r('remote','add','origin',v['repo']);r('config','remote.origin.promisor','true');r('config','remote.origin.partialclonefilter','blob:none');r('sparse-checkout','set','--no-cone',*v['sparse'])
  r('fetch','-q','--depth','1','--filter=blob:none','origin','HEAD' if newest else v['version']);r('checkout','-q','FETCH_HEAD');v['version']=r('rev-parse','HEAD');print(k,v['version'][:9])
 SO.write_text(json.dumps(J,indent=1)+'\n')
def main(a):
 if a[0]=='fetch':fetch(a[1],'--newest' in a,'--packages' in a)
 elif a[0]=='init':
  if G.exists():raise SystemExit('already started; use grow')
  P=pools(a[1],set());D={b:v[:int(a[2])] for b,v in P.items()};save(D);note(0,D,{b:len(P[b])-len(D[b]) for b in D})
 elif a[0]=='grow':grow(a[1],float(a[2]) if len(a)>2 else MIN_GROWTH)
 elif a[0]=='check':e=check();print('OK' if not e else '\n'.join(e));return bool(e)
 elif a[0]=='audit':
  import extract
  P={x['id']:x for x in extract.pool(a[1])};J=json.loads(SO.read_text());here=set(J)-set(absent(a[1]));L=[x for v in load().values() for x in v];K=[x for x in L if x['source'] in here];A=random.sample(K,min(int(a[2]),len(K)))
  if len(K)<len(L):print(f'NOT CHECKED: {len(L)-len(K)} of {len(L)} examples, because these sources are not downloaded: '+', '.join(sorted(set(J)-here)))
  bad=[x['id'] for x in A if x['id'] not in P or P[x['id']]['answer']!=x['answer']];print(f'{len(A)-len(bad)} of {len(A)} match their source');return bool(bad)
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
