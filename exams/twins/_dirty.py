"""A dirty copy of the golden shooter pack for repair practice: 2 or 3 faults, chosen by the seed. _dirty.py OUT SEED [FAULT]
OUT must be new. FAULT is always one of the faults; the others stay secret until you open the answer key, OUT-key.json next to OUT."""
import io,json,pathlib,random,shutil,sys
import numpy as np
from PIL import Image
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent.parent))
import make_fps_twins as M
def normals(e):
 """The image entry and pixels of the model's normal map."""
 i=e.j['images'][e.j['textures'][e.j['materials'][0]['normalTexture']['index']]['source']];v=e.j['bufferViews'][i['bufferView']];o=v.get('byteOffset',0);return i,v,np.asarray(Image.open(io.BytesIO(bytes(e.b[o:o+v['byteLength']]))).convert('RGB'))
def flip_green(e):
 """OpenGL to DirectX normals, or back."""
 i,v,a=normals(e);a=a.copy();a[...,1]=255-a[...,1];f=io.BytesIO();Image.fromarray(a).save(f,'PNG');e.b.extend(b'\0'*(-len(e.b)%4));v['byteOffset']=len(e.b);v['byteLength']=len(f.getvalue());e.b.extend(f.getvalue());i['mimeType']='image/png'
def green_down(e):
 """True for DirectX normals (green down). A bump has one height per pixel, so its slopes must agree along both diagonals; that holds for only one direction of green.
 Needs relief that is not flat and not only in rows or columns; the truck's flat map cannot be judged."""
 a=normals(e)[2]/127.5-1;p,q=a[...,0]/a[...,2],a[...,1]/a[...,2];s=float((np.diff(p,axis=0)[:,:-1]*np.diff(q,axis=1)[:-1]).sum());assert abs(s)>.1,'too flat to tell';return s>0
NO_CHECK={'normal_green_inverted':(M.R,flip_green,None)} # exams/grade_fps_slice.py has no check for this one
POOL={**{k:M.TWINS[k][:3] for k in ('exported_in_inches','fifth_bone_on_one_magazine_point','occlusion_dropped','loop_hitches_on_frame_one','loop_starts_on_frame_one','mp3_with_40_ms_gap','loop_ends_in_40_ms_of_silence','idle_6_db_too_loud','roughness_and_metal_swapped','muzzle_socket_turned','wheel_joint_turned_4_degrees','cab_hull_misnamed','magazine_texture_stretched')},**NO_CHECK}
def clash(a,b):
 """Two faults that would hide each other: the same sound, or both on the wheel loop."""
 return POOL[a][0].split('.')[0]==POOL[b][0].split('.')[0] and ('.' in POOL[a][0] or {a,b}=={'loop_hitches_on_frame_one','loop_starts_on_frame_one'})
def choose(seed,first=None):
 r=random.Random(seed);names=[k for k in sorted(POOL) if '.mp3' not in POOL[k][0] or shutil.which('ffmpeg')]
 if first and first not in names:raise SystemExit(f'{first} is not possible here; choose from '+', '.join(names))
 F=[first] if first else [];n=r.choice((2,3));r.shuffle(names)
 for k in names:
  if len(F)<n and k not in F and not any(clash(k,x) for x in F):F.append(k)
 return F
def dirty(out,seed,first=None):
 out=pathlib.Path(out).resolve();key=out.with_name(out.name+'-key.json');F=choose(seed,first)
 if out.exists() or key.exists():raise SystemExit(f'{out} or its key exists already')
 shutil.copytree(M.GOLD,out);models={}
 for k in F:
  n,f,_=POOL[k]
  if '.' not in n:e=models.setdefault(n,M.Edit(n));f(e)
  else:(out/(n.split('.')[0]+'.wav')).unlink();f(out/n)
 for n,e in models.items():e.save(out/f'{n}.glb')
 key.write_text(json.dumps([dict(fault=k,file=POOL[k][0] if '.' in POOL[k][0] else POOL[k][0]+'.glb',check=POOL[k][2]) for k in F],indent=1)+'\n');return F,key
if __name__=='__main__':
 if len(sys.argv) not in (3,4):raise SystemExit(__doc__)
 F,key=dirty(sys.argv[1],int(sys.argv[2]),*sys.argv[3:]);print(f'{len(F)} faults in {sys.argv[1]}. Diagnose and repair first, then open {key}')
