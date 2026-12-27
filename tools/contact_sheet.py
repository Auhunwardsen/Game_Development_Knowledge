"""Six labeled pictures of a finished .glb in one PNG: beauty, albedo, roughness, metallic, normal, wireframe. contact_sheet.py FILE.glb OUT.png [--px 512] [--samples 64] [--view X,Y,Z]
Blender renders (found by exams/toolbox.py), Pillow writes the labels. Shows level 0 in its rest pose, without collision hulls.
The beauty picture has neutral studio light on a curved gray backdrop; the light grows with the model, so small and large models get the same exposure. The data pictures show the numbers in the maps without light or view transform: black is 0, white is 1, blue is background.
--view is the direction from the model to the camera in Blender axes (Z up, the model faces -Y). A sheet helps a person look; it proves nothing by itself."""
import json,math,pathlib,sys,tempfile
PANELS=['beauty','albedo','roughness','metallic','normal','wireframe']
def render(path,OUT,px,samples,view):
 """Runs in Blender's Python."""
 import re,time,bpy
 from mathutils import Vector
 bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene;bpy.ops.import_scene.gltf(filepath=path);keep=[];sec={}
 for o in list(bpy.data.objects):
  if o.type=='ARMATURE':o.data.pose_position='REST'
  if o.type!='MESH' or re.match('U(CX|BX|SP|CP)_',o.name) or re.search('_LOD[1-9]',o.name) or o.name.startswith('Icosphere'):o.hide_render=True
  else:keep.append(o)
 assert keep,'nothing to show';bpy.context.view_layer.update()
 plain=bpy.data.materials.new('none');plain.use_nodes=True
 for o in keep:
  if not o.data.materials:o.data.materials.append(plain)
 C=[o.matrix_world@v.co for o in keep for v in o.data.vertices];lo=Vector(map(min,*C));hi=Vector(map(max,*C));mid=(lo+hi)/2;R=(hi-lo).length/2
 s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.seed=0;s.render.resolution_x=s.render.resolution_y=px;s.render.image_settings.file_format='PNG'
 cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.lens=85;d=Vector(view).normalized();q=(-d).to_track_quat('-Z','Y');cam.rotation_euler=q.to_euler();x,y=q@Vector((1,0,0)),q@Vector((0,1,0));X=[(c-mid)@x for c in C];Y=[(c-mid)@y for c in C];mid=mid+x*(min(X)+max(X))/2+y*(min(Y)+max(Y))/2;half=max(max(X)-min(X),max(Y)-min(Y))/2;cam.location=mid+d*(half*1.12/math.tan(cam.data.angle/2)+R*.8);cam.data.clip_start=R*.01;cam.data.clip_end=R*80 # framed by the outline of the model
 def material(name,color,rough):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return m
 # floor that bends up into a wall behind the model, wider than any view of it
 flat=Vector((d.x,d.y,0)).normalized() if abs(d.x)+abs(d.y)>1e-6 else Vector((0,-1,0));side=Vector((-flat.y,flat.x,0));c0=Vector((mid.x,mid.y,lo.z-R*.002));bend=R*4;prof=[(R*30,0)]+[(-R*3-bend*math.sin(a*math.pi/32),bend*(1-math.cos(a*math.pi/32))) for a in range(17)]+[(-R*3-bend,R*40)];V=[c0+flat*u+side*w+Vector((0,0,h)) for w in (-R*40,R*40) for u,h in prof];n=len(prof);g=bpy.data.meshes.new('backdrop');g.from_pydata(V,[],[(i,i+1,i+1+n,i+n) for i in range(n-1)]);g.shade_smooth();back=bpy.data.objects.new('backdrop',g);s.collection.objects.link(back);g.materials.append(material('backdrop',(.2,.2,.2),.95))
 w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;N,K=w.node_tree.nodes,w.node_tree.links;bg=N['Background'];hidden=[back]
 # soft boxes around the camera direction, large enough to show up as long highlights on metal and glass
 for (r,b,u),e,sz in (((-1.5,1.2,1.7),1.,1.7),((2.2,1.,.5),.3,2.2),((1.1,-1.7,1.5),.8,1.4),((-2.,-1.2,.9),.45,1.2)):
  l=bpy.data.lights.new('box','AREA');l.size=sz*R;l.energy=e*R*R*115;o=bpy.data.objects.new('box',l);s.collection.objects.link(o);o.location=mid+(side*r+flat*b+Vector((0,0,u)))*R*1.5;o.rotation_euler=(mid-o.location).to_track_quat('-Z','Y').to_euler();hidden.append(o)
 def shot(name,n,transform,denoise):s.cycles.samples=n;s.cycles.use_denoising=denoise;s.view_settings.view_transform=transform;s.view_settings.look='None';s.render.filepath=str(pathlib.Path(OUT)/f'{name}.png');t=time.time();bpy.ops.render.render(write_still=True);sec[name]=round(time.time()-t,1)
 # a brighter sky than ground gives metal something to reflect
 tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');mr=N.new('ShaderNodeMapRange');K.new(tc.outputs['Generated'],sp.inputs[0]);K.new(sp.outputs[2],mr.inputs[0]);mr.inputs[1].default_value=-.3;mr.inputs[2].default_value=.9;mr.inputs[3].default_value=.12;mr.inputs[4].default_value=.75;K.new(mr.outputs[0],bg.inputs[0]);shot('beauty',samples,'AgX',True)
 K.remove(bg.inputs[0].links[0])
 for o in hidden:o.hide_render=True
 mats={m for o in keep for m in o.data.materials}
 for kind,transform,color in (('albedo','Standard',(.03,.05,.09)),('roughness','Raw',(.1,.2,.4)),('metallic','Raw',(.1,.2,.4)),('normal','Raw',(.1,.12,.16)),('wireframe','Standard',(.03,.05,.09))):
  undo=[];bg.inputs[0].default_value=(*color,1)
  for m in mats:
   N,K=m.node_tree.nodes,m.node_tree.links;P=next((x for x in N if x.type=='BSDF_PRINCIPLED'),None);O=next(x for x in N if x.type=='OUTPUT_MATERIAL' and x.is_active_output);old=O.inputs[0].links[0].from_socket;had=set(N);E=N.new('ShaderNodeEmission')
   def put(k):
    if k.links:K.new(k.links[0].from_socket,E.inputs[0])
    else:v=k.default_value;E.inputs[0].default_value=(v,v,v,1) if isinstance(v,float) else v
   if kind=='wireframe':W=N.new('ShaderNodeWireframe');W.use_pixel_size=True;W.inputs[0].default_value=.7;x=N.new('ShaderNodeMix');x.data_type='RGBA';K.new(W.outputs[0],x.inputs[0]);x.inputs[6].default_value=(.6,.6,.6,1);x.inputs[7].default_value=(.02,.04,.1,1);K.new(x.outputs[2],E.inputs[0])
   elif not P:E.inputs[0].default_value=(1,0,1,1)
   elif kind=='normal':
    k=P.inputs['Normal'];t=k.links[0].from_node.inputs['Color'] if k.links else None
    if t:put(t)
    else:E.inputs[0].default_value=(.5,.5,1,1)
   else:put(P.inputs[dict(albedo='Base Color',roughness='Roughness',metallic='Metallic')[kind]])
   K.new(E.outputs[0],O.inputs[0]);undo.append((N,K,O,old,[x for x in N if x not in had]))
  shot(kind,16,transform,False)
  for N,K,O,old,new in undo:
   K.new(old,O.inputs[0]);[N.remove(x) for x in new]
 return dict(seconds=sec,size=[round(v,4) for v in hi-lo],objects=sorted(o.name for o in keep))
