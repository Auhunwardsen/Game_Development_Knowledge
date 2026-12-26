"""Pictures of the finished .glb files, loaded fresh. preview.py OUT PICTURES"""
import bpy,sys,pathlib,math
from mathutils import Vector
OUT,PIC=map(pathlib.Path,sys.argv[-2:]);PIC.mkdir(exist_ok=True)
SH=[('rifle_right','SK_Rifle_Carbine',(-1,.12,.10),1.0,None,0,(0,-.02,.135),0),('rifle_front','SK_Rifle_Carbine',(-.62,.42,.75),.86,None,0,(0,-.02,.14),0),('rifle_reload','SK_Rifle_Carbine',(-1,.15,.25),1.05,'Rifle_Reload_Tactical',13,(0,-.08,.135),0),
 ('grenade','SK_FragGrenade',(.55,.35,.8),.15,None,0,(.006,.05,0),0),('grenade_pulled','SK_FragGrenade',(.75,.3,-.55),.21,'Grenade_PullPin',24,(.02,.055,-.01),0),('truck_front','SK_TacticalTruck',(.62,.38,.85),6.0,None,0,(0,1.05,0),0),('truck_rear','SK_TacticalTruck',(-.8,.45,-.75),6.0,None,0,(0,1.05,0),0),('truck_lod1','SK_TacticalTruck',(.62,.38,.85),6.0,None,0,(0,1.05,0),1),('truck_lod2','SK_TacticalTruck',(.62,.38,.85),6.0,None,0,(0,1.05,0),2)]
B=lambda p:Vector((p[0],-p[2],p[1]))
for name,n,d,w,clip,fr,c,lod in SH:
 if len(sys.argv)>3 and not any(a in name for a in sys.argv[1:-2]):continue
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(OUT/f'{n}.glb'));S=bpy.context.scene
 for o in S.objects:
  if o.type=='MESH' and not o.name.endswith(f'LOD{lod}'):o.hide_render=True
  if o.type=='ARMATURE':
   for t in o.animation_data.nla_tracks if o.animation_data else ():t.mute=t.name!=clip
   if o.animation_data:o.animation_data.action=None
   if not clip:o.data.pose_position='REST'
 S.frame_set(fr);cam=bpy.data.objects.new('c',bpy.data.cameras.new('c'));S.collection.objects.link(cam);S.camera=cam;v=B(d).normalized();cam.data.lens=70;cam.location=B(c)+v*w*2.1;cam.rotation_euler=(-v).to_track_quat('-Z','Y').to_euler();cam.data.clip_start=.01
 for q,e,s in ((B((-.6,1,.7)),4.,1.),(B((.9,.5,.3)),1.6,1.3),(B((0,.6,-1)),3.,.8)):
  l=bpy.data.lights.new('l','AREA');l.size=w*s;l.energy=e*w*w*14;o=bpy.data.objects.new('l',l);S.collection.objects.link(o);o.location=B(c)+q.normalized()*w*1.8;o.rotation_euler=(-q).to_track_quat('-Z','Y').to_euler()
 W=bpy.data.worlds.new('w');S.world=W;W.use_nodes=True;W.node_tree.nodes['Background'].inputs[0].default_value=(.30,.33,.37,1);W.node_tree.nodes['Background'].inputs[1].default_value=.7
 if 'truck' in name:
  bpy.ops.mesh.primitive_plane_add(size=200);m=bpy.data.materials.new('g');m.use_nodes=True;m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.16,.16,.155,1);m.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=.9;bpy.context.object.data.materials.append(m)
 S.render.engine='CYCLES';S.cycles.samples=40;S.cycles.use_denoising=True;S.render.resolution_x,S.render.resolution_y=1100,620;S.view_settings.view_transform='AgX';S.render.filepath=str(PIC/f'{name}.png');bpy.ops.render.render(write_still=True)
