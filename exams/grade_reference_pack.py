"""Grade a reference pack (a folder with reference_manifest.json and its pictures) against its resolved_spec.json. grade_reference_pack.py FOLDER SPEC.json [--save FILE]; exit 1 when a check fails.
Limits come from reference.*, sizes from reference_brief.dimensions_m, the form from harness/schemas/reference_manifest.schema.json. Sharpness, size and likeness are measured again from the files with code of its own; the numbers in the manifest are only compared.
 manifest_schema: the form of the manifest. core_view_count: core_views_min to core_views_max pictures; planned views count only when source_mode is autonomous_lookup and no local picture or video is there; detail_bank_max when it is set.
 one_variant: every declared variant is the same; pictures without one are counted in the value. core_quality: short side, sharpness (floor, and sharpness_source_ratio_min of the median of the frames from the same video), and the numbers in the manifest agree with the file (px exact, sharpness 15%, hash duplicate_distance_max bits).
 core_not_duplicates: no two core views show the same picture, also after recompressing, resizing, brightening, blurring, a crop of up to 8% per side or a mirror flip. A flipped copy counts as a duplicate because it adds nothing and puts details on the wrong side; the other side of a symmetric object is a new picture and passes.
 core_angles: no known angle twice (left, right and side are three angles; each of them covers side), every wanted angle is there or planned, none planned that is there. core views without a known angle cover nothing and are counted in the value.
 no_raw_video: every core view is one still picture by its content, not only its ending, and a video frame names its video and second. The ending may name another picture format.
 blueprints_used: every blueprint in the folder (by file name or a folder called blueprints) is a view, under its own name or, when that name has characters a path may not have, as a copy with the same bytes; crops lie inside the drawing; sizes agree with the brief to 2%; meters_per_px fits the sizes. For weapons drawings of the inside must stay out.
 lookups_within_budget: ambiguity_lookups_max, detail bank first, link and license for each answer and for each core view from a lookup (in provenance_notes, with the name of the file), and for weapons only outside views.
 clean_paths: relative names, inside the folder, the file exists, listed once; plain https links; no private path in the notes. A bad path is counted, never repeated.
SHARPNESS: gray (on white where see-through), longest side 512 px, variance of the Laplacian / variance of the picture. HASH: 9 x 8 gray, a bit is 1 where the right neighbor is brighter, row by row. DIFFERENCE: 32 x 32 gray, both at mean 0 and deviation 1, mean difference, lowest over small crops. Same picture: difference at most duplicate_difference_max, also mirrored; or at most 2.5 times that with a hash distance within duplicate_distance_max, not mirrored.
Cannot prove: that the pictures show the same object, that angle, part or variant tags are true, that sizes are right, who owns a picture or whether a license note is true, that noise is not taken for sharpness, that a smear in one direction is seen (it lowers the score far less than a soft lens), that a declared weapon view is harmless beyond its words. Numbers of the detail bank are not measured again."""
import collections,functools,hashlib,io,pathlib,re,statistics,subprocess,sys
import numpy as np
from PIL import Image,ImageOps
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]/'tools'))
from resolve_spec import check_document,parse
from grade_character_rig import Skip,broken,judge,once
from grade_lookdev import plain
from grade_uv_forensics import Unfit,need,show
CHECKS=['manifest_schema','core_view_count','one_variant','core_quality','core_not_duplicates','core_angles','no_raw_video','blueprints_used','lookups_within_budget','clean_paths']
PATH=re.compile(r'(?!(?:.*/)?\.\.?(?:/|$))[A-Za-z0-9_][A-Za-z0-9_ ./-]*');URL=re.compile(r'https://[A-Za-z0-9-]+(\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}(/[^\s@?#\\\x00-\x1f]*)?')
PRIVATE=re.compile(r'(?:^|[\s"\'(=:])(?:/(?!/)\S|~/|\\\\)|\b[A-Za-z]:[\\/](?!/)|file:/',re.I)
PLAN=re.compile(r'blueprint|orthographic|(?:^|[^a-z])ortho(?:$|[^a-z])|schematic|technical.?drawing|three.?view',re.I)
GUN=re.compile(r'\b(weapon|gun|rifle|pistol|revolver|shotgun|carbine|smg|firearm|grenade|launcher|rocket|missile|mortar|bomb|mine|warhead|cannon|explosive)s?\b',re.I)
INSIDE=re.compile(r'\b(internals?|inside|inner|mechanisms?|cut ?away|cross ?sections?|exploded|disassembl\w*|parts? (?:drawing|diagram|list)s?|build plans?|blueprints?|schematics?|how to|make your own|machining|receiver|bolt carrier|trigger group|firing pin|sear|fuzes?|fuses?|detonators?|primers?|explosive fill\w*|tolerances?|cnc|step file)\b',re.I)
STILL={'PNG':'png','JPEG':'jpg','WEBP':'webp'};MOVIE=('.mp4','.mov','.webm','.mkv','.avi','.m4v');NEAR=2.5
spaced=lambda t:re.sub(r'[^A-Za-z0-9]+',' ',str(t)).strip();same=lambda a,b:spaced(a).lower()==spaced(b).lower();cover=lambda want,have:want in have or want=='side' and bool({'left','right'}&set(have))
r4=lambda x:round(float(x),4)
# ---- measuring, not shared with the curator
@functools.lru_cache(64)
def look(raw):
 """Everything measured from the bytes of one picture."""
 with Image.open(io.BytesIO(raw)) as im:
  f=im.format;n=getattr(im,'n_frames',1)
  if f not in STILL or n>1:raise Unfit(f'not a still picture: {f}, {n} frames')
  im=ImageOps.exif_transpose(im)
  if im.mode in('RGBA','LA','PA') or 'transparency' in im.info:im=im.convert('RGBA');w=Image.new('RGBA',im.size,'white');w.alpha_composite(im);im=w
  g=im.convert('L')
 z=512/max(g.size);a=np.asarray(g.resize([max(3,round(x*z)) for x in g.size],Image.LANCZOS),np.float32);l=np.diff(a,2,0)[:,1:-1]+np.diff(a,2,1)[1:-1];s=128
 small=g.resize((s,s),Image.LANCZOS);T=[];H=[]
 for k in range(17): # crops in steps of half a percent
  e=k*s/200;q=(e,e,s-e,s-e);t=np.asarray(small.resize((32,32),Image.LANCZOS,q),float);T.append((t-t.mean())/max(t.std(),1e-6));H.append(np.diff(np.asarray(small.resize((9,8),Image.LANCZOS,q),float),axis=1)>0)
 bits=np.diff(np.asarray(g.resize((9,8),Image.LANCZOS),float),axis=1)>0
 return dict(format=STILL[f],px=list(g.size),sharp=float(l.var()/max(a.var(),1e-9)),hash=int(''.join('01'[int(b)] for b in bits.ravel()),2),T=np.array(T),H=np.array(H))
