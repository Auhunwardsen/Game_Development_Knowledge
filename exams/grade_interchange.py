"""Grade a prop .glb and a walk .bvh from the finished file and the brief alone, plus Tier B runs in real programs."""
import json,pathlib,re,sys
import numpy as np
from glb import Glb,weld,volume,areas
import toolbox

def guard(names):
 """A missing or damaged file fails every check instead of crashing."""
 def wrap(f):
  def g(path,b):
   try:return f(path,b)
   except Exception as e:return [(n,f'unreadable: {type(e).__name__}','a readable file',False) for n in names]
  return g
 return wrap
PROP=['closed_and_clean','normals_outward','uv_coverage','pivot_at_base','meters_y_up','material_slots']
def prims(g):
 """All triangle primitives in world space."""
 W=g.world();out=[]
 for i,n in enumerate(g.nodes):
  if 'mesh' not in n:continue
  M=W[i][:3,:3]
  for p in g.j['meshes'][n['mesh']]['primitives']:
   a=p['attributes'];v=g.acc(a['POSITION']).astype(float)@M.T+W[i][:3,3];f=g.acc(p['indices']).reshape(-1,3).astype(int)
   nr=g.acc(a['NORMAL']).astype(float)@np.linalg.inv(M) if 'NORMAL' in a else None
   out.append(dict(v=v,f=f,n=nr,uv=g.acc(a['TEXCOORD_0']).astype(float) if 'TEXCOORD_0' in a else None,material=p.get('material'),node=n.get('name','')))
 assert out,'no mesh';return out
@guard(PROP)
def prop(path,b):
 g=Glb(path);P=prims(g);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)))
 off=np.cumsum([0]+[len(p['v']) for p in P]);v=np.concatenate([p['v'] for p in P]);f=np.concatenate([p['f']+o for p,o in zip(P,off)]);u,wf=weld(v,f)
 e=np.concatenate([wf[:,[0,1]],wf[:,[1,2]],wf[:,[2,0]]]);_,c=np.unique(np.sort(e,1),axis=0,return_counts=True);A=areas(u,wf);zero=int((A<1e-10).sum());bad=int((c!=2).sum())
 add('closed_and_clean',bad+zero,'0 open or non-manifold edges and 0 zero-area faces',bad+zero==0)
 good=wf[A>=1e-10];e=np.concatenate([good[:,[0,1]],good[:,[1,2]],good[:,[2,0]]]);dup=len(e)-len(np.unique(e,axis=0));vol=volume(u,good)
 agree=[]
 for p in P:
  if p['n'] is None:continue
  t=p['v'][p['f']];fn=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);k=np.linalg.norm(fn,axis=1)>2e-10;agree+=list((fn*p['n'][p['f']].mean(1)).sum(1)[k]>0)
 none=any(p['n'] is None for p in P);share=0. if none else float(np.mean(agree))
 add('normals_outward',round(share,3),'positive volume, one winding, vertex normals present and agreeing on 99% of faces',vol>0 and dup==0 and share>.99)
 if any(p['uv'] is None for p in P):add('uv_coverage','missing','UVs on every part, inside 0..1, not collapsed',False)
 else:
  uv=np.concatenate([p['uv'] for p in P]);t=uv[f];x=t[:,1]-t[:,0];y=t[:,2]-t[:,0];ua=np.abs(x[:,0]*y[:,1]-x[:,1]*y[:,0])/2;k=areas(v,f)>=1e-10;flat=float((ua[k]<1e-9).mean())
  add('uv_coverage',round(float(ua.sum()),3),'all inside 0..1, total UV area 0.2 or more, under 1% of faces flat',uv.min()>-1e-4 and uv.max()<1+1e-4 and ua.sum()>=.2 and flat<.01)
 lo,hi=v.min(0),v.max(0);c=(lo+hi)/2;off_=float(max(abs(lo[1]),abs(c[0]),abs(c[2])));add('pivot_at_base',round(off_,4),'origin within 1 cm of the base center',off_<.01)
 err=float(np.max(np.abs((hi-lo)/np.array(b['size_m'])-1)));add('meters_y_up',round(err,3),'width, height (Y), depth within 2% of the brief in meters',err<.02)
 m=len({p['material'] for p in P});add('material_slots',m,f"at most {b['max_materials']}",m<=b['max_materials']);return C

