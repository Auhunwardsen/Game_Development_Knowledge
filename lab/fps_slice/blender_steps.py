"""Runs in Blender's Python. bake OUT: ambient occlusion of each model. export OUT: rigs, clips and .glb files. The three steps are driven by make_pack.py."""
import bpy,bmesh,sys,pathlib,json
import numpy as np
HERE=pathlib.Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import assets as A
step,OUT=sys.argv[-2],pathlib.Path(sys.argv[-1]);B=lambda v:np.c_[v[:,0],-v[:,2],v[:,1]] # glTF axes to Blender axes
def fresh():bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
def mesh(name,parts,lod,spread=False):
 """One mesh from the parts that this detail level shows, with exact normals, texture places and one bone per part."""
 V=[];N=[];U=[];F=[];W=[];o=0
 for p,b,st,keep in parts:
  if keep<lod or not len(p['f']):continue
  uv=p['tex']+([1.,0.] if spread and p['shared'] else [0.,0.]);V.append(p['v']);N.append(p['n']);U.append(uv);F.append(p['f']+o);W+=[b]*len(p['v']);o+=len(p['v'])
 V,N,U,F=map(np.concatenate,(V,N,U,F));m=bpy.data.meshes.new(name);m.from_pydata(B(V).tolist(),[],F.tolist());uv=m.uv_layers.new(name='UVMap');k=F.ravel();uv.data.foreach_set('uv',np.c_[U[k,0],1-U[k,1]].astype('f').ravel());m.shade_smooth();m.normals_split_custom_set_from_vertices(B(N).tolist());m.update();ob=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(ob);return ob,np.array(W)
def bake():
 for n,k in A.ASSETS.items():
  fresh();L,C,at,ppm=A.layout(n);ob,_=mesh('bake',L[0][0],0,True);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=24;w=bpy.data.worlds.new('w');s.world=w;w.light_settings.distance=.6 if 'Truck' in n else .05 if 'Rifle' in n else .02
  im=bpy.data.images.new('ao',1024,1024,float_buffer=False);im.colorspace_settings.name='Non-Color';m=bpy.data.materials.new('m');m.use_nodes=True;t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;m.node_tree.nodes.active=t;ob.data.materials.append(m);bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.bake(type='AO',margin=6);im.filepath_raw=str(OUT/f'{n}_ao.png');im.file_format='PNG';im.save()
def turn(ax,deg):a=np.radians(deg)/2;q=[np.cos(a),0,0,0];q[1+ax]=np.sin(a);return q
ease=lambda x:x*x*(3-2*x)
def lerp(f,K):
 """Eased value at frame f from (frame, value) pairs."""
 for (a,x),(b,y) in zip(K,K[1:]):
  if f<=b:return x+(y-x)*ease((f-a)/(b-a))
 return K[-1][1]
KICK=[0,1.,.95,.6,.3,.08,0];BOLT=[0,-.066,-.072,-.058,-.030,-.006,0];PULL=[0,14,14,9,3,0,0]
CLIPS=dict(SK_Rifle_Carbine=dict(
  Rifle_Fire_Cycle=(6,lambda f:dict(bolt_carrier=((0,0,BOLT[f]),(0,0)),trigger=((0,0,0),(0,PULL[f])),receiver=((0,0,-.006*KICK[f]),(0,-.7*KICK[f])))),
  Rifle_Reload_Tactical=(60,lambda f:dict(magazine=((0,lerp(f,[(0,0),(6,0),(18,-.36),(30,-.36),(41,-.004),(43,.0008),(45,0),(60,0)]),lerp(f,[(0,0),(8,0),(18,.05),(30,.04),(38,0),(60,0)])),(0,lerp(f,[(0,0),(8,0),(18,-16),(30,-12),(39,0),(60,0)]))),
   charging_handle=((0,0,lerp(f,[(0,0),(46,0),(50,-.070),(51,-.070),(55,0),(60,0)])),(0,0)),bolt_carrier=((0,0,lerp(f,[(0,0),(46,0),(50,-.070),(52,-.070),(54,0),(60,0)])),(0,0)),
   receiver=((0,lerp(f,[(0,0),(8,.012),(40,.012),(56,0),(60,0)]),0),(2,lerp(f,[(0,0),(8,-14),(40,-14),(56,0),(60,0)])))))),
 SK_FragGrenade=dict(Grenade_PullPin=(30,lambda f:dict(pin=((lerp(f,[(0,0),(3,.002),(13,.060),(30,.075)]),0,0),(0,lerp(f,[(0,0),(4,-20),(13,-35),(30,-35)]))),spoon=((0,0,0),(0,lerp(f,[(0,0),(14,0),(19,122),(24,112),(30,115)])))))),
 SK_TacticalTruck=dict(Truck_Wheel_Spin_Loop=(30,lambda f:{w:((0,0,0),(0,12.*f)) for w in ('wheel_FL','wheel_FR','wheel_RL','wheel_RR')})))
