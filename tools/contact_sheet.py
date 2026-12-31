"""Six labeled pictures of a finished .glb in one PNG: beauty, albedo, roughness, metallic, normal, wireframe. contact_sheet.py FILE.glb OUT.png [--px 512] [--samples 64] [--view X,Y,Z] [--frame auto|tabletop|human] [--size-m MIN MAX] [--spec SPEC.json]
Blender renders (found by exams/toolbox.py), Pillow writes the labels. Shows level 0 in its rest pose, without collision hulls.
The camera follows the real size. Up to 1.2 m high and 2.5 m long: from above on a curved gray backdrop, in studio light that grows with the model. Larger: from standing height (1.6 m) with a 50 mm lens (35 mm over 4 m), open ground with joints every meter, a horizon, and sun with a firm shadow. The object's own size counts, not how high it sits.
Tall thin objects get a third row: base, middle and top up close. --size-m refuses a file whose longest side is outside the limits and names the likely wrong unit; nothing is rescaled. --spec takes these limits from reality_alignment.fabrication. The data pictures show the numbers in the maps without light or view transform: black is 0, white is 1, blue is background.
--view is the direction from the model to the camera in Blender axes (Z up, the model faces -Y). A sheet helps a person look; it proves nothing by itself."""
import json,math,pathlib,sys,tempfile
import numpy as np
PANELS=['beauty','albedo','roughness','metallic','normal','wireframe'];CLOSE=['base','middle','top']
RULES=dict(view='auto',tabletop_height_max_m=1.2,long_side_human_m=2.5,eye_height_m=1.6,size_m=None)
class SizeError(ValueError):pass
def rules(spec=None,**own):
 """Limits of the camera: the spec's reality_alignment.fabrication over RULES, and the caller's own over both."""
 from material_library import plain
 F=((plain(spec or {}).get('reality_alignment') or {}).get('fabrication') or {});return {k:own[k] if own.get(k) is not None else F[k] if F.get(k) is not None else v for k,v in RULES.items()}
def box(path):
 """Width, height and depth in meters of what is drawn at level 0, Y up."""
 import re
 from material_library import Glb,drawn
 g=Glb(path);W=g.world();P=[g.acc(p['attributes']['POSITION']).astype(float)@W[i][:3,:3].T+W[i][:3,3] for i,n in enumerate(g.nodes) for m,p in drawn(g) if m is n and not re.search('_LOD[1-9]',n.get('name',''))]
 if not P:raise SizeError('nothing to show')
 P=np.concatenate(P);return np.ptp(P,axis=0)
def shot_for(size,R):
 """tabletop or human, and the lens. Refuses a size outside size_m; never rescales."""
 long=float(max(size));lim=R['size_m']
 if lim and not lim[0]<=long<=lim[1]:
  unit=next((n for n,f in (('centimeters',.01),('millimeters',.001),('inches',.0254),('meters saved as centimeters',100.)) if lim[0]<=long*f<=lim[1]),None);raise SizeError(f"longest side is {long:.4g} m, allowed is {lim[0]:g} to {lim[1]:g} m"+(f'; it would fit if the numbers were {unit}' if unit else '')+'. Fix the scale of the file; nothing was rescaled')
 if R['view'] not in('auto','tabletop','human'):raise SizeError(f"view is {R['view']!r}: auto, tabletop or human")
 human=R['view']=='human' or R['view']=='auto' and (size[1]>R['tabletop_height_max_m'] or long>R['long_side_human_m']);return dict(human=bool(human),lens=35 if size[1]>4 else 50,eye=R['eye_height_m'],close=bool(size[1]>3*max(size[0],size[2])))