def likeness(a,b,flip=False):
 """(difference, hash distance) of two pictures at the small crop where they fit best."""
 T,H=b['T'],b['H']
 if flip:T=T[:,:,::-1];H=~H[:,:,::-1]
 d=np.r_[abs(a['T']-T[0]).mean((1,2)),abs(a['T'][0]-T).mean((1,2))];i=int(d.argmin());k=i%17;p,q=(a['H'][k],H[0]) if i<17 else (a['H'][0],H[k]);return float(d[i]),int((p!=q).sum())
def twins(a,b,far,diff):
 d,h=likeness(a,b);m=likeness(a,b,True)[0]
 return 'same picture' if d<=diff or d<=NEAR*diff and h<=far else 'mirrored copy' if m<=diff else None
def tracked_media(repo):
 """Files Git tracks that belong to a reference intake: anything under lab/local_ingest, and pictures or videos next to or below a tracked reference_manifest.json. Reads only. None when Git can't say."""
 r=subprocess.run(['git','-C',str(repo),'ls-files','-z'],capture_output=True,text=True,errors='replace')
 if r.returncode:return None
 F=[f for f in r.stdout.split('\0') if f];home=[f[:-len('reference_manifest.json')] for f in F if f.split('/')[-1]=='reference_manifest.json'];return sorted(f for f in F if f.startswith('lab/local_ingest/') or f.lower().endswith(MOVIE+('.png','.jpg','.jpeg','.webp')) and any(f.startswith(h) for h in home))
