extends SceneTree
## Headless engine checks. Run: godot --headless --path . --fixed-fps 60 -s lab.gd -- OUT.json
var R := {}
var fails: Array[String] = []
func check(ok: bool, name: String) -> void:
	if not ok: fails.append(name)
func _initialize() -> void:
	seed(7); run.call_deferred()
func run() -> void:
	R.engine = Engine.get_version_info().string
	R.physics_engine = ProjectSettings.get_setting("physics/3d/physics_engine")
	for t: String in ["tunneling", "jump", "rover", "stacking", "character", "materials", "navigation", "camera", "network", "saves", "inventory", "quests", "procgen", "ui", "audio", "pooling", "predictor", "gated", "debris", "dialog", "performance"]:
		var t0 := Time.get_ticks_msec()
		R[t] = await call("t_" + t)
		print(t, " ", Time.get_ticks_msec() - t0, "ms ", JSON.stringify(R[t]))
	R.failures = fails
	var a := OS.get_cmdline_user_args()
	if a.size(): FileAccess.open(a[0], FileAccess.WRITE).store_string(JSON.stringify(R, " ", false) + "\n")
	print("FAILURES ", fails); quit(1 if fails.size() else 0)
func steps(n: int) -> void:
	for i in n: await physics_frame
func room() -> Node3D:
	var w := SubViewport.new(); w.own_world_3d = true; root.add_child(w); var n := Node3D.new(); w.add_child(n); return n
func body(parent: Node, b: PhysicsBody3D, shape: Shape3D, at := Vector3.ZERO) -> PhysicsBody3D:
	var c := CollisionShape3D.new(); c.shape = shape; b.add_child(c); b.position = at; parent.add_child(b); return b
func box(x: float, y: float, z: float) -> BoxShape3D:
	var s := BoxShape3D.new(); s.size = Vector3(x, y, z); return s

func t_tunneling() -> Dictionary:
	var out := {}
	for rate: int in [60, 240]:
		Engine.physics_ticks_per_second = rate
		for speed: float in [10.0, 30.0, 100.0]:
			for ccd: bool in [false, true]:
				var w := room(); body(w, StaticBody3D.new(), box(.1, 4, 200)); var balls: Array[RigidBody3D] = []
				for i in 60:
					var b := RigidBody3D.new(); var s := SphereShape3D.new(); s.radius = .1; b.gravity_scale = 0; b.linear_damp_mode = RigidBody3D.DAMP_MODE_REPLACE; b.linear_damp = 0; b.continuous_cd = ccd; b.linear_velocity = Vector3(speed, 0, 0)
					body(w, b, s, Vector3(-3.0 - randf() * speed / rate, 0, i - 30)); balls.append(b)
				await steps(int(8.0 / speed * rate) + 4)
				var miss := 0
				for b in balls: miss += int(b.position.x > .5)
				out["%dhz_%dmps_%s" % [rate, int(speed), "ccd" if ccd else "discrete"]] = snappedf(miss / 60.0, .001); w.get_parent().free()
	Engine.physics_ticks_per_second = 60
	check(out["60hz_100mps_ccd"] == 0.0, "ccd stops linear tunneling"); check(out["60hz_100mps_discrete"] > .5, "discrete tunneling reproduced"); return out

func t_jump() -> Dictionary:
	var out := {"exact_apex_m": snappedf(25.0 / 19.6, .0001)}
	for rate: int in [30, 60, 120]:
		Engine.physics_ticks_per_second = rate
		for mode: String in ["naive", "midpoint"]:
			var w := room(); var c := CharacterBody3D.new(); c.motion_mode = CharacterBody3D.MOTION_MODE_FLOATING; body(w, c, box(.5, 1, .5)); await steps(2)
			var v := 5.0; var top := 0.0; var dt := 1.0 / rate
			for i in rate:
				await physics_frame
				var nv := v - 9.8 * dt
				c.velocity = Vector3.UP * (nv if mode == "naive" else (v + nv) * .5); c.move_and_slide(); v = nv; top = maxf(top, c.position.y)
			out["%s_%dhz" % [mode, rate]] = snappedf(top, .0001); w.get_parent().free()
	Engine.physics_ticks_per_second = 60
	check(absf(out.midpoint_30hz - out.midpoint_120hz) < .01, "midpoint jump is tick-rate independent"); return out

func make_rover(w: Node3D, at: Vector3) -> RigidBody3D:
	var r := RigidBody3D.new(); r.set_script(load("res://rover.gd")); r.mass = 800; r.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; r.center_of_mass = Vector3(0, -.2, 0); body(w, r, box(1.5, .5, 2.6), at); return r