def sheet(path,out,px=512,samples=64,view=(.75,-1.,.42)):
 """Render and join; returns seconds, and how much of the beauty picture is burnt out or black."""
 import numpy as np
 from PIL import Image,ImageDraw,ImageFont
 from material_library import in_blender
 with tempfile.TemporaryDirectory() as d:
  r=in_blender(pathlib.Path(__file__).resolve(),'--render',pathlib.Path(path).resolve(),d,px,samples,','.join(map(str,view)));I=[Image.open(pathlib.Path(d)/f'{k}.png').convert('RGB') for k in PANELS]
 b=max(20,px//15);S=Image.new('RGB',(px*3,(px+b)*2),(18,18,20));D=ImageDraw.Draw(S);f=ImageFont.load_default(size=b*.62)
 for i,(k,im) in enumerate(zip(PANELS,I)):x,y=i%3*px,i//3*(px+b);S.paste(im,(x,y+b));D.text((x+8,y+b*.14),k.capitalize(),fill=(235,235,235),font=f)
 S.save(out);a=np.asarray(I[0]);return dict(r,sheet=str(out),burnt_share=round(float((a.min(2)>=250).mean()),4),black_share=round(float((a.max(2)<=3).mean()),4))
if __name__=='__main__':
 a=sys.argv[1:];a=a[a.index('--')+1:] if '--' in a else a
 if a and a[0]=='--render':print('RESULT='+json.dumps(render(a[1],a[2],int(a[3]),int(a[4]),[float(v) for v in a[5].split(',')])),flush=True);raise SystemExit
 if len(a)<2:raise SystemExit(__doc__)
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));opt=lambda k,z:a[a.index(k)+1] if k in a else z
 try:print(json.dumps(sheet(a[0],a[1],int(opt('--px',512)),int(opt('--samples',64)),[float(v) for v in opt('--view','.75,-1,.42').split(',')])))
 except FileNotFoundError as e:raise SystemExit(str(e))
