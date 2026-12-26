#!/usr/bin/env python3
"""Stress tasks: small jobs done with the real programs, the recommended way and the common wrong way. The recommended way must hold and the wrong way must fail.
Usage: APPS_DIR=... python3 lab/stress.py [lab/report_stress.json]     programs are found by exams/toolbox.py; a missing one is SKIPPED"""
import datetime,io,json,pathlib,re,struct,sys,tempfile
import numpy as np
R=pathlib.Path(__file__).resolve().parent.parent;sys.path.insert(0,str(R/'exams'))
import toolbox
from glb import Glb
C={}
def check(name,*needs):
 def w(f):C[name]=(needs,f);return f
 return w
def bpy(w,code,*a):
 exe=toolbox.find('blender');(w/'b.py').write_text('import bpy,sys\nA=sys.argv[-%d:]\nbpy.ops.wm.read_factory_settings(use_empty=True)\n'%max(1,len(a))+code);return toolbox.sh(exe,*([w/'b.py'] if 'python' in pathlib.Path(exe).name else ['-b','--factory-startup','--python',w/'b.py','--']),*a)[1]
KEYS='''bpy.ops.mesh.primitive_cube_add();o=bpy.context.object;s=int(A[1]);bpy.context.scene.render.fps=30
for k,z in ((0,0),(15,1),(30,0)):o.location.z=z;o.keyframe_insert('location',frame=s+k)
bpy.context.scene.frame_start=s;bpy.context.scene.frame_end=s+30;bpy.ops.export_scene.gltf(filepath=A[0])
'''
@check('loop_keys_start_at_frame_zero','blender')
def _(w):
 def span(s):bpy(w,KEYS,w/f'{s}.glb',s);g=Glb(w/f'{s}.glb');t=[g.acc(x['input']).ravel() for x in g.j['animations'][0]['samplers']];return float(min(x[0] for x in t)),float(max(x[-1] for x in t))
 a,b=span(0),span(1);return a[0]==0 and abs(a[1]-1)<1e-4,b[0]==0 and abs(b[1]-1)<1e-4,f'keys from frame 0: {a[0]:.3f} to {a[1]:.3f} s; from frame 1: {b[0]:.3f} to {b[1]:.3f} s, so a loop holds its first pose for one frame'
ORM='''bpy.ops.mesh.primitive_cube_add();m=bpy.data.materials.new('M_X');m.use_nodes=True;N=m.node_tree;P=N.nodes['Principled BSDF'];bpy.context.object.data.materials.append(m)
im=bpy.data.images.new('orm',16,16);im.pixels=[.3,.6,1,1]*256;im.filepath_raw=A[0]+'.png';im.file_format='PNG';im.save();im.colorspace_settings.name='Non-Color'
t=N.nodes.new('ShaderNodeTexImage');t.image=im;s=N.nodes.new('ShaderNodeSeparateColor');N.links.new(t.outputs['Color'],s.inputs[0]);N.links.new(s.outputs[1],P.inputs['Roughness']);N.links.new(s.outputs[2],P.inputs['Metallic'])
if A[1]=='group':
 g=bpy.data.node_groups.new('glTF Material Output','ShaderNodeTree');g.interface.new_socket('Occlusion',in_out='INPUT',socket_type='NodeSocketFloat');n=N.nodes.new('ShaderNodeGroup');n.node_tree=g;N.links.new(s.outputs[0],n.inputs['Occlusion'])
bpy.ops.export_scene.gltf(filepath=A[0])
'''
@check('occlusion_needs_its_own_output','blender')
def _(w):
 def has(k):bpy(w,ORM,w/f'{k}.glb',k);return 'occlusionTexture' in Glb(w/f'{k}.glb').j['materials'][0]
 return has('group'),has('plain'),'the red channel is exported as occlusion only through a node group named "glTF Material Output" with an Occlusion input; without it, it is dropped with no error'
UVO='''import mathutils
bpy.ops.mesh.primitive_plane_add();o=bpy.context.object
for l in o.data.uv_layers.active.data:l.uv=(.25,.9)
bpy.ops.export_scene.gltf(filepath=A[0])
'''
@check('v_axis_is_flipped_on_export','blender')
def _(w):
 bpy(w,UVO,w/'u.glb');v=float(Glb(w/'u.glb').mesh('Plane')['uv'][0,1]);return abs(v-.1)<1e-5,abs(v-.9)<1e-5,f'V 0.9 in Blender (from the bottom) is {v:.2f} in glTF (from the top)'