def material(n):
 """Base color, one ORM picture and a normal map (+Y). Occlusion goes through the node group that the exporter looks for."""
 m=bpy.data.materials.new('M_'+n[3:]);m.use_nodes=True;m.use_backface_culling=True;N=m.node_tree;P=N.nodes['Principled BSDF']
 def tex(kind,data):t=N.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(OUT/f'T_{n[3:]}_{kind}.png'));t.image.name=f'T_{n[3:]}_{kind}';t.image.colorspace_settings.name='Non-Color' if data else 'sRGB';return t.outputs['Color']
 N.links.new(tex('BC',False),P.inputs['Base Color']);s=N.nodes.new('ShaderNodeSeparateColor');N.links.new(tex('ORM',True),s.inputs[0]);N.links.new(s.outputs[1],P.inputs['Roughness']);N.links.new(s.outputs[2],P.inputs['Metallic']);q=N.nodes.new('ShaderNodeNormalMap');N.links.new(tex('N',True),q.inputs['Color']);N.links.new(q.outputs[0],P.inputs['Normal'])
 g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat');o=N.nodes.new('ShaderNodeGroup');o.node_tree=g;N.links.new(s.outputs[0],o.inputs['Occlusion']);return m
def export():
 for n in A.ASSETS:
  fresh();L,C,at,ppm=A.layout(n);_,J,socks,hulls=L[0];S=bpy.context.scene;ar=bpy.data.armatures.new(n);rig=bpy.data.objects.new(n,ar);bpy.context.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode='EDIT')
  for b,(par,h) in J.items(): # every bone points up without roll, so its axes in the file are the model's own: X left, Y up, Z forward
   e=ar.edit_bones.new(b);p=B(np.array([h],float))[0];e.head=p;e.tail=p+[0,0,.05 if 'Truck' not in n else .3];e.roll=0;e.parent=ar.edit_bones[par] if par else None
  bpy.ops.object.mode_set(mode='OBJECT');mat=material(n)
  for l in range(3):
   ob,W=mesh(f'{n}_LOD{l}',L[l][0],l);ob.data.materials.append(mat)
   for b in J:
    i=np.flatnonzero(W==b).tolist()
    if i:ob.vertex_groups.new(name=b).add(i,1.,'REPLACE')
   ob.parent=rig;ob.modifiers.new('Armature','ARMATURE').object=rig
  for i,H in enumerate(hulls):
   bm=bmesh.new();[bm.verts.new(p) for p in B(H)];r=bmesh.ops.convex_hull(bm,input=bm.verts);bmesh.ops.delete(bm,geom=[g for g in r['geom_interior'] if isinstance(g,bmesh.types.BMVert)],context='VERTS');bmesh.ops.recalc_face_normals(bm,faces=bm.faces);m=bpy.data.meshes.new('h');bm.to_mesh(m);o=bpy.data.objects.new(f'UCX_{n}'+(f'_{i:02d}' if len(hulls)>1 else ''),m);bpy.context.collection.objects.link(o);o.parent=rig
  bpy.context.view_layer.update()
  from mathutils import Matrix,Vector
  for s_,(b,p) in socks.items():o=bpy.data.objects.new(s_,None);bpy.context.collection.objects.link(o);o.parent=rig;o.parent_type='BONE';o.parent_bone=b;bpy.context.view_layer.update();o.matrix_world=Matrix.Translation(Vector(B(np.array([p]))[0]))
  rig.animation_data_create();end=0
  for c,(N,f) in CLIPS[n].items():
   act=bpy.data.actions.new(c);act.use_fake_user=True;rig.animation_data.action=act;end=max(end,N)
   for fr in range(N+1):
    for b,(loc,(ax,deg)) in f(fr).items():q=rig.pose.bones[b];q.rotation_mode='QUATERNION';q.location=loc;q.rotation_quaternion=turn(ax,deg);q.keyframe_insert('location',frame=fr);q.keyframe_insert('rotation_quaternion',frame=fr)
   for q in rig.pose.bones:q.location=(0,0,0);q.rotation_quaternion=(1,0,0,0)
  rig.animation_data.action=None;S.frame_start=0;S.frame_end=end;S.frame_set(0)
  bpy.ops.export_scene.gltf(filepath=str(OUT/f'{n}.glb'),export_animation_mode='ACTIONS',export_rest_position_armature=True,export_optimize_animation_size=False,export_image_format='AUTO',export_def_bones=False)
{'bake':bake,'export':export}[step]()
