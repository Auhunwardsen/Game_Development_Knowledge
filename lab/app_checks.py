"""Checks of real applications and libraries that make game content. Every check pairs the recommended way with a common wrong way, which must fail.
Setup (Ubuntu): apt-get install gimp krita lmms puredata-core melt cmake xvfb; pip install open3d pymeshlab usd-core opencv-python-headless pycolmap pillow pytest into the Blender Python; npm i gltf-validator in NODE_DIR.
Usage: BPY_PYTHON app_checks.py OUT.json NODE_DIR [NAME...]     A program that is missing is reported as skipped, never as passed."""
import hashlib,json,os,pathlib,re,shutil,subprocess,sys,tempfile,wave
import numpy as np
L=pathlib.Path(__file__).resolve().parent;NODE=pathlib.Path(sys.argv[2]) if len(sys.argv)>2 else pathlib.Path('.');C={}
def app(name,needs=()):
 def w(f):C[name]=(f,needs);return f
 return w
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'exams'))
import app_guard
def run(*a,**k):
 """One quiet run. Blender, Godot, Unity and Unreal go through app_guard: no window, no second instance, one retry."""
 if app_guard.app_of(a[0]):c,o=app_guard.run([str(x) for x in a],timeout=240,**k);return subprocess.CompletedProcess(a,c,o,'')
 return subprocess.run([str(x) for x in a],capture_output=True,text=True,timeout=240,**k)
def sha(p):return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()
def wav(p):
 with wave.open(str(p)) as w:n,c,r,s=w.getnframes(),w.getnchannels(),w.getframerate(),w.getsampwidth();b=w.readframes(n)
 if s==3:x=np.frombuffer(b,np.uint8).reshape(-1,3).astype(np.int32);x=((x[:,0]|x[:,1]<<8|x[:,2]<<16)<<8>>8)/2**23
 else:x=np.frombuffer(b,{2:'<i2',4:'<i4'}[s]).astype(float)/2**(8*s-1)
 return x.reshape(-1,c),r
# each check returns {statement: (recommended way holds, wrong way holds, numbers)}
@app('opencv')
def _(T):
 import cv2
 from PIL import Image
 r=np.random.default_rng(4);P=np.zeros((54,3),np.float32);P[:,:2]=np.mgrid[0:9,0:6].T.reshape(-1,2)*.025;K=np.array([[900,0,640],[0,900,360],[0,0,1.]]);d=np.array([-.25,.08,.001,-.001,0])
 def views(n,noise,tilt=.6):
  o=[]
  while len(o)<n:
   rv=r.uniform(-tilt,tilt,3);tv=np.array([r.uniform(-.15,.02),r.uniform(-.1,.02),r.uniform(.3,.55)]);q=cv2.projectPoints(P,rv,tv,K,d)[0][:,0]
   if (q>10).all() and (q[:,0]<1270).all() and (q[:,1]<710).all():o.append((q+r.normal(0,noise,q.shape)).astype(np.float32).reshape(-1,1,2))
  return o
 def cal(V):e,M,k,_,_=cv2.calibrateCamera([P.reshape(-1,1,3)]*len(V),V,(1280,720),None,None);return e,abs(M[0,0]-900)/900,M,k
 g=cal(views(14,.15));b=cal(views(14,3.));flat=cal(views(14,.15,tilt=.01))
 X=np.array([[-.3,-.17,.5],[0,-.17,.5],[.3,-.17,.5]]);q=cv2.projectPoints(X,np.zeros(3),np.zeros(3),K,d)[0];bend=lambda z:float(abs(z[1,1]-(z[0,1]+z[2,1])/2));u=cv2.undistortPoints(q,g[2],g[3],P=g[2])[:,0]
 im=np.zeros((4,4,3),np.uint8);im[...,0]=200;cv2.imwrite(str(T/'a.png'),im);cv2.imwrite(str(T/'b.png'),cv2.cvtColor(im,cv2.COLOR_RGB2BGR));red=lambda p:bool(np.asarray(Image.open(p))[0,0,0]==200)
 cam=np.array([0,.5,2.]);gl=cam*[1,-1,-1] # its cameras look along +Z with Y down; Blender and glTF cameras look along -Z with Y up
 return dict(reprojection_error_under_a_pixel=(g[0]<1,b[0]<1,[round(g[0],3),round(b[0],3)]),tilted_boards_find_the_lens=(g[1]<.01,flat[1]<.01,dict(focal_error=[round(g[1],4),round(flat[1],4)],flat_boards_reprojection=round(flat[0],3))),undistort_before_measuring=(bend(u)<.5,bend(q[:,0])<.5,[round(bend(u),2),round(bend(q[:,0]),2)]),swap_channels_before_saving=(red(T/'b.png'),red(T/'a.png'),None),flip_y_and_z_for_a_y_up_camera=(gl[1]<0 and gl[2]<0,cam[1]<0 and cam[2]<0,None))
