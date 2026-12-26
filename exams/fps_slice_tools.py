"""Runs the shooter pack through real programs. A program that is not installed is SKIPPED, never passed. Used by grade_fps_slice.py --tools."""
import json,pathlib,re,shutil,tempfile
import numpy as np
import toolbox as T
from grade_fps_slice import SPEC,SOUND,decode,kweight,GOLD
HERE=pathlib.Path(__file__).resolve().parent;IMPORTER=HERE.parent/'lab/fps_slice/godot/fps_slice_post_import.gd'
JS="const v=require(process.argv[1]),fs=require('fs');v.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2])),{maxIssues:20}).then(r=>console.log('RESULT='+JSON.stringify([r.issues.numErrors,r.issues.numWarnings,[...new Set(r.issues.messages.map(m=>m.code))]]))).catch(e=>console.log('RESULT=[1,0,[\"rejected\"]]'))"
BL='''
import bpy,json,sys
from mathutils import Vector
out={}
for f in sys.argv[sys.argv.index('--')+1:]:
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30;bpy.ops.import_scene.gltf(filepath=f)
 A=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];d=bpy.context.evaluated_depsgraph_get();L=[o for o in bpy.data.objects if o.type=='MESH' and o.name.endswith('_LOD0')][0]
 bpy.context.scene.frame_set(0);bpy.context.view_layer.update();d.update();e=L.evaluated_get(d);v=[e.matrix_world@x.co for x in e.data.vertices];lo=[min(p[i] for p in v) for i in range(3)];hi=[max(p[i] for p in v) for i in range(3)]
 out[f.split('/')[-1]]=dict(bones=sorted(b.name for b in A.data.bones),size=[round(hi[i]-lo[i],4) for i in range(3)],low=round(lo[2],4),most=max(sum(g.weight>1e-4 for g in x.groups) for x in L.data.vertices),clips={a.name:[round(x,2) for x in a.frame_range] for a in bpy.data.actions},empties=sorted(o.name for o in bpy.data.objects if o.name.startswith('socket_')),hulls=sum(o.name.startswith('UCX_') for o in bpy.data.objects))
print('RESULT='+json.dumps(out))
'''
def last(o):m=re.findall(r'RESULT=(.*)',o);return json.loads(m[-1]) if m else None
def validator(d,w):
 e=T.find('gltf-validator');r={}
 for n in SPEC:
  c,o=T.sh(T.find('node') or 'node','-e',JS,e,d/f'{n}.glb') if e.endswith('.js') else (1,'');r[n]=last(o)
 return all(x and x[0]==0 for x in r.values()),{n:f'{x[0]} errors, {x[1]} warnings {x[2]}' if x else 'no answer' for n,x in r.items()}
def blender(d,w):
 e=T.find('blender');(w/'b.py').write_text(BL);F=[d/f'{n}.glb' for n in SPEC];c,o=T.sh(e,w/'b.py','--',*F) if 'python' in pathlib.Path(e).name else T.sh(e,'-b','--factory-startup','-P',w/'b.py','--',*F);r=last(o);bad=[]
 if not r:return False,o[-300:]
 for n,s in SPEC.items():
  x=r[n+'.glb'];X,Z,Y=x['size'][0],x['size'][1],x['size'][2]
  if x['bones']!=sorted(s['bones']):bad.append(f'{n} bones')
  if not all(a<=v<=b for v,(a,b) in zip((X,Y,Z),s['size'])):bad.append(f'{n} size {x["size"]}')
  if s['ground'] is not None and abs(x['low'])>s['ground']:bad.append(f'{n} lowest point {x["low"]}')
  if x['most']>4 or x['hulls']!=s['hulls']:bad.append(f'{n} influences {x["most"]}, hulls {x["hulls"]}')
  for k,N in s['clips'].items():
   q=next((v for a,v in x['clips'].items() if a.startswith(k)),None)
   if q is None or abs(q[1]-q[0]-N)>.05:bad.append(f'{n} {k} {q}')
 if r['SK_Rifle_Carbine.glb']['empties']!=['socket_foregrip','socket_muzzle','socket_optic']:bad.append('sockets')
 return not bad,bad or {n:[*x['size'],*x['clips'].items()] for n,x in r.items()}
def project(d,w):
 """The pack imported twice: as Godot does it alone (plain) and with the repository's import script (ready)."""
 g=T.find('godot');p=w/'godot';p.mkdir();(p/'project.godot').write_text('config_version=5\n');shutil.copy(HERE/'fps_slice_runtime.gd',p/'check.gd');shutil.copy(IMPORTER,p/IMPORTER.name)
 for k in ('plain','ready'):
  (p/k).mkdir();[shutil.copy(d/f'{n}.glb',p/k) for n in SPEC]
 shutil.copy(d/'SFX_Truck_Engine_Idle_Loop.ogg',p);T.sh(g,'--headless','--path',p,'--import')
 for n in SPEC:
  f=p/'ready'/f'{n}.glb.import';t=f.read_text();assert 'import_script/path=""' in t;f.write_text(t.replace('import_script/path=""',f'import_script/path="res://{IMPORTER.name}"'))
 shutil.rmtree(p/'.godot') # Godot sometimes keeps the old import when only the settings changed a moment ago
 c,log=T.sh(g,'--headless','--path',p,'--import');c2,o=T.sh(g,'--headless','--path',p,'-s','check.gd','--',w/'godot.json');log+=o
 return (json.loads((w/'godot.json').read_text()) if (w/'godot.json').exists() else None),log
