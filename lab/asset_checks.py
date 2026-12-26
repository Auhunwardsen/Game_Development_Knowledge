#!/usr/bin/env python3
"""Real files made in Blender, then measured without Blender: a stop clip, held items, a path-traced reference picture, and a staged fall with its sound.
Each check does the job the recommended way and the common wrong way; the first must hold and the second must fail.
Usage: APPS_DIR=... python3 lab/asset_checks.py lab/report_assets.json [SEED]     a missing Blender is SKIPPED"""
import datetime,json,pathlib,sys,tempfile,wave
import numpy as np
L=pathlib.Path(__file__).resolve().parent;sys.path[:0]=[str(L),str(L.parent/'exams')]
import toolbox
from glb import Glb
from stress import bpy
C={}
def check(f):C[f.__name__]=f;return f
def keys(g,node):
 # Blender writes one animation per moving object, so look through all of them
 a,c=next((a,c) for a in g.j['animations'] for c in a['channels'] if c['target']['path']=='translation' and g.nodes[c['target']['node']]['name']==node);s=a['samplers'][c['sampler']];return g.acc(s['input']).ravel(),g.acc(s['output'])
MOVE='''import json
J=json.load(open(A[1]));bpy.context.scene.render.fps=60
for n,k in J.items():
 bpy.ops.mesh.primitive_cube_add(size=.2);o=bpy.context.object;o.name=n
 for f,p in k:o.location=p;o.keyframe_insert('location',frame=f)
bpy.context.scene.frame_end=max(int(f) for k in J.values() for f,_ in k);bpy.ops.export_scene.gltf(filepath=A[0],export_format='GLB')
'''
def clip(w,n,J):(w/f'{n}.json').write_text(json.dumps(J));bpy(w,MOVE,w/f'{n}.glb',w/f'{n}.json');return Glb(w/f'{n}.glb')
@check
def stop_clip_matches_controller(w,r):
 """The game's body brakes at 60 steps a second. The clip must cover the same ground, or the feet slide at the end."""
 V=[(float(r.uniform(4,8)),float(r.uniform(8,16))) for _ in range(4)];real=[];dt=1/60
 for v,b in V:
  x,u=0.,v
  while u>0:u=max(0.,u-b*dt);x+=u*dt
  real.append(x)
 def go(n,D):
  g=clip(w,n,{f'Root{i}':[[0,[i,0,0]],[max(1,round(v/b*60)),[i,-d,0]]] for i,((v,b),d) in enumerate(zip(V,D))});o=[]
  for i in range(len(V)):t,p=keys(g,f'Root{i}');o.append(np.linalg.norm(p[-1]-p[0]))
  return max(abs(a-b) for a,b in zip(o,real))
 a=go('stop_ok',[v*v/(2*b)-v*dt/2 for v,b in V]);b=go('stop_bad',[v*v/(2*b) for v,b in V]);return a<=.02,b<=.02,f'largest gap {a*1000:.1f} mm with the half-step correction, {b*1000:.1f} mm with speed x speed / (2 x braking) alone'
ITEM='''import json,mathutils
J=json.load(open(A[1]))
for i,(size,grip) in enumerate(J['items']):
 bpy.ops.object.select_all(action='DESELECT');bpy.ops.mesh.primitive_cylinder_add(radius=.02,depth=size,vertices=12);o=bpy.context.object;o.name=f'Item{i}'
 bpy.ops.mesh.primitive_uv_sphere_add(radius=.004,segments=8,ring_count=6,location=(0,0,grip));m=bpy.context.object;m.name=f'Grip{i}';bpy.ops.object.transform_apply(location=True)
 if J['fix']:
  for q in (o,m):q.data.transform(mathutils.Matrix.Translation((0,0,-grip)))
bpy.ops.export_scene.gltf(filepath=A[0],export_format='GLB')
'''
@check
def any_item_fits_any_socket(w,r):
 """Three items, five sockets, no offset stored per item: the painted grip must land on the socket."""
 I=[(float(s),float(s*r.uniform(-.4,-.2))) for s in r.uniform(.3,1.2,3)];M=[]
 for _ in range(5):q=r.normal(size=4);M.append(Glb.mat(r.uniform(-1,1,3),q/np.linalg.norm(q),1))
 def go(n,fix):
  (w/f'{n}.json').write_text(json.dumps(dict(items=I,fix=fix)));bpy(w,ITEM,w/f'{n}.glb',w/f'{n}.json');g=Glb(w/f'{n}.glb');W=g.world();e=[]
  for i in range(3):
   k=g.name[f'Grip{i}'];p=g.acc(g.j['meshes'][g.nodes[k]['mesh']]['primitives'][0]['attributes']['POSITION']);c=(W[k]@np.r_[(p.min(0)+p.max(0))/2,1])
   e+=[np.linalg.norm((m@c)[:3]-m[:3,3]) for m in M]
  return max(e)
 a,b=go('grip_ok',True),go('grip_bad',False);return a<.001,b<.001,f'grip misses the socket by {a*1000:.2f} mm with the grip at the origin, {b*1000:.0f} mm with the origin in the middle'
