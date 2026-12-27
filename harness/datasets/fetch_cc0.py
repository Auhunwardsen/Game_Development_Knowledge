#!/usr/bin/env python3
"""CC0 props from Poly Haven, at most 1k textures, without hoarding. Needs no packages. Powered by Poly Haven (https://polyhaven.com).
Usage: fetch_cc0.py [--count 12]             list the varied set a study would use, with sizes; downloads no model
       fetch_cc0.py --asset NAME --out DIR   fetch the one asset the current scene needs; delete DIR once it is imported or baked
A study of several props never stays on disk: extract_blender.py --cc0 calls study() here, which works in a temporary folder and deletes it at the end, also after an error.
Sizes are checked before anything is downloaded. DIR must be outside this repository or ignored by Git. One retry per file, then it stops."""
import argparse,contextlib,hashlib,json,pathlib,shutil,subprocess,sys,tempfile,time,urllib.parse,urllib.request
R=pathlib.Path(__file__).resolve().parents[2];PREFIX='gdk_cc0_';RES='1k';API='https://api.polyhaven.com';HOSTS=('api.polyhaven.com','dl.polyhaven.org')
AGENT='GameDevKnowledge/1.0 (local CC0 craft baseline)';MAX_FILE=60<<20;MAX_ALL=400<<20
KINDS=('containers','tools','seating','electronics','lighting','table','appliances','instrument','industrial','shelves','dishes','office','structures','wall decoration','decorative') # one prop each, in this order
SKIP={'plants','trees','rocks','ground cover','flowers','grass','food','nature','rigged','creature','potted plants','succulent','buildings'} # built with other methods than props
class FetchError(RuntimeError):pass
def get(url,limit=MAX_FILE):
 u=urllib.parse.urlsplit(url)
 if u.scheme!='https' or u.hostname not in HOSTS:raise FetchError(f'refused address {url}')
 for last in (False,True):
  try:
   with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':AGENT}),timeout=60) as r:
    if urllib.parse.urlsplit(r.url).hostname not in HOSTS:raise FetchError(f'{url} led to another host')
    b=r.read(limit+1)
   if len(b)>limit:raise FetchError(f'{url} is larger than {limit>>20} MB')
   return b
  except OSError as e:
   if last:raise FetchError(f'{url}: {e}')
   time.sleep(2)
def choose(assets,n):
 """The most downloaded prop per kind; never the same one, nor two from one name family (box_01, box_02)."""
 o=[];fam=set();ok={k:v for k,v in assets.items() if v.get('type')==2 and not SKIP&set(v['categories']) and 200<=(v.get('polycount') or 0)<=150000}
 for kind in KINDS*2:
  if len(o)>=n:break
  for k in sorted((k for k,v in ok.items() if kind in v['categories']),key=lambda k:(-ok[k].get('download_count',0),k)):
   f=k.lower().rstrip('0123456789_')
   if k not in o and f not in fam:o.append(k);fam.add(f);break
 return o
def allowed(path):
 """Outside this repository, or ignored by Git."""
 p=pathlib.Path(path).resolve();return not p.is_relative_to(R) or subprocess.run(['git','-C',str(R),'check-ignore','-q',str(p)+'/x.blend'],capture_output=True).returncode==0
def inside(base,rel):
 p=(base/rel).resolve()
 if not p.is_relative_to(base.resolve()):raise FetchError(f'unsafe file name {rel}')
 return p
def plan(assets,names):
 """[(name, files, map names of the glTF version, bytes)], read from the file lists alone. Too much in all is refused here, before any download."""
 o=[]
 for k in names:
  f=json.loads(get(f'{API}/files/{urllib.parse.quote(k)}'));b=f['blend'][RES]['blend'];L=[(k+'.blend',b),*b.get('include',{}).items()];g=f.get('gltf',{}).get(RES,{}).get('gltf',{}).get('include',{});o.append((k,L,sorted(pathlib.PurePosixPath(n).name for n in g if n.startswith('textures/')),sum(x['size'] for _,x in L)))
 big=[f'{k}/{r}' for k,L,_,_ in o for r,x in L if x['size']>MAX_FILE];total=sum(q[3] for q in o)
 if big or total>MAX_ALL:raise FetchError(f'too large, nothing downloaded: {total>>20} MB in all, limit {MAX_ALL>>20}; single files over {MAX_FILE>>20} MB: {big}')
 return o
def download(assets,P,out):
 for k,L,maps,_ in P:
  d=pathlib.Path(out)/k
  for rel,x in L:
   q=inside(d,rel);data=get(x['url'])
   if hashlib.md5(data).hexdigest()!=x['md5']:raise FetchError(f'{k}/{rel}: checksum differs')
   q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(data)
  (d/(k+'.source.json')).write_text(json.dumps(dict(source='Poly Haven',license='CC0',author=', '.join(assets[k]['authors']),url='https://polyhaven.com/a/'+k,kinds=assets[k]['categories'],gltf_maps=maps),indent=1)+'\n')
def models():return json.loads(get(API+'/assets?type=models'))
def sweep(now=None):
 """Remove study folders left by a run that was killed. Only folders this helper names, and only after an hour, so a running study is safe."""
 for p in pathlib.Path(tempfile.gettempdir()).glob(PREFIX+'*'):
  try:
   if p.is_dir() and not p.is_symlink() and (now or time.time())-p.stat().st_mtime>3600:shutil.rmtree(p)
  except OSError as e:print('could not remove',p,type(e).__name__)
@contextlib.contextmanager
def study(count):
 """A temporary folder with a varied set of props. It is gone when the block ends, whatever happens inside."""
 if not 1<=count<=15:raise FetchError('a study has 1 to 15 props')
 sweep();d=pathlib.Path(tempfile.mkdtemp(prefix=PREFIX))
 try:a=models();download(a,plan(a,choose(a,count)),d);yield d
 finally:
  for wait in (0,1,3): # a scanner may hold a file for a moment
   time.sleep(wait);shutil.rmtree(d,ignore_errors=True)
   if not d.exists():break
  else:raise FetchError(f'could not delete {d}; delete it by hand')
def main(a=None):
 p=argparse.ArgumentParser(description=__doc__.split('\n')[0]);p.add_argument('--count',type=int,default=12);p.add_argument('--asset');p.add_argument('--out');o=p.parse_args(a)
 if bool(o.asset)!=bool(o.out):raise SystemExit('--asset NAME and --out DIR belong together')
 if not 1<=o.count<=15:raise SystemExit('--count is 1 to 15')
 if o.out and not allowed(o.out):raise SystemExit(f'{o.out} would be tracked by Git; nothing fetched')
 A=models()
 if o.asset and o.asset not in A:raise SystemExit(f'no model named {o.asset}')
 P=plan(A,[o.asset] if o.asset else choose(A,o.count))
 for k,_,_,n in P:print(k,round(n/1e6,1),'MB')
 if o.asset:download(A,P,o.out);print('saved in',o.out,'- delete it once the asset is imported or baked')
if __name__=='__main__':
 try:main()
 except FetchError as e:sys.exit(f'STOPPED {e}')
