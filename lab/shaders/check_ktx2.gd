extends SceneTree
# Load a KTX2 file with the engine's own reader.
func _init() -> void:
	var image := Image.new()
	var error := image.load_ktx_from_buffer(FileAccess.get_file_as_bytes(OS.get_cmdline_user_args()[0]))
	if error == OK:
		print("RESULT ", error, " ", image.get_width(), " ", image.get_height(), " ", image.get_mipmap_count())
	else:
		print("RESULT ", error, " 0 0 0")
	quit()