func t_rover() -> Dictionary:
	var out := {}
	for cfg: Array in [[60, 1.6, .5], [120, 1.6, .5], [60, 9.0, .5], [60, 14.0, .7], [240, 14.0, .7]]:
		Engine.physics_ticks_per_second = cfg[0]
		var w := room(); body(w, StaticBody3D.new(), box(60, 1, 60), Vector3(0, -.5, 0)); var r := make_rover(w, Vector3(0, 1.3, 0)); r.frequency = cfg[1]; r.damping_ratio = cfg[2]
		await steps(cfg[0] * 4)
		var lo := 1e9; var hi := -1e9
		for i in cfg[0]: await physics_frame; lo = minf(lo, r.position.y); hi = maxf(hi, r.position.y)
		var want: float = .1 + .5 + .36 - 9.8 / pow(TAU * cfg[1], 2)
		out["%dhz_f%.1f_z%.1f" % cfg] = {"ride_height_m": snappedf((lo + hi) / 2, .0001), "analytic_m": snappedf(want, .0001), "jitter_m": snappedf(hi - lo, .00001)}; w.get_parent().free()
	Engine.physics_ticks_per_second = 60
	check(absf(out["60hz_f1.6_z0.5"].ride_height_m - out["60hz_f1.6_z0.5"].analytic_m) < .01, "rover ride height matches analytic")
	check(absf(out["60hz_f1.6_z0.5"].ride_height_m - out["120hz_f1.6_z0.5"].ride_height_m) < .005, "rover tick-rate independent at rest")
	var ws := room(); body(ws, StaticBody3D.new(), box(60, 1, 60), Vector3(0, -.5, 0)).rotation.x = deg_to_rad(15)
	var p := make_rover(ws, Vector3(0, 1.6, 0)); p.rotation.x = deg_to_rad(15); await steps(180); var a := p.position; await steps(300)
	out.parked_15deg_creep_m_in_5s = snappedf(a.distance_to(p.position), .0001); check(out.parked_15deg_creep_m_in_5s < .05, "rover parks on slope"); ws.get_parent().free()
	var wt := room(); var ter: Node3D = load("res://assets/terrain.glb").instantiate(); wt.add_child(ter); var d := make_rover(wt, Vector3(0, 1.4, 0)); d.brake = false; d.drive = 3.0; await steps(20)
	var air := 0; var low := 1e9; var upmin := 1.0; var n := 0
	while n < 600 and Vector2(d.position.x, d.position.z).length() < 21: await physics_frame; n += 1; air += int(d.grounded == 0); upmin = minf(upmin, d.global_basis.y.y); low = minf(low, d.position.y)
	out.terrain_drive = {"distance_m": snappedf(Vector2(d.position.x, d.position.z).length(), .01), "seconds": snappedf(n / 60.0, .01), "airborne_share": snappedf(float(air) / n, .001), "min_up": snappedf(upmin, .001), "lowest_y": snappedf(low, .01)}
	check(d.position.y > -5 and upmin > .3 and out.terrain_drive.distance_m > 10, "rover crosses imported terrain"); wt.get_parent().free(); return out

func t_stacking() -> Dictionary:
	var out := {}
	for rate: int in [60, 240]:
		Engine.physics_ticks_per_second = rate
		for ratio: float in [1.0, 5.0, 10.0, 20.0, 50.0, 100.0]:
			var w := room(); body(w, StaticBody3D.new(), box(20, 1, 20), Vector3(0, -.5, 0)); var bs: Array[RigidBody3D] = []
			for i in 8:
				var b := RigidBody3D.new(); b.mass = ratio if i == 7 else 1.0; body(w, b, box(1, 1, 1), Vector3(0, .5 + i, 0)); bs.append(b)
			await steps(10 * rate); var drift := 0.0; var sink := 0.0
			for i in 8: drift = maxf(drift, Vector2(bs[i].position.x, bs[i].position.z).length()); sink = maxf(sink, .5 + i - bs[i].position.y)
			out["%dhz_top_mass_x%d" % [rate, int(ratio)]] = {"stands": sink < .5, "max_drift_m": snappedf(drift, .0001), "max_sink_m": snappedf(sink, .0001)}; w.get_parent().free()
	Engine.physics_ticks_per_second = 60
	check(out["60hz_top_mass_x1"].stands, "equal-mass stack stands"); return out