def stand(P,flat,eye,half,fill=.9):
 """Where a standing person's camera goes: near enough to fill the picture, at eye height over the lowest point, horizon inside the picture. P: points, Z up; flat: level direction to the camera; half: half the opening angle. Returns place and turn (columns right, up, back)."""
 P=np.asarray(P,float);g=P[:,2].min();mid=(P.min(0)+P.max(0))/2;a=np.array([*flat[:2],0.]);a/=np.linalg.norm(a);side=np.array([-a[1],a[0],0.]);r=float(np.linalg.norm(np.ptp(P,axis=0)))
 def look(d):
  c=np.array([*mid[:2],0.])+a*d+[0,0,g+eye];q=P-c;f=-(q@a);n=f.min()
  if n<=.05*r:return None
  s=q@side;yaw=np.arctan2(s,f);yaw=(yaw.min()+yaw.max())/2;f2=f*np.cos(yaw)+s*np.sin(yaw);s2=s*np.cos(yaw)-f*np.sin(yaw);e=np.arctan2(q[:,2],f2);tilt=max((e.min()+e.max())/2,-.8*half);z=f2*np.cos(tilt)+q[:,2]*np.sin(tilt);h=q[:,2]*np.cos(tilt)-f2*np.sin(tilt)
  if z.min()<=0 or max(abs(s2/z).max(),abs(h/z).max())>fill*math.tan(half):return None
  back=a*np.cos(yaw)-side*np.sin(yaw);right=side*np.cos(yaw)+a*np.sin(yaw);b=back*np.cos(tilt)-np.array([0,0,1.])*np.sin(tilt);return c,np.c_[right,np.cross(b,right),b]
 lo,hi=0.,r
 while look(hi) is None:
  hi*=1.5
  if hi>1e4*r:raise SizeError('no place for the camera')
 for _ in range(40):
  m=(lo+hi)/2
  if look(m) is None:lo=m
  else:hi=m
 return look(hi)