PARENT=dict(Hips=None,Spine='Hips',Chest='Spine',Neck='Chest',Head='Neck')
for s in ('Left','Right'):PARENT.update({s+'Arm':'Chest',s+'ForeArm':s+'Arm',s+'Hand':s+'ForeArm',s+'UpLeg':'Hips',s+'Leg':s+'UpLeg',s+'Foot':s+'Leg'})
def read_bvh(path):
 """Joints [(name,parent,offset,channels)], frame time and the frame table."""
 head,motion=pathlib.Path(path).read_text().split('MOTION',1);J=[];stack=[];tok=iter(head.split());cur=None
 for t in tok:
  if t in ('ROOT','JOINT'):cur=len(J);J.append([next(tok),stack[-1] if stack else None,None,[]])
  elif t=='End':next(tok);cur=None
  elif t=='{':stack.append(cur)
  elif t=='}':stack.pop();cur=None
  elif t=='OFFSET':
   o=np.array([float(next(tok)) for _ in range(3)]);i=stack[-1]
   if i is not None:J[i][2]=o
  elif t=='CHANNELS':J[stack[-1]][3]=[next(tok) for _ in range(int(next(tok)))]
 L=motion.strip().split('\n');n=int(L[0].split(':')[1]);dt=float(L[1].split(':')[1]);D=np.array([l.split() for l in L[2:]],float)
 assert not stack and J and len(D)==n and D.shape[1]==sum(len(j[3]) for j in J) and np.isfinite(D).all(),'bad BVH';return J,dt,D
def fk(J,D):
 """World position of every joint in every frame, in file units."""
 n=len(D);R=[];P=[];col=0
 for name,par,off,ch in J:
  M=np.tile(np.eye(3),(n,1,1));t=np.tile(off,(n,1))
  for c in ch:
   x=D[:,col];col+=1;ax='XYZ'.index(c[0])
   if c.endswith('position'):t[:,ax]=x if par is None else off[ax]+x
   else:
    a=np.radians(x);i,j=[(1,2),(2,0),(0,1)][ax];Q=np.tile(np.eye(3),(n,1,1));Q[:,i,i]=Q[:,j,j]=np.cos(a);Q[:,j,i]=np.sin(a);Q[:,i,j]=-np.sin(a);M=M@Q
  if par is None:R.append(M);P.append(t)
  else:P.append(P[par]+np.einsum('nij,nj->ni',R[par],t));R.append(R[par]@M)
 return {j[0]:p for j,p in zip(J,P)}