func t_character() -> Dictionary:
	var w := room(); var c: Node3D = load("res://assets/character.glb").instantiate(); w.add_child(c)
	var sk: Skeleton3D = c.find_children("*", "Skeleton3D", true, false)[0]; var ap: AnimationPlayer = c.find_children("*", "AnimationPlayer", true, false)[0]
	var names := ap.get_animation_list(); var walk: String = ""
	for n in names: if n.begins_with("walk"): walk = n
	var an := ap.get_animation(walk); var out := {"bones": sk.get_bone_count(), "animations": Array(names), "walk_loops": an.loop_mode == Animation.LOOP_LINEAR, "walk_length_s": snappedf(an.length, .0001)}
	var pose := func(t: float) -> Array:
		ap.play(walk); ap.seek(t, true); var o := []
		for i in sk.get_bone_count(): o.append(sk.global_transform * sk.get_bone_global_pose(i))
		return o
	var a: Array = pose.call(0.0); var b: Array = pose.call(an.length - 1e-5); var seam := 0.0
	for i in a.size(): seam = maxf(seam, a[i].origin.distance_to(b[i].origin))
	var slide := 0.0; var lift := 0.0; var len_err := 0.0
	var thigh := sk.find_bone("thigh.L"); if thigh < 0: thigh = sk.find_bone("thigh_L")
	var foot := sk.find_bone("foot.L"); if foot < 0: foot = sk.find_bone("foot_L")
	var ref: Array = pose.call(0.0); var z0: float = ref[foot].origin.z; var y0: float = ref[foot].origin.y; var l0: float = ref[thigh].origin.distance_to(ref[foot - 1].origin)
	for i in 58:
		var t := i / 100.0; var p: Array = pose.call(t)
		slide = maxf(slide, absf(p[foot].origin.z + 1.2 * t - z0)); lift = maxf(lift, absf(p[foot].origin.y - y0)); len_err = maxf(len_err, absf(p[thigh].origin.distance_to(p[foot - 1].origin) - l0))
	out.merge({"loop_seam_m": snappedf(seam, .0001), "stance_foot_slide_m": snappedf(slide, .0001), "stance_foot_lift_m": snappedf(lift, .0001), "bone_length_error_m": snappedf(len_err, .00001)})
	check(out.bones == 14, "character has 14 bones"); check(out.walk_loops, "loop suffix imported"); check(seam < .002, "walk loop seam"); check(slide < .01, "planted foot does not slide at authored speed"); w.get_parent().free(); return out

func t_materials() -> Dictionary:
	var r: Node3D = load("res://assets/rover.glb").instantiate(); var mi: MeshInstance3D = r.find_child("Body"); var m: BaseMaterial3D = mi.mesh.surface_get_material(0)
	var img := m.normal_texture.get_image(); if img.is_compressed(): img.decompress()
	var c := img.get_pixel(10, 10); var a := mi.mesh.surface_get_arrays(0)
	var out := {"normal_enabled": m.normal_enabled, "normal_mean_blue_ok": c.b > .6, "roughness_channel": m.roughness_texture_channel, "metallic_channel": m.metallic_texture_channel, "has_tangents": a[Mesh.ARRAY_TANGENT] != null, "body_triangles": a[Mesh.ARRAY_INDEX].size() / 3.0, "seat_socket": str(r.find_child("Socket_Seat").position), "size_m": str(mi.mesh.get_aabb().size.snappedf(.01))}
	check(out.normal_enabled and out.has_tangents, "normal map and tangents survive import"); check(m.roughness_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_GREEN and m.metallic_texture_channel == BaseMaterial3D.TEXTURE_CHANNEL_BLUE, "glTF roughness=G metallic=B"); r.free(); return out

