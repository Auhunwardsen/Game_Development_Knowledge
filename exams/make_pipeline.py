"""Hand-off packages: a USDZ file and a small Godot project folder, with broken twins. Usage: make_pipeline.py OUT SEED"""
import io,json,pathlib,struct,sys,wave,zipfile
import numpy as np
from PIL import Image
def scene(b):
 x,y,z=b['size_m'];P=[(i*x/2*s,j*y,k*z/2) for s in (1,) for i in (-1,1) for j in (0,1) for k in (-1,1)];Q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
 return f'''#usda 1.0
(
    defaultPrim = "Prop"
    metersPerUnit = 1
    upAxis = "Y"
)

def Xform "Prop"
{{
    def Mesh "Body"
    {{
        int[] faceVertexCounts = [{', '.join(['4']*6)}]
        int[] faceVertexIndices = [{', '.join(str(i) for q in Q for i in q)}]
        point3f[] points = [{', '.join('(%g, %g, %g)'%p for p in P)}]
        uniform token subdivisionScheme = "none"
        asset inputs:picture = @textures/base.png@
    }}
}}
'''.encode()
def png(r,n):o=io.BytesIO();Image.fromarray(np.tile(r.integers(0,256,(1,n,3),dtype=np.uint8),(n,1,1))).save(o,'PNG');return o.getvalue()
def usdz(path,b,r,F=None):
 files=[('scene.usda',scene(b)),('textures/base.png',png(r,b['picture_px']))]
 if F=='scene_is_not_usd':files[0]=('scene.usda',b'this is not a scene')
 if F=='binary_scene_hides_a_missing_file':files[0]=('scene.usdc',b'PXR-USDC'+b'\0'*40+b'textures/missing.png')
 if F=='picture_is_text':files[1]=('textures/base.png',b'not a picture')
 if F=='picture_comes_first':files.reverse()
 if F=='forbidden_file_inside':files.append(('notes.txt',b'todo'))
 with zipfile.ZipFile(path,'w') as z:
  for i,(n,d) in enumerate(files):
   q=zipfile.ZipInfo(n,(2026,1,1,0,0,0));q.compress_type=zipfile.ZIP_DEFLATED if F=='compressed' else zipfile.ZIP_STORED
   if F!='not_aligned':
    pad=-(z.fp.tell()+30+len(n))%64;pad+=64 if 0<pad<4 else 0;q.extra=struct.pack('<HH',0x1986,pad-4)+b'\0'*(pad-4) if pad else b''
   z.writestr(q,d)
def wav(r):
 o=io.BytesIO()
 with wave.open(o,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(44100);w.writeframes((r.standard_normal(4410)*3000).astype('<i2').tobytes())
 return o.getvalue()
def game_project(path,b,r,F=None):
 d=pathlib.Path(path);n=b['prop'];f=f'{n}_01'
 T={'project.godot':f'config_version=5\n\n[application]\n\nconfig/name="{n}"\nrun/main_scene="res://levels/{n}_room.tscn"\n',
  f'props/{f}.gd':'extends Node3D\n\nfunc _ready() -> void:\n\tpass\n',
  f'levels/{n}_room.tscn':f'[gd_scene load_steps=2 format=3]\n\n[ext_resource type="Script" path="res://props/{f}.gd" id="1"]\n\n[node name="Room" type="Node3D"]\n\n[node name="Prop" type="Node3D" parent="."]\nscript = ExtResource("1")\n',
  '.gitignore':'# generated\n.godot/\n/build/\n*.translation\n','.gitattributes':'* text=auto eol=lf\n*.png filter=lfs diff=lfs merge=lfs -text\n*.wav filter=lfs diff=lfs merge=lfs -text\n'}
 B={f'props/{f}.png':png(r,64),f'audio/{n}_hit.wav':wav(r)}
 if F=='wrong_case_in_a_path':k=f'levels/{n}_room.tscn';T[k]=T[k].replace(f'props/{f}.gd',f'props/{f.capitalize()}.gd')
 if F=='capitals_and_spaces':B[f'props/{n.capitalize()} Copy.png']=B[f'props/{f}.png']
 if F=='two_names_one_file':
  # Keep the unsafe spelling on case-insensitive volumes. Other volumes retain both.
  B={f'props/{f.upper()}.png':B[f'props/{f}.png'],**B}
 if F=='generated_folder_not_ignored':T['.gitignore']='/build/\n'
 if F=='build_output_committed':B['build/game.pck']=b'GDPC'+b'\0'*64
 if F=='exported_program_elsewhere':B['exports/game.x86_64']=b'\x7fELF'+b'\0'*64
 if F=='flac_outside_lfs':B[f'audio/{n}_long.flac']=b'fLaC'+b'\0'*64
 if F=='missing_file_in_csharp':T['props/Loader.cs']='var p = GD.Load<Texture2D>("res://props/missing.png");\n'
 if F=='sound_outside_lfs':T['.gitattributes']=T['.gitattributes'].replace('*.wav filter=lfs diff=lfs merge=lfs -text\n','')
 for k,v in {**T,**B}.items():q=d/k;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(v if isinstance(v,bytes) else v.encode())
MAKE=dict(usdz=usdz,game_project=game_project)
def main(out,seed):
 import grade_pipeline as G
 O=pathlib.Path(out);O.mkdir(parents=True,exist_ok=True);r=np.random.default_rng([seed,41]);u=lambda a,b:round(float(r.uniform(a,b)),3)
 B=dict(usdz=dict(size_m=[u(.3,2),u(.3,2),u(.3,2)],picture_px=int(r.choice([64,128,256]))),game_project=dict(prop=str(r.choice(['lamp','crate','door','bench','sign']))));(O/'pipeline.json').write_text(json.dumps(B,indent=1))
 for k,f in MAKE.items():
  for F in (None,*G.FAULTS[k]):f(O/(k+('--'+F if F else '')+G.EXT[k]),B[k],np.random.default_rng([seed,42]),F)
if __name__=='__main__':sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));main(sys.argv[1],int(sys.argv[2]))
