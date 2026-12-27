#!/usr/bin/env python3
"""Sort the pictures, videos and drawings of one asset into a small reference pack: reference_manifest.json.
curate_references.py ASSET [--input-dir DIR] [--brief FILE] [--spec SPEC] [--out FILE] [--frames N] [--part NAME ...]
ASSET names the folder lab/local_ingest/refs/ASSET. --brief: a request for tools/resolve_spec.py or only its reference_brief block. --spec: a finished spec; else one is resolved from the brief or the name. --part: an unclear part to look up (at most reference.ambiguity_lookups_max).
Exit 0 ready, 1 written but something is missing (printed), 2 refused or invalid and nothing written.
The user's files are never changed, moved or deleted. Frames, crops and copies with a clean name go to DIR/_curated, which is written again on every run.
TAGS. Angle, part, variant and blueprint view come from file and folder names (truck_front.jpg, truck_left_wheel_detail.jpg, truck_variant_desert_back.png, truck_mk2_side.png, truck_blueprint_side_6.1x2.4x2.6m.png), from the note of a reference in the brief, or from tags.json in the folder, which wins:
 {"variant": "desert", "dimensions_m": {"length", "width", "height"}, "unclear": ["rear hinge"], "files": {"IMG_1.jpg": {"angle", "variant", "parts": [], "materials": [], "blueprint": true, "view": "side", "views": {"front": [x, y, w, h]}}, "_curated/walk_f000040.png": {"angle": "front"}}}
 Without a tag the angle stays "unknown". Nothing is guessed from pixels. A front and a left word together are a corner view: three_quarter. A picture with a part tag is a detail and never a core view.
ORDER. Too small, too soft and duplicate pictures go to the detail bank, then the sharpest picture of each wanted angle becomes a core view, then others (known angles first, then the ones that differ most) up to the number of wanted angles. Everything else is kept in the detail bank with the reason.
 sharpness: gray, longest side 512 px, variance of the Laplacian over variance of the picture. hash: 9 x 8 gray, a bit is 1 where the right neighbor is brighter. Limits: reference.* of the spec.
VIDEO needs FFmpeg: at most 600 evenly spread frames are scored, the video is cut into N windows, the sharpest frame of each is taken; one under sharpness_source_ratio_min of the median of the video, or of the taken frames, is too soft. blurdetect, where the FFmpeg has it, is a second opinion that only adds a note. Without FFmpeg the video is SKIPPED in provenance_notes.
SIZES come from tags.json, a file name (length x width x height with a unit) or the brief, in this order; more than 2% apart is an error. They are never read off a drawing. A crop without a tag is the box around the ink; meters_per_px is given only when width and height of that box agree on it (3%).
LOOKUPS. A provider has plan(asset, angles, variant) and find(part, asset). The one here only writes search texts and never uses the network; whoever runs the tool may pass another to curate(). An answer needs a link and a license note; pictures are not downloaded. The detail bank is asked first. For weapons only outside views and overall size: texts and files about inner parts, parts drawings or build plans are refused.
Cannot prove: that the pictures show the same object or variant, that a tag is true, rights, that grain is not taken for sharpness, or that a smear in one direction is seen: it lowers the score far less than a soft lens, so a video smeared from start to end can pass the floor."""
import argparse,collections,hashlib,json,pathlib,re,shutil,subprocess,sys,tempfile
import numpy as np
from PIL import Image,ImageOps
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
import resolve_spec as RS
REPO=pathlib.Path(__file__).resolve().parent.parent;DONE='_curated'
IMAGES={'.png':'png','.jpg':'jpg','.jpeg':'jpg','.webp':'webp'};KINDS={'PNG':'png','JPEG':'jpg','WEBP':'webp'};DRAWINGS=('.pdf','.svg','.dxf','.dwg')
WORDS=dict(front='front',back='back',rear='back',left='left',right='right',side='side',top='top',bottom='bottom',underside='bottom',threequarter='three_quarter',corner='three_quarter')
PARTS=set('wheel tire rim door window hatch hinge latch lock handle grip stock muzzle barrel sight scope rail magazine sling bumper grille mirror lamp headlight taillight light mount bracket bolt screw vent exhaust pipe antenna track turret seat cabin dashboard label logo strap buckle glove boot helmet belt pocket face hand hair eye ear leg arm foot roof wall lid corner_cap'.split())
MATERIALS=set('metal steel aluminum aluminium brass copper rubber wood glass fabric leather plastic paint rust concrete stone brick canvas carbon chrome'.split());DETAIL={'detail','details','closeup','close','macro'}
SHEET=re.compile(r'blueprints?|orthographics?|ortho|schematics?|threeview',re.I)
GUN=re.compile(r'\b(weapon|gun|rifle|pistol|revolver|shotgun|carbine|smg|firearm|grenade|launcher|rocket|missile|mortar|bomb|mine|warhead|cannon|explosive|ammunition|cartridge|bullet)s?\b')
INNER=re.compile(r'\b(internals?|inside|interior|inner|innards|mechanisms?|cut ?aways?|sections?|cross ?sections?|exploded|disassembl\w*|field strip\w*|takedown|parts? (drawing|diagram|list|kit)s?|build plans?|blueprints?|schematics?|technical drawings?|how to|make your own|homemade|diy|print files?|3d print\w*|stl|machining|machined|milling|cnc|step file|cad|receivers?|bolt carriers?|bolt face|trigger groups?|fire control\w*|firing pins?|strikers?|sears?|auto sears?|select fire|fuzes?|fuses?|detonators?|primers?|propellants?|fillings?|explosive fill\w*|payloads?|tolerances?|rifling|chambers?|suppressor baffles?|baffles?)\b')
class Refused(ValueError):"""The input is invalid or not allowed; nothing is written."""
plainer=lambda t:' '.join(re.findall(r'[a-z0-9]+',str(t).lower()));tokens=lambda t:re.findall(r'[a-z]+|\d+',re.sub(r'(?<=[a-z])(?=[A-Z])',' ',str(t)).lower())
covers=lambda want,have:want in have or want=='side' and bool({'left','right'}&set(have))
# ---- safety and lookups
def outside_only(*texts):
 """Refuse a text about the inside or the making of a weapon."""
 if any(INNER.search(plainer(t)) for t in texts):raise Refused('refused: for weapons only outside views and overall size are looked up, no inner mechanism, parts drawing or build plan')
