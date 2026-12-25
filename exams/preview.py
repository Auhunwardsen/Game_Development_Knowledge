"""One picture of a graded set, so a person can look at it too. Usage: BPY_PYTHON preview.py SET_DIR OUT.png (needs Blender's bpy and Pillow)"""
import bpy,math,pathlib,sys
from mathutils import Vector
D=pathlib.Path(sys.argv[1]).resolve();out=pathlib.Path(sys.argv[2]).resolve();out.mkdir(parents=True,exist_ok=True)
def shot(name,src,setup,cam,look,w=420,h=340):
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=60;bpy.ops.import_scene.gltf(filepath=str(D/src));s=bpy.context.scene;setup();m=bpy.data.materials.new('M');m.use_nodes=True;b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(.35,.55,.75,1);b.inputs['Roughness'].default_value=.5
 for o in s.objects:
  if o.type=='MESH':
   o.data.materials.clear();o.data.materials.append(m)
   if 'colonly' in o.name:o.hide_render=True
 c=bpy.data.objects.new('C',bpy.data.cameras.new('C'));s.collection.objects.link(c);c.location=cam;c.data.lens=40;c.rotation_euler=(Vector(look)-c.location).to_track_quat('-Z','Y').to_euler();s.camera=c
 l=bpy.data.objects.new('S',bpy.data.lights.new('S','SUN'));s.collection.objects.link(l);l.data.energy=3;l.rotation_euler=(.8,.2,.6);w_=bpy.data.worlds.new('W');s.world=w_;w_.use_nodes=True;next(n for n in w_.node_tree.nodes if n.type=='BACKGROUND').inputs[0].default_value=(.8,.85,.9,1)
 s.render.engine='CYCLES';s.cycles.samples=16;s.cycles.use_denoising=False;s.render.resolution_x=w;s.render.resolution_y=h;s.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
def spread(names,dx):
 def f():
  for i,n in enumerate(names):bpy.data.objects[n].location.x+=i*dx
 return f
def opened():bpy.data.objects['Door'].rotation_mode='XYZ';bpy.data.objects['Door'].rotation_euler.z=math.radians(-50)
def act(rig,name,frame):
 def f():
  o=bpy.data.objects[rig];o.animation_data.action=next(a for a in bpy.data.actions if a.name.startswith(name))
  try:o.animation_data.action_slot=o.animation_data.action.slots[0]
  except Exception:pass
  for q in bpy.data.objects:
   if q.name.startswith(('Crate','Icosphere')) and name!='grab':q.hide_render=True
  bpy.context.scene.render.fps=60;bpy.context.scene.frame_set(frame)
 return f
shot('door','door.glb',opened,(1.9,-3.2,1.7),(.5,0,1.1));shot('kit','kit.glb',spread(['Wall','WallDoor','WallHalfHigh'],4.02),(6.5,-15,4),(6.5,0,1.4));shot('vase','vase.glb',spread(['Vase_LOD0','Vase_LOD1','Vase_LOD2'],.9),(.9,-3.2,1.2),(.9,0,.4))
for n,f in (('walk',8),('sprint',6),('jump',45),('stand',28),('grab',60)):shot(n,'biped.glb',act('Hero',n,f),(3.6,-1.2,1.3),(0,0,.95))
shot('trot','quadruped.glb',act('Dog','trot',9),(2.2,-.6,.8),(0,0,.4))