def render(path,OUT,px,samples,view,how):
 """Runs in Blender's Python."""
 import re,time,bpy,_cycles
 from mathutils import Matrix,Vector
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
 cam=bpy.data.objects.new('cam',bpy.data.cameras.new('cam'));s.collection.objects.link(cam);s.camera=cam;cam.data.lens=how['lens'] if how['human'] else 85;d=Vector(view).normalized();q=(-d).to_track_quat('-Z','Y');cam.rotation_euler=q.to_euler();x,y=q@Vector((1,0,0)),q@Vector((0,1,0));X=[(c-mid)@x for c in C];Y=[(c-mid)@y for c in C];mid=mid+x*(min(X)+max(X))/2+y*(min(Y)+max(Y))/2;half=max(max(X)-min(X),max(Y)-min(Y))/2;cam.location=mid+d*(half*1.12/math.tan(cam.data.angle/2)+R*.8);cam.data.clip_start=R*.01;cam.data.clip_end=R*80 # framed by the outline of the model
 def point(c,m):cam.matrix_world=Matrix([[*map(float,m[i]),float(c[i])] for i in range(3)]+[[0,0,0,1]])
 if how['human']:place,turn=stand(C,(d.x,d.y) if abs(d.x)+abs(d.y)>1e-6 else (0,-1),how['eye'],cam.data.angle/2);point(place,turn);cam.data.clip_end=5000
 def material(name,color,rough):
  m=bpy.data.materials.new(name);m.use_nodes=True;p=m.node_tree.nodes['Principled BSDF'];p.inputs['Base Color'].default_value=(*color,1);p.inputs['Roughness'].default_value=rough;return m
 def studio():
  # floor that bends up into a wall behind the model, wider than any view of it
  flat=Vector((d.x,d.y,0)).normalized() if abs(d.x)+abs(d.y)>1e-6 else Vector((0,-1,0));side=Vector((-flat.y,flat.x,0));c0=Vector((mid.x,mid.y,lo.z-R*.002));bend=R*4;prof=[(R*30,0)]+[(-R*3-bend*math.sin(a*math.pi/32),bend*(1-math.cos(a*math.pi/32))) for a in range(17)]+[(-R*3-bend,R*40)];V=[c0+flat*u+side*w+Vector((0,0,h)) for w in (-R*40,R*40) for u,h in prof];n=len(prof);g=bpy.data.meshes.new('backdrop');g.from_pydata(V,[],[(i,i+1,i+1+n,i+n) for i in range(n-1)]);g.shade_smooth();back=bpy.data.objects.new('backdrop',g);s.collection.objects.link(back);g.materials.append(material('backdrop',(.2,.2,.2),.95));return back,flat,side
 w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;N,K=w.node_tree.nodes,w.node_tree.links;bg=N['Background'];hidden=[]
 def outdoors():
  # flat ground with a joint every meter, and a low sun behind the left shoulder of the camera
  g=bpy.data.meshes.new('ground');e=2000;z=lo.z-.001;g.from_pydata([(-e,-e,z),(e,-e,z),(e,e,z),(-e,e,z)],[],[(0,1,2,3)]);o=bpy.data.objects.new('ground',g);s.collection.objects.link(o);hidden.append(o);m=material('ground',(.16,.155,.145),.9);g.materials.append(m);N,K=m.node_tree.nodes,m.node_tree.links;t=N.new('ShaderNodeNewGeometry').outputs['Position'];x=N.new('ShaderNodeTexBrick');x.offset=0;x.inputs['Scale'].default_value=1;x.inputs['Brick Width'].default_value=1;x.inputs['Row Height'].default_value=1;x.inputs['Mortar Size'].default_value=.006;K.new(t,x.inputs['Vector']);x.inputs['Color1'].default_value=(.17,.165,.155,1);x.inputs['Color2'].default_value=(.15,.146,.137,1);x.inputs['Mortar'].default_value=(.07,.068,.064,1);f=N.new('ShaderNodeTexNoise');f.inputs['Scale'].default_value=3;f.inputs['Detail'].default_value=9;f.inputs['Roughness'].default_value=.7;K.new(t,f.inputs['Vector']);y=N.new('ShaderNodeMix');y.data_type='RGBA';y.blend_type='OVERLAY';y.inputs[0].default_value=.55;K.new(x.outputs['Color'],y.inputs[6]);K.new(f.outputs[0],y.inputs[7]);K.new(y.outputs[2],N['Principled BSDF'].inputs['Base Color'])
  l=bpy.data.lights.new('sun','SUN');l.energy=6.5;l.color=(1,.95,.88);l.angle=math.radians(.53);o=bpy.data.objects.new('sun',l);s.collection.objects.link(o);hidden.append(o);r=turn[:,0]*-.45+turn[:,2]*1.1;o.rotation_euler=Vector((float(r[0]),float(r[1]),1.15)).to_track_quat('Z','Y').to_euler()
 def indoors():
  back,flat,side=studio();hidden.append(back)
  # soft boxes around the camera direction, large enough to show up as long highlights on metal and glass
  for (r,b,u),e,sz in (((-1.5,1.2,1.7),1.,1.7),((2.2,1.,.5),.3,2.2),((1.1,-1.7,1.5),.8,1.4),((-2.,-1.2,.9),.45,1.2)):
   l=bpy.data.lights.new('box','AREA');l.size=sz*R;l.energy=e*R*R*115;o=bpy.data.objects.new('box',l);s.collection.objects.link(o);o.location=mid+(side*r+flat*b+Vector((0,0,u)))*R*1.5;o.rotation_euler=(mid-o.location).to_track_quat('-Z','Y').to_euler();hidden.append(o)
 def shot(name,n,transform,denoise):s.cycles.samples=n;s.cycles.use_denoising=denoise and getattr(_cycles,'with_openimagedenoise',False);s.view_settings.view_transform=transform;s.view_settings.look='None';s.render.filepath=str(pathlib.Path(OUT)/f'{name}.png');t=time.time();bpy.ops.render.render(write_still=True);sec[name]=round(time.time()-t,1)
 outdoors() if how['human'] else indoors()
 # a brighter sky than ground gives metal something to reflect
 tc=N.new('ShaderNodeTexCoord');sp=N.new('ShaderNodeSeparateXYZ');mr=N.new('ShaderNodeMapRange');K.new(tc.outputs['Generated'],sp.inputs[0]);K.new(sp.outputs[2],mr.inputs[0]);mr.inputs[1].default_value=-.3;mr.inputs[2].default_value=.9;mr.inputs[3].default_value=.12;mr.inputs[4].default_value=.75;K.new(mr.outputs[0],bg.inputs[0])
 if how['human']: # clear sky, pale at the horizon
  c=N.new('ShaderNodeValToRGB');e=c.color_ramp.elements;e[0].position=0;e[0].color=(.62,.68,.74,1);e[1].position=1;e[1].color=(.16,.30,.55,1);x=e.new(.25);x.color=(.36,.50,.70,1);tc2=N.new('ShaderNodeMapRange');K.new(tc.outputs['Generated'],sp.inputs[0]);K.new(sp.outputs[2],tc2.inputs[0]);K.new(tc2.outputs[0],c.inputs[0]);K.new(c.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.6
 shot('beauty',samples,'AgX',True)
 if how['close']: # the same place with a longer lens
  keep_m,lens,z0,H=cam.matrix_world.copy(),cam.data.lens,lo.z,hi.z-lo.z;wide=min(H/3,1.6*max(hi.x-lo.x,hi.y-lo.y))
  for k,h in zip(CLOSE,(z0+wide/2,mid.z,hi.z-wide/2)):b=cam.location-Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,h));cam.rotation_euler=b.to_track_quat('Z','Y').to_euler();cam.data.lens=cam.data.sensor_width*b.length/wide;shot(k,samples,'AgX',True)
  cam.matrix_world=keep_m;cam.data.lens=lens
 K.remove(bg.inputs[0].links[0]);bg.inputs[1].default_value=1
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
 cx=cam.matrix_world;return dict(camera=dict(kind='human' if how['human'] else 'tabletop',lens_mm=cam.data.lens,height_m=round(cx.translation.z-lo.z,3),distance_m=round((cx.translation-(lo+hi)/2).length,3)),seconds=sec,size=[round(v,4) for v in hi-lo],objects=sorted(o.name for o in keep))