MOCAP=['hierarchy_complete','loop_closes','root_motion_continuous','foot_slide']
@guard(MOCAP)
def mocap(path,b):
 J,dt,D=read_bvh(path);C=[];add=lambda n,v,l,k:C.append((n,v,l,bool(k)));W={n:p/b['units_per_meter'] for n,p in fk(J,D).items()};par={j[0]:None if j[1] is None else J[j[1]][0] for j in J}
 miss=sorted(n for n,p in PARENT.items() if n not in par or par[n]!=p);rest={}
 for n,p,o,_ in J:rest[n]=o+(rest[J[p][0]] if p is not None else 0)
 swapped=[a for a in ('Arm','UpLeg') if 'Left'+a in rest and 'Right'+a in rest and rest['Left'+a][0]<=rest['Right'+a][0]]
 add('hierarchy_complete',len(miss)+len(swapped),'all 17 named joints under the right parents, left limbs on the +X side of a figure facing +Z',not miss and not swapped)
 N=b['cycle_frames'];root=W['Hips'];rel={n:p-root*[1,0,1] for n,p in W.items()};gap=float(max(np.linalg.norm(p[-1]-p[0]) for p in rel.values()));whole=(len(D)-1)%N==0 and len(D)>N and abs(dt*b['fps']-1)<1e-3
 add('loop_closes',round(gap,5),f'whole cycles of {N} frames at the brief fps, first and last pose within 2 mm',whole and gap<.002)
 d=np.diff(root[:,[0,2]],axis=0);jerk=float(np.linalg.norm(np.diff(d,axis=0),axis=1).max());sp=float((root[-1,2]-root[0,2])/((len(D)-1)*dt))
 add('root_motion_continuous',round(jerk,4),f'root step changes under 5 mm per frame and forward speed within 5% of the brief (got {sp:.3f} m/s)',jerk<.005 and abs(sp/b['walk_speed_mps']-1)<.05)
 worst=0.;planted=1.
 for s in ('Left','Right'):
  p=W.get(s+'Foot');assert p is not None;k=p[:,1]<p[:,1].min()+.005;planted=min(planted,float(k.mean()));edge=np.flatnonzero(np.diff(np.r_[0,k,0]))
  for a,z in zip(edge[::2],edge[1::2]):
   q=p[a:z][:,[0,2]];worst=max(worst,float(np.linalg.norm(q-q[0],axis=1).max()))
 add('foot_slide',round(worst,4),f'planted foot drifts under 1 cm per stance, each foot planted 25% or more (got {planted:.2f})',worst<.01 and planted>=.25);return C
GRADE=dict(prop=prop,mocap=mocap)
EXT=dict(prop='.glb',mocap='.bvh')
FAULTS=dict(prop={'open_hole':'closed_and_clean','zero_area_face':'closed_and_clean','inside_out':'normals_outward','one_face_turned':'normals_outward','no_normals':'normals_outward','no_uv':'uv_coverage','uv_outside':'uv_coverage','uv_collapsed':'uv_coverage','pivot_in_center':'pivot_at_base','authored_in_centimeters':'meters_y_up','z_up_export':'meters_y_up','too_many_materials':'material_slots'},
 mocap={'missing_hand':'hierarchy_complete','left_and_right_swapped':'hierarchy_complete','loop_pops':'loop_closes','fractional_cycle':'loop_closes','root_teleports':'root_motion_continuous','feet_slide':'foot_slide'})

# ---- Tier B: real programs. Each makes its own input and also feeds a broken one where that makes sense.
H=pathlib.Path(__file__).resolve().parent
def inputs(work):
 import make_interchange as M
 work=pathlib.Path(work);work.mkdir(parents=True,exist_ok=True);M.main(work,1,only=None);(work/'damaged.glb').write_bytes((work/'prop.glb').read_bytes()[:200]);return work,M.briefs(1)
def gltf_validator(work):
 w,_=inputs(work);exe=toolbox.find('gltf-validator')
 if exe.endswith('.js') and not toolbox.find('node'):return 'SKIPPED','node'
 js="const v=require(process.argv[1]),fs=require('fs');v.validateBytes(new Uint8Array(fs.readFileSync(process.argv[2]))).then(r=>{console.log('ERRORS='+r.issues.numErrors);process.exit(0)}).catch(e=>{console.log('REJECTED');process.exit(0)})"
 def run(p):
  if exe.endswith('.js'):return toolbox.sh(toolbox.find('node'),'-e',js,pathlib.Path(exe).parent,p)[1]
  c,o=toolbox.sh(exe,'-o',p);m=re.search(r'"numErrors":\s*(\d+)',o);return f'ERRORS={m[1]}' if m else 'REJECTED'
 good,bad=run(w/'prop.glb').strip(),run(w/'damaged.glb').strip();ok=good.endswith('ERRORS=0')
 rej='REJECTED' in bad or bool(re.search(r'ERRORS=[1-9]',bad));return ok and rej,f"good: {good[-40:]}; damaged rejected: {rej}"
