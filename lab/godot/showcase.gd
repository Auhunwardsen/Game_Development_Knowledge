extends Node3D
## Small playable scene: rover (arrow keys or WASD) on the imported terrain with a walking character.
func _ready() -> void:
	add_child(load("res://assets/terrain.glb").instantiate())
	var r := RigidBody3D.new(); r.set_script(load("res://rover.gd")); r.mass = 800; r.center_of_mass_mode = RigidBody3D.CENTER_OF_MASS_MODE_CUSTOM; r.center_of_mass = Vector3(0, -.2, 0); r.position.y = 1.2; r.name = "Rover"
	var c := CollisionShape3D.new(); var s := BoxShape3D.new(); s.size = Vector3(1.5, .5, 2.6); c.shape = s; r.add_child(c)
	var m: Node3D = load("res://assets/rover.glb").instantiate(); m.position.y = -.85; r.add_child(m); add_child(r)
	var p: Node3D = load("res://assets/character.glb").instantiate(); p.position = Vector3(2.4, 0, 1.2); p.name = "Walker"; add_child(p)
	var a: AnimationPlayer = p.find_children("*", "AnimationPlayer", true, false)[0]
	for n in a.get_animation_list(): if n.begins_with("walk"): a.play(n)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-50, 35, 0); sun.shadow_enabled = true; sun.light_energy = .75; add_child(sun)
	var e := WorldEnvironment.new(); e.environment = Environment.new(); e.environment.background_mode = Environment.BG_COLOR; e.environment.background_color = Color("9db8d6"); e.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; e.environment.ambient_light_color = Color("b9c6d8"); e.environment.ambient_light_energy = .35; add_child(e)
	var cam := Camera3D.new(); add_child(cam); cam.look_at_from_position(Vector3(5, 2.6, 6), Vector3(.8, .8, 0)); cam.current = true
	var l := Label.new(); l.text = "WASD or arrows: drive"; l.position = Vector2(16, 12); l.add_theme_color_override("font_outline_color", Color.BLACK); l.add_theme_constant_override("outline_size", 6); add_child(l)
func _physics_process(dt: float) -> void:
	var r: RigidBody3D = $Rover; var d := float(Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)) - float(Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN))
	var t := float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)) - float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))
	r.brake = d == 0; r.drive = d * 5
	if t != 0: r.angular_velocity.y = lerpf(r.angular_velocity.y, t * clampf(r.linear_velocity.dot(r.global_basis.z) * .4, -1.2, 1.2), minf(1, 6 * dt))
func _process(_dt: float) -> void:
	if "--shot" in OS.get_cmdline_user_args() and Engine.get_process_frames() == 90:
		get_viewport().get_texture().get_image().save_png(OS.get_cmdline_user_args()[-1]); get_tree().quit()