class Planner:
 """Writes search texts. No network. Another provider keeps the two methods; find may return {"url", "license"}."""
 def plan(s,asset,angles,variant=None):return [dict(angle=a,query=f"exterior photo of {asset}{' '+variant if variant else ''}, {a.replace('_',' ')} view, whole object, plain background") for a in angles]
 def find(s,part,asset):return None
def query(part,asset):return f'exterior close photo of the {part} of {asset}, outside surface'
# ---- pictures
def gray(im):
 im=ImageOps.exif_transpose(im)
 if 'A' in im.getbands() or 'transparency' in im.info:im=im.convert('RGBA');back=Image.new('RGBA',im.size,(255,)*4);im=Image.alpha_composite(back,im)
 return im.convert('L')
def sharpness(g):
 """How much of the contrast is fine detail. Blur lowers it steadily."""
 k=512/max(g.size);a=np.asarray(g.resize((max(3,round(g.width*k)),max(3,round(g.height*k))),Image.LANCZOS),float);c=a[1:-1,1:-1];return float((a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:]-4*c).var()/max(a.var(),1e-9))
def difference_hash(g):
 a=np.asarray(g.resize((9,8),Image.LANCZOS),float);return np.packbits(a[:,1:]>a[:,:-1]).tobytes().hex()
class Look:
 """What duplicates are judged by: the picture and its small crops at 32 x 32, without brightness and contrast."""
 def __init__(s,g):
  g=g.resize((128,128),Image.LANCZOS);s.t=[];s.b=[]
  for p in range(17):
   m=.64*p;box=(m,m,128-m,128-m);a=np.asarray(g.resize((32,32),Image.LANCZOS,box),float).ravel();s.t.append((a-a.mean())/max(a.std(),1e-6));h=np.asarray(g.resize((9,8),Image.LANCZOS,box),float);s.b.append(h[:,1:]>h[:,:-1])
  s.t=np.stack(s.t);s.mirror=s.t.reshape(-1,32,32)[:,:,::-1].reshape(17,-1)
 def near(s,o):return min((float(np.mean(np.abs(x-y))),int(np.count_nonzero(p^q))) for x,y,p,q in [*((s.t[i],o.t[0],s.b[i],o.b[0]) for i in range(17)),*((s.t[0],o.t[i],s.b[0],o.b[i]) for i in range(17))])
 def copy_of(s,o,far,limit):
  """The same picture again: recompressed, resized, cropped, blurred, brighter or mirrored."""
  d,h=s.near(o);return d<=limit or d<=2.5*limit and h<=far or min(np.abs(s.t-o.mirror[0]).mean(1).min(),np.abs(s.t[0]-o.mirror).mean(1).min())<=limit