func t_navigation() -> Dictionary:
	var out := {}; var map := NavigationServer3D.map_create(); NavigationServer3D.map_set_active(map, true); NavigationServer3D.map_set_use_async_iterations(map, false); NavigationServer3D.map_set_cell_size(map, .25); NavigationServer3D.map_set_cell_height(map, .25)
	var bake := func(gap_blocked: bool, cell: float, sealed: bool) -> NavigationMesh:
		var g := NavigationMeshSourceGeometryData3D.new(); g.add_faces(PackedVector3Array([Vector3(-10, 0, 10), Vector3(-10, 0, -10), Vector3(10, 0, -10), Vector3(-10, 0, 10), Vector3(10, 0, -10), Vector3(10, 0, 10)]), Transform3D())
		var walls := [[-10.0, -7.0], [-5.0, 7.0]] if not gap_blocked else [[-10.0, 7.0]]
		if sealed: walls = [[-10.0, 10.0]]
		for s: Array in walls:
			var b := BoxMesh.new(); b.size = Vector3(s[1] - s[0], 3, .5); g.add_faces(b.get_faces(), Transform3D(Basis(), Vector3((s[0] + s[1]) / 2, 1.5, 0)))
		var nm := NavigationMesh.new(); nm.cell_size = cell; nm.cell_height = cell; nm.agent_radius = .5; nm.agent_height = 1.75; nm.agent_max_climb = .25; NavigationServer3D.bake_from_source_geometry_data(nm, g); return nm
	var region := NavigationServer3D.region_create(); NavigationServer3D.region_set_use_async_iterations(region, false); NavigationServer3D.region_set_map(region, map); var from := Vector3(-6, 0, -6); var to := Vector3(-6, 0, 6)
	for s: Array in [["open", false, false], ["short_route_blocked", true, false], ["sealed", false, true]]:
		NavigationServer3D.region_set_navigation_mesh(region, bake.call(s[1], .25, s[2])); var it := NavigationServer3D.map_get_iteration_id(map); var waited := 0
		while waited < 300 and NavigationServer3D.map_get_iteration_id(map) == it: await physics_frame; OS.delay_msec(1); waited += 1
		var p := NavigationServer3D.map_get_path(map, from, to, true); var l := 0.0
		if p.is_empty(): check(false, "navigation path exists"); continue
		for i in range(1, p.size()): l += p[i].distance_to(p[i - 1])
		out[s[0]] = {"length_m": snappedf(l, .01), "frames_until_map_updated": waited, "end_gap_m": snappedf(Vector2(p[-1].x - to.x, p[-1].z - to.z).length(), .01)}
	for cell: float in [.25, .1, .05]:
		var t := Time.get_ticks_usec(); bake.call(false, cell, false); out["bake_ms_cell_%.2f" % cell] = snappedf((Time.get_ticks_usec() - t) / 1000.0, .1)
	if out.size() == 6: check(out.open.length_m < 13 and out.short_route_blocked.length_m > 20 and out.short_route_blocked.end_gap_m < .3, "path reroutes after rebake")
	if out.size() == 6: check(out.sealed.end_gap_m > 4, "sealed target returns partial path, not empty")
	NavigationServer3D.free_rid(region); NavigationServer3D.free_rid(map); return out

func t_camera() -> Dictionary:
	var w := room(); body(w, StaticBody3D.new(), box(6, 6, .2), Vector3(0, 0, 2)); var p := CharacterBody3D.new(); body(w, p, box(.5, 1.8, .5)); var arm := SpringArm3D.new(); arm.spring_length = 4; arm.margin = .1; var s := SphereShape3D.new(); s.radius = .2; arm.shape = s; p.add_child(arm); arm.add_excluded_object(p.get_rid()); await steps(3)
	var hit := arm.get_hit_length(); p.position.x = 20; await steps(3); var out := {"blocked_length_m": snappedf(hit, .01), "clear_length_m": snappedf(arm.get_hit_length(), .01)}
	check(hit < 1.95 and out.clear_length_m > 3.8, "camera pulls in before wall"); w.get_parent().free(); return out

func peer(name: String) -> Node:
	var b := Node.new(); b.name = name; root.add_child(b); var d := Node.new(); d.name = "Door"; d.set_script(load("res://net_door.gd")); b.add_child(d); var api := SceneMultiplayer.new(); set_multiplayer(api, b.get_path()); return d
func t_network() -> Dictionary:
	var s := peer("Server"); var a := peer("A"); var b := peer("B"); var e := ENetMultiplayerPeer.new(); check(e.create_server(28571, 4) == OK, "server starts"); s.multiplayer.multiplayer_peer = e
	for c: Node in [a, b]: var q := ENetMultiplayerPeer.new(); q.create_client("127.0.0.1", 28571); c.multiplayer.multiplayer_peer = q
	var up := func(c: Node) -> bool: return c.multiplayer.multiplayer_peer.get_connection_status() == MultiplayerPeer.CONNECTION_CONNECTED
	var n := 0
	while n < 600 and not (up.call(a) and up.call(b)): n += 1; OS.delay_msec(2); await process_frame
	for i in 5:
		for c: Node in [a, b]: c.request_take.rpc_id(1, 1); c.request_take.rpc_id(1, 2)
	for i in 60: OS.delay_msec(2); await process_frame
	var out := {"requests_sent": 20, "commits": s.commits, "converged": s.reward_owner == a.reward_owner and a.reward_owner == b.reward_owner and s.reward_owner != 0}
	b.multiplayer.multiplayer_peer.close(); b.reward_owner = 0; b.revision = 0; b.open = false; await process_frame
	var q2 := ENetMultiplayerPeer.new(); q2.create_client("127.0.0.1", 28571); b.multiplayer.multiplayer_peer = q2; n = 0
	while n < 600 and not up.call(b): n += 1; OS.delay_msec(2); await process_frame
	b.request_snapshot.rpc_id(1)
	for i in 60: OS.delay_msec(2); await process_frame
	out.reconnect_restored = b.open and b.reward_owner == s.reward_owner; out.old_peer_id_still_owner_after_reconnect = s.reward_owner == b.multiplayer.get_unique_id()
	check(out.commits == 1 and out.converged, "one commit under contention"); check(out.reconnect_restored, "reconnect restores state")
	for c: Node in [a, b, s]: c.multiplayer.multiplayer_peer.close(); set_multiplayer(null, c.get_parent().get_path()); c.get_parent().queue_free()
	return out