@app('open3d')
def _(T):
 import open3d as o
 r=np.random.default_rng(2);X=r.uniform(-1,1,(4000,3))*[1,.6,.3];X=X[(abs(X[:,2]-.1*np.sin(3*X[:,0]))<.05)|(X[:,0]>.8)|(X[:,1]>.5)];pc=lambda x:o.geometry.PointCloud(o.utility.Vector3dVector(x))
 def rot(a):c,s=np.cos(a),np.sin(a);M=np.eye(4);M[:2,:2]=[[c,-s],[s,c]];M[:3,3]=[.05,-.03,.02];return M
 def icp(a):
  M=rot(a);S=pc(X+r.normal(0,.002,X.shape));D=pc(X@M[:3,:3].T+M[:3,3]);q=o.pipelines.registration.registration_icp(S,D,.25,np.eye(4),o.pipelines.registration.TransformationEstimationPointToPoint(),o.pipelines.registration.ICPConvergenceCriteria(max_iteration=80));return float(np.linalg.norm(q.transformation[:3,:3]-M[:3,:3])),q.inlier_rmse
 a,b=icp(.12),icp(2.4);p=pc(X);o.io.write_point_cloud(str(T/'x.ply'),p);s=lambda q:np.asarray(q.points).max(0)-np.asarray(q.points).min(0);k=o.io.read_point_cloud(str(T/'x.ply'));mm=o.geometry.PointCloud(k);mm.scale(1000,center=(0,0,0));same=lambda q:bool(np.allclose(s(q),s(p),atol=1e-5))
 out=np.concatenate([X,r.uniform(-4,4,(40,3))]);cl=pc(out).remove_radius_outlier(6,.3)[0];size=lambda q:bool(abs(s(q)-s(p)).max()<.1)
 return dict(alignment_needs_a_close_start=(a[0]<.01,b[0]<.01,[round(a[0],4),round(b[0],3),round(a[1],4),round(b[1],4)]),ply_keeps_size_if_units_are_agreed=(same(k),same(mm),None),remove_outliers_before_measuring=(size(cl),size(pc(out)),None))