# ---- names and tags
def read_name(rel,own,known):
 """Tags of a file name and its folders. own: words of the asset; known: part names of the spec."""
 raw=re.sub(r'(?i)(?<!\d)(3[_ -]4|34)(?!\d)|three[_ -]?quarters?',' threequarter ',str(pathlib.PurePosixPath(rel).with_suffix('')));raw=re.sub(r'\d+(?:\.\d+)?x\d+(?:\.\d+)?x\d+(?:\.\d+)?\s*[cm]?m\b',' ',raw,flags=re.I);W=tokens(raw.replace('/',' '));v=re.search(r'(?i)(?:^|[^a-z])variant[_ -]+([a-z0-9]+)',raw) or re.search(r'(?i)(?:^|[^a-z0-9])(mk\d+)(?![a-z0-9])',raw);v=v.group(1).lower() if v else None
 A=list(dict.fromkeys(WORDS[w] for w in W if w in WORDS));A=[a for a in A if a!='side' or len(A)==1];parts=list(dict.fromkeys(w for w in W if w in known and w not in own));detail=bool(DETAIL&set(W))
 if detail and not parts:parts=[w for w in W if not w.isdigit() and len(w)>2 and w not in {*own,*DETAIL,*WORDS,*MATERIALS,v,'img','photo','photos','pic','picture','dsc','frame','up','the','with','variant'}][:3] or ['detail']
 corner={'front','back'}&set(A) and {'left','right'}&set(A) and len(A)==2;return dict(angle=A[0] if len(A)==1 else 'three_quarter' if corner and not parts else 'unknown',variant=v,parts=parts,materials=[w for w in dict.fromkeys(W) if w in MATERIALS],blueprint=bool(SHEET.search(raw)) or {'technical','drawing'}<=set(W))
def size_in(name):
 """Length x width x height in meters from a file name, or None."""
 m=re.search(r'(?<![\d.])(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)\s*(mm|cm|m)(?![a-z])',name,re.I);return dict(zip(('length','width','height'),(round(float(x)*dict(mm=.001,cm=.01,m=1)[m.group(4).lower()],6) for x in m.groups()[:3]))) if m else None
def read_tags(root):
 """tags.json, checked. Messages name the key, never a path outside the folder."""
 p=root/'tags.json'
 if not p.is_file():return dict(files={})
 try:T=RS.parse(p.read_text(encoding='utf-8'))
 except (RS.SpecError,UnicodeDecodeError) as e:raise Refused(f'tags.json: {e}')
 def table(x,keys,at):
  if not isinstance(x,dict):raise Refused(f'{at} is not a table')
  if set(x)-set(keys):raise Refused(f"{at}: unknown key {sorted(set(x)-set(keys))[0]!r}; allowed: {', '.join(keys)}")
 text=lambda x:isinstance(x,str) and 0<len(x.strip())<=80 and x.isprintable();texts=lambda x:isinstance(x,list) and all(map(text,x));num=lambda x:type(x) in(int,float) and np.isfinite(x) and x>0
 table(T,('variant','dimensions_m','unclear','files'),'tags.json');T={**T,'files':T.get('files',{})};box=lambda c:isinstance(c,list) and len(c)==4 and all(type(x) is int and x>=0 for x in c) and min(c[2:])>0
 if T.get('variant') is not None and not text(T['variant']):raise Refused('tags.json: variant is not a short text')
 if not texts(T.get('unclear',[])):raise Refused('tags.json: unclear is not a list of short texts')
 if 'dimensions_m' in T:
  table(T['dimensions_m'],('length','width','height'),'tags.json dimensions_m')
  if not T['dimensions_m'] or not all(num(x) and 1e-4<=x<=1e4 for x in T['dimensions_m'].values()):raise Refused('tags.json: dimensions_m needs numbers in meters from 0.0001 to 10000')
 if not isinstance(T['files'],dict):raise Refused('tags.json: files is not a table')
 for n,t in T['files'].items():
  at='tags.json, a file entry';table(t,('angle','variant','parts','materials','blueprint','view','views','crop'),at)
  if t.get('angle','unknown') not in(*WORDS.values(),'unknown'):raise Refused(f"{at}: angle must be one of {', '.join(sorted(set(WORDS.values())))}, unknown")
  if any(k in t and not texts(t[k]) for k in('parts','materials')) or t.get('variant') is not None and not text(t['variant']) or type(t.get('blueprint',False)) is not bool:raise Refused(f'{at}: parts and materials are lists of short texts, variant a text, blueprint true or false')
  if t.get('view','front') not in('front','side','top','back') or not isinstance(t.get('views',{}),dict) or not set(t.get('views',{}))<={'front','side','top','back'} or not all(map(box,[*t.get('views',{}).values(),*([t['crop']] if 'crop' in t else [])])):raise Refused(f'{at}: view is front, side, top or back; views gives each a box [x, y, width, height] in pixels')
 return T