func save_atomic(path: String, d: Dictionary) -> void:
	var text := JSON.stringify(d); var f := FileAccess.open(path + ".tmp", FileAccess.WRITE); f.store_string(JSON.stringify({"sum": text.sha256_text(), "data": text})); f.close()
	if FileAccess.file_exists(path): DirAccess.rename_absolute(path, path + ".bak")
	DirAccess.rename_absolute(path + ".tmp", path)
func load_safe(path: String) -> Dictionary:
	for p: String in [path, path + ".bak"]:
		if not FileAccess.file_exists(p): continue
		var j := JSON.new(); if j.parse(FileAccess.get_file_as_string(p)) != OK: continue
		var o: Variant = j.data
		if o is Dictionary and o.has("data") and str(o.data).sha256_text() == o.sum:
			var d: Dictionary = JSON.parse_string(o.data)
			if int(d.version) == 1: d.version = 2; d.inventory = {"parts": d.parts}; d.erase("parts")
			return d
	return {}
func t_saves() -> Dictionary:
	var p := OS.get_user_data_dir() + "/lab_save.json"; for x: String in ["", ".bak", ".tmp"]: DirAccess.remove_absolute(p + x)
	save_atomic(p, {"version": 1, "parts": 3}); var mig := load_safe(p); save_atomic(p, {"version": 2, "inventory": {"parts": 5}}); var f := FileAccess.open(p, FileAccess.WRITE); f.store_string("{\"sum\":\"x\",\"da"); f.close(); var rec := load_safe(p)
	var big := 9007199254740993; var js: Variant = JSON.parse_string(JSON.stringify({"id": big, "n": 3}))
	var out := {"migrated": mig.inventory.parts == 3, "recovered_after_truncation": rec.get("version", 0) == 2, "json_int_becomes_float": typeof(js.n) == TYPE_FLOAT, "json_64bit_id_preserved": int(js.id) == big, "var_to_bytes_id_preserved": bytes_to_var(var_to_bytes({"id": big})).id == big}
	check(out.migrated and out.recovered_after_truncation, "save migration and recovery"); return out

func t_inventory() -> Dictionary:
	var bags := [{"ore": 50, "part": 0}, {"ore": 50, "part": 0}]; var done := {}; var rng := RandomNumberGenerator.new(); rng.seed = 11; var applied := 0; var rejected := 0; var dup := 0
	for i in 20000:
		var id := rng.randi_range(0, 14999); if done.has(id): dup += 1; continue
		done[id] = true; var who := rng.randi() % 2
		if rng.randf() < .3:
			if bags[who].ore >= 5: bags[who].ore -= 5; bags[who].part += 1; applied += 1
			else: rejected += 1
		else:
			var item: String = ["ore", "part"][rng.randi() % 2]; var n := rng.randi_range(-2, 9)
			if n > 0 and bags[who][item] >= n: bags[who][item] -= n; bags[1 - who][item] += n; applied += 1
			else: rejected += 1
	var value: int = bags[0].ore + bags[1].ore + 5 * (bags[0].part + bags[1].part)
	var out := {"applied": applied, "rejected": rejected, "duplicate_ids_ignored": dup, "conserved": value == 100}; check(out.conserved, "inventory conserves value"); return out

func quest_softlocks(q: Dictionary) -> Array:
	var todo := [[]]; var seen := {}; var edges := {}; var win := {}
	while todo.size():
		var s: Array = todo.pop_back(); var k := ",".join(s); if seen.has(k): continue
		seen[k] = s; edges[k] = []
		if s.has("end_repair") or s.has("end_rescue"): win[k] = true; continue
		for n: String in q:
			if s.has(n): continue
			if q[n].need.all(func(x: String) -> bool: return s.has(x)) and not q[n].ban.any(func(x: String) -> bool: return s.has(x)):
				var t := s.duplicate(); t.append(n); t.sort(); edges[k].append(",".join(t)); todo.append(t)
	var grew := true
	while grew:
		grew = false
		for k: String in edges:
			if not win.has(k) and edges[k].any(func(x: String) -> bool: return win.has(x)): win[k] = true; grew = true
	return [seen.size(), seen.keys().filter(func(k: String) -> bool: return not win.has(k))]
