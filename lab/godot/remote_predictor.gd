class_name RemotePredictor extends RefCounted
## Predicts where a remote player will be 50-250 ms after the newest snapshot, on a flat plane in meters.
## Trained on simulated walking and driving. Presentation only: never use it for authoritative state.
var hidden: int
var w: Array[PackedFloat32Array] = []
func _init(path := "res://assets/movement_model.json") -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	hidden = int(d.hidden)
	for a: Array in d.weights: w.append(PackedFloat32Array(a))
func _layer(x: PackedFloat32Array, k: PackedFloat32Array, b: PackedFloat32Array, relu: bool) -> PackedFloat32Array:
	var n := b.size(); var y := b.duplicate()
	for i in x.size():
		var q := x[i]
		if q == 0.0: continue
		var o := i * n
		for j in n: y[j] += q * k[o + j]
	if relu: for j in n: y[j] = maxf(0.0, y[j])
	return y
## pos: the last 5 snapshots, newest first. age: seconds each is older than the newest (age[0] = 0).
func predict(pos: PackedVector2Array, age: PackedFloat32Array, horizon: float) -> Vector2:
	var h := clampf(horizon, 0.0, 0.25)
	var v := (pos[0] - pos[1]) / age[1]
	var speed := v.length()
	var a := v.angle() if speed > 0.2 else 0.0
	var x := PackedFloat32Array()
	for i in range(1, 5): var r := (pos[i] - pos[0]).rotated(-a); x.append(r.x); x.append(r.y)
	for i in range(1, 5): x.append(age[i] * 5.0)
	x.append(h * 4.0); x.append(speed / 6.0)
	var o := _layer(_layer(_layer(x, w[0], w[1], true), w[2], w[3], true), w[4], w[5], false)
	return pos[0] + (v.rotated(-a) * h + Vector2(o[0], o[1]) * h * 6.0).rotated(a)