@app('meshlab')
def _(T):
 import pymeshlab as ml
 def dirty():
  import open3d as o
  a=o.geometry.TriangleMesh.create_sphere(1,20);v,f=np.asarray(a.vertices),np.asarray(a.triangles);f=np.delete(f,[100,101],0);v2=np.concatenate([v,v,[[3,0,0],[3.1,0,0],[3,.1,0]]]);f2=np.concatenate([f[:380],f[380:]+len(v),[[2*len(v),2*len(v)+1,2*len(v)+2]]]);s=ml.MeshSet();s.add_mesh(ml.Mesh(v2,f2));return s
 op=dict(dup='meshing_remove_duplicate_vertices',stray=('meshing_remove_connected_component_by_face_number',dict(mincomponentsize=25)),holes=('meshing_close_holes',dict(maxholesize=30)),normals='meshing_re_orient_faces_coherently')
 def clean(order):
  s=dirty()
  for k in order:
   n,a=op[k] if isinstance(op[k],tuple) else (op[k],{})
   s.apply_filter(n,**a)
  t=s.get_topological_measures();return s,t['boundary_edges']==0 and t['connected_components_number']==1,[t['boundary_edges'],t['connected_components_number']]
 g,ok,n1=clean(['dup','stray','holes','normals']);b,bad,n2=clean(['holes','stray','normals']);g.save_current_mesh(str(T/'m.obj'));size=lambda s:s.current_mesh().bounding_box().diagonal();q=ml.MeshSet();q.load_new_mesh(str(T/'m.obj'));o=size(q);q.apply_filter('compute_matrix_from_scaling_or_normalization',axisx=2.,uniformflag=True);once=size(q);q.apply_filter('compute_matrix_from_scaling_or_normalization',axisx=2.,uniformflag=True);twice=size(q)
 return dict(merge_duplicates_before_closing_holes=(ok,bad,[n1,n2]),obj_round_trip_keeps_size=(abs(o-size(g))<1e-3,abs(once-size(g))<1e-3,[round(o,3),round(once,3)]),scale_is_applied_once=(abs(once/o-2)<1e-3,abs(twice/o-2)<1e-3,None))
@app('openusd')
def _(T):
 from pxr import Usd,UsdGeom,Sdf,Gf,UsdUtils
 a=Usd.Stage.CreateNew(str(T/'base.usda'));UsdGeom.SetStageMetersPerUnit(a,1);UsdGeom.SetStageUpAxis(a,'Y');r=UsdGeom.Xform.Define(a,'/Crate');a.SetDefaultPrim(r.GetPrim());c=UsdGeom.Cube.Define(a,'/Crate/Body');c.GetSizeAttr().Set(1.);c.CreateDisplayColorAttr([(1,0,0)]);a.Save();h=sha(T/'base.usda')
 l=Sdf.Layer.CreateNew(str(T/'art.usda'));l.subLayerPaths.append('./base.usda');l.Save();shutil.copy(T/'art.usda',T/'nounits.usda');u=Usd.Stage.Open(l);UsdGeom.SetStageMetersPerUnit(u,1);UsdGeom.SetStageUpAxis(u,'Y');u.SetDefaultPrim(u.GetPrimAtPath('/Crate'));l.Save();s=Usd.Stage.Open(str(T/'art.usda'));UsdGeom.Cube(s.GetPrimAtPath('/Crate/Body')).GetDisplayColorAttr().Set([(0,0,1)])
 s.Save()
 def col(p):q=Usd.Stage.Open(str(p));return tuple(UsdGeom.Cube(q.GetPrimAtPath('/Crate/Body')).GetDisplayColorAttr().Get()[0])
 layered=col(T/'art.usda')==(0,0,1) and sha(T/'base.usda')==h
 shutil.copy(T/'base.usda',T/'copy.usda');z=Usd.Stage.Open(str(T/'copy.usda'));UsdGeom.Cube(z.GetPrimAtPath('/Crate/Body')).GetDisplayColorAttr().Set([(0,0,1)]);z.Save();direct=sha(T/'copy.usda')==h
 w=Usd.Stage.CreateNew(str(T/'world.usda'));UsdGeom.SetStageMetersPerUnit(w,.01)
 def put(n,fix):
  x=UsdGeom.Xform.Define(w,n);x.GetPrim().GetReferences().AddReference('./base.usda')
  if fix:x.AddScaleOp().Set(Gf.Vec3f(100,100,100))
  b=UsdGeom.BBoxCache(0,['default']).ComputeWorldBound(x.GetPrim()).ComputeAlignedRange().GetSize()[0];return b*.01
 good,bad=put('/A',True),put('/B',False);w.GetRootLayer().Save()
 (T/'broken.usda').write_text((T/'art.usda').read_text().replace('base.usda','gone.usda'));miss=lambda p:len(UsdUtils.ComputeAllDependencies(str(p))[2])==0
 look="import bpy,sys\nbpy.ops.wm.read_factory_settings(use_empty=True)\ntry:bpy.ops.wm.usd_import(filepath=sys.argv[1])\nexcept RuntimeError:pass\nm=[o for o in bpy.data.objects if o.type=='MESH']\nprint('SEES',len(m),max([abs(d-1) for o in m for d in o.dimensions]+[0])<1e-4)" # own process: Blender ships its own copy of the USD library
 sees=lambda p:'SEES 1 True' in run(sys.executable,'-c',look,T/p).stdout;two,gone=sees('art.usda'),sees('broken.usda')
 return dict(override_in_a_layer_leaves_the_base_alone=(layered,direct,None),units_differ_so_scale_the_reference=(abs(good-1)<1e-4,abs(bad-1)<1e-4,[round(good,4),round(bad,4)]),missing_layer_is_reported=(miss(T/'art.usda'),miss(T/'broken.usda'),None),second_tool_sees_the_same_scene=(two,gone,None),top_layer_states_its_own_units=(two,sees('nounits.usda'),None))