func t_quests() -> Dictionary:
	var good := {"meet": {"need": [], "ban": []}, "fuse": {"need": ["meet"], "ban": []}, "sell_fuse": {"need": ["fuse"], "ban": ["power"]}, "buy_fuse": {"need": ["sell_fuse"], "ban": []}, "power": {"need": ["fuse"], "ban": []}, "end_repair": {"need": ["power"], "ban": ["evacuate"]}, "evacuate": {"need": ["meet"], "ban": ["power"]}, "end_rescue": {"need": ["evacuate"], "ban": []}}
	good.power.ban = []; var bad := good.duplicate(true); bad.power.ban = ["sell_fuse"]; bad.evacuate.ban = ["power", "sell_fuse"]
	var g := quest_softlocks(good); var b := quest_softlocks(bad); var out := {"good_states": g[0], "good_softlocks": g[1].size(), "broken_states": b[0], "broken_softlocks_found": b[1].size(), "example": b[1][0] if b[1].size() else ""}
	check(g[1].is_empty() and not b[1].is_empty(), "softlock search separates good and broken quest"); return out

func cave(sd: int, repair: bool) -> Array:
	var rng := RandomNumberGenerator.new(); rng.seed = sd; var n := 40; var g := PackedByteArray(); g.resize(n * n)
	for i in n * n: var x := i % n; var y := i / n; g[i] = 1 if x == 0 or y == 0 or x == n - 1 or y == n - 1 or rng.randf() < .45 else 0
	for pass_i in 4:
		var h := g.duplicate()
		for y in range(1, n - 1): for x in range(1, n - 1):
			var c := 0
			for dy in 3: for dx in 3: c += g[(y + dy - 1) * n + x + dx - 1]
			h[y * n + x] = 1 if c >= 5 else 0
		g = h
	var lab := PackedInt32Array(); lab.resize(n * n); var parts: Array[Array] = []
	for i in n * n:
		if g[i] or lab[i]: continue
		var cells := [i]; lab[i] = parts.size() + 1; var q := 0
		while q < cells.size():
			for d: int in [1, -1, n, -n]: var j: int = cells[q] + d; if not g[j] and not lab[j]: lab[j] = parts.size() + 1; cells.append(j)
			q += 1
		parts.append(cells)
	if repair and parts.size() > 1:
		for k in range(1, parts.size()):
			var a: int = parts[k][0]; var b: int = parts[0][0]
			while a != b:
				a += signi(b % n - a % n) if b % n != a % n else signi(b / n - a / n) * n
				g[a] = 0
		return [1, g]
	return [parts.size(), g]
func reach_all(g: PackedByteArray) -> bool:
	var s := g.find(0); if s < 0: return false
	var seen := {s: true}; var q := [s]
	while q.size(): var c: int = q.pop_back(); for d: int in [1, -1, 40, -40]: if not g[c + d] and not seen.has(c + d): seen[c + d] = true; q.append(c + d)
	return seen.size() == g.count(0)
func t_procgen() -> Dictionary:
	var raw := 0; var fixed := 0; var same := true
	for i in 200: raw += int(reach_all(cave(50000 + i, false)[1])); fixed += int(reach_all(cave(50000 + i, true)[1]))
	same = cave(9, true)[1] == cave(9, true)[1]; var out := {"seeds": 200, "connected_without_repair": raw / 200.0, "connected_with_repair": fixed / 200.0, "deterministic": same}
	check(fixed == 200 and same, "all caves connected and repeatable"); return out

func focus_reach(all: Array[Control]) -> Dictionary:
	var reached := {all[0]: true}; var q: Array[Control] = [all[0]]
	while q.size():
		var c: Control = q.pop_back()
		for side: int in 4:
			var o := c.find_valid_focus_neighbor(side)
			if o and not reached.has(o): reached[o] = true; q.append(o)
	return reached