def gltf_transform(work):
 w,_=inputs(work);exe=toolbox.find('gltf-transform');out=w/'round.glb';c,o=toolbox.sh(exe,'copy',w/'prop.glb',out)
 if c or not out.exists():return False,o[-200:]
 r={x[0]:x[3] for x in prop(out,_['prop'])};c2,_o=toolbox.sh(exe,'copy',w/'damaged.glb',w/'no.glb')
 return all(r.values()) and c2!=0,f"round trip checks {sum(r.values())}/{len(r)}; damaged rejected: {c2!=0}"
USD_JS=r'''
import sys,json
from pxr import Usd,UsdGeom,Gf
d=json.load(open(sys.argv[1]));path=sys.argv[2]
s=Usd.Stage.CreateNew(path);UsdGeom.SetStageMetersPerUnit(s,d['mpu']);UsdGeom.SetStageUpAxis(s,d['up'])
x=UsdGeom.Xform.Define(s,'/Prop');s.SetDefaultPrim(x.GetPrim());m=UsdGeom.Mesh.Define(s,'/Prop/Body')
m.CreatePointsAttr([Gf.Vec3f(*p) for p in d['v']]);m.CreateFaceVertexCountsAttr([3]*len(d['f']));m.CreateFaceVertexIndicesAttr([i for t in d['f'] for i in t]);s.GetRootLayer().Save()
t=Usd.Stage.Open(path);box=UsdGeom.BBoxCache(Usd.TimeCode.Default(),['default']).ComputeWorldBound(t.GetDefaultPrim()).ComputeAlignedRange()
errors=[]
try:
 from pxr import UsdValidation
 r=UsdValidation.ValidationRegistry();vs=r.GetOrLoadAllValidators();errors=[e.GetMessage() for e in UsdValidation.ValidationContext(vs).Validate(t) if e.GetType()==UsdValidation.ValidationErrorType.Error];ran=True
except Exception as e:ran=False
print('R='+json.dumps(dict(mpu=UsdGeom.GetStageMetersPerUnit(t),up=UsdGeom.GetStageUpAxis(t),default=bool(t.GetDefaultPrim()),size=list(box.GetSize()),errors=errors[:3],validated=ran)))
'''
def usdchecker(work):
 w,B=inputs(work);g=Glb(w/'prop.glb');P=prims(g);off=np.cumsum([0]+[len(p['v']) for p in P]);v=np.concatenate([p['v'] for p in P]).tolist();f=np.concatenate([p['f']+o for p,o in zip(P,off)]).tolist()
 exe=toolbox.find('usdchecker');py=exe if 'python' in pathlib.Path(exe).name else sys.executable;(w/'usd_stage.py').write_text(USD_JS)
 def run(name,mpu,up):
  (w/f'{name}.json').write_text(json.dumps(dict(v=v,f=f,mpu=mpu,up=up)));c,o=toolbox.sh(py,w/'usd_stage.py',w/f'{name}.json',w/f'{name}.usda');m=re.search(r'^R=(.*)$',o,re.M)
  if not m:return False,o[-200:]
  r=json.loads(m[1]);size=np.array(r['size'])*r['mpu'];ok=abs(r['mpu']-1)<1e-9 and r['up']=='Y' and r['default'] and np.allclose(size,B['prop']['size_m'],rtol=.02) and not r['errors']
  return bool(ok),f"mpu {r['mpu']} up {r['up']} validators {'ran' if r['validated'] else 'unavailable'} errors {r['errors']}"
 good,d=run('good',1.0,'Y');bad,bd=run('bad',0.01,'Z');rej=not bad and bd.startswith('mpu');return good and rej,f"{d[:200]}; wrong units/axis rejected: {rej}"