INF='''import math
a=bpy.data.armatures.new('Rig');o=bpy.data.objects.new('Rig',a);bpy.context.collection.objects.link(o);bpy.context.view_layer.objects.active=o;bpy.ops.object.mode_set(mode='EDIT');p=None
for i in range(6):b=a.edit_bones.new(f'b{i}');b.head=(0,0,i*.3);b.tail=(0,0,(i+1)*.3);b.parent=p;p=b
bpy.ops.object.mode_set(mode='OBJECT');bpy.ops.mesh.primitive_grid_add(x_subdivisions=2,y_subdivisions=40,size=1.8,location=(0,0,.9),rotation=(math.pi/2,0,0));m=bpy.context.object;m.name='Body';bpy.ops.object.transform_apply(location=True,rotation=True)
G=[m.vertex_groups.new(name=f'b{i}') for i in range(6)];wide=float(A[1])
for v in m.data.vertices:
 for i in range(6):
  x=math.exp(-((v.co.z-(i+.5)*.3)/wide)**2)
  if x>.001:G[i].add([v.index],x,'REPLACE')
m.modifiers.new('A','ARMATURE').object=o;m.parent=o
for i in range(1,6):o.pose.bones[f'b{i}'].rotation_mode='XYZ';o.pose.bones[f'b{i}'].rotation_euler=(.35,0,0)
bpy.context.view_layer.update();e=m.evaluated_get(bpy.context.evaluated_depsgraph_get());P=[list(e.matrix_world@v.co) for v in e.data.vertices];R0=[list(v.co) for v in m.data.vertices]
import json;open(A[0]+'.json','w').write(json.dumps([R0,P]));open(A[0]+'.max','w').write(str(max(len(v.groups) for v in m.data.vertices)))
for i in range(1,6):o.pose.bones[f'b{i}'].rotation_euler=(0,0,0)
bpy.ops.export_scene.gltf(filepath=A[0],export_rest_position_armature=True)
'''
@check('at_most_four_bones_before_export','blender')
def _(w):
 def move(wide): # shape in Blender against the exported file, posed the same way
  f=w/f'{wide}.glb';o=bpy(w,INF,f,wide);r,P=map(np.array,json.loads(pathlib.Path(str(f)+'.json').read_text()));g=Glb(f);pose={}
  for i in range(1,6):n=g.name[f'b{i}'];t,q,s=g.trs(n);a=.175;pose[n]=(t,np.array([np.sin(a),0,0,np.cos(a)]) if np.allclose(q,[0,0,0,1]) else q,s)
  m=g.mesh('Body');X=g.skin('Body',pose);X=np.c_[X[:,0],-X[:,2],X[:,1]];V=np.c_[m['v'][:,0],-m['v'][:,2],m['v'][:,1]];k=np.array([np.argmin(np.linalg.norm(r-v,axis=1)) for v in V]);return float(np.linalg.norm(X-P[k],axis=1).max()),int(pathlib.Path(str(f)+'.max').read_text()),int((m['weights']>0).sum(1).max())
 a,b=move(.12),move(.45);return a[0]<.001 and a[1]<=4,b[0]<.001,f'{a[1]} bones per point in Blender: the export differs by {a[0]*1000:.2f} mm; {b[1]} bones: cut to {b[2]} and it differs by {b[0]*1000:.1f} mm'
@check('loop_length_survives_the_codec','ffmpeg')
def _(w):
 f=toolbox.find('ffmpeg');toolbox.sh(f,'-v','error','-y','-f','lavfi','-i','sine=220:sample_rate=48000:duration=2','-c:a','pcm_s16le',w/'a.wav')
 def n(name,*a):toolbox.sh(f,'-v','error','-y','-i',w/'a.wav',*a,w/name);toolbox.sh(f,'-v','error','-y','-i',w/name,'-f','s16le','-ac','1','-ar','48000',w/'o.raw');return (w/'o.raw').stat().st_size//2
 a,b,c=n('a.ogg','-c:a','libvorbis'),n('a.mp3','-c:a','libmp3lame','-write_xing','0'),n('a.m4a','-c:a','aac');return a==96000,b==96000,f'96000 samples become {a} as Ogg Vorbis, {b} as MP3 without its length tag, {c} as AAC'