func lum(c: Color) -> float: var l := c.srgb_to_linear(); return .2126 * l.r + .7152 * l.g + .0722 * l.b
func contrast(a: Color, b: Color) -> float: return (maxf(lum(a), lum(b)) + .05) / (minf(lum(a), lum(b)) + .05)
func t_ui() -> Dictionary:
	var p := PanelContainer.new(); root.add_child(p); var v := VBoxContainer.new(); p.add_child(v); var g := GridContainer.new(); g.columns = 4; v.add_child(g); var all: Array[Control] = []
	for i in 12: var b := Button.new(); b.text = "Slot %d" % i; b.custom_minimum_size = Vector2(64, 64); g.add_child(b); all.append(b)
	var h := HBoxContainer.new(); v.add_child(h)
	for s: String in ["Use", "Drop", "Close"]: var b := Button.new(); b.text = s; h.add_child(b); all.append(b)
	for i in 3: await process_frame
	var auto := focus_reach(all)
	var lost: Array = all.filter(func(c: Control) -> bool: return not auto.has(c)).map(func(c: Button) -> String: return c.text)
	for i in 3: var n: Control = all[12 + i]; n.focus_neighbor_top = n.get_path_to(all[8 + i]); all[8 + i].focus_neighbor_bottom = all[8 + i].get_path_to(n)
	var reached := focus_reach(all)
	var fixed := Label.new(); fixed.text = "Inventory settings"; root.add_child(fixed); await process_frame; var w := fixed.get_minimum_size().x; fixed.text = "[!!! Ïñvéñţöŕý šéţţîñğš øñé ţŵø !!!]"; await process_frame; var grow := fixed.get_minimum_size().x / w
	var out := {"focusable": all.size(), "reachable_automatic": auto.size(), "lost_automatic": lost, "reachable_with_explicit_neighbors": reached.size(), "contrast_white_on_dark": snappedf(contrast(Color.WHITE, Color("202830")), .01), "contrast_grey_on_grey": snappedf(contrast(Color("8a8a8a"), Color("5a5a5a")), .01), "pseudo_localized_width_ratio": snappedf(grow, .01)}
	check(reached.size() == all.size(), "all controls reachable by d-pad"); check(out.contrast_white_on_dark >= 4.5 and out.contrast_grey_on_grey < 4.5, "contrast check separates pass and fail"); p.free(); fixed.free(); return out

func t_audio() -> Dictionary:
	var out := {}; var last := -1; var repeats := 0; var rng := RandomNumberGenerator.new(); rng.seed = 5; var w := room(); var pool: Array[AudioStreamPlayer3D] = []
	for i in 4: var s := AudioStreamWAV.load_from_file("res://assets/step_%d.wav" % i); out["step_%d_s" % i] = snappedf(s.get_length(), .001)
	for i in 1000:
		var k := rng.randi_range(0, 2)
		if last >= 0 and k >= last: k += 1
		if k == last: repeats += 1
		last = k
	for i in 8: var a := AudioStreamPlayer3D.new(); a.unit_size = 4; a.max_distance = 40; w.add_child(a); pool.append(a)
	out.immediate_repeats_in_1000 = repeats; out.voice_cap = pool.size(); check(repeats == 0, "footstep picker never repeats"); w.get_parent().free(); return out

func t_pooling() -> Dictionary:
	var free_list: Array[Node3D] = []; var live: Array = []; var made := 0; var peak := 0; var dropped := 0
	for f in 600:
		live = live.filter(func(x: Array) -> bool:
			if x[1] <= f: free_list.append(x[0]); return false
			return true)
		for i in (12 if f % 20 == 0 else 1):
			if live.size() >= 64: dropped += 1; continue
			var n: Node3D
			if free_list.size(): n = free_list.pop_back()
			else: n = Node3D.new(); made += 1
			live.append([n, f + 45])
		peak = maxi(peak, live.size())
	for x: Array in live: x[0].free()
	for n in free_list: n.free()
	var out := {"spawned_nodes": made, "peak_live": peak, "dropped_over_cap": dropped}; check(made <= 64 and peak <= 64, "effect pool stays within cap"); return out

func t_predictor() -> Dictionary:
	var P: GDScript = load("res://remote_predictor.gd"); var p: RefCounted = P.new(); var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/movement_model.json")); var worst := 0.0; var last: Array
	for c: Dictionary in d.cases:
		var q := PackedVector2Array(); for a: Array in c.pos: q.append(Vector2(a[0], a[1]))
		var age := PackedFloat32Array(c.age); worst = maxf(worst, p.predict(q, age, c.h).distance_to(Vector2(c.out[0], c.out[1]))); last = [q, age, c.h]
	var t := Time.get_ticks_usec()
	for i in 500: p.predict(last[0], last[1], last[2])
	var out := {"cases": d.cases.size(), "max_difference_from_training_code_m": snappedf(worst, .000001), "microseconds_per_player": snappedf((Time.get_ticks_usec() - t) / 500.0, .1)}
	check(worst < .001, "trained model matches in engine"); return out
func t_gated() -> Dictionary:
	var P: GDScript = load("res://gated_predictor.gd"); var p: RefCounted = P.new(); var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/movement_gate.json")); var worst := 0.0; var last: Array; var third := 0
	for c: Dictionary in d.cases:
		var q := PackedVector2Array(); for a: Array in c.pos: q.append(Vector2(a[0], a[1]))
		var age := PackedFloat64Array(c.age); worst = maxf(worst, p.predict(q, age, c.h).distance_to(Vector2(c.out[0], c.out[1]))); third += int(c.gate > 1.5); if c.gate > .1 and c.gate < .9: last = [q, age, c.h]
	var t := Time.get_ticks_usec()
	for i in 200: p.predict(last[0], last[1], last[2])
	var out := {"cases": d.cases.size(), "answered_by_third_network": third, "max_difference_from_training_code_m": snappedf(worst, .000001), "microseconds_per_player": snappedf((Time.get_ticks_usec() - t) / 200.0, .1)}
	check(worst < .001 and third > 0 and third < d.cases.size(), "gated model matches in engine"); return out