def measure(path,spec):
 """Rows of (check, value, limit, passed), and numbers that are only reported."""
 path=pathlib.Path(path);R={}
 try:
  S=plain(spec);S=S if isinstance(S,dict) else {};J=parse((path/'reference_manifest.json').read_text(encoding='utf-8'));assert isinstance(J,dict),'no table'
 except Exception as e:return broken(CHECKS,type(e)('no readable reference_manifest.json') if isinstance(e,OSError) else e,'a folder with a readable reference_manifest.json'),{}
 C=lambda k,*a:need(S,'reference.'+k,*a);kind=need(S,'kind') if 'kind' in S else None;home=path.resolve()
 def rows(k):
  x=J.get(k)
  if x is None and k in('planned_views',):return []
  if not isinstance(x,list) or not all(isinstance(y,dict) for y in x):raise Unfit(f'{k} is not a list of tables')
  return x
 def file(p):
  """The file of a clean path, else None."""
  if not isinstance(p,str) or not PATH.fullmatch(p):return None
  f=(path/p);return f if f.is_file() and f.resolve().is_relative_to(home) else None
 media=lambda ends:[f for f in sorted(path.rglob('*')) if f.is_file() and f.suffix.lower() in ends and f.relative_to(path).parts[0]!='_curated']
 gun=kind in('weapon','throwable') or bool(GUN.search(spaced(J.get('asset_id')))) or bool(GUN.search(spaced(S.get('asset',''))))
 @once
 def core():
  V=rows('core_views')
  if V:return V
  if J.get('source_mode')=='autonomous_lookup' and rows('planned_views'):raise Skip('not in this pack: no pictures yet, only planned views')
  raise Unfit('nothing found: no core views')
 @once
 def seen():
  O=[]
  for i,v in enumerate(core()):
   f=file(v.get('path'))
   if f is None:raise Unfit(f'core_views[{i}]: no such file, or a path that is not allowed')
   try:O.append(look(f.read_bytes()))
   except Unfit:raise
   except Exception:raise Unfit(f'core_views[{i}]: the content is no readable picture')
  return O
 def manifest_schema():E=check_document(J,'reference_manifest');return [f"{e['path']}: {e['message']}"[:140] for e in E[:6]] or 'fits','harness/schemas/reference_manifest.schema.json',not E
 def core_view_count():
  V=rows('core_views');P=rows('planned_views');lo,hi=C('core_views_min','number'),C('core_views_max','number');top=C('detail_bank_max','number',True);bank=rows('detail_bank');mode=J.get('source_mode');n=len(V);D=dict(pictures=n,planned=len(P),detail_bank=len(bank));auto=False
  if mode=='autonomous_lookup':
   own=sum(v.get('origin')!='lookup' for v in V+bank)+len(media(MOVIE+('.png','.jpg','.jpeg','.webp')))
   if own:D['problem']=f'{own} local files are there, so planned views do not count'
   else:auto=True;n+=len({p.get('angle') for p in P})
  elif mode=='user_override' and P:D['problem']='user_override with planned views; that is hybrid'
  return D,f'{lo} to {hi} core views'+('' if auto else ', planned ones do not count')+(f'; at most {top} in the detail bank' if top is not None else ''),lo<=n<=hi and 'problem' not in D and (top is None or len(bank)<=top)
 def one_variant():
  V=[v.get('variant') for v in core()];K=[v for v in [J.get('variant'),*V] if v is not None];N=sorted({spaced(v).lower() for v in K});return dict(variants=N,not_known=V.count(None)),'one variant, wherever one is declared',len(N)<=1
 def core_quality():
  low,floor,share=C('image_px_min','number'),C('sharpness_min','number'),C('sharpness_source_ratio_min','number');bits=C('duplicate_distance_max','number');G=collections.defaultdict(list);V=[];ok=True;src=lambda v:v['source'].get('path') if v.get('origin')=='video_frame' and isinstance(v.get('source'),dict) else None
  for v in rows('core_views')+rows('detail_bank'):
   f=file(v.get('path')) if src(v) else None
   if f:G[src(v)].append(look(f.read_bytes())['sharp'])
  for v,m in zip(core(),seen()):
   bad=[];s=m['sharp'];c=v.get('sharpness');h=v.get('hash')
   if min(m['px'])<low:bad.append('too small')
   if s<floor:bad.append('too soft')
   if src(v) and len(G[src(v)])>2 and s<share*statistics.median(G[src(v)]):bad.append('soft next to other frames of its video')
   if v.get('px')!=m['px']:bad.append('px is not the size of the file')
   if type(c) not in(int,float) or not abs(c-s)<=.15*s+1e-4:bad.append('sharpness in the manifest is not that of the file')
   if not isinstance(h,str) or not re.fullmatch('[0-9a-f]{16}',h) or bin(int(h,16)^m['hash']).count('1')>bits:bad.append('hash in the manifest is not that of the file')
   ok&=not bad;V.append([min(m['px']),r4(s),*bad])
  return V,f'[short side, sharpness]: at least {low} px and {floor}; {share} of the median of its video; true numbers in the manifest',ok
 def core_not_duplicates():
  far,diff=C('duplicate_distance_max','number'),C('duplicate_difference_max','number');M=seen();bad=[];best=9
  for i in range(len(M)):
   for j in range(i):
    t=twins(M[i],M[j],far,diff);best=min(best,likeness(M[i],M[j])[0])
    if t:bad.append(f'views {j} and {i}: {t}')
  return bad[:8] or (f'{len(M)} different pictures, nearest difference {best:.3f}' if len(M)>1 else 'one picture'),f'difference over {diff}, over {NEAR*diff:g} where the hashes are within {far} bits',not bad
 def core_angles():
  want=C('core_angles_wanted');V=[v.get('angle') for v in rows('core_views')];P=[p.get('angle') for p in rows('planned_views')]
  if not V and not P:raise Unfit('nothing found: no core views and no plan')
  K=[a for a in V if a!='unknown'];bad=[f'{a} is there {n} times' for a,n in collections.Counter(K).items() if n>1]+[f'{a} is planned {n} times' for a,n in collections.Counter(P).items() if n>1]+[f'{a} is planned but already there' for a in dict.fromkeys(P) if cover(a,K)]+[f'{a} is missing and not planned' for a in want if not cover(a,K+P)]+['a plan without an angle']*('unknown' in P)
  return dict(there=K,planned=P,not_known=V.count('unknown'),**({'problems':bad} if bad else {})),f'each angle once; {", ".join(want)} there or planned',not bad
 def no_raw_video():
  allow=C('formats');bad=[]
  for i,v in enumerate(core()):
   n=str(v.get('path')).lower();f=file(v.get('path'));e=n.rsplit('.',1)[-1].replace('jpeg','jpg')
   if n.endswith(MOVIE) or e not in allow:bad.append(f'view {i}: the ending is no picture format')
   elif f is None:raise Unfit(f'core_views[{i}]: no such file, or a path that is not allowed')
   else:
    try:
     if look(f.read_bytes())['format'] not in allow:bad.append(f'view {i}: format not allowed')
    except Exception as x:bad.append(f'view {i}: '+(str(x) if isinstance(x,Unfit) else 'the content is no readable picture'))
   s=v.get('source');s=s if isinstance(s,dict) else {}
   if v.get('origin')=='video_frame' and (not str(s.get('path')).lower().endswith(MOVIE) or type(s.get('time_s')) not in(int,float)):bad.append(f'view {i}: a video frame without its video and second')
  return bad[:8] or f'{len(core())} still pictures',f'still pictures ({", ".join(allow)}) by content; frames name their video and second',not bad
 def blueprints_used():
  B=J.get('orthographic_blueprints');F=[f for f in media(('.png','.jpg','.jpeg','.webp','.pdf','.svg','.dxf')) if PLAN.search(f.name) or any(p.lower() in('blueprint','blueprints') for p in f.relative_to(path).parts[:-1])];brief=S.get('reference_brief',{}).get('dimensions_m') if isinstance(S.get('reference_brief'),dict) else None;brief={k:v for k,v in (brief or {}).items() if v}
  if B is None and not F:raise Skip('not in this pack: no blueprint in the folder, none in the manifest')
  if B is None:return f'{len(F)} blueprints in the folder, none in the manifest','every blueprint is used',False
  V=B['views'];bad=[];sha=lambda f:hashlib.sha256(f.read_bytes()).hexdigest();A=[];N={v['path'] for v in V};within=lambda n:bool(INSIDE.search(PLAN.sub(' ',spaced(n))))
  for i,v in enumerate(V):
   f=file(v['path'])
   if f is None:bad.append(f'view {i}: no such file, or a path that is not allowed');continue
   A.append(sha(f))
   if gun and within(v['path']):bad.append(f'view {i}: a drawing of the inside of a weapon')
   with Image.open(f) as im:w,h=ImageOps.exif_transpose(im).size
   x,y,cw,ch=v['crop'] or (0,0,w,h)
   if min(cw,ch)<8 or x+cw>w or y+ch>h:bad.append(f'view {i}: the crop leaves the drawing')
   d,m=B['dimensions_m'] or {},v['meters_per_px'];wide=dict(front='width',back='width',side='length').get(v['view'])
   if m and wide and d.get(wide) and d.get('height'):
    q=(cw*m/d[wide],ch*m/d['height'])
    if min(q)<.95 or max(q)>4:bad.append(f'view {i}: meters_per_px makes the drawing {q[0]:.2f} times as wide and {q[1]:.2f} times as high as the object')
   if m and v['view']=='top' and d.get('length') and d.get('width'):
    q=(max(cw,ch)*m/max(d['length'],d['width']),min(cw,ch)*m/min(d['length'],d['width']))
    if min(q)<.95 or max(q)>4:bad.append(f'view {i}: meters_per_px does not fit the sizes')
  bad+=[f'{n} blueprints in the folder are not used'] if (n:=sum((r:=f.relative_to(path).as_posix()) not in N and (PATH.fullmatch(r) is not None or sha(f) not in A) for f in F if not(gun and within(f.name)))) else []
  D=B['dimensions_m'];src=B['dimensions_from']
  if D is None:bad+=['the brief has sizes, the manifest has none'] if brief else []
  else:
   bad+=[f'{k} {D[k]:g} m, brief {brief[k]:g} m' for k in D if brief.get(k) and abs(D[k]-brief[k])>.02*brief[k]]+[f'{k} is in the brief only' for k in brief if k not in D]
   if src not in('declared','file_name','brief'):bad.append('sizes without a source')
   if src=='brief' and not brief:bad.append('sizes said to be from a brief that has none')
  return dict(views=[v['view'] for v in V],sizes=D or 'not known',**({'problems':bad[:6]} if bad else {})),'every blueprint in the folder is a view; sizes as in the brief (2%); scale fits',not bad
 def lookups_within_budget():
  L=rows('ambiguity_lookups');top=C('ambiguity_lookups_max','number');bank=rows('detail_bank');notes=J.get('provenance_notes') or [];bad=[] if len(L)<=top else ['too many'];has=lambda part:[b['path'] for b in bank if any(same(part,p) for p in b.get('parts') or [])]
  for i,l in enumerate(L):
   a=l['answer'];H=has(l['part'])
   if a=='detail_bank' and l.get('path') not in H:bad.append(f'lookup {i}: the detail bank has no such picture of this part')
   elif a!='detail_bank' and H:bad.append(f'lookup {i}: the detail bank already shows this part')
   if a=='lookup' and not (isinstance(l.get('url'),str) and URL.fullmatch(l['url'])):bad.append(f'lookup {i}: no plain https link')
   if a=='lookup' and not (isinstance(l.get('license'),str) and l['license'].strip()):bad.append(f'lookup {i}: no license note')
  for i,v in enumerate(rows('core_views')):
   if v.get('origin')=='lookup' and not any(str(v.get('path')) in n and 'https://' in n and re.search('licen[sc]e',n,re.I) for n in notes):bad.append(f'core view {i} is from a lookup, but no note has its name, link and license')
  Q=[x.get('query') for x in L+rows('planned_views')]+[l['part'] for l in L]
  if gun:bad+=['a query asks for the inside or the making of a weapon']*sum(bool(INSIDE.search(spaced(q))) for q in Q)
  return dict(collections.Counter(l['answer'] for l in L),**({'problems':bad[:6]} if bad else {})),f'at most {top}; detail bank first; link and license for an answer'+('; outside views only' if gun else ''),not bad
 def clean_paths():
  B=J.get('orthographic_blueprints') or {};A=[v.get('path') for v in rows('core_views')+rows('detail_bank')];P=A+[v.get('path') for v in B.get('views') or []]+[v['source'].get('path') for v in rows('core_views')+rows('detail_bank') if isinstance(v.get('source'),dict)]+[l.get('path') for l in rows('ambiguity_lookups') if l.get('path') is not None];form=[p for p in P if not isinstance(p,str) or not PATH.fullmatch(p)];gone=[p for p in P if p not in form and file(p) is None];U=[l['url'] for l in rows('ambiguity_lookups') if l.get('url') is not None]
  T=[*(J.get('provenance_notes') or []),*[q.get('query','') for q in rows('ambiguity_lookups')+rows('planned_views')],*[l.get('license') or '' for l in rows('ambiguity_lookups')]];D={'not allowed':len(form),'not in the folder':len(gone),'listed twice':len(A)-len(set(map(str,A))),'links not allowed':sum(not isinstance(u,str) or not URL.fullmatch(u) for u in U),'notes with a private path':sum(bool(PRIVATE.search(str(t))) for t in T)};D={k:v for k,v in D.items() if v}
  return D or f'{len(P)} paths, {len(U)} links','relative names of files in the folder, each listed once; plain https links',not D
 try:
  K={v.get('path') for v in rows('core_views')+rows('detail_bank')+list((J.get('orthographic_blueprints') or {}).get('views') or [])};n=sum(f.relative_to(path).as_posix() not in K for f in media(('.png','.jpg','.jpeg','.webp')));R['pictures in the folder that the manifest does not list']=n
 except Exception:pass
 loc=locals();return judge({c:loc[c] for c in CHECKS}),R