def sheet(path,out,px=512,samples=64,view=(.75,-1.,.42),spec=None,frame=None,size_m=None):
 """Render and join; returns seconds, and how much of the beauty picture is burnt out or black."""
 from PIL import Image,ImageDraw,ImageFont
 from material_library import in_blender
 how=shot_for(box(path),rules(spec,view=frame,size_m=size_m));K=PANELS+CLOSE*how['close']
 with tempfile.TemporaryDirectory() as d:
  r=in_blender(pathlib.Path(__file__).resolve(),'--render',pathlib.Path(path).resolve(),d,px,samples,','.join(map(str,view)),json.dumps(how));I=[Image.open(pathlib.Path(d)/f'{k}.png').convert('RGB') for k in K]
 b=max(20,px//15);S=Image.new('RGB',(px*3,(px+b)*(len(K)//3)),(18,18,20));D=ImageDraw.Draw(S);f=ImageFont.load_default(size=b*.62)
 for i,(k,im) in enumerate(zip(K,I)):x,y=i%3*px,i//3*(px+b);S.paste(im,(x,y+b));D.text((x+8,y+b*.14),k.capitalize(),fill=(235,235,235),font=f)
 S.save(out);a=np.asarray(I[0]);return dict(r,sheet=str(out),burnt_share=round(float((a.min(2)>=250).mean()),4),black_share=round(float((a.max(2)<=3).mean()),4))
if __name__=='__main__':
 a=sys.argv[1:];a=a[a.index('--')+1:] if '--' in a else a
 if a and a[0]=='--render':print('RESULT='+json.dumps(render(a[1],a[2],int(a[3]),int(a[4]),[float(v) for v in a[5].split(',')],json.loads(a[6]))),flush=True);raise SystemExit
 if len(a)<2:raise SystemExit(__doc__)
 sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent));opt=lambda k,z:a[a.index(k)+1] if k in a else z
 lim=a[a.index('--size-m')+1:a.index('--size-m')+3] if '--size-m' in a else None;f=opt('--spec',None)
 try:print(json.dumps(sheet(a[0],a[1],int(opt('--px',512)),int(opt('--samples',64)),[float(v) for v in opt('--view','.75,-1,.42').split(',')],json.loads(pathlib.Path(f).read_text(encoding='utf-8')) if f else None,opt('--frame',None),[float(v) for v in lim] if lim else None)))
 except (FileNotFoundError,SizeError) as e:raise SystemExit(str(e))
