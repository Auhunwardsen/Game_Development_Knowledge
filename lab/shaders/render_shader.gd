extends SceneTree
# Draw a canvas_item shader on a 64 px square and save it. Needs a display (xvfb-run) and a GL driver.
func _init() -> void:
	call_deferred("run")

func run() -> void:
	var a := OS.get_cmdline_user_args()
	var view := SubViewport.new()
	view.size = Vector2i(64, 64)
	view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	root.add_child(view)
	var rect := ColorRect.new()
	rect.size = Vector2(64, 64)
	view.add_child(rect)
	var shader := Shader.new()
	shader.code = FileAccess.get_file_as_string(a[0])
	var material := ShaderMaterial.new()
	material.shader = shader
	var values: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(a[1]))
	for key in values:
		var v = values[key]
		material.set_shader_parameter(key, Color(v[0], v[1], v[2], v[3]) if v is Array else v)
	rect.material = material
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	view.get_texture().get_image().save_png(a[2])
	quit()
