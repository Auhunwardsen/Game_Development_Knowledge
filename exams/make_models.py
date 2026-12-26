"""Build the 3D modeling answers and their deliberately broken twins in Blender. Usage: BPY_PYTHON make_models.py OUT SEED"""
import bpy,bmesh,json,math,pathlib,sys
import numpy as np
from mathutils import Matrix,Vector
O=pathlib.Path(sys.argv[1]);O.mkdir(parents=True,exist_ok=True);R=np.random.default_rng([int(sys.argv[2]),1]);BR={}
def reset():bpy.ops.wm.read_factory_settings(use_empty=True)
def obj(name,bm,at=(0,0,0),parent=None,uv=True,tri=True):
 bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
 if tri:bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
 me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.location=at;o.parent=parent
 if uv:unwrap(o)
 return o
def pick(o):bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def unwrap(o):
 pick(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=1.15,island_margin=.01);bpy.ops.object.mode_set(mode='OBJECT')
def empty(n,at,parent=None):o=bpy.data.objects.new(n,None);bpy.context.scene.collection.objects.link(o);o.location=at;o.parent=parent;return o
def box(lo,hi,bevel=0):
 bm=bmesh.new();lo,hi=Vector(lo),Vector(hi);bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation((lo+hi)/2)@Matrix.Diagonal((*(hi-lo),1)))
 if bevel:bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bevel,segments=2,affect='EDGES',profile=.6)
 return bm
def prism(pts,y0,y1,axis='y'):
 """Closed solid from a flat outline."""
 bm=bmesh.new();f=(lambda p,t:(p[0],t,p[1])) if axis=='y' else (lambda p,t:(t,p[0],p[1]));a=[bm.verts.new(f(p,y0)) for p in pts];b=[bm.verts.new(f(p,y1)) for p in pts];n=len(pts);bm.faces.new(a);bm.faces.new(b[::-1])
 for i in range(n):bm.faces.new((a[i],b[i],b[(i+1)%n],a[(i+1)%n]))
 return bm
def save(n):bpy.ops.export_scene.gltf(filepath=str(O/(n+'.glb')),export_format='GLB',export_yup=True)
# ---- door: pivots, sockets, collision, real size
b=BR['door']=dict(width=round(float(R.uniform(.8,1.1)),3),height=round(float(R.uniform(2.0,2.3)),3),thickness=.05,max_triangles=2500)
def door(fault=None):
 reset();w,h,t=b['width'],b['height'],b['thickness'];g=.004 if fault!='door_jams_in_frame' else -.01
 J=.08;obj('Frame',prism([(-J-g,0),(-g,0),(-g,h+g),(w+g,h+g),(w+g,0),(w+g+J,0),(w+g+J,h+g+J),(-J-g,h+g+J)],-t/2-.01,t/2+.01))
 off=w/2 if fault=='pivot_in_middle' else 0;bm=box((-off,-t/2,.006),(w-off,t/2,h),.004)
 if fault=='hole_in_mesh':bm.faces.ensure_lookup_table();bmesh.ops.delete(bm,geom=[max(bm.faces,key=lambda f:f.calc_area())],context='FACES_ONLY')
 d=obj('Door',bm,(off,0,0));hx=w-.09-off
 for sg in (-1,1):
  hb=box((hx-.012,min(sg*t/2,sg*(t/2+.05)),.98),(hx+.012,max(sg*t/2,sg*(t/2+.05)),1.004),.003);k=obj('Handle_'+('Out' if sg<0 else 'In'),hb,parent=d)
 grip=obj('Grip_Out',box((hx-.12,-t/2-.062,.98),(hx+.012,-t/2-.04,1.004),.003),parent=d);obj('Grip_In',box((hx-.12,t/2+.04,.98),(hx+.012,t/2+.062,1.004),.003),parent=d)
 f=.25 if fault=='hand_socket_floats' else 0
 empty('Socket_Hand_Out',(hx-.06,-t/2-.051-f,.992),d);empty('Socket_Hand_In',(hx-.06,t/2+.051+f,.992),d)
 if fault=='collision_is_full_mesh':c=bmesh.new();c.from_mesh(d.data);bmesh.ops.subdivide_edges(c,edges=c.edges[:],cuts=3,use_grid_fill=True)
 else:e=.15 if fault=='collision_too_big' else 0;c=box((-off-e,-t/2-e,.006),(w-off+e,t/2+e,h+e))
 obj('Door-colonly',c,parent=d,uv=False)
 if fault=='scale_not_applied':d.scale=(1.,1.,1.02)
 if fault=='inside_out':
  for p in d.data.polygons:p.flip()
 if fault=='stretched_texture':
  for l in d.data.uv_layers.active.data:l.uv[0]=l.uv[0]**5
 save('door'+('--'+fault if fault else ''))
