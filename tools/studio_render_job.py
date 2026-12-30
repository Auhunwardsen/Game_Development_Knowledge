"""Blender background job for bounded material preview of a supplied GLB, not production art generation."""
import sys, os, math
import bpy
from mathutils import Vector
from pathlib import Path
source,output=sys.argv[sys.argv.index('--')+1:][:2]
size=int(sys.argv[sys.argv.index('--')+3]);size=max(128,min(768,size))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=source)
meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
if not meshes:raise RuntimeError('No meshes in model')
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
lo=Vector([min(p[i] for p in pts) for i in range(3)]);hi=Vector([max(p[i] for p in pts) for i in range(3)]);center=(lo+hi)/2;span=max(hi-lo)
if span<=0 or not math.isfinite(span):raise RuntimeError('Invalid model bounds')
scene=bpy.context.scene
for obj in list(scene.objects):
    if obj.type in ('CAMERA','LIGHT'):bpy.data.objects.remove(obj,do_unlink=True)
def point(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,relative,power,size_factor):
    data=bpy.data.lights.new(name,'AREA');data.energy=power*span*span;data.shape='DISK';data.size=span*size_factor;o=bpy.data.objects.new(name,data);scene.collection.objects.link(o);o.location=center+Vector(relative)*span;point(o,center)
light('Key',(2,-3,4),450,3);light('Fill',(-3,-1,2),170,3);light('Rim',(1,3,3),300,2)
camdata=bpy.data.cameras.new('PreviewCamera');cam=bpy.data.objects.new('PreviewCamera',camdata);scene.collection.objects.link(cam);cam.location=center+Vector((2.4,-3.2,2.0))*span;point(cam,center);camdata.type='ORTHO';camdata.ortho_scale=span*1.75;camdata.clip_end=max(100,span*20);scene.camera=cam
scene.world=bpy.data.worlds.new('Studio World');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.12,.15,.19,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=8;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=2
scene.render.resolution_x=size;scene.render.resolution_y=size;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=output;scene.render.film_transparent=False
bpy.ops.render.render(write_still=True)
print('GDK_NATIVE_PREVIEW_OK',len(meshes),size,flush=True)