# ---- blueprints
def ink(im,box=None):
 """Box around everything that differs from the paper (the usual border color)."""
 a=np.asarray(gray(im),int);x0,y0,w,h=box or (0,0,a.shape[1],a.shape[0]);a=a[y0:y0+h,x0:x0+w]
 if not a.size:return None
 paper=np.median(np.r_[a[0],a[-1],a[:,0],a[:,-1]]);m=abs(a-paper)>40;Y,X=np.flatnonzero(m.any(1)),np.flatnonzero(m.any(0))
 return None if not len(Y) else [x0+int(X[0]),y0+int(Y[0]),int(X[-1]-X[0]+1),int(Y[-1]-Y[0]+1)]
def scale(view,box,D):
 """Meters per pixel when both sides of the box agree on it, else None."""
 a,b=dict(front=('width','height'),back=('width','height'),side=('length','height'),top=('length','width'))[view]
 if not box or not D or not D.get(a) or not D.get(b):return None
 w,h=box[2:];p,q=(D[a],D[b]) if view!='top' or (w>=h)==(D[a]>=D[b]) else (D[b],D[a]);s,t=p/w,q/h;return float(f'{(s+t)/2:.6g}') if abs(s-t)<=.03*max(s,t)+max(p/w/w,q/h/h) else None
