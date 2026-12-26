extends SceneTree
# Headless AudioServer check: buses exist, and AudioStreamPlayer3D level falls with distance.
# Levels are read from a capture effect on the SFX bus. Pass "-- broken" to leave the bus out; it must fail.
var capture: AudioEffectCapture

func _init() -> void:
	call_deferred("run")

func tone() -> AudioStreamWAV:
	var data := PackedByteArray()
	data.resize(48000 * 2)
	for i in 48000:
		data.encode_s16(i * 2, int(sin(TAU * 440.0 * i / 48000.0) * 8000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = 48000
	w.data = data
	w.loop_mode = AudioStreamWAV.LOOP_FORWARD
	w.loop_end = 48000
	return w

func level(p: AudioStreamPlayer3D, model: int, distance: float) -> float:
	p.stop()
	p.attenuation_model = model
	p.position = Vector3(0, 0, -distance)
	await create_timer(0.2).timeout
	p.play()
	await create_timer(0.35).timeout
	capture.clear_buffer()
	await create_timer(0.4).timeout
	var frames := capture.get_buffer(capture.get_frames_available())
	var sum := 0.0
	for f in frames:
		sum += f.x * f.x + f.y * f.y
	if frames.is_empty() or sum <= 0.0:
		return -200.0
	return 10.0 * log(sum / frames.size()) / log(10.0)

func run() -> void:
	var broken := OS.get_cmdline_user_args().has("broken")
	for bus_name in (["Music"] if broken else ["SFX", "Music"]):
		AudioServer.add_bus()
		AudioServer.set_bus_name(AudioServer.bus_count - 1, bus_name)
	var sfx := AudioServer.get_bus_index("SFX")
	if sfx < 0 or AudioServer.get_bus_index("Music") < 0:
		print("missing bus")
		quit(1)
		return
	capture = AudioEffectCapture.new()
	capture.buffer_length = 1.0
	AudioServer.add_bus_effect(sfx, capture)
	var camera := Camera3D.new()
	root.add_child(camera)
	camera.make_current()
	var p := AudioStreamPlayer3D.new()
	p.stream = tone()
	p.bus = "SFX"
	p.unit_size = 1.0
	p.attenuation_filter_cutoff_hz = 20500.0
	root.add_child(p)
	await create_timer(0.2).timeout
	var out := {"buses": true}
	var models := {"inverse": AudioStreamPlayer3D.ATTENUATION_INVERSE_DISTANCE, "square": AudioStreamPlayer3D.ATTENUATION_INVERSE_SQUARE_DISTANCE, "disabled": AudioStreamPlayer3D.ATTENUATION_DISABLED}
	for key in models:
		var near: float = await level(p, models[key], 2.0)
		var far: float = await level(p, models[key], 8.0)
		if near <= -199.0 or far <= -199.0:
			print("nothing captured")
			quit(1)
			return
		out[key + "_2m_minus_8m_db"] = near - far
	print("RESULT " + JSON.stringify(out))
	p.stop()
	quit(0)
