"""Build original lab assets with Blender (pip package bpy) and check them. Usage: python build_assets.py OUT_DIR PREVIEW_DIR
Blender axes: Z up, models face -Y. glTF export converts to Y up, facing +Z. Units: meters."""
import bpy,bmesh,json,math,pathlib,sys
import numpy as np
from mathutils import Matrix,Vector,noise
OUT=pathlib.Path(sys.argv[1]).resolve();PRE=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=True);PRE.mkdir(parents=True,exist_ok=True)
REPORT={'blender':bpy.app.version_string}
def reset():
 bpy.ops.wm.read_factory_settings(use_empty=True);bpy.context.scene.render.fps=30
def link(o):bpy.context.scene.collection.objects.link(o);return o
def active(o):
 bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def mat(name,color,rough=.6,metal=0.):
 m=bpy.data.materials.new(name)
 try:m.use_nodes=True
 except Exception:pass
 b=next(n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough;b.inputs['Metallic'].default_value=metal
 return m
def part(name,build,material,bevel=0.,loc=(0,0,0)):
 bm=bmesh.new();build(bm)
 if bevel:bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle(0)>math.radians(50)],offset=bevel,segments=2,affect='EDGES',profile=.6)
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
 o=link(bpy.data.objects.new(name,me));o.location=loc;me.materials.append(material);return o
def box(size,at=(0,0,0)):
 return lambda bm:bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(at)@Matrix.Diagonal((*size,1)))
def cyl(r,w,seg=24):
 return lambda bm:bmesh.ops.create_cone(bm,cap_ends=True,segments=seg,radius1=r,radius2=r,depth=w,matrix=Matrix.Rotation(math.pi/2,4,'Y'))
def unwrap(o):
 active(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(66),island_margin=.02);bpy.ops.object.mode_set(mode='OBJECT')
def qa(o):
 bm=bmesh.new();bm.from_mesh(o.data);uv=bm.loops.layers.uv.active
 r=dict(triangles=sum(len(f.verts)-2 for f in bm.faces),non_manifold_edges=sum(not e.is_manifold for e in bm.edges),zero_area_faces=sum(f.calc_area()<1e-9 for f in bm.faces),
  loose_vertices=sum(not v.link_faces for v in bm.verts),scale_applied=all(abs(s-1)<1e-6 for s in o.scale),
  uv_in_unit_square=bool(uv) and all(-1e-4<=c<=1.0001 for f in bm.faces for l in f.loops for c in l[uv].uv))
 bm.free();return r
def image(name,arr,color):
 h,w,_=arr.shape;im=bpy.data.images.new(name,w,h,alpha=False);im.colorspace_settings.name='sRGB' if color else 'Non-Color'
 im.pixels.foreach_set(np.concatenate([arr,np.ones((h,w,1))],2).astype(np.float32).ravel());im.pack();return im
def textured(name):
 """Original tileable worn metal: base color, metallic/roughness and an OpenGL (+Y) normal map derived from one height field."""
 n=256;y,x=np.mgrid[0:n,0:n]/n*2*np.pi;rng=np.random.default_rng(4);h=np.zeros((n,n))
 for _ in range(60):
  fx,fy=rng.integers(-14,15,2);h+=np.sin(fx*x+fy*y+rng.uniform(0,6.28))/(1+math.hypot(fx,fy))
 h=(h-h.min())/(h.max()-h.min());wear=np.clip((h-.55)*6,0,1)
 dx=(np.roll(h,-1,1)-np.roll(h,1,1))*n/2*.03;dy=(np.roll(h,-1,0)-np.roll(h,1,0))*n/2*.03
 nr=np.dstack([-dx,-dy,np.ones_like(h)]);nr/=np.linalg.norm(nr,axis=2,keepdims=True)
 base=np.array([.75,.30,.08])*(1-wear[...,None])+np.array([.55,.55,.57])*wear[...,None]
 orm=np.dstack([np.ones_like(h),.75-.4*wear,wear])
 m=mat(name,(1,1,1));t=m.node_tree;b=next(q for q in t.nodes if q.type=='BSDF_PRINCIPLED')
 def tex(im):q=t.nodes.new('ShaderNodeTexImage');q.image=im;return q
 t.links.new(tex(image(name+'_base',base,True)).outputs[0],b.inputs['Base Color'])
 s=t.nodes.new('ShaderNodeSeparateColor');t.links.new(tex(image(name+'_orm',orm,False)).outputs[0],s.inputs[0]);t.links.new(s.outputs[1],b.inputs['Roughness']);t.links.new(s.outputs[2],b.inputs['Metallic'])
 q=t.nodes.new('ShaderNodeNormalMap');t.links.new(tex(image(name+'_normal',nr*.5+.5,False)).outputs[0],q.inputs['Color']);t.links.new(q.outputs[0],b.inputs['Normal']);return m