# ---- video
def ffmpeg():return shutil.which('ffmpeg')
def can(tool,what,where):r=subprocess.run([tool,'-hide_banner',*where],capture_output=True,text=True,errors='replace');return re.search(r'(?m)(?:^|\s)-?'+what+r'\b',r.stdout+r.stderr) is not None
def frames(video,n,ratio,floor,tool,out,stem):
 """[(file, second, score, soft)] with the sharpest frame of each of n windows, and a note."""
 pace=['-fps_mode','vfr'] if can(tool,'fps_mode',['-h','full']) else ['-vsync','vfr'];second=can(tool,'blurdetect',['-filters']);src=str(video.resolve());first=subprocess.run([tool,'-hide_banner','-nostdin','-i',src,'-map','0:v:0','-c','copy','-f','framecrc','-'],capture_output=True,text=True,errors='replace').stdout;c=sum(x[:1]!='#' for x in first.splitlines())
 if not c:raise ValueError('no video frames')
 step=max(1,-(-c//600));T=[];S=[];B={}
 with tempfile.TemporaryDirectory() as d:
  chain=f"select='not(mod(n,{step}))',showinfo,scale=512:512:force_original_aspect_ratio=decrease:flags=lanczos,format=gray"+(',blurdetect=block_width=32:block_height=32,metadata=print:file=blur.txt' if second else '')
  with open(pathlib.Path(d)/'log','w+') as log:
   p=subprocess.Popen([tool,'-hide_banner','-nostdin','-i',src,'-map','0:v:0','-vf',chain,*pace,'-f','image2pipe','-c:v','pgm','-'],stdout=subprocess.PIPE,stderr=log,cwd=d)
   while (h:=p.stdout.readline()):
    size=p.stdout.readline().split();p.stdout.readline();w,q=map(int,size);S.append(sharpness(Image.frombytes('L',(w,q),p.stdout.read(w*q))))
   p.stdout.close();p.wait();log.seek(0);T=[float(x) for x in re.findall(r'pts_time:\s*([\d.]+)',log.read())]
  f=pathlib.Path(d)/'blur.txt'
  if f.exists():
   for x in re.finditer(r'frame:(\d+)[^\n]*\n(?:lavfi\.blur=([\d.]+))?',f.read_text()):
    if x.group(2):B[int(x.group(1))]=float(x.group(2))
 k=min(len(S),len(T))
 if not k:raise ValueError('no video frames')
 S=np.array(S[:k]);mid=float(np.median(S));E=np.linspace(0,k,min(n,k)+1).round().astype(int);pick=[int(a+S[a:b].argmax()) for a,b in zip(E,E[1:])];least=max(floor,ratio*mid,ratio*float(np.median(S[pick])));out.mkdir(exist_ok=True)
 with tempfile.TemporaryDirectory() as d:
  subprocess.run([tool,'-v','error','-nostdin','-i',src,'-map','0:v:0','-vf',"select='"+'+'.join(f'eq(n,{i*step})' for i in pick)+"'",*pace,'-compression_level','1',str(pathlib.Path(d)/'%d.png')],check=True,capture_output=True);O=[]
  for j,i in enumerate(pick):f=out/f'{stem}_f{i*step:06}.png';shutil.copyfile(pathlib.Path(d)/f'{j+1}.png',f);O.append((f,round(T[i],3),float(S[i]),bool(S[i]<least)))
 odd=sum(B[i]>1.5*np.median(list(B.values())) for i in pick if i in B) if B else 0;return O,f'{k} frames scored, median sharpness {mid:.3f}, {len(O)} taken, {sum(o[3] for o in O)} of them too soft'+(f'; blurdetect calls {odd} of the taken frames blurred' if odd else '')
# ---- the whole folder
def curate(asset,root,spec,provider=None,count=None,parts=()):
 """(manifest, list of what is missing). Writes only into root/_curated."""
 if not RS.NAME.fullmatch(asset if isinstance(asset,str) else ''):raise Refused('ASSET must be a name of letters, digits, _ and -')
 P=RS.plain(spec);C=P.get('reference');kind=P.get('kind');root=pathlib.Path(root);provider=provider or Planner();name=P.get('asset') or asset.replace('_',' ')
 if not isinstance(C,dict):raise Refused('the spec has no reference section')
 gun=kind in('weapon','throwable') or bool(GUN.search(plainer(asset)+' '+plainer(name)));T=read_tags(root);notes=['Own files of the user where nothing else is said; the user states the rights.'];todo=[];own={w for w in tokens(asset)+tokens(name) if w not in WORDS};known={*PARTS,*(w for s in P.get('slots') or {} for w in tokens(s) if len(w)>2 and w not in('body','main','base'))}
 if gun:outside_only(asset,name)
 say=(lambda t:notes.append(t[:400]));home=root.resolve();skip=collections.Counter();out=root/DONE;F=[]
 for f in sorted(root.rglob('*'),key=lambda f:f.relative_to(root).as_posix()) if root.is_dir() else []:
  rel=f.relative_to(root)
  if not f.is_file() or rel.parts[0]==DONE or any(x.startswith('.') for x in rel.parts) or rel.as_posix() in('tags.json','reference_manifest.json'):continue
  if not f.resolve().is_relative_to(home):skip['is a link to a place outside the folder']+=1;continue
  F.append((rel.as_posix(),f))
 good=re.compile(RS.schema('reference_manifest')['properties']['core_views']['items']['properties']['path']['pattern'])
 def clean(rel,f):
  """A name that fits the manifest; other files get a copy in _curated."""
  if good.fullmatch(rel) and len(rel)<=300:return rel
  n=re.sub(r'[^A-Za-z0-9_.-]+','_',pathlib.PurePosixPath(rel).stem).strip('_.-')[:80] or 'file';n=f"{DONE}/{n}_{hashlib.sha256(rel.encode('utf-8','surrogateescape')).hexdigest()[:6]}{f.suffix.lower()}";out.mkdir(exist_ok=True);shutil.copyfile(f,root/n);say(f'{n} is a copy: the name of the original has characters a manifest path may not have.');return n
 said={}
 for x in (P.get('reference_brief') or {}).get('references') or []:
  if x.get('path') and x.get('note'):said[pathlib.PurePosixPath(x['path']).name]=x['note']
 def tags(rel,frame=False):
  t=dict(angle='unknown',variant=None,parts=[],materials=[],blueprint=False) if frame else read_name(rel,own,known);n=pathlib.PurePosixPath(rel).name
  if n in said and not frame:
   q=read_name(re.sub(r'[/.]',' ',said[n]),own,known);t.update({k:v for k,v in q.items() if v and v!='unknown' and k!='blueprint' and not t[k] or k=='angle' and t[k]=='unknown'})
  return {**t,**T['files'].get(rel,{})}
 L=[];sheets=[];movies=[];used=set();stems=set()
 for rel,f in F:
  e=f.suffix.lower();t=tags(rel);used.add(rel)
  if gun and INNER.search(plainer(SHEET.sub(' ',re.sub(r'(?i)technical.?drawing',' ',rel)))):skip['is about the inside of a weapon and was left out']+=1;continue
  if IMAGES.get(e) in C['formats']:(sheets if t['blueprint'] or 'view' in t or 'views' in t else L).append((rel,f,t))
  elif e[1:] in C['video_formats']:movies.append((rel,f,t))
  elif t['blueprint'] or e in DRAWINGS:skip['is a drawing in a format that is not read; export it as PNG']+=1;todo.append('a drawing is not PNG, JPG or WEBP')
  else:skip['is no picture or video of an allowed format']+=1
 # sizes
 D={};claims=[('declared',T.get('dimensions_m'))]+[('file_name',size_in(pathlib.PurePosixPath(rel).name)) for rel,*_ in sheets+L]+[('brief',{k:v for k,v in ((P.get('reference_brief') or {}).get('dimensions_m') or {}).items() if v})];claims=[(a,b) for a,b in claims if b];src=None
 for a,b in claims:
  src=src or a
  for k,v in b.items():
   if abs(D.setdefault(k,v)-v)>.02*min(v,D[k]):raise Refused(f'sizes disagree: {k} is {D[k]:g} m ({src}) and {v:g} m ({a}); correct one of them')
 # blueprints
 views=[]
 for rel,f,t in sheets:
  try:
   with Image.open(f) as im:
    if im.format not in KINDS:raise ValueError
    im=ImageOps.exif_transpose(im);im=im.convert('RGBA') if im.mode in('P','LA') else im.copy()
  except Exception:skip['is a drawing that cannot be opened']+=1;todo.append('a drawing cannot be opened');continue
  angle=dict(left='side',right='side').get(t['angle'],t['angle']);V=t.get('views') or ({t.get('view') or angle:t.get('crop')} if t.get('view') or angle in('front','side','top','back') else {})
  if not V:todo.append(f'{rel}: which view is it? Put front, side, top or back into the name, or "views" with boxes into tags.json') if good.fullmatch(rel) else todo.append('a drawing has no view tag');say('A drawing has no view tag and is not used.');continue
  n=clean(rel,f)
  for v,c in V.items():
   if c and (c[0]+c[2]>im.width or c[1]+c[3]>im.height):raise Refused('tags.json: a crop leaves its drawing')
   box=ink(im,c)
   if box is None:todo.append('a drawing is empty');continue
   m=scale(v,box,D);crop=c or box;crop=None if crop==[0,0,*im.size] else crop;views.append(dict(view=v,path=n,crop=crop,meters_per_px=m))
   if crop:out.mkdir(exist_ok=True);im.crop((crop[0],crop[1],crop[0]+crop[2],crop[1]+crop[3])).save(out/(re.sub(r'[^A-Za-z0-9_-]+','_',str(pathlib.PurePosixPath(n).with_suffix('')).removeprefix(DONE+'/'))+f'_crop_{v}.png'))
   if D and m is None:say(f'{v} drawing: width and height of the ink do not agree on one scale (notes or size lines on the sheet?); no meters_per_px.')
 plans=dict(dimensions_m=D or None,dimensions_from=src,views=views) if views or src in('declared','file_name') else None
 # pictures and frames
 E=[]
 def add(rel,f,t,origin,source=None,soft=False):
  try:
   with Image.open(f) as im:
    if im.format not in KINDS or getattr(im,'n_frames',1)>1:raise ValueError
    g=gray(im)
  except Exception:skip['cannot be opened as a still picture']+=1;return
  s=sharpness(g);e=dict(path=rel,angle=t['angle'],variant=t['variant'],origin=origin,source=source,px=list(g.size),sharpness=round(s,5),hash=difference_hash(g));why='too_small' if min(g.size)<C['image_px_min'] else 'too_soft' if soft or s<C['sharpness_min'] else None;E.append(dict(e=e,why=why,look=Look(g),t=t))
 for rel,f,t in L:add(clean(rel,f),f,t,'photo')
 tool=ffmpeg() if movies else None
 for rel,f,t in movies:
  n=clean(rel,f)
  if not tool:say(f'{n}: SKIPPED (ffmpeg not available), no frames taken.');todo.append('ffmpeg is needed for a video');continue
  stem=re.sub(r'[^A-Za-z0-9_-]+','_',str(pathlib.PurePosixPath(n).with_suffix('')).removeprefix(DONE+'/')).strip('_') or 'video'
  while stem in stems:stem+='_2'
  stems.add(stem)
  try:O,note=frames(f,count or C['video_frames'],C['sharpness_source_ratio_min'],C['sharpness_min'],tool,out,stem)
  except Exception as e:skip['is a video that cannot be read']+=1;todo.append('a video cannot be read');continue
  say(f'{n}: {note}.')
  for g,at,s,soft in O:p=f'{DONE}/{g.name}';used.add(p);add(p,g,{**tags(p,True),'variant':t['variant'],'parts':t['parts'],'materials':t['materials'],**T['files'].get(p,{})},'video_frame',dict(path=n,time_s=at),soft)
 for k,v in sorted(skip.items()):say(f"{v} file{'s' if v>1 else ''}: {k}.")
 if set(T['files'])-used:todo.append(f"tags.json names {len(set(T['files'])-used)} files that are not there")
 # one variant
 N=collections.Counter(plainer(x['t']['variant']) for x in E if x['t']['variant'] and not x['why'] and not x['t']['parts']);variant=T.get('variant') or (min(N,key=lambda v:(-N[v],v)) if N else None);fits=lambda x:not x['t']['variant'] or plainer(x['t']['variant'])==plainer(variant)
 if len(N)>1:say(f'{len(N)} variants are tagged; core views show only {plainer(variant)}.')
 # duplicates, then the choice
 order=sorted((x for x in E if not x['why']),key=lambda x:(bool(x['t']['parts']),not fits(x),x['e']['angle']=='unknown',-x['e']['sharpness'],x['e']['path']));kept=[]
 for x in order:
  if any(x['look'].copy_of(y['look'],C['duplicate_distance_max'],C['duplicate_difference_max']) for y in kept):x['why']='duplicate'
  else:kept.append(x)
 free=[x for x in kept if not x['t']['parts'] and fits(x)];core=[];goal=min(C['core_views_max'],max(C['core_views_min'],len(C['core_angles_wanted'])));have=lambda:[x['e']['angle'] for x in core]
 for a in C['core_angles_wanted']:
  x=next((x for x in free if x not in core and covers(a,[x['e']['angle']])),None)
  if x and len(core)<goal:core.append(x)
 while len(core)<goal:
  R=[x for x in free if x not in core and (x['e']['angle']=='unknown' or x['e']['angle'] not in have())]
  if not R:break
  core.append(max(R,key=lambda x:(x['e']['angle']!='unknown',min((x['look'].near(y['look'])[0] for y in core),default=x['e']['sharpness']))))
 bank=[{**x['e'],'parts':x['t']['parts'],'materials':x['t']['materials'],'why':x['why'] or 'extra'} for x in E if x not in core];most=C['detail_bank_max']
 if most is not None and len(bank)>most:bank.sort(key=lambda b:(['extra','too_small','too_soft','duplicate'].index(b['why']),b['path']));say(f'{len(bank)-most} pictures are not listed: the detail bank holds at most {most}.');bank=bank[:most]
 # plans and lookups
 gone=[a for a in C['core_angles_wanted'] if not covers(a,have())];plan=[dict(angle=p['angle'],query=p['query']) for p in provider.plan(name,gone,variant)] if gone else [];ask=list(dict.fromkeys([*T.get('unclear',[]),*parts]))
 if [p['angle'] for p in plan]!=gone:raise Refused('the lookup provider did not plan exactly the angles that are missing')
 if len(ask)>C['ambiguity_lookups_max']:raise Refused(f"{len(ask)} unclear parts, but at most {C['ambiguity_lookups_max']} lookups; name the ones that matter most")
 if gun:outside_only(*(p['query'] for p in plan),*ask)
 looks=[]
 for part in ask:
  b=next((b for w in('extra','too_small','duplicate','too_soft') for b in bank if b['why']==w and (b['variant'] is None or variant is None or plainer(b['variant'])==plainer(variant)) and any(plainer(p)==plainer(part) for p in b['parts'])),None) or next((b for b in bank if any(plainer(p)==plainer(part) for p in b['parts'])),None);l=dict(part=part,query=query(part,name),answer='detail_bank' if b else 'open',path=b['path'] if b else None,url=None,license=None)
  if not b:
   hit=provider.find(part,name)
   if hit and isinstance(hit,dict) and hit.get('url') and str(hit.get('license') or '').strip():l.update(answer='lookup',url=hit['url'],license=hit['license'])
   elif hit:say(f'A lookup answer for {plainer(part)[:60]} had no link or no license note and was not used.')
  looks.append(l)
 local=any(f.suffix.lower() in IMAGES or f.suffix.lower()[1:] in C['video_formats'] for _,f in F);mode='autonomous_lookup' if not local else 'hybrid' if plan or any(l['answer']=='lookup' for l in looks) else 'user_override'
 if local and len(core)<C['core_views_min']:todo.append(f"{len(core)} of at least {C['core_views_min']} core views; add sharp pictures, or run the planned searches")
 if n:=have().count('unknown'):say(f'{n} core views have no known angle; put angles into tags.json and run again.')
 J=dict(schema_version='1.0',asset_id=asset,variant=variant,source_mode=mode,orthographic_blueprints=plans,core_views=[x['e'] for x in core],detail_bank=bank,planned_views=plan,ambiguity_lookups=looks,provenance_notes=notes)
 if bad:=RS.check_document(J,'reference_manifest'):raise Refused('; '.join(f"{e['path']}: {e['message']}" for e in bad[:4]))
 return J,todo
def main(a=None,provider=None):
 p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter);p.add_argument('asset');p.add_argument('--input-dir');p.add_argument('--brief');p.add_argument('--spec');p.add_argument('--out');p.add_argument('--frames',type=int);p.add_argument('--part',action='append',default=[]);o=p.parse_args(a)
 try:
  if not RS.NAME.fullmatch(o.asset):raise Refused('ASSET must be a name of letters, digits, _ and -')
  if o.frames is not None and not 1<=o.frames<=16:raise Refused('--frames must be from 1 to 16')
  if o.input_dir and not pathlib.Path(o.input_dir).is_dir():raise Refused('--input-dir is no folder')
  read=lambda f:RS.parse(pathlib.Path(f).read_text(encoding='utf-8'));q=read(o.brief) if o.brief else {}
  if not isinstance(q,dict):raise Refused('--brief is not a table')
  if 'asset' not in q:q={'asset':o.asset.replace('_',' ').replace('-',' '),**({'reference_brief':q} if q else {})}
  spec=read(o.spec) if o.spec else RS.resolve(q)
  if o.spec and o.brief:
   d=RS.plain(RS.resolve(q))['reference_brief']['dimensions_m'];s=RS.plain(spec).get('reference_brief',{}).get('dimensions_m') or {}
   if any(d[k] and s.get(k) and abs(d[k]-s[k])>.02*d[k] for k in d):raise Refused('sizes in --brief and --spec disagree')
  root=pathlib.Path(o.input_dir) if o.input_dir else REPO/RS.plain(spec)['reference']['folder']/o.asset;J,todo=curate(o.asset,root,spec,provider,count=o.frames,parts=o.part);f=pathlib.Path(o.out) if o.out else root/'reference_manifest.json'
  if not o.input_dir:root.mkdir(parents=True,exist_ok=True)
  f.write_text(json.dumps(J,indent=1)+'\n',encoding='utf-8')
 except (Refused,RS.SpecError) as e:print(f'ERROR {e}',file=sys.stderr);return 2
 except (OSError,UnicodeDecodeError) as e:print(f'ERROR file: {e.strerror if isinstance(e,OSError) else "not UTF-8 text"}',file=sys.stderr);return 2
 B=J['orthographic_blueprints'];print(f"{J['source_mode']}: {len(J['core_views'])} core views, {len(J['detail_bank'])} in the detail bank, {len(B['views']) if B else 0} blueprint views, {len(J['planned_views'])} planned, {len(J['ambiguity_lookups'])} lookups")
 if B and B['dimensions_m'] and B['dimensions_from']!='brief':print('For the request: '+json.dumps({'reference_brief':{'dimensions_m':B['dimensions_m']}}))
 for t in dict.fromkeys(todo):print('MISSING '+t)
 return int(bool(todo))
if __name__=='__main__':raise SystemExit(main())
