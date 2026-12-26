#!/usr/bin/env python3
"""Build the whole pack: make_pack.py OUT [--install]. Needs Blender (bpy) and FFmpeg, found by exams/toolbox.py. --install copies the result to exams/golden/fps_slice."""
import pathlib,shutil,subprocess,sys
H=pathlib.Path(__file__).resolve().parent;R=H.parents[1];sys.path[:0]=[str(H),str(R/'exams')]
import toolbox,textures,sounds
O=pathlib.Path(sys.argv[1]).resolve();O.mkdir(parents=True,exist_ok=True)
def blender(step):
 exe=toolbox.find('blender');assert exe,toolbox.missing('blender');a=[str(H/'blender_steps.py')] if 'python' in pathlib.Path(exe).name else ['-b','--factory-startup','--python',str(H/'blender_steps.py'),'--'];r=subprocess.run([exe,*a,step,str(O)],capture_output=True,text=True)
 if 'Traceback' in r.stdout+r.stderr:raise SystemExit((r.stdout+r.stderr)[-1500:])
blender('bake');textures.make(O);blender('export');sounds.make(O)
if '--install' in sys.argv:
 G=R/'exams/golden/fps_slice';G.mkdir(parents=True,exist_ok=True);[shutil.copy(p,G/p.name) for p in O.iterdir() if p.suffix in('.glb','.wav','.ogg')];print('installed',len(list(G.iterdir())),'files')
