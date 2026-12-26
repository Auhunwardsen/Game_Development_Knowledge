extends RigidBody3D
## Original raycast-suspension rover. Author suspension as frequency and damping ratio, not raw stiffness.
@export var frequency := 1.6
@export var damping_ratio := 0.5
@export var rest_length := 0.5
@export var radius := 0.36
@export var grip := 1.0
var drive := 0.0
var brake := true
var grounded := 0
var anchors := {}
const MOUNTS := [Vector3(.86, -.1, .95), Vector3(-.86, -.1, .95), Vector3(.86, -.1, -.95), Vector3(-.86, -.1, -.95)]
func _ready() -> void:
	linear_damp_mode = DAMP_MODE_REPLACE; angular_damp_mode = DAMP_MODE_REPLACE; linear_damp = 0.0; angular_damp = 0.0; can_sleep = false
func _physics_process(dt: float) -> void:
	var m := mass / 4.0
	var w := TAU * frequency
	var k := m * w * w
	var c := 2.0 * damping_ratio * m * w
	var up := global_basis.y
	grounded = 0
	for mount: Vector3 in MOUNTS:
		var from := to_global(mount)
		var q := PhysicsRayQueryParameters3D.create(from, from - up * (rest_length + radius)); q.exclude = [get_rid()]
		var hit := get_world_3d().direct_space_state.intersect_ray(q)
		if hit.is_empty(): anchors.erase(mount); continue
		grounded += 1
		var arm := from - global_position
		var v := linear_velocity + angular_velocity.cross(arm - center_of_mass)
		var x: float = rest_length + radius - from.distance_to(hit.position)
		var n := maxf(k * x - c * v.dot(up), 0.0)
		var fwd := global_basis.z.slide(hit.normal).normalized()
		var side := fwd.cross(hit.normal)
		var t := -side * v.dot(side) * m / dt * 0.5
		t += (-fwd * v.dot(fwd) * m / dt * 0.5) if brake else fwd * drive * m
		# Velocity-only friction creeps on slopes. When parked, hold each wheel to a contact anchor instead.
		if brake and v.length() < 0.3:
			if not anchors.has(mount): anchors[mount] = hit.position
			var pull: Vector3 = (anchors[mount] - hit.position).slide(hit.normal)
			t = pull * m * 400.0 - v.slide(hit.normal) * m * 40.0 * minf(1.0, 0.5 / (40.0 * dt))
			if t.length() > grip * n: anchors[mount] = hit.position
		else: anchors.erase(mount)
		apply_force(up * n + t.limit_length(grip * n), arm)