def export(name,**k):
 bpy.ops.export_scene.gltf(filepath=str(OUT/(name+'.glb')),export_format='GLB',export_apply=k.pop('apply',True),export_yup=True,**k)
def render(name,target,dist,height):
 s=bpy.context.scene;c=link(bpy.data.objects.new('Cam',bpy.data.cameras.new('Cam')));c.data.lens=45;c.location=Vector(target)+Vector((dist*.75,-dist,height));c.rotation_euler=(Vector(target)-c.location).to_track_quat('-Z','Y').to_euler();s.camera=c
 l=link(bpy.data.objects.new('Sun',bpy.data.lights.new('Sun','SUN')));l.data.energy=3.5;l.data.angle=.2;l.rotation_euler=(.8,.3,.6)
 w=bpy.data.worlds.new('W');s.world=w
 try:w.use_nodes=True
 except Exception:pass
 bg=next((n for n in w.node_tree.nodes if n.type=='BACKGROUND'),None)
 if bg:bg.inputs[0].default_value=(.55,.68,.85,1);bg.inputs[1].default_value=.8
 g=link(bpy.data.objects.new('Floor',bpy.data.meshes.new('Floor')));g.data.from_pydata([(-20,-20,0),(20,-20,0),(20,20,0),(-20,20,0)],[],[(0,1,2,3)]);g.data.materials.append(mat('Floor',(.35,.36,.38),.9))
 s.render.engine='CYCLES';s.cycles.samples=32;s.cycles.use_denoising=False;s.render.resolution_x=640;s.render.resolution_y=480;s.render.filepath=str(PRE/(name+'.png'));bpy.ops.render.render(write_still=True)

# 1. Rover: hierarchical hard-surface prop with separate wheels, sockets and a shared textured material
reset();paint=textured('WornPaint');dark=mat('Rubber',(.03,.03,.035),.9);glass=mat('Glass',(.05,.12,.16),.15)
root=link(bpy.data.objects.new('Rover',None))
def hull(bm):
 box((1.5,2.6,.35),(0,0,.75))(bm);box((1.3,1.1,.5),(0,.35,1.17))(bm)
body=part('Body',hull,paint,.05);win=part('Windshield',box((1.1,.04,.32),(0,-.22,1.2)),glass,.01)
wheels=[part('Wheel_'+n,cyl(.36,.28),dark,.04,(x,y,.36)) for n,x,y in (('FL',.86,-.95),('FR',-.86,-.95),('BL',.86,.95),('BR',-.86,.95))]
seat=link(bpy.data.objects.new('Socket_Seat',None));seat.location=(.3,.2,1.0)
for o in (body,win,*wheels,seat):o.parent=root
for o in (body,win,*wheels):unwrap(o)
REPORT['rover']={o.name:qa(o) for o in (body,win,*wheels)};export('rover',export_tangents=True);render('rover',(0,0,.7),4.2,2.4)