@app('colmap')
def _(T):
 import pycolmap as p
 def go(n,noise,name):
  d=T/name;d.mkdir();o=p.SyntheticDatasetOptions();o.num_rigs=1;o.num_cameras_per_rig=1;o.num_frames_per_rig=n;o.num_points3D=150;db=p.Database.open(str(d/'db.db'));gt=p.synthesize_dataset(o,db)
  if noise:q=p.SyntheticNoiseOptions();q.point2D_stddev=noise;p.synthesize_noise(q,gt,db)
  db.close();(d/'out').mkdir();(d/'im').mkdir();R=p.incremental_mapping(str(d/'db.db'),str(d/'im'),str(d/'out'));m=max(R.values(),key=lambda x:x.num_reg_images()) if R else None
  return (m.num_reg_images()/n,m.compute_mean_reprojection_error()) if m else (0.,99.)
 a,b=go(12,.3,'good'),go(12,8.,'blurry');ok=lambda v:v[0]>=.9 and v[1]<1
 return dict(most_images_register_with_low_error=(ok(a),ok(b),[[round(x,3) for x in a],[round(x,3) for x in b]]))
@app('gimp',['gimp'])
def _(T):
 from PIL import Image
 r=np.random.default_rng(1);M={k:r.integers(0,256,(64,64),np.uint8) for k in ('ao','rough','metal')};[Image.fromarray(v).save(T/f'{k}.png') for k,v in M.items()];Image.fromarray(np.full((64,64,3),90,np.uint8)).save(T/'base.png')
 def pack(o,out):return f'(let* ((a (car (gimp-file-load RUN-NONINTERACTIVE "{T}/{o[0]}.png" "a"))) (b (car (gimp-file-load RUN-NONINTERACTIVE "{T}/{o[1]}.png" "b"))) (c (car (gimp-file-load RUN-NONINTERACTIVE "{T}/{o[2]}.png" "c"))) (i (car (plug-in-compose RUN-NONINTERACTIVE a (car (gimp-image-get-active-drawable a)) b c -1 "RGB")))) (file-png-save RUN-NONINTERACTIVE i (car (gimp-image-get-active-drawable i)) "{T}/{out}" "x" 0 6 0 0 0 0 0))'
 lay=f'(let* ((i (car (gimp-file-load RUN-NONINTERACTIVE "{T}/base.png" "b"))) (d (car (gimp-image-get-active-drawable i))) (l (car (gimp-layer-new i 64 64 RGBA-IMAGE "dirt" 50 LAYER-MODE-NORMAL)))) (gimp-image-insert-layer i l 0 0) (gimp-context-set-foreground (list 255 0 0)) (gimp-drawable-fill l FILL-FOREGROUND) (gimp-xcf-save 0 i l "{T}/src.xcf" "s") (let* ((f (car (gimp-image-flatten i)))) (file-png-save RUN-NONINTERACTIVE i f "{T}/flat.png" "f" 0 6 0 0 0 0 0)))'
 back=lambda f:f'(let* ((i (car (gimp-file-load RUN-NONINTERACTIVE "{T}/{f}" "s")))) (gimp-message (string-append "LAYERS " (number->string (car (gimp-image-get-layers i))))))'
 q=run('gimp','-i','-d','-f','-b',pack(('ao','rough','metal'),'orm.png'),'-b',pack(('metal','rough','ao'),'swap.png'),'-b',lay,'-b',back('src.xcf'),'-b',back('flat.png'),'-b','(gimp-quit 0)',env=dict(os.environ,HOME=str(T)));n=re.findall(r'LAYERS (\d)',q.stdout+q.stderr)
 def ok(f):x=np.asarray(Image.open(T/f).convert('RGB')).astype(int);return all(abs(x[...,i]-M[k]).max()<=1 for i,k in enumerate(('ao','rough','metal')))
 fl=np.asarray(Image.open(T/'flat.png').convert('RGB')).astype(int)[0,0]
 return dict(packed_channels_hold_the_right_maps=(ok('orm.png'),ok('swap.png'),None),layered_source_can_still_be_edited=(n[0]=='2',n[1]=='2',n),flat_export_shows_the_mix=(fl[0]>120,fl[0]==90,fl.tolist()))