BPY=r'''
import bpy,sys,json
glb,bvh,out=sys.argv[-3:]
bpy.ops.wm.read_factory_settings(use_empty=True);r={}
try:
 bpy.ops.import_scene.gltf(filepath=glb)
 from mathutils import Vector
 pts=[o.matrix_world@Vector(c) for o in bpy.context.scene.objects if o.type=='MESH' for c in o.bound_box]
 r['size']=[max(p[i] for p in pts)-min(p[i] for p in pts) for i in range(3)]
 bpy.ops.import_anim.bvh(filepath=bvh,global_scale=0.01,axis_forward='-Z',axis_up='Y',update_scene_fps=True,update_scene_duration=True)
 a=bpy.context.object;r['frames']=int(round(a.animation_data.action.frame_range[1]-a.animation_data.action.frame_range[0]))+1;r['bones']=len(a.data.bones)
except Exception as e:r['error']=str(e)[-200:]
open(out,'w').write(json.dumps(r))
'''
def blender(work):
 w,B=inputs(work);exe=toolbox.find('blender');(w/'bpy_import.py').write_text(BPY);J,dt,D=read_bvh(w/'mocap.bvh')
 def run(glb,out):
  a=[w/'bpy_import.py','--',glb,w/'mocap.bvh',out] if 'python' not in pathlib.Path(exe).name else [w/'bpy_import.py',glb,w/'mocap.bvh',out]
  if '--' in a:a=['-b','--factory-startup','--python',*a]
  c,o=toolbox.sh(exe,*a);return json.loads(out.read_text()) if out.exists() else dict(error=o[-200:])
 r=run(w/'prop.glb',w/'bpy.json')
 if 'error' in r:return False,r['error']
 s=B['prop']['size_m'];size_ok=np.allclose(r['size'],[s[0],s[2],s[1]],rtol=.02);ok=size_ok and r['frames']==len(D) and r['bones']>=17
 rej='error' in run(w/'damaged.glb',w/'bpy_bad.json');return bool(ok and rej),f"size ok {bool(size_ok)}, frames {r['frames']}/{len(D)}, bones {r['bones']}, damaged rejected {rej}"
GD='''extends SceneTree
func _init():
	var out := {}
	for n in ["prop", "damaged"]:
		var doc := GLTFDocument.new(); var st := GLTFState.new()
		var err := doc.append_from_file("res://" + n + ".glb", st)
		if err != OK:
			out[n] = null; continue
		var scene := doc.generate_scene(st)
		var box := AABB(); var first := true
		for m in scene.find_children("*", "", true, false):
			if m is ImporterMeshInstance3D or m is MeshInstance3D:
				var mesh = m.mesh.get_mesh() if m is ImporterMeshInstance3D else m.mesh
				var b: AABB = m.transform * mesh.get_aabb()
				box = b if first else box.merge(b); first = false
		out[n] = null if first else [box.size.x, box.size.y, box.size.z]
	print("R=" + JSON.stringify(out))
	quit()
'''
def godot(work):
 w,B=inputs(work);p=w/'gd';p.mkdir(exist_ok=True)
 for n in ('prop','damaged'):(p/f'{n}.glb').write_bytes((w/f'{n}.glb').read_bytes())
 (p/'project.godot').write_text('config_version=5\n');(p/'check.gd').write_text(GD);exe=toolbox.find('godot');toolbox.sh(exe,'--headless','--path',p,'--import');c,o=toolbox.sh(exe,'--headless','--path',p,'-s','check.gd');m=re.search(r'^R=(.*)$',o,re.M)
 if not m:return False,o[-200:]
 r=json.loads(m[1]);ok=r['prop'] is not None and np.allclose(r['prop'],B['prop']['size_m'],rtol=.02);return bool(ok and r['damaged'] is None),f"size m {[round(x,3) for x in r['prop'] or []]} vs {B['prop']['size_m']}; damaged rejected {r['damaged'] is None}"
def assimp(work):
 w,B=inputs(work);exe=toolbox.find('assimp');run=lambda p:toolbox.sh(exe,'info',p)
 c,o=run(w/'prop.glb');m=re.search(r'Meshes:\s+(\d+)',o);v=re.search(r'Vertices:\s+(\d+)',o);n=sum(len(p['v']) for p in prims(Glb(w/'prop.glb')));c2,_=run(w/'damaged.glb')
 return c==0 and bool(m) and bool(v) and int(v[1])==n and c2!=0,f"{m and m[1]} meshes, {v and v[1]} of {n} vertices; damaged rejected {c2!=0}"