FR='#version 450\nlayout(location=0) in vec2 uv;layout(location=0) out vec4 o;\n'
def glsl(w,name,body):p=w/f'{name}.frag';p.write_text(FR+body);c,o=toolbox.sh(toolbox.find('glslangValidator'),'-V',p,'-o',w/f'{name}.spv');return c==0
@check('uniforms_live_in_a_block','glslangValidator')
def _(w):return glsl(w,'a','layout(set=0,binding=0) uniform U{vec4 tint;}u;\nvoid main(){o=u.tint;}\n'),glsl(w,'b','uniform vec4 tint;\nvoid main(){o=tint;}\n'),'a loose uniform works in OpenGL but does not compile for Vulkan'
@check('one_binding_for_each_resource','glslangValidator','spirv-val','naga')
def _(w):
 def ok(n,b):
  c=glsl(w,n,f'layout(set=0,binding=0) uniform texture2D t;layout(set=0,binding={b}) uniform sampler s;\nvoid main(){{o=texture(sampler2D(t,s),uv);}}\n');v=toolbox.sh(toolbox.find('spirv-val'),w/f'{n}.spv')[0]==0;return c,v,toolbox.sh(toolbox.find('naga'),w/f'{n}.spv')[0]==0
 a,b=ok('a',1),ok('b',0);return all(a),all(b),f'a texture and a sampler on one binding: glslang accepts {b[0]}, spirv-val accepts {b[1]}, naga accepts {b[2]}'
@check('uniform_arrays_step_16_bytes','naga','glslangValidator')
def _(w):
 def ok(t):p=w/'c.wgsl';p.write_text(f'struct U{{a:vec3<f32>,w:array<{t},4>}}\n@group(0) @binding(0) var<uniform> u:U;\n@fragment fn main()->@location(0) vec4<f32>{{return vec4<f32>(u.a,u.w[2]{".x" if "vec4" in t else ""});}}\n');return toolbox.sh(toolbox.find('naga'),p)[0]==0
 p=w/'d.frag';p.write_text(FR+'layout(set=0,binding=0) uniform U{vec3 a;float w[4];}u;\nvoid main(){o=vec4(u.a,u.w[2]);}\n');s=re.search(r'ArrayStride (\d+)',toolbox.sh(toolbox.find('glslangValidator'),'-V','-H',p,'-o',w/'d.spv')[1]);return ok('vec4<f32>') and bool(s) and s[1]=='16',ok('f32'),f'GLSL std140 gives float[4] a step of {s and s[1]} bytes; WGSL refuses array<f32,4> in a uniform block, so the CPU side must also write one float per 16 bytes'
def drop(w,*a,engine='Jolt Physics',fps=60):
 p=w/('p'+re.sub(r'\W','','_'.join(a)+engine+str(fps)));p.mkdir(exist_ok=True);(p/'project.godot').write_text('config_version=5\n'+(f'[physics]\n3d/physics_engine="{engine}"\n' if engine else ''));(p/'p.gd').write_text((R/'lab/stress_drop.gd').read_text());_,o=toolbox.sh(toolbox.find('godot'),'--headless','--path',p,'--fixed-fps',fps,'-s','p.gd','--',*(a or ('x=1',)));m=re.search(r'HASH (\w+) low ([\d.-]+)',o);return m[1],float(m[2]),re.search(r'ENGINE (.*?) MI',o)[1]
@check('same_spawn_order_same_result','godot')
def _(w):a,b,c,d=drop(w),drop(w,fps=144),drop(w,'order=reversed'),drop(w,'x=2');return a[0]==b[0]==d[0],a[0]==c[0],'24 falling boxes end in exactly the same state at 60 and 144 frames per second; created in reversed order they do not'
@check('tick_rate_is_part_of_the_result','godot')
def _(w):a,b=drop(w),drop(w,'hz=120');return a[0]==drop(w,'x=3')[0],a[0]==b[0],'60 and 120 physics ticks per second end in different states'
@check('name_the_physics_engine','godot')
def _(w):a,b=drop(w),drop(w,engine='');return a[2]=='Jolt Physics' and drop(w,'x=4')[0]==a[0],a[0]==b[0],f'a project file without the setting runs "{b[2]}" and ends in another state'
@check('boundary_plane_sits_at_plus_d','godot')
def _(w):y=drop(w,'plane=1')[1];return abs(y-1.25)<.05,abs(y+.75)<.05,f'with Plane(UP, 1) a box of 0.5 m rests at y {y:.2f}: the surface is at y = +1 (Godot 4.8, Jolt)'
API='''import json
def t(f):
 try:f();return True
 except Exception:return False
bpy.ops.mesh.primitive_cube_add();o=bpy.context.object;o.location.x=1;o.keyframe_insert('location',frame=1);x=o.animation_data.action;m=o.data;a=bpy.data.armatures.new('a')
from bpy_extras import anim_utils
def eng(n):bpy.context.scene.render.engine=n
r=dict(curves=[t(lambda:anim_utils.action_get_channelbag_for_slot(x,o.animation_data.action_slot).fcurves[0]),t(lambda:x.fcurves[0])],normals=[t(lambda:m.corner_normals[0].vector),t(lambda:m.calc_normals_split())],bones=[t(lambda:a.collections.new('IK')),t(lambda:a.layers[0])],engine=[t(lambda:eng('BLENDER_EEVEE')),t(lambda:eng('BLENDER_EEVEE_NEXT'))])
open(A[0],'w').write(json.dumps([bpy.app.version_string,r]))
'''
for k,why in dict(curves='F-curves are read from the channelbag of an action slot; action.fcurves is gone',normals='corner normals are read from mesh.corner_normals; calc_normals_split is gone',bones='bones are grouped in armature.collections; armature.layers is gone',engine='the real-time renderer is called BLENDER_EEVEE; BLENDER_EEVEE_NEXT is gone').items():
 def f(w,k=k,why=why):bpy(w,API,w/'r.json');v,r=json.loads((w/'r.json').read_text());return r[k][0],r[k][1],f'Blender {v}: {why}'
 C['blender_api_'+k]=(('blender',),f)