def grade(path,spec):return measure(path,spec)[0]
GRADE=dict.fromkeys(('refs_full','refs_prop','refs_video','refs_planned','refs_hybrid'),grade);EXT=dict.fromkeys(GRADE,'')
FAULTS=dict(
 refs_full=dict(fifth_core_view='core_view_count',blueprint_ignored='blueprints_used',sizes_100_times='blueprints_used',length_and_width_swapped='blueprints_used',core_view_recompressed='core_not_duplicates',core_view_blurred='core_quality',sharpness_number_lies='core_quality',one_picture_too_small='core_quality'),
 refs_prop=dict(dump_of_15='core_view_count',one_view_only='core_view_count',same_picture_flipped='core_not_duplicates',same_picture_cropped='core_not_duplicates',size_as_text='manifest_schema'),
 refs_video=dict(blurred_frame='core_quality',frame_soft_next_to_the_others='core_quality',neighbor_frames='core_not_duplicates',video_as_core_view='no_raw_video',video_renamed_to_png='no_raw_video',frame_without_its_second='no_raw_video'),
 refs_planned=dict(four_lookups='lookups_within_budget',answer_without_license='lookups_within_budget',plan_too_short='core_view_count',wanted_angle_not_planned='core_angles',asks_for_the_inside_of_a_weapon='lookups_within_budget'),
 refs_hybrid=dict(two_variants='one_variant',absolute_path='clean_paths',private_path_in_a_note='clean_paths',angle_twice='core_angles',missing_angle_not_planned='core_angles',detail_bank_not_asked='lookups_within_budget',plans_instead_of_pictures='core_view_count'))
if __name__=='__main__':raise SystemExit(show(measure,__doc__,sys.argv[1:]))
