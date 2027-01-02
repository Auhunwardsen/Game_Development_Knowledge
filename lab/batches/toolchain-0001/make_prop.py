import bpy, pathlib, sys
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