@app('krita',['krita','xvfb-run'])
def _(T):
 from PIL import Image
 r=np.random.default_rng(3);x=r.integers(0,256,(64,64,3),np.uint8);Image.fromarray(x).save(T/'a.png');env=dict(os.environ,HOME=str(T))
 for a,b in (('a.png','a.kra'),('a.kra','b.png'),('a.kra','b.jpg')):run('xvfb-run','-a','krita',T/a,'--export','--export-filename',T/b,env=env)
 same=lambda f:bool(abs(np.asarray(Image.open(T/f).convert('RGB')).astype(int)-x).max()<=1)
 y,z=np.mgrid[0:64,0:64]/64;tile=.5+.25*np.sin(2*np.pi*y)+.25*np.cos(4*np.pi*z);ramp=.5+.4*y;seam=lambda t:float(abs(t[0]-t[-1]).mean()/abs(np.diff(t,axis=0)).mean());out=[]
 for n,t in (('tile',tile),('ramp',ramp)):
  Image.fromarray((t*255).astype(np.uint8)).save(T/f'{n}.png');run('xvfb-run','-a','krita',T/f'{n}.png','--export','--export-filename',T/f'{n}.kra',env=env);run('xvfb-run','-a','krita',T/f'{n}.kra','--export','--export-filename',T/f'{n}_o.png',env=env);out.append(seam(np.asarray(Image.open(T/f'{n}_o.png').convert('L')).astype(float)))
 return dict(png_export_is_exact_and_jpeg_is_not=(same('b.png'),same('b.jpg'),None),seam_step_after_export_is_like_any_other_step=(out[0]<2,out[1]<2,[round(v,2) for v in out]))