def godot(d,w):
 r,log=project(d,w)
 if not r:return False,log[-400:]
 bad=['engine log: '+x for x in re.findall(r'(?:SCRIPT ERROR|ERROR).*',log)[:3]]
 for n,s in SPEC.items():
  x=r['ready/'+n]
  if 'error' in x:bad.append(n+' not imported');continue
  if sorted(x['bones'])!=sorted(s['bones']):bad.append(f'{n} bones {x["bones"]}')
  if x['drawn_ucx'] or x['shapes']!=s['hulls']:bad.append(f'{n} draws {x["drawn_ucx"]} hulls and has {x["shapes"]} shapes')
  if x['drawn_near']!=[n+'_LOD0'] or x['drawn_far']!=[n+'_LOD2']:bad.append(f'{n} shows {x["drawn_near"]} near, {x["drawn_far"]} far')
  for k,N in s['clips'].items():
   c=x['clips'].get(k)
   if not c:bad.append(k+' missing');continue
   if abs(c['length']-N/30)>.002:bad.append(f'{k} lasts {c["length"]:.3f} s')
   if c['loops']!=k.endswith('_Loop'):bad.append(f'{k} loops: {c["loops"]}')
   if k!='Grenade_PullPin' and c['gap']>.002:bad.append(f'{k} ends {c["gap"]} away from its start')
   for b in dict(Rifle_Fire_Cycle=['bolt_carrier','trigger'],Rifle_Reload_Tactical=['magazine','bolt_carrier','charging_handle'],Grenade_PullPin=['pin','spoon'],Truck_Wheel_Spin_Loop=['wheel_FL','wheel_FR','wheel_RL','wheel_RR'])[k]:
    if c['moved'][b]<.03:bad.append(f'{b} does not move in {k}')
 for k,v in r['ready/SK_Rifle_Carbine']['sockets'].items():
  a=np.degrees(np.arctan2(np.hypot(v[3],v[4]),v[5]))
  if a>.25:bad.append(f'{k} points {a:.1f} degrees off')
 if len(r['ready/SK_Rifle_Carbine']['sockets'])!=3:bad.append('sockets missing')
 if abs(r['engine_ogg_seconds']-4)>.001:bad.append(f'engine loop lasts {r["engine_ogg_seconds"]} s')
 return not bad,bad or 'bones, sockets, clips, collision shapes and detail levels all work with the import script'
def godot_alone(d,w):
 """Not a mark for the pack: a PASS means Godot alone still gets these four things wrong, so the import script is still needed."""
 r,log=project(d,w);t=r['plain/SK_TacticalTruck'];c=r['plain/SK_Rifle_Carbine']['clips'];v=dict(collision_hulls_drawn=t['drawn_ucx'],detail_levels_drawn_at_once=len(t['drawn_near']),clip_names=sorted(c)+sorted(t['clips']),fire_clip_loops=next(x['loops'] for k,x in c.items() if k.startswith('Rifle_Fire')));return v==dict(collision_hulls_drawn=5,detail_levels_drawn_at_once=3,clip_names=['Rifle_Fire','Rifle_Reload_Tactical','Truck_Wheel_Spin'],fire_clip_loops=True),v
def ffmpeg(d,w):
 bad=[];r={}
 for f in sorted(p for p in d.iterdir() if p.suffix in('.wav','.ogg')):
  loop='Loop' in f.name;c,o=T.sh(T.find('ffmpeg'),'-hide_banner','-nostats',*(['-stream_loop','2'] if loop else []),'-i',f,'-af','ebur128=peak=true','-f','null','-');s=o[o.rindex('Summary:'):];tp=float(re.search(r'Peak:\s+(-?[\d.]+)',s)[1]);r[f.name]=[tp]
  if tp>-1:bad.append(f'{f.name} true peak {tp}')
  if loop:
   I=float(re.search(r'I:\s+(-?[\d.]+)',s)[1]);r[f.name].append(I);x,sr=decode(f);own=kweight(np.tile(x[:,0],3),sr)
   if abs(I+18)>.5 or abs(I-own)>.3:bad.append(f'{f.name} {I} LUFS, own meter {own:.1f}')
 return not bad,bad or r
def sox(d,w):
 bad=[];r={}
 for f in sorted(d.glob('*.wav')):
  c,o=T.sh(T.find('sox'),f,'-n','stats');q=lambda k:float(re.search(k+r'\s+(-?[\d.]+)',o)[1]);dc,pk,flat=q('DC offset'),q('Pk lev dB'),q('Flat factor');c,o=T.sh(T.find('sox'),'--i','-s',f);n=int(o.split()[-1]);want=round(SOUND[f.stem]['s']*48000);r[f.name]=[pk,dc,n]
  if abs(dc)>.001 or pk>-1 or flat>0 or n!=want:bad.append(f'{f.name} peak {pk} dB, DC {dc}, flat {flat}, {n} samples')
 return not bad,bad or r
def unreal(d,w):return False,'found, but no import test is written yet'
RUN=[('gltf_validator','gltf-validator',validator),('blender_reimport','blender',blender),('godot_import_and_playback','godot',godot),('godot_without_the_script','godot',godot_alone),('ffmpeg_loudness_and_true_peak','ffmpeg',ffmpeg),('sox_peak_offset_length','sox',sox),('unreal_import','UnrealEditor-Cmd',unreal)]
def run(d=GOLD,only=None):
 d=pathlib.Path(d).resolve();out={}
 for n,need,f in RUN:
  if only and n not in only:continue
  if not T.find(need):out[n]=dict(result=T.missing(need),detail='')
  else:
   with tempfile.TemporaryDirectory() as t:
    try:ok,v=f(d,pathlib.Path(t))
    except Exception as e:ok,v=False,f'{type(e).__name__}: {e}'
   out[n]=dict(result='PASS' if ok else 'FAIL',detail=v)
  print(out[n]['result'],n,str(out[n]['detail'])[:700])
 return out
