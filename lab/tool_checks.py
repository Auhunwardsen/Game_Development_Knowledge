"""Checks of the content tools themselves: FFmpeg conversion and Blender export. Run with the Blender (bpy) Python. Usage: tool_checks.py OUT.json"""
import hashlib,json,pathlib,subprocess,sys,tempfile,wave
import bpy,bmesh
L=pathlib.Path(__file__).resolve().parent;T=pathlib.Path(tempfile.mkdtemp());R={};F=[]
def check(ok,name):
 if not ok:F.append(name)
def run(*a):return subprocess.run(a,capture_output=True,text=True)
def pcm(p):
 with wave.open(str(p)) as w:return w.getframerate(),w.getnchannels(),hashlib.sha256(w.readframes(w.getnframes())).hexdigest()
# FFmpeg: lossless round trip, probe values, broken file refused
a=L/'godot/assets/step_0.wav';run('ffmpeg','-v','error','-y','-i',str(a),str(T/'a.flac'));run('ffmpeg','-v','error','-y','-i',str(T/'a.flac'),'-c:a','pcm_s16le',str(T/'b.wav'));run('ffmpeg','-v','error','-y','-i',str(a),'-c:a','libvorbis',str(T/'a.ogg'));run('ffmpeg','-v','error','-y','-i',str(T/'a.ogg'),'-c:a','pcm_s16le',str(T/'c.wav'))
p=json.loads(run('ffprobe','-v','error','-show_streams','-of','json',str(T/'a.flac')).stdout)['streams'][0];(T/'bad.wav').write_bytes(a.read_bytes()[20:200]);bad=run('ffmpeg','-v','error','-i',str(T/'bad.wav'),'-f','null','-').returncode
R['ffmpeg']=dict(flac_round_trip_identical=pcm(a)==pcm(T/'b.wav'),vorbis_round_trip_identical=pcm(a)==pcm(T/'c.wav'),rate=int(p['sample_rate']),channels=p['channels'],broken_file_refused=bad!=0);f=R['ffmpeg'];check(f['flac_round_trip_identical'] and not f['vorbis_round_trip_identical'],'flac is lossless, vorbis is not');check((f['rate'],f['channels'])==pcm(a)[:2],'ffprobe agrees with the file');check(f['broken_file_refused'],'broken audio refused')
# Blender: an export gate, a glTF round trip and a repeatable export
def reset():bpy.ops.wm.read_factory_settings(use_empty=True)
def make(scale=(1,1,1),hole=False,uv=True):
 me=bpy.data.meshes.new('crate');b=bmesh.new();bmesh.ops.create_cube(b,size=1)
 for v in b.verts:v.co.x*=1;v.co.y*=2;v.co.z*=3
 if hole:b.faces.ensure_lookup_table();b.faces.remove(b.faces[0])
 if uv:
  u=b.loops.layers.uv.new('UVMap')
  for q in b.faces:
   for l,c in zip(q.loops,((0,0),(1,0),(1,1),(0,1))):l[u].uv=c
 b.to_mesh(me);b.free();o=bpy.data.objects.new('SM_crate',me);o.scale=scale;bpy.context.collection.objects.link(o);bpy.context.view_layer.update();return o
def gate(o):
 b=bmesh.new();b.from_mesh(o.data);e=[]
 if any(abs(s-1)>1e-5 for s in o.scale):e.append('scale not applied')
 if any(len(x.link_faces)!=2 for x in b.edges):e.append('open or shared edge')
 if not o.data.uv_layers:e.append('no UVs')
 b.free();return e
reset();R['export_gate']=dict(good=gate(make()),scaled=gate(make(scale=(2,1,1))),open_mesh=gate(make(hole=True)),no_uv=gate(make(uv=False)));g=R['export_gate'];check(g['good']==[] and all(len(g[k])==1 for k in ('scaled','open_mesh','no_uv')),'export gate catches each fault once')
def export(n):
 reset();make();bpy.ops.export_scene.gltf(filepath=str(T/n),export_format='GLB');return hashlib.sha256((T/n).read_bytes()).hexdigest()
same=export('a.glb')==export('b.glb');b=(T/'a.glb').read_bytes();j=json.loads(b[20:20+int.from_bytes(b[12:16],'little')]);acc=j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['POSITION']];size=[round(h-l,4) for l,h in zip(acc['min'],acc['max'])]
reset();bpy.ops.import_scene.gltf(filepath=str(T/'a.glb'));o=[x for x in bpy.data.objects if x.type=='MESH'][0]
R['gltf']=dict(same_bytes_twice=same,size_in_file_xyz=size,name_after_round_trip=o.name,size_after_round_trip_xyz=[round(x,4) for x in o.dimensions],blender=bpy.app.version_string);check(same,'export repeats exactly');check(size==[1,3,2],'glTF file is Y up in meters');check(o.name=='SM_crate' and R['gltf']['size_after_round_trip_xyz']==[1,2,3],'round trip keeps name and size')
R['failures']=F;pathlib.Path(sys.argv[1]).write_text(json.dumps(R,indent=1)+'\n');print('tool check failures',F);raise SystemExit(bool(F))