@app('pure-data',['pd'])
def _(T):
 # a tone whose volume is driven by a game value; extreme values arrive in the middle
 def patch(n,safe):
  L=['#N canvas 0 0 400 400 10;','#X obj 10 10 loadbang;','#X obj 10 40 t b b b;',f'#X msg 200 60 open -bytes 2 {T}/{n}.wav \\, start;','#X obj 10 60 del 500;','#X msg 10 90 50;','#X msg 60 90 0.2;','#X obj 10 160 sig~;','#X obj 150 120 osc~ 220;','#X obj 10 200 *~;','#X obj 10 240 '+('clip~ -0.9 0.9;' if safe else '*~ 1;'),'#X obj 10 300 writesf~ 1;','#X obj 10 120 '+('clip 0 1;' if safe else 'f;'),'#X obj 200 160 del 1000;','#X msg 200 190 stop;','#X obj 250 190 del 100;','#X msg 250 220 \\; pd quit;','#X msg 300 60 \\; pd dsp 1;']
  L+=['#X connect %d %d %d %d;'%c for c in ((0,0,1,0),(1,2,2,0),(1,1,5,0),(1,0,3,0),(3,0,4,0),(4,0,11,0),(5,0,11,0),(11,0,6,0),(6,0,8,0),(7,0,8,1),(8,0,9,0),(9,0,10,0),(2,0,10,0),(1,0,12,0),(12,0,13,0),(13,0,10,0),(12,0,14,0),(14,0,15,0),(0,0,16,0))];(T/f'{n}.pd').write_text('\n'.join(L)+'\n')
  # connections count objects from 0, in the order written after the canvas line
  run('pd','-noaudio','-nogui','-r','48000',T/f'{n}.pd');return wav(T/f'{n}.wav')
 (a,r),(b,_)=patch('safe',True),patch('raw',False);clip=lambda x:float((abs(x)>.999).mean());quiet=float(abs(a[:int(.3*r)]).max())
 (c,_)=patch('again',True)
 return dict(extreme_input_stays_below_full_scale=(clip(a)==0,clip(b)==0,[round(clip(a),3),round(clip(b),3)]),same_patch_gives_the_same_file=(bool(np.array_equal(a,c)),bool(np.array_equal(a,b)),round(quiet,2)))
@app('lmms',['lmms'])
def _(T):
 bpm=120;bars=4
 def song(vol=70):
  notes=''.join(f'<note key="{57+k%5}" vol="100" pan="0" len="40" pos="{k*48}"/>' for k in range(bars*4))
  return f'''<?xml version="1.0"?><!DOCTYPE lmms-project><lmms-project version="1.0" creator="LMMS" creatorversion="1.2.2" type="song"><head timesig_numerator="4" timesig_denominator="4" bpm="{bpm}" mastervol="{vol}" masterpitch="0"/><song><trackcontainer type="song" visible="1"><track type="0" name="lead" muted="0" solo="0"><instrumenttrack vol="80" pan="0" fxch="0" pitch="0" basenote="57"><instrument name="tripleoscillator"><tripleoscillator/></instrument></instrumenttrack><pattern type="1" name="lead" pos="0" len="{bars*192}" muted="0" steps="16" frozen="0">{notes}</pattern></track></trackcontainer><fxmixer><fxchannel num="0" name="Master" volume="1" muted="0"/></fxmixer></song></lmms-project>'''
 (T/'a.mmp').write_text(song());env=dict(os.environ,HOME=str(T),QT_QPA_PLATFORM='offscreen');o=[]
 for n,x in (('loop',['-l']),('plain',[])):o.append(run('lmms','--allowroot','render',T/'a.mmp','-o',T/f'{n}.wav','-f','wav','-s','48000',*x,env=env))
 (a,r),(b,_)=wav(T/'loop.wav'),wav(T/'plain.wav');want=bars*4*60/bpm;L=lambda x:len(x)/r
 return dict(loop_render_is_a_whole_number_of_bars=(abs(L(a)-want)<.01,abs(L(b)-want)<.01,[round(L(a),3),round(L(b),3),want]))
@app('mlt',['melt','ffprobe'])
def _(T):
 run('ffmpeg','-v','error','-y','-f','lavfi','-i','testsrc=size=320x180:rate=30','-t','4','-vf',"select='not(eq(mod(n,7),3))'",'-fps_mode','vfr',T/'vfr.mkv');run('melt',T/'vfr.mkv','-profile','atsc_720p_30','-consumer',f'avformat:{T}/cfr.mp4','vcodec=libx264','an=1','r=30',env=dict(os.environ,QT_QPA_PLATFORM='offscreen'))
 def steps(p):t=[float(x['pts_time']) for x in json.loads(run('ffprobe','-v','error','-select_streams','v','-show_entries','packet=pts_time','-of','json',p).stdout)['packets']];d=np.diff(sorted(t));return float(d.max()/d.min())
 a,b=steps(T/'cfr.mp4'),steps(T/'vfr.mkv');play=lambda p:run('ffmpeg','-v','error','-xerror','-i',p,'-f','null','-').returncode==0;(T/'cut.mp4').write_bytes((T/'cfr.mp4').read_bytes()[:20000])
 return dict(export_has_even_frame_times=(a<1.05,b<1.05,[round(a,3),round(b,3)]),export_plays_to_the_end=(play(T/'cfr.mp4'),play(T/'cut.mp4'),None))
