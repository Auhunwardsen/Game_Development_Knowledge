extends SceneTree
## Load a LOD folder, instance it many times, step frames. Headless: CPU time and CPU memory only, there is no GPU.
## godot --headless -s load.gd -- FOLDER COUNT FRAMES OUT.json
var kept: Array = []
func _initialize() -> void:
	run.call_deferred()
func run() -> void:
	var a := OS.get_cmdline_user_args()
	var dir := a[0]; var count := int(a[1]); var frames := int(a[2])
	for i in 3: await process_frame
	var base := Performance.get_monitor(Performance.MEMORY_STATIC)
	var lods: Array[Node] = []; var errors: Array[String] = []
	for i in 4:
		var doc := GLTFDocument.new(); var state := GLTFState.new()
		if doc.append_from_file(dir.path_join("LOD%d.glb" % i), state) != OK: errors.append("LOD%d" % i); continue
		var n := doc.generate_scene(state)
		if n == null or n.find_children("*", "MeshInstance3D", true, false).is_empty(): errors.append("LOD%d has no mesh" % i); continue
		lods.append(n)
	for f in DirAccess.get_files_at(dir):
		if f.ends_with(".png"):
			var img := Image.load_from_file(dir.path_join(f))
			if img == null: errors.append(f); continue
			img.generate_mipmaps(); kept.append(img); kept.append(ImageTexture.create_from_image(img))
	var world := Node3D.new(); root.add_child(world)
	if lods.size() == 4:
		for i in count:
			var n: Node3D = lods[i % 4].duplicate(); n.position = Vector3(i % 20, 0, i / 20) * 2.0; world.add_child(n)
	var times: Array[float] = []; var t := Time.get_ticks_usec(); var peak := 0.0
	for i in frames:
		for c in world.get_children(): c.rotate_y(0.01)
		await process_frame
		var now := Time.get_ticks_usec(); times.append((now - t) / 1000.0); t = now
		peak = maxf(peak, Performance.get_monitor(Performance.MEMORY_STATIC))
	times.sort()
	var out := {"errors": errors, "instances": world.get_child_count(), "frames": times.size(), "frame_ms_p95": times[int(times.size() * 0.95) - 1] if times.size() else -1.0, "static_mb_added": (peak - base) / 1048576.0}
	FileAccess.open(a[3], FileAccess.WRITE).store_string(JSON.stringify(out))
	for n in lods: n.free()
	quit(0 if errors.is_empty() else 1)
