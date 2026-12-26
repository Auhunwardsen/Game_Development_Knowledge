extends SceneTree
var bodies := []; var n := 0; var args := {}
func _initialize():
	for a in OS.get_cmdline_user_args(): args[a.split("=")[0]] = a.split("=")[1]
	Engine.physics_ticks_per_second = int(args.get("hz", "60"))
	print("ENGINE ", ProjectSettings.get_setting("physics/3d/physics_engine"), " MI skeleton '", MeshInstance3D.new().skeleton, "'")
	var f := StaticBody3D.new(); var fs := CollisionShape3D.new()
	if args.has("plane"):
		var w := WorldBoundaryShape3D.new(); w.plane = Plane(Vector3.UP, float(args.plane)); fs.shape = w
	else:
		var b := BoxShape3D.new(); b.size = Vector3(40, 1, 40); fs.shape = b; f.position.y = -.5
	f.add_child(fs); root.add_child(f)
	var order := range(24)
	if args.get("order", "") == "reversed": order.reverse()
	var pos := {}
	for i in order:
		var r := RigidBody3D.new(); var s := CollisionShape3D.new(); var q := BoxShape3D.new(); q.size = Vector3(.5, .5, .5); s.shape = q; r.add_child(s)
		r.position = Vector3((i % 3) * .3, 3 + i * .55, (i % 5) * .12); r.name = "b%d" % i; r.can_sleep = false; root.add_child(r); bodies.append(r)
	physics_frame.connect(step)
func step():
	n += 1
	if n >= Engine.physics_ticks_per_second * 4:
		bodies.sort_custom(func(a, b): return String(a.name).naturalnocasecmp_to(String(b.name)) < 0)
		var h := HashingContext.new(); h.start(HashingContext.HASH_SHA256)
		for b in bodies: h.update(var_to_bytes(b.global_transform))
		print("HASH ", h.finish().hex_encode().left(12), " low ", snappedf(bodies.map(func(b): return b.global_position.y).min(), .001), " first ", bodies[0].global_position.snapped(Vector3.ONE * .001)); quit()