# 2. Character: bones, voxel-merged body, automatic weights limited to 4, planted-foot walk and idle
reset();SPEED,CYCLE,DUTY,L1,L2,HIP,ANK=1.2,1.0,.6,.44,.44,.86,.08
B={'root':((0,0,0),(0,0,.15),None),'hips':((0,0,.92),(0,0,1.06),'root'),'spine':((0,0,1.06),(0,0,1.45),'hips'),'head':((0,0,1.5),(0,0,1.75),'spine')}
for s,x in (('L',.1),('R',-.1)):
 B['thigh.'+s]=((x,0,HIP+.02),(x,0,HIP+.02-L1),'hips');B['shin.'+s]=((x,0,HIP+.02-L1),(x,0,HIP+.02-L1-L2),'thigh.'+s);B['foot.'+s]=((x,0,HIP+.02-L1-L2),(x,-.17,.03),'shin.'+s)
 a=x*2.1;B['arm.'+s]=((a,0,1.42),(a*1.25,0,1.14),'spine');B['forearm.'+s]=((a*1.25,0,1.14),(a*1.35,-.03,.86),'arm.'+s)
HIPZ=HIP+.02
arm=bpy.data.armatures.new('Rig');rig=link(bpy.data.objects.new('Rig',arm));active(rig);bpy.ops.object.mode_set(mode='EDIT')
for n,(h,t,p) in B.items():
 e=arm.edit_bones.new(n);e.head,e.tail=h,t;e.parent=arm.edit_bones[p] if p else None;e.use_deform=n!='root'
bpy.ops.object.mode_set(mode='OBJECT')
def body_build(bm):
 def seg(a,b,r):
  a,b=Vector(a),Vector(b)
  for i in range(9):bmesh.ops.create_uvsphere(bm,u_segments=16,v_segments=10,radius=r,matrix=Matrix.Translation(a.lerp(b,i/8)))
 R={'hips':.13,'spine':.14,'head':.1,'thigh':.075,'shin':.055,'foot':.04,'arm':.045,'forearm':.038}
 for n,(h,t,p) in B.items():
  if n!='root':seg(h,t,R[n.split('.')[0]])
 seg((-.18,0,1.4),(.18,0,1.4),.07);seg((-.1,0,.92),(.1,0,.92),.09)
suit=part('Body',body_build,mat('Suit',(.12,.32,.5),.7))
active(suit);m=suit.modifiers.new('R','REMESH');m.mode='VOXEL';m.voxel_size=.022;bpy.ops.object.modifier_apply(modifier='R')
m=suit.modifiers.new('S','SMOOTH');m.factor=.5;m.iterations=6;bpy.ops.object.modifier_apply(modifier='S')
m=suit.modifiers.new('D','DECIMATE');m.ratio=.35;bpy.ops.object.modifier_apply(modifier='D');bpy.ops.object.shade_smooth();unwrap(suit)
bpy.ops.object.select_all(action='DESELECT');suit.select_set(True);rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.parent_set(type='ARMATURE_AUTO')
active(suit);bpy.ops.object.vertex_group_limit_total(group_select_mode='ALL',limit=4);bpy.ops.object.vertex_group_normalize_all(group_select_mode='ALL',lock_active=False)
W=[[g.weight for g in v.groups if g.weight>1e-6] for v in suit.data.vertices]
rest={b.name:b.matrix_local.to_3x3() for b in arm.bones}
def turn(n,axis,a):
 """Rotate a bone about an armature-space axis relative to its parent."""
 pb=rig.pose.bones[n];pb.rotation_mode='QUATERNION';r=rest[n];pb.rotation_quaternion=(r.inverted()@Matrix.Rotation(a,3,axis)@r).to_quaternion()
def leg(s,f,h,drop):
 """Two-bone analytic IK in the walking plane; f is ankle distance forward of the hip."""
 down=HIPZ-drop-h;D=min(math.hypot(f,down),L1+L2-1e-4);hip=math.atan2(f,down)+math.acos((L1*L1+D*D-L2*L2)/(2*L1*D));knee=math.pi-math.acos((L1*L1+L2*L2-D*D)/(2*L1*L2))
 turn('thigh.'+s,'X',-hip);turn('shin.'+s,'X',knee);turn('foot.'+s,'X',hip-knee)
