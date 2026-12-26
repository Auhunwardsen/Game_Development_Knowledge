extends SceneTree
# Compile a .gdshader headless. A failed compile prints SHADER ERROR and leaves no uniforms.
func _init() -> void:
	var s := Shader.new()
	s.code = FileAccess.get_file_as_string(OS.get_cmdline_user_args()[0])
	var m := ShaderMaterial.new()
	m.shader = s
	print("RESULT ", s.get_shader_uniform_list().size())
	quit()