PLAY_PY=r"""
import bpy,sys
bvh,out=sys.argv[-2:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_anim.bvh(filepath=bvh,global_scale=0.01,axis_forward='-Z',axis_up='Y',update_scene_fps=True,update_scene_duration=True)
bpy.ops.export_scene.gltf(filepath=out,export_animations=True,export_force_sampling=True,export_anim_slide_to_zero=True)
"""
PLAY_GD="""extends SceneTree
func _initialize():
	var doc := GLTFDocument.new(); var st := GLTFState.new(); var out := {}
	if doc.append_from_file("res://walk.glb", st) == OK:
		var s := doc.generate_scene(st, 60.0); root.add_child(s)
		await process_frame
		var k: Skeleton3D = s.find_children("*", "Skeleton3D", true, false)[0]
		var p: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
		var n: String = p.get_animation_list()[0]; var L := p.get_animation(n).length; var rows := []; var D := float(OS.get_cmdline_user_args()[0])
		p.play(n)
		for i in 9:
			p.seek(D * i / 8.0, true)
			var row := []
			for b in ["Hips", "LeftFoot", "RightFoot"]:
				var o: Vector3 = k.global_transform * k.get_bone_global_pose(k.find_bone(b)).origin
				row.append([o.x, o.y, o.z])
			rows.append(row)
		out = {"length": L, "rows": rows}
	print("R=" + JSON.stringify(out)); quit()
"""
def playback(work):
 """The .bvh goes through Blender to .glb and is played in Godot; joints must be where our own reading of the .bvh puts them."""
 w,B=inputs(work);J,dt,D=read_bvh(w/'mocap.bvh');W=fk(J,D);b=B['mocap']
 if not toolbox.find('blender'):return 'SKIPPED','blender'
 exe=toolbox.find('blender');(w/'conv.py').write_text(PLAY_PY)
 def play(bvh):
  p=w/('play_'+bvh.stem);p.mkdir();a=[w/'conv.py',bvh,p/'walk.glb'];a=a if 'python' in pathlib.Path(exe).name else ['-b','--factory-startup','--python',a[0],'--',*a[1:]];toolbox.sh(exe,*a)
  (p/'project.godot').write_text('config_version=5\n');(p/'play.gd').write_text(PLAY_GD);_,o=toolbox.sh(toolbox.find('godot'),'--headless','--path',p,'-s','play.gd','--',(len(D)-1)*dt);m=re.search(r'^R=(.*)$',o,re.M);return json.loads(m[1]) if m else {}

 r=play(w/'mocap.bvh')
 if not r:return False,'no playback'
 T=np.linspace(0,(len(D)-1)*dt,9)/dt;want=np.stack([np.stack([np.interp(T,np.arange(len(D)),W[n][:,a]) for a in range(3)],1) for n in ('Hips','LeftFoot','RightFoot')],1)/b['units_per_meter']
 err=lambda r:float(np.linalg.norm(np.array(r['rows'])-want,axis=2).max());e=err(r);f=err(play(w/'mocap--feet_slide.bvh'));n=abs(r['length']-(len(D)-1)*dt)
 return e<.01 and n<.02 and f>.02,f"worst joint error {e*1000:.1f} mm (limit 10), length off {n:.3f} s; sliding twin differs by {f*1000:.0f} mm (must exceed 20)"
TIER_B=[dict(id='mocap/godot_playback',needs='godot',run=playback),dict(id='prop/assimp_info',needs='assimp',run=assimp)]+[dict(id=f'{k}/{n}',needs=needs,run=f) for k,n,needs,f in (('prop','gltf_validator','gltf-validator',gltf_validator),('prop','gltf_transform','gltf-transform',gltf_transform),('prop','usd_stage','usdchecker',usdchecker),('mocap','blender_import','blender',blender),('prop','godot_import','godot',godot))]
