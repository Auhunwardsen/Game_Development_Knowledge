"""Small cross-tool smoke check. Original nonfunctional utility prop; audio fixture is nonmusical transient noise. Requires installed Blender, Godot and ffprobe. No engine training."""
import argparse, json, os, pathlib, random, re, shutil, struct, subprocess, sys, wave
GUARD=next((p/'exams' for p in pathlib.Path(__file__).resolve().parents if (p/'exams/app_guard.py').is_file()),None) # the shared start rules, when the whole repository is here
if GUARD:sys.path.insert(0,str(GUARD));import app_guard
BLENDER_SCRIPT='''import bpy, pathlib, sys
print('Blender',bpy.app.version_string)
p=pathlib.Path(sys.argv[sys.argv.index("--")+1])
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for name,loc,scale,color in [("UtilityCase",(0,0,.3),(.55,.35,.3),(.16,.32,.4,1)),("Lid",(0,0,.64),(.56,.36,.04),(.44,.48,.51,1)),("Handle",(0,0,.74),(.21,.06,.06),(.11,.12,.14,1))]:
 bpy.ops.mesh.primitive_cube_add(size=2,location=loc)
 o=bpy.context.object;o.name=name;o.scale=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 m=bpy.data.materials.new(name+"Mat");m.diffuse_color=color;o.data.materials.append(m)
 mod=o.modifiers.new("EdgeRound","BEVEL");mod.width=.015;mod.segments=2
 bpy.ops.object.modifier_apply(modifier=mod.name)
bpy.ops.wm.save_as_mainfile(filepath=str(p/"utility_case.blend"))
bpy.ops.export_scene.gltf(filepath=str(p/"utility_case.glb"),export_format="GLB")
bpy.ops.export_scene.fbx(filepath=str(p/"utility_case.fbx"))
'''
GODOT_SCRIPT='''extends SceneTree
func _initialize():
    var document = GLTFDocument.new()
    var state = GLTFState.new()
    var err = document.append_from_file("res://utility_case.glb", state)
    if err != OK:
        printerr("GLB parse failed: ", err)
        quit(1)
        return
    var node = document.generate_scene(state)
    if node == null:
        printerr("No generated scene")
        quit(2)
        return
    var count = node.find_children("*", "MeshInstance3D", true, false).size()
    print("MESH_COUNT=", count)
    node.free()
    quit(0 if count >= 3 else 3)
'''
def main():
 p=argparse.ArgumentParser();p.add_argument('output',type=pathlib.Path);a=p.parse_args();d=a.output.resolve();d.mkdir(parents=True,exist_ok=True)
 missing=[x for x in ['blender','godot','ffprobe','ffmpeg'] if not shutil.which(x)]
 if missing:raise SystemExit('Unavailable tools: '+', '.join(missing))
 def run(cmd,log):
  if GUARD and app_guard.app_of(cmd[0]):c,o=app_guard.run([shutil.which(cmd[0]),*cmd[1:]],timeout=120);(d/log).write_text(o);return subprocess.CompletedProcess(cmd,c,o)
  r=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',timeout=120);(d/log).write_text(r.stdout,encoding='utf-8');return r
 (d/'make_prop.py').write_text(BLENDER_SCRIPT)
 b=run(['blender','-b','--factory-startup','--python',str(d/'make_prop.py'),'--',str(d)],'blender.log')
 assert b.returncode==0 and all((d/f).stat().st_size>0 for f in ['utility_case.blend','utility_case.glb','utility_case.fbx'])
 (d/'project.godot').write_text('[application]\nconfig/name="Toolchain Smoke"\n[rendering]\nrenderer/rendering_method="gl_compatibility"\n')
 (d/'check.gd').write_text(GODOT_SCRIPT)
 g=run(['godot','--headless','--path',str(d),'--script','check.gd'],'godot.log')
 assert g.returncode==0 and 'MESH_COUNT=3' in g.stdout, g.stdout
 rng=random.Random(73);n=4800
 with wave.open(str(d/'test_transient.wav'),'wb') as w:
  w.setparams((1,2,48000,0,'NONE','not compressed'));w.writeframes(b''.join(struct.pack('<h',int(9000*rng.uniform(-1,1)*(1-i/n)**4)) for i in range(n)))
 f=run(['ffmpeg','-hide_banner','-y','-i',str(d/'test_transient.wav'),'-ar','44100',str(d/'test_transient_44100.wav')],'ffmpeg.log');assert f.returncode==0
 q=run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(d/'test_transient_44100.wav')],'ffprobe.json');j=json.loads(q.stdout);assert q.returncode==0 and j['streams'][0]['sample_rate']=='44100' and abs(float(j['format']['duration'])-.1)<.01
 said=lambda t,w:next((l.strip() for l in t.splitlines() if l.strip().startswith(w)),'not printed') # read from the runs above; no program is started again for its version
 versions=dict(blender=said(b.stdout,'Blender '),godot=said(g.stdout,'Godot Engine'),ffmpeg=said(f.stdout,'ffmpeg version'))
 (d/'report.json').write_text(json.dumps({'status':'passed','versions':versions,'checks':['original Blender static prop exported nonempty BLEND/GLB/FBX','Godot GLTFDocument parsed and instantiated three mesh nodes','FFmpeg resampled nonmusical test transient; ffprobe confirmed sample rate and duration'],'limitations':['No visual rendering or full imported scene interaction tested','Unity, FL Studio, ElevenLabs, Unreal not executed','No external model trained or retrained','Audio fixture only, no music']},indent=2))
 print((d/'report.json').read_text())
if __name__=='__main__':main()
