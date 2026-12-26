extends SceneTree
# Reports what Godot made of the shooter pack. Usage: godot --headless --path PROJECT -s fps_slice_runtime.gd -- OUT.json
func _init():run.call_deferred()
func run():
	var out := {}
	for f in ["SK_Rifle_Carbine", "SK_FragGrenade", "SK_TacticalTruck"]:
		for k in ["plain", "ready"]:
			var ps = load("res://%s/%s.glb" % [k, f]);var r := {};out[k + "/" + f] = r
			if ps == null:r["error"] = "not imported";continue
			var s: Node3D = ps.instantiate();root.add_child(s);await process_frame
			var sk: Skeleton3D = s.find_children("*", "Skeleton3D", true, false)[0];var ap: AnimationPlayer = s.find_children("*", "AnimationPlayer", true, false)[0]
			var bones := [];for b in sk.get_bone_count():bones.append(sk.get_bone_name(b))
			r["bones"] = bones;r["drawn_near"] = [];r["drawn_far"] = [];r["drawn_ucx"] = 0;r["shapes"] = 0;r["sockets"] = {};r["clips"] = {}
			for m in s.find_children("*", "MeshInstance3D", true, false):
				if String(m.name).begins_with("UCX_"):r["drawn_ucx"] += 1
				else:
					for q in [["drawn_near", 1.], ["drawn_far", 9999.]]:
						if m.visibility_range_begin <= q[1] and (m.visibility_range_end == 0. or q[1] < m.visibility_range_end):r[q[0]].append(String(m.name))
			for c in s.find_children("*", "CollisionShape3D", true, false):r["shapes"] += int(c.shape is ConvexPolygonShape3D and c.shape.points.size() >= 4)
			for c in s.find_children("socket_*", "Node3D", true, false):
				var t: Transform3D = c.global_transform;r["sockets"][String(c.name)] = [t.origin.x, t.origin.y, t.origin.z, t.basis.z.x, t.basis.z.y, t.basis.z.z]
			for a in ap.get_animation_list():
				var A := ap.get_animation(a);var d := {"length": A.length, "loops": A.loop_mode != Animation.LOOP_NONE, "moved": {}};ap.play(a);ap.pause()
				var first := [];var move := [];ap.seek(0., true)
				for b in sk.get_bone_count():first.append(sk.get_bone_global_pose(b));move.append(0.)
				for i in 121:
					ap.seek(A.length * i / 120., true)
					for b in sk.get_bone_count():
						var p := sk.get_bone_global_pose(b);move[b] = maxf(move[b], p.origin.distance_to(first[b].origin) + (p.basis.x - first[b].basis.x).length() + (p.basis.y - first[b].basis.y).length())
				var gap := 0.
				ap.seek(A.length, true)
				for b in sk.get_bone_count():
					var p := sk.get_bone_global_pose(b);gap = maxf(gap, p.origin.distance_to(first[b].origin) + (p.basis.y - first[b].basis.y).length());d["moved"][bones[b]] = snappedf(move[b], .0001)
				d["gap"] = snappedf(gap, .0001);r["clips"][String(a)] = d
			s.free()
	var e = load("res://SFX_Truck_Engine_Idle_Loop.ogg");out["engine_ogg_seconds"] = e.get_length() if e else 0.
	FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE).store_string(JSON.stringify(out));quit()