def foot(p):
 half=SPEED*CYCLE*DUTY/2;p%=1
 if p<DUTY:return half-SPEED*CYCLE*p,ANK-.08+HIPZ-L1-L2
 u=(p-DUTY)/(1-DUTY);v=-SPEED*CYCLE*(1-DUTY);h00=2*u**3-3*u*u+1;h10=u**3-2*u*u+u;h01=-2*u**3+3*u*u;h11=u**3-u*u
 return -half*h00+v*h10+half*h01+v*h11,HIPZ-L1-L2+.11*math.sin(math.pi*u)**2
def animate(name,frames,pose):
 a=bpy.data.actions.new(name);a.use_fake_user=True;rig.animation_data_create().action=a
 for f in range(frames+1):
  pose(f/frames)
  for pb in rig.pose.bones:
   pb.keyframe_insert('rotation_quaternion',frame=f)
   if pb.name=='hips':pb.keyframe_insert('location',frame=f)
def shift(z):rig.pose.bones['hips'].location=rest['hips'].inverted()@Vector((0,0,z))
def walk(t):
 drop=.05+.012*math.cos(4*math.pi*t);shift(-drop)
 for s,o in (('L',0),('R',.5)):f,h=foot(t+o);leg(s,f,h,drop)
 w=2*math.pi*t;turn('spine','Z',.09*math.cos(w));turn('head','Z',-.08*math.cos(w))
 for s,sg in (('L',1),('R',-1)):turn('arm.'+s,'X',sg*.42*math.cos(w));turn('forearm.'+s,'X',-.28-.12*sg*math.cos(w))
def idle(t):
 drop=.02+.006*math.sin(2*math.pi*t);shift(-drop)
 for s in 'LR':leg(s,0,HIPZ-L1-L2,drop);turn('arm.'+s,'X',.04*math.sin(2*math.pi*t));turn('forearm.'+s,'X',-.15)
 turn('spine','X',.015*math.sin(2*math.pi*t));turn('head','Z',.05*math.sin(2*math.pi*t))
animate('walk-loop',30,walk);animate('idle-loop',60,idle)
REPORT['character']=dict(qa(suit),bones=len(arm.bones),max_influences=max(map(len,W)),unweighted_vertices=sum(not w for w in W),max_weight_sum_error=max(abs(sum(w)-1) for w in W),walk=dict(speed_mps=SPEED,cycle_s=CYCLE,duty=DUTY))
bpy.context.scene.frame_set(0);export('character',apply=False,export_animation_mode='ACTIONS',export_force_sampling=True,export_influence_nb=4)
rig.animation_data.action=bpy.data.actions['walk-loop'];bpy.context.scene.frame_set(4);render('character',(0,0,.95),3.0,.7)

# 3. Terrain: seeded height field; keep slopes walkable near the center
reset();N=96;S=48.
def hgt(x,y):
 d=math.hypot(x,y);return (noise.fractal(Vector((x*.06,y*.06,3.7)),1.,2.,5)*2.2)*min(1,max(0,(d-6)/10))
v=[(x,y,hgt(x,y)) for j in range(N+1) for i in range(N+1) for x,y in [((i/N-.5)*S,(j/N-.5)*S)]]
f=[(k,k+1,k+N+2,k+N+1) for j in range(N) for k in range(j*(N+1),j*(N+1)+N)]
me=bpy.data.meshes.new('Terrain-col');me.from_pydata(v,[],f);uv=me.uv_layers.new(name='UVMap')
for l in me.loops:c=me.vertices[l.vertex_index].co;uv.data[l.index].uv=(c.x/S+.5,c.y/S+.5)
ter=link(bpy.data.objects.new('Terrain-col',me));me.materials.append(mat('Ground',(.28,.3,.18),.95));active(ter);bpy.ops.object.shade_smooth()
slopes=[math.degrees(p.normal.angle(Vector((0,0,1)))) for p in me.polygons];REPORT['terrain']=dict(qa(ter),size_m=S,max_slope_deg=round(max(slopes),1),walkable_share_45deg=round(sum(s<45 for s in slopes)/len(slopes),4))
export('terrain')
(OUT/'blender_report.json').write_text(json.dumps(REPORT,indent=1)+'\n');print(json.dumps(REPORT))