SHOT='''s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False;s.render.resolution_x=s.render.resolution_y=64;s.render.resolution_percentage=100
s.render.image_settings.file_format='OPEN_EXR';s.render.image_settings.color_depth='32'
bpy.ops.mesh.primitive_plane_add(size=8);bpy.ops.mesh.primitive_plane_add(size=8,location=(0,2,2),rotation=(1.5708,0,0));bpy.ops.mesh.primitive_uv_sphere_add(location=(0,0,1))
bpy.ops.object.light_add(type='AREA',location=(3,-3,4),rotation=(.8,.6,0));bpy.context.object.data.energy=300;bpy.context.object.data.size=2
bpy.ops.object.camera_add(location=(0,-7,2),rotation=(1.4,0,0));s.camera=bpy.context.object;import array
for n in A[1].split(','):
 for seed in (1,2):
  s.cycles.samples=int(n);s.cycles.seed=seed;s.render.filepath=f'{A[0]}/r{n}_{seed}.exr';bpy.ops.render.render(write_still=True)
  i=bpy.data.images.load(s.render.filepath);a=array.array('f',i.pixels[:]);open(f'{A[0]}/r{n}_{seed}.f32','wb').write(a.tobytes())
'''
@check
def reference_render_has_settled(w,r):
 """A path-traced picture may judge a game's picture only when two different random seeds agree."""
 bpy(w,SHOT,w,'4,64,1024');q=lambda n,s:np.fromfile(w/f'r{n}_{s}.f32',np.float32).reshape(-1,4)[:,:3]
 d={n:float(np.sqrt(((q(n,1)-q(n,2))**2).mean())/q(n,1).mean()) for n in (4,64,1024)};fall=d[4]/d[64];return d[1024]<.03 and 2.5<fall<6,d[4]<.03,f'two seeds differ by {d[4]:.1%} of the mean at 4 samples, {d[64]:.1%} at 64 and {d[1024]:.1%} at 1024; 16 times the samples cut noise {fall:.1f} times (4 expected)'
@check
def staged_fall_with_sound(w,r):
 """Combined: five body parts touch down in order in the clip, and each thump in the sound file starts with its contact."""
 m=np.array([.12,.2,.3,.2,.18]);gap=r.uniform(.05,.09,5);good=np.round((.4+np.cumsum(gap))*60).astype(int);bad=np.full(5,30)
 def go(n,F):
  g=clip(w,n,{f'Part{i}':[[0,[i*.3,0,1.]],[int(f),[i*.3,0,.1]],[80,[i*.3,0,.1]]] for i,f in enumerate(F)});T=[]
  for i in range(5):t,p=keys(g,f'Part{i}');T.append(t[np.argmax(p[:,1]<=p[:,1].min()+.001)])
  T=np.array(T);sr=48000;x=np.zeros(int(sr*1.6));k=np.arange(int(.05*sr))/sr
  for a,q in zip(T,m):i=int(round(a*sr));x[i:i+len(k)]+=q*np.exp(-k*90)*np.sin(2*np.pi*140*k)
  with wave.open(str(w/f'{n}.wav'),'wb') as f:f.setnchannels(1);f.setsampwidth(2);f.setframerate(sr);f.writeframes((np.clip(x,-1,1)*32000).astype('<i2').tobytes())
  with wave.open(str(w/f'{n}.wav')) as f:y=np.frombuffer(f.readframes(f.getnframes()),'<i2')/32768
  h=int(.005*sr);e=np.sqrt((y[:len(y)//h*h].reshape(-1,h)**2).mean(1));on=[i*.005 for i in range(1,len(e)) if e[i]>.02 and e[i]>2*e[i-1]+1e-4];hits=[]
  for a in on:
   if not hits or a-hits[-1]>.03:hits.append(a)
  worst=max(m[abs(T-a)<=.034].sum() for a in T);heard=len(hits)==5 and max(abs(np.array(hits)-np.sort(T)))<=.04;return heard and worst<.5,worst,len(hits)
 a,b=go('fall_ok',good),go('fall_bad',bad);return a[0],b[0],f'at most {a[1]:.0%} of the body lands at one moment and {a[2]} thumps are heard in step; landing at once gives {b[1]:.0%} and {b[2]} thump'
def main(a):
 seed=int(a[1]) if len(a)>1 else int(np.random.default_rng().integers(1e6));o={};skip=[] if toolbox.find('blender') else [toolbox.missing('blender')]
 for i,(n,f) in enumerate({} if skip else C.items()):
  with tempfile.TemporaryDirectory() as d:ok,bad,why=f(pathlib.Path(d),np.random.default_rng([seed,i]))
  o[n]=dict(recommended=bool(ok),wrong_way=bool(bad),detail=why);print('PASS' if ok and not bad else 'FAIL',n,'|',why)
 for s in skip:print('SKIPPED',s)
 if a:pathlib.Path(a[0]).write_text(json.dumps(dict(date=str(datetime.date.today()),seed=seed,checks=o,skipped=skip,failures=[n for n,v in o.items() if not v['recommended'] or v['wrong_way']]),indent=1)+'\n')
 return any(not v['recommended'] or v['wrong_way'] for v in o.values())
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