for f in (None,'pivot_in_middle','hole_in_mesh','door_jams_in_frame','hand_socket_floats','collision_is_full_mesh','collision_too_big','scale_not_applied','inside_out','stretched_texture'):door(f)
# ---- wall kit: pieces must join on a grid
k=BR['kit']=dict(grid=float(R.choice([2.,3.,4.])),height=round(float(R.uniform(2.6,3.4)),2),door=[1.2,2.2],pieces=['Wall','WallDoor','WallHalfHigh'])
def kit(fault=None):
 reset();G,H=k['grid'],k['height'];pr=[(-.1,0),(.1,0),(.1,H),(-.1,H),(-.1,.2),(-.14,.14),(-.14,0.)][:7];pr=[(-.14,0),(.1,0),(.1,H),(-.1,H),(-.1,.18),(-.14,.14)]
 for i,n in enumerate(k['pieces']):
  L=G-(.02 if fault=='piece_too_short' and n=='WallDoor' else 0);q=pr
  if fault=='edge_profile_differs' and n=='WallHalfHigh':q=[(-.14,0),(.1,0),(.1,H),(-.1,H),(-.1,.24),(-.14,.2)]
  s=-G/2 if fault=='pivot_off_grid' and n=='Wall' else 0;o=obj(n,prism(q,s,s+L,'x'),(0,i*2.,0),uv=False)
  if n!='Wall':
   lo,hi=((G/2-.6,-1,-.1),(G/2+.6,1,2.2)) if n=='WallDoor' else ((.3,-1,1.1),(G-.3,1,H-.3));c=obj('cut',box(lo,hi),(0,i*2.,0),uv=False);pick(o);m=o.modifiers.new('B','BOOLEAN');m.operation='DIFFERENCE';m.object=c;m.solver='EXACT';bpy.ops.object.modifier_apply(modifier='B');bpy.data.objects.remove(c)
 for o in list(bpy.context.scene.objects):o.location=(0,0,0)
 save('kit'+('--'+fault if fault else ''))
for f in (None,'piece_too_short','edge_profile_differs','pivot_off_grid'):kit(f)
# ---- vase from front and side references, with sculpted detail and three detail levels
n=7;p=BR['vase']=dict(height=round(float(R.uniform(.4,1.2)),3),front=[round(float(x),3) for x in R.uniform(.12,.4,n)],side=[round(float(x),3) for x in R.uniform(.12,.4,n)],lod_max_share=[1,.5,.2])
def curve(c,u):
 x=np.linspace(0,1,len(c));w=np.clip((u-x[:-1])/(x[1]-x[0]),0,1);w=w*w*(3-2*w);return c[0]+float((np.diff(c)*w).sum())
def vase(fault=None):
 reset();H=p['height'];S,T=96,120;s=1.08 if fault=='too_wide' else 1
 for lod,r in enumerate((1,.45,.16)):
  bm=bmesh.new();ring=[]
  for j in range(T+1):
   u=j/T;a=curve(p['front'],u)*H*s;c=curve(p['front' if fault=='side_view_ignored' else 'side'],u)*H;ring.append([bm.verts.new((a*math.cos(q),c*math.sin(q),u*H)) for q in np.arange(S)/S*2*math.pi])
  for j in range(T):
   for i in range(S):bm.faces.new((ring[j][i],ring[j][(i+1)%S],ring[j+1][(i+1)%S],ring[j+1][i]))
  bm.faces.new(ring[0][::-1]);bm.faces.new(ring[-1]);amp=(.02 if fault=='detail_breaks_the_form' else .0025)*H
  bm.normal_update();fr=24
  D=[(v,v.normal*amp*math.sin(fr*math.atan2(v.co.y,v.co.x))*math.sin(v.co.z/H*fr*2)*(0<v.co.z<H)) for v in bm.verts]
  for v,q in D:v.co+=q
  o=obj(f'Vase_LOD{lod}',bm,uv=False)
  if r<1:
   if fault=='lod_not_reduced':r=.95
   if fault=='lod_ruins_outline' and lod==2:r=.003
   pick(o);m=o.modifiers.new('D','DECIMATE');m.ratio=r;bpy.ops.object.modifier_apply(modifier='D')
 save('vase'+('--'+fault if fault else ''))
for f in (None,'side_view_ignored','too_wide','lod_not_reduced','lod_ruins_outline','detail_breaks_the_form'):vase(f)
(O/'models.json').write_text(json.dumps(BR,indent=1))
