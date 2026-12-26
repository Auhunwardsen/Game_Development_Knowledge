"""Grade a USDZ package and a Godot project folder from the finished files and the brief alone. Rules: the USDZ specification, and Godot's project and version control guides."""
import fnmatch,io,pathlib,re,struct,sys,zipfile
from PIL import Image
H=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(H))
SCENE=('.usd','.usda','.usdc');OTHER=('.usdz','.png','.jpg','.jpeg','.exr','.avif','.m4a','.mp3','.wav')
def text_scene(s):
 """File names a .usda scene asks for, without comments and quoted text; None if it is not such a scene."""
 if not s.startswith(b'#usda 1.0') or not re.search(rb'^\s*(def|over|class)\b',s,re.M):return None
 t=re.sub(r'""".*?"""|"(?:\\.|[^"\\\n])*"|\'(?:\\.|[^\'\\\n])*\'|#[^\n]*','',s.decode(),flags=re.S);return {a or c for a,c in re.findall(r'@@@(.*?)@@@|@([^@\n]*)@',t)}
def picture(d):
 try:Image.open(io.BytesIO(d)).load();return True
 except Exception:return False
def usdz(p,b):
 raw=pathlib.Path(p).read_bytes();C=[]
 with zipfile.ZipFile(p) as z:
  I=sorted(z.infolist(),key=lambda i:i.header_offset);assert I and z.testzip() is None,'damaged'
  bad=[]
  for i in I:
   n,e=struct.unpack_from('<HH',raw,i.header_offset+26);start=i.header_offset+30+n+e
   if i.compress_type!=zipfile.ZIP_STORED:bad.append(i.filename+' is compressed')
   if start%64:bad.append(i.filename+f' starts at {start}')
  C.append(('stored_and_aligned','; '.join(bad[:2]) or 'ok','no compression, and each file\'s data starts at a multiple of 64 bytes',not bad))
  first=I[0].filename.lower();odd=[i.filename for i in I if not i.filename.lower().endswith(SCENE+OTHER)];N=set(z.namelist());lost=[]
  for i in I:
   n=i.filename;d=z.read(i)
   if n.lower().endswith(SCENE):
    want=text_scene(d)
    if want is None:lost.append(n+' is not a readable text scene');continue # a binary scene could name missing files unseen, so it is refused here; Tier B opens it for real
    at=pathlib.PurePosixPath(n).parent;lost+=[w for w in sorted(want) if w and (at/w.split('[')[0]).as_posix() not in N]
   elif n.lower().endswith(('.png','.jpg','.jpeg')) and not picture(d):lost.append(n+' is not a picture')
  C.append(('scene_first_and_complete','; '.join(lost[:2]) or I[0].filename,'a text USD scene first, only scene, picture and sound files that open, and every file a scene names',first.endswith(SCENE) and not odd and not lost))
 return C
BINARY=('.png','.jpg','.jpeg','.tga','.exr','.hdr','.wav','.ogg','.mp3','.glb','.fbx','.blend','.psd','.flac','.m4a','.opus','.webp','.mp4','.ogv','.webm','.gltf_bin','.usdc','.usdz','.obj','.zip','.ktx2','.ttf','.otf')
def rules(f):return [l.strip() for l in f.read_text().splitlines() if l.strip() and not l.lstrip().startswith('#')] if f.is_file() else []
def ignored(n,R):
 """The simple .gitignore patterns used in game projects: folder/, /rooted, *.ext and !exceptions."""
 hit=False
 for r in R:
  neg=r.startswith('!');q=r.lstrip('!');folder=q.endswith('/');root=q.startswith('/') or '/' in q.rstrip('/');q=q.strip('/');parts=n.split('/')
  dirs=['/'.join(parts[:i]) for i in range(1,len(parts)+(not folder))];ok=any(fnmatch.fnmatchcase(x if root else x.rsplit('/',1)[-1],q) for x in dirs)
  if ok:hit=not neg
 return hit
TEXT=('.tscn','.tres','.gd','.godot','.cs','.gdshader','.gdshaderinc','.cfg','.json','.import','.gdextension')
PROGRAM=(b'\x7fELF',b'MZ',b'GDPC',b'\xcf\xfa\xed\xfe',b'\xca\xfe\xba\xbe');LIBRARY=('.so','.dll','.dylib') # an exported game under any name; add-on libraries may stay
def fits(n,q):
 """A .gitattributes pattern: without a slash it matches the file name anywhere, with one it matches the path, and * stops at a slash."""
 if '/' not in q.strip('/') and not q.startswith('/'):return fnmatch.fnmatchcase(n.rsplit('/',1)[-1],q)
 r=re.escape(q.lstrip('/')).replace(r'\*\*/','(?:.*/)?').replace(r'\*\*','.*').replace(r'\*','[^/]*').replace(r'\?','[^/]');return re.fullmatch(r,n) is not None