@app('ffmpeg',['ffmpeg'])
def _(T):
 a=L/'godot/assets/step_0.wav';c=['ffmpeg','-v','error','-y','-i',a];x=['-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact'];run(*c,*x,T/'1.flac');run(*c,*x,T/'2.flac');run(*c,'-af','volume=0.9',*x,T/'3.flac');return dict(kept_command_repeats_exactly=(sha(T/'1.flac')==sha(T/'2.flac'),sha(T/'1.flac')==sha(T/'3.flac'),None))
@app('gltf',['node'])
def _(T):
 js=T/'v.js';js.write_text("const v=require(process.argv[2]+'/node_modules/gltf-validator');v.validateBytes(new Uint8Array(require('fs').readFileSync(process.argv[3]))).then(r=>console.log(JSON.stringify(r.issues)))");src=L/'godot/assets/character.glb';b=bytearray(src.read_bytes());n=int.from_bytes(b[12:16],'little');j=json.loads(b[20:20+n]);j['accessors'][0]['count']=j['accessors'][0]['count']*50;t=json.dumps(j,separators=(',',':')).encode();t+=b' '*(-len(t)%4);rest=bytes(b[20+n:]);o=bytes(b[:8])+(20+len(t)+len(rest)).to_bytes(4,'little')+len(t).to_bytes(4,'little')+b'JSON'+t+rest;(T/'bad.glb').write_bytes(o)
 e=lambda p:json.loads(run('node',js,NODE.resolve(),p).stdout)['numErrors'];g,w=e(src),e(T/'bad.glb');return dict(official_validator_reports_no_errors=(g==0,w==0,[g,w]))
@app('cmake',['cmake'])
def _(T):
 def make(n,link):
  d=T/n;(d/'lib').mkdir(parents=True);(d/'lib/mathx.h').write_text('int twice(int);');(d/'lib/mathx.c').write_text('#include "mathx.h"\nint twice(int a){return 2*a;}');(d/'main.c').write_text('#include "mathx.h"\nint main(){return twice(2)-4;}')
  (d/'CMakeLists.txt').write_text('cmake_minimum_required(VERSION 3.20)\nproject(g C)\nadd_library(mathx STATIC lib/mathx.c)\ntarget_include_directories(mathx PUBLIC lib)\nadd_executable(game main.c)\n'+('target_link_libraries(game PRIVATE mathx)\n' if link else 'target_include_directories(game PRIVATE lib)\ntarget_link_options(game PRIVATE -L${CMAKE_BINARY_DIR} -lmathx)\n'));(d/'CMakePresets.json').write_text(json.dumps(dict(version=3,configurePresets=[dict(name='dev',generator='Unix Makefiles',binaryDir='${sourceDir}/out',cacheVariables=dict(CMAKE_BUILD_TYPE='Release'))])))
  a=run('cmake','--preset','dev',cwd=d);b=run('cmake','--build','out','--target','game',cwd=d);return d,a.returncode==0 and b.returncode==0
 d,ok=make('good',True);_,bad=make('raw',False);again=run('cmake','--build','out',cwd=d).stdout;(d/'main.c').write_text((d/'main.c').read_text()+'\n');os.utime(d/'main.c',(2e9,2e9));touched=run('cmake','--build','out',cwd=d).stdout;run('cmake','-S','.','-B','byhand',cwd=d);typ=lambda o:'CMAKE_BUILD_TYPE:STRING=Release' in (d/o/'CMakeCache.txt').read_text()
 return dict(targets_build_from_an_empty_folder=(ok,bad,None),nothing_recompiles_without_a_change=('Building' not in again,'Building' not in touched,None),preset_gives_everyone_the_same_settings=(typ('out'),typ('byhand'),None))