def validate(p):
 e=toolbox.find('gltf-validator');js="const v=require(process.argv[1]),fs=require('fs');v.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2]))).then(r=>console.log('E='+r.issues.messages.filter(m=>m.severity==0).map(m=>m.code).join(',')))"
 return re.search(r'E=(.*)',toolbox.sh(toolbox.find('node'),'-e',js,pathlib.Path(e).parent,p)[1])[1]
def skinned(w,name,times=None,weights=None):
 import make_mesh3d as M
 b=M.briefs(3)['skin_loop'];p=w/f'{name}.glb';M.skin_loop(p,b,None);raw=p.read_bytes();n=struct.unpack_from('<I',raw,12)[0];J=json.loads(raw[20:20+n]);B=bytearray(raw[28+n:])
 if times:a=J['accessors'][J['animations'][0]['samplers'][0]['input']];o=J['bufferViews'][a['bufferView']]['byteOffset'];t=np.frombuffer(bytes(B[o:o+4*a['count']]),'<f4').copy();t[3]=t[2];B[o:o+4*a['count']]=t.tobytes()
 if weights:
  k=J['meshes'][0]['primitives'][0]['attributes']['WEIGHTS_0'];a=J['accessors'][k];v=J['bufferViews'][a['bufferView']];o=v['byteOffset'];x=np.frombuffer(bytes(B[o:o+16*a['count']]),'<f4').reshape(-1,4);q=np.floor(x*255).astype(int);q[np.arange(len(q)),q.argmax(1)]+=(255-q.sum(1)) if weights=='fixed' else 0
  if weights!='fixed':q=np.round(x*255).astype(int)
  d=q.astype('u1').tobytes();B[o:o+len(d)]=d;v['byteLength']=len(d);a.update(componentType=5121,normalized=True)
 j=json.dumps(J).encode();j+=b' '*(-len(j)%4);p.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(j)+len(B))+struct.pack('<II',len(j),0x4E4F534A)+j+struct.pack('<II',len(B),0x004E4942)+B);return validate(p)
@check('key_times_always_rise','gltf-validator','node')
def _(w):a,b=skinned(w,'a'),skinned(w,'b',times=1);return a=='',b=='','two keys at the same time: '+b
@check('byte_weights_add_to_255','gltf-validator','node')
def _(w):a,b=skinned(w,'a',weights='fixed'),skinned(w,'b',weights='rounded');return a=='',b=='','weights rounded one by one: '+b.split(',')[0]+f' on {b.count(",")+1} points; put the remainder on the largest weight'
def main(a):
 out=dict(date=str(datetime.date.today()),checks={},skipped=[]);bad=[]
 for n,(needs,f) in C.items():
  miss=[x for x in needs if not toolbox.find(x)]
  if miss:out['skipped'].append(f'{n}: {toolbox.missing(miss[0])}');print('SKIPPED',n,toolbox.missing(miss[0]));continue
  with tempfile.TemporaryDirectory() as d:
   try:good,wrong,why=f(pathlib.Path(d))
   except Exception as e:good,wrong,why=False,False,repr(e)[:300]
  out['checks'][n]=dict(recommended=bool(good),wrong_way=bool(wrong),detail=why);ok=good and not wrong;bad+=[] if ok else [n];print('PASS' if ok else 'FAIL',n,'|',why)
 out['failures']=bad
 if a:pathlib.Path(a[0]).write_text(json.dumps(out,indent=1)+'\n')
 print(f"{len(out['checks'])-len(bad)} of {len(out['checks'])} checks hold, {len(out['skipped'])} skipped");return bool(bad)
if __name__=='__main__':raise SystemExit(main(sys.argv[1:]))