def game_project(p,b):
 d=pathlib.Path(p);assert (d/'project.godot').is_file(),'no project.godot';F=sorted(x.relative_to(d).as_posix() for x in d.rglob('*') if x.is_file());C=[];R=rules(d/'.gitignore')
 bad=[f for f in F if not all(re.fullmatch(r'\.?[a-z0-9_-]+(\.[a-z0-9_-]+)*',s) for s in f.split('/')) and not (f.endswith(('.cs','.csproj','.sln','.md')) and ' ' not in f) and not re.fullmatch(r'(LICENSE|COPYING|NOTICE)(\.txt)?',f.rsplit('/',1)[-1])];low={}
 for f in F:low.setdefault(f.lower(),[]).append(f)
 bad+=[' = '.join(v) for v in low.values() if len(v)>1];C.append(('names_safe_everywhere','; '.join(bad[:2]) or 'ok','lower-case names without spaces (C# files, .md and LICENSE may have capitals), and no two names that differ only by case',not bad))
 miss=[f'{f}: {q}' for f in F if f.endswith(TEXT) for q in re.findall(r'res://([^"\'\s:,)\]]+)',(d/f).read_text(errors='replace')) if q not in F and not (d/q).is_dir() and not set('%{')&set(q)];C.append(('paths_resolve','; '.join(miss[:2]) or 'ok','every res:// path names a file with exactly that spelling',not miss))
 bad=[f for f in F if f.split('/')[0] in ('build','.godot') or f.endswith(('.pck','.exe','.translation')) or not f.endswith(LIBRARY) and (d/f).open('rb').read(4).startswith(PROGRAM)]+[x for x in ('.godot/editor/cache.cfg','build/game.exe') if not ignored(x,R)];C.append(('generated_files_kept_out','; '.join(bad[:2]) or 'ok','.godot and build output are ignored and absent',not bad))
 lfs=[r.split()[0] for r in rules(d/'.gitattributes') if 'filter=lfs' in r.split()];bad=[f for f in F if f.lower().endswith(BINARY) and not any(fits(f,q) for q in lfs)];C.append(('binaries_in_lfs','; '.join(bad[:2]) or 'ok','every picture, sound and model matches an LFS rule in .gitattributes',not bad and any(f.lower().endswith(BINARY) for f in F)))
 return C
FAULTS=dict(usdz={'compressed':'stored_and_aligned','not_aligned':'stored_and_aligned','picture_comes_first':'scene_first_and_complete','forbidden_file_inside':'scene_first_and_complete','scene_is_not_usd':'scene_first_and_complete','binary_scene_hides_a_missing_file':'scene_first_and_complete','picture_is_text':'scene_first_and_complete'},
 game_project={'capitals_and_spaces':'names_safe_everywhere','two_names_one_file':'names_safe_everywhere','wrong_case_in_a_path':'paths_resolve','generated_folder_not_ignored':'generated_files_kept_out','build_output_committed':'generated_files_kept_out','sound_outside_lfs':'binaries_in_lfs','flac_outside_lfs':'binaries_in_lfs','exported_program_elsewhere':'generated_files_kept_out','missing_file_in_csharp':'paths_resolve'})
def safe(f,names):
 def g(p,b):
  try:return f(p,b)
  except Exception as e:return [(n,str(e)[:80] or type(e).__name__,'a readable package',False) for n in names]
 return g
GRADE={k:safe(f,list(dict.fromkeys(FAULTS[k].values()))) for k,f in dict(usdz=usdz,game_project=game_project).items()}
EXT=dict(usdz='.usdz',game_project='')
# ---- Tier B: real programs ----
def made(w):
 import json,make_pipeline as M
 M.main(w,7);return json.loads((w/'pipeline.json').read_text())
def openusd(w):
 import json,toolbox
 B=made(w);py=toolbox.find('usdchecker')
 if 'python' not in pathlib.Path(py).name:py=sys.executable
 (w/'open.py').write_text("import sys,json\nfrom pxr import Usd,UsdGeom\ntry:\n s=Usd.Stage.Open(sys.argv[1]);b=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default']).ComputeWorldBound(s.GetDefaultPrim()).ComputeAlignedRange().GetSize();print('R='+json.dumps([list(b),UsdGeom.GetStageMetersPerUnit(s),str(UsdGeom.GetStageUpAxis(s))]))\nexcept Exception as e:print('R=null')\n")
 def go(f):_,o=toolbox.sh(py,w/'open.py',w/f);m=re.search(r'^R=(.*)$',o,re.M);return json.loads(m[1]) if m else None
 r=go('usdz.usdz');bad=go('usdz--picture_comes_first.usdz');ok=bool(r) and all(abs(a-b)<1e-3 for a,b in zip(r[0],B['usdz']['size_m'])) and r[1:]==[1.0,'Y']
 return ok and bad is None,f"OpenUSD opens it at the right size {ok}; wrong first file refused {bad is None}"
def godot(w):
 import toolbox
 B=made(w)['game_project'];g=toolbox.find('godot')
 def go(d):
  toolbox.sh(g,'--headless','--path',d,'--import');c,o=toolbox.sh(g,'--headless','--path',d,'--quit-after','3');return c==0 and not re.search(r'ERROR|Failed',o)
 a,b=go(w/'game_project'),go(w/'game_project--wrong_case_in_a_path');return a and not b,f"project runs without errors {a}; wrong-case path reported {not b}"
TIER_B=[dict(id='usdz/openusd_opens',needs='usdchecker',run=openusd),dict(id='game_project/godot_runs',needs='godot',run=godot)]