## Debris is removed one second after it falls asleep; without the rule every piece stays in the world.
func t_debris() -> Dictionary:
	var out := {}
	for rule: bool in [false, true]:
		var w := room(); body(w, StaticBody3D.new(), box(30, 1, 30), Vector3(0, -.5, 0)); var bits: Array[RigidBody3D] = []; var asleep := {}; var awake_removed := 0; var peak := 0
		for i in 80: var b := RigidBody3D.new(); b.mass = .5; body(w, b, box(.2, .2, .2), Vector3((i % 8) * .5 - 2, .5 + (i / 8) * .3, (i / 8) * .3 - 1.5)); b.angular_velocity = Vector3(randf(), randf(), randf()) * 4; bits.append(b)
		for f in 900:
			await physics_frame
			if rule:
				for b: RigidBody3D in bits.duplicate():
					if not b.sleeping: asleep.erase(b); continue
					asleep[b] = asleep.get(b, 0) + 1
					if asleep[b] >= 60: awake_removed += int(not b.sleeping); asleep.erase(b); bits.erase(b); b.queue_free()
			peak = maxi(peak, bits.size())
		out["left_after_15_s_with_rule" if rule else "left_after_15_s_without_rule"] = bits.size()
		if rule: out.removed_while_moving = awake_removed
		w.get_parent().free()
	check(out.left_after_15_s_with_rule == 0 and out.left_after_15_s_without_rule == 80 and out.removed_while_moving == 0, "settled debris is removed and nothing moving is"); return out

## An on-screen dialog must keep directional focus inside itself.
func t_dialog() -> Dictionary:
	var ui := Control.new(); root.add_child(ui); var menu := VBoxContainer.new(); ui.add_child(menu); var back: Array[Control] = []
	for i in 6: var b := Button.new(); b.text = "Menu %d" % i; b.custom_minimum_size = Vector2(200, 40); menu.add_child(b); back.append(b)
	var dlg := HBoxContainer.new(); ui.add_child(dlg); dlg.position = Vector2(20, 90); var inside: Array[Control] = []
	for s: String in ["Overwrite", "Cancel"]: var b := Button.new(); b.text = s; b.custom_minimum_size = Vector2(80, 40); dlg.add_child(b); inside.append(b)
	for i in 3: await process_frame
	var out := {}
	for fix: bool in [false, true]:
		menu.focus_behavior_recursive = Control.FOCUS_BEHAVIOR_DISABLED if fix else Control.FOCUS_BEHAVIOR_INHERITED; await process_frame; inside[1].grab_focus(); var r := focus_reach(inside + back)
		out["fixed" if fix else "plain"] = {"escapes_to_menu": back.filter(func(c: Control) -> bool: return r.has(c)).size(), "dialog_buttons_reached": inside.filter(func(c: Control) -> bool: return r.has(c)).size()}
	check(out.plain.escapes_to_menu > 0 and out.fixed.escapes_to_menu == 0 and out.fixed.dialog_buttons_reached == 2, "dialog keeps focus inside"); ui.free(); return out

func t_performance() -> Dictionary:
	var out := {"note": "2 shared cloud CPU cores, headless; compare ratios only"}; var t := Time.get_ticks_usec(); var x := 0.0
	for i in 2000000: x += i * .5
	var typed := Time.get_ticks_usec() - t; t = Time.get_ticks_usec(); var y = 0.0; var arr = [0.5]
	for i in 2000000: y += i * arr[0]
	out.typed_loop_ms = typed / 1000.0; out.untyped_loop_ms = (Time.get_ticks_usec() - t) / 1000.0
	for n: int in [100, 400, 1600]:
		var w := room(); body(w, StaticBody3D.new(), box(200, 1, 200), Vector3(0, -.5, 0))
		for i in n: body(w, RigidBody3D.new(), box(.5, .5, .5), Vector3((i % 40) * .8 - 16, .3 + (i / 400) * .6, (i / 40 % 10) * .8))
		await steps(5); t = Time.get_ticks_usec(); await steps(30); out["physics_ms_per_step_%d_boxes" % n] = snappedf((Time.get_ticks_usec() - t) / 30000.0, .001); await steps(240); t = Time.get_ticks_usec(); await steps(30); out["after_sleep_%d" % n] = snappedf((Time.get_ticks_usec() - t) / 30000.0, .001); w.get_parent().free()
	return out
