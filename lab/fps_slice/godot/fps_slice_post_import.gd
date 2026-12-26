@tool
extends EditorScenePostImport
# Set this under Import > Import Script for each .glb of the shooter pack. It does what Godot does not do by itself:
#  * UCX_ meshes become hidden convex collision shapes (Godot would draw them)
#  * _LOD0/_LOD1/_LOD2 are shown one at a time by distance (Godot would draw all three on top of each other)
#  * clips get their own names back: Godot cuts a last "_Loop" or "_Cycle" off, so Rifle_Fire_Cycle arrives as Rifle_Fire
#  * only clips named *_Loop repeat (Godot also loops every clip whose name ended in "cycle")
# Collision goes under one StaticBody3D called "Collision". For a thrown grenade or a driven truck, move its shapes under your RigidBody3D or VehicleBody3D.
const NEAR := 15.0 # meters where LOD1 takes over from LOD0, for a 1 m object; larger objects switch further away
const FAR := 45.0
func _post_import(scene: Node) -> Object:
	var body := StaticBody3D.new();body.name = "Collision"
	for m in scene.find_children("*", "MeshInstance3D", true, false):
		var n := String(m.name)
		if n.begins_with("UCX_"):
			var c := CollisionShape3D.new();c.name = n;c.shape = m.mesh.create_convex_shape(true, false);c.transform = _place(m, scene);body.add_child(c)
			m.get_parent().remove_child(m);m.free()
		elif n.contains("_LOD"):
			var size := maxf(1.0, m.mesh.get_aabb().get_longest_axis_size());var lod := n.right(1).to_int()
			m.visibility_range_begin = [0.0, NEAR, FAR][lod] * size;m.visibility_range_end = [NEAR, FAR, 0.0][lod] * size
	if body.get_child_count() > 0:
		scene.add_child(body);body.owner = scene
		for c in body.get_children():c.owner = scene
	else:body.free()
	for p in scene.find_children("*", "AnimationPlayer", true, false):
		for o in _clip_names(get_source_file()):
			var cut := RegEx.create_from_string("(?i)[-_ ]?(loop|cycle)$").sub(o, "")
			if not p.has_animation(o) and p.has_animation(cut):p.get_animation_library("").rename_animation(cut, o)
		for k in p.get_animation_list():p.get_animation(k).loop_mode = Animation.LOOP_LINEAR if String(k).ends_with("_Loop") else Animation.LOOP_NONE
	return scene
func _place(n: Node3D, top: Node) -> Transform3D:
	var t := Transform3D.IDENTITY
	var x: Node = n
	while x != null and x != top:
		if x is Node3D:t = x.transform * t
		x = x.get_parent()
	return t
func _clip_names(path: String) -> Array:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null or f.get_buffer(4).get_string_from_ascii() != "glTF":return []
	f.seek(12);var n := f.get_32();f.seek(20)
	var j = JSON.parse_string(f.get_buffer(n).get_string_from_utf8())
	return j.get("animations", []).map(func(a):return a.get("name", "")) if j is Dictionary else []