@app('git',['git'])
def _(T):
 g=lambda d,*a:run('git','-C',d,'-c','user.name=t','-c','user.email=t@t','-c','init.defaultBranch=main',*a)
 def repo(n,all_files):
  d=T/n;d.mkdir();g(d,'init','-q');(d/'.gitignore').write_text('build/\n');(d/'game.py').write_text('import rules;print(rules.x)');(d/'rules.py').write_text('x=1');(d/'build').mkdir();(d/'build/cache.bin').write_bytes(b'0'*1000);g(d,'add',*(['-A'] if all_files else ['game.py','.gitignore']));g(d,'commit','-qm','x');c=T/(n+'-clone');run('git','clone','-q',d,c);return run(sys.executable,c/'game.py').returncode==0,run(sys.executable,d/'game.py').returncode==0,(c/'build').exists()
 a,b=repo('ok',True),repo('forgot',False);d=T/'force';d.mkdir();g(d,'init','-q');(d/'build').mkdir();(d/'build/cache.bin').write_bytes(b'0');g(d,'add','-A');g(d,'commit','-qm','x');f=run('git','-C',d,'ls-files').stdout
 return dict(fresh_clone_runs=(a[0],b[0],'the forgetful copy still ran on its own machine: %s'%b[1]),generated_folder_is_ignored=(not a[2],'build/' not in f,None))
@app('pytest')
def _(T):
 import xml.etree.ElementTree as ET
 def suite(n,body):
  d=T/n;d.mkdir();(d/'test_x.py').write_text(body);o=[];ids=['test_a','test_b','test_c']
  for p in (ids,ids[::-1]):o.append(run(sys.executable,'-m','pytest','-q','-p','no:cacheprovider',f'--junitxml={d}/r.xml',*[f'test_x.py::{i}' for i in p],cwd=d).returncode==0)
  s=ET.parse(d/'r.xml').getroot().find('testsuite');return all(o),(int(s.get('tests')),int(s.get('failures')))
 a=suite('ok',"import pytest\n@pytest.fixture\ndef bag():return []\ndef test_a(bag):bag.append(1);assert bag==[1]\ndef test_b(bag):assert bag==[]\ndef test_c(tmp_path):(tmp_path/'s').write_text('1');assert (tmp_path/'s').read_text()=='1'\n");b=suite('shared',"bag=[]\ndef test_a():bag.append(1);assert bag==[1]\ndef test_b():assert bag==[1]\ndef test_c():assert True\n")
 return dict(tests_pass_in_any_order=(a[0],b[0],[a[1],b[1]]),report_file_counts_failures=(a[1]==(3,0),b[1]==(3,0),None))
def main():
 import contextlib,io
 R={};F=[];S=[];pick=sys.argv[3:]
 for n,(f,needs) in C.items():
  if pick and n not in pick:continue
  if [x for x in needs if not shutil.which(x)]:S.append(n);continue
  T=pathlib.Path(tempfile.mkdtemp())
  try:o=f(T)
  except ImportError as e:S.append(f'{n}: {e}');continue
  except app_guard.AppBlocked as e:S.append(f'{n}: BLOCKED {e}');continue
  except Exception as e:F.append(f'{n}: {type(e).__name__} {e}');continue
  finally:shutil.rmtree(T,ignore_errors=True)
  R[n]={k:dict(recommended=bool(a),wrong_way=bool(b),numbers=x) for k,(a,b,x) in o.items()};F+=[f'{n}/{k}' for k,(a,b,_) in o.items() if not a or b]
 R['skipped']=S;R['failures']=F;pathlib.Path(sys.argv[1]).write_text(json.dumps(R,indent=1,default=float)+'\n');print('app checks',sum(len(v) for k,v in R.items() if isinstance(v,dict)),'failures',F,'skipped',S);return bool(F)
if __name__=='__main__':raise SystemExit(main())
