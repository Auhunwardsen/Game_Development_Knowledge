class_name GatedPredictor extends RefCounted
## Predicts where a remote player will be 50-250 ms after the newest snapshot, on a flat plane in meters.
## Two trained networks and a gate that reads how shaky the last 8 snapshots are. A third network answers alone for rough movement (batch 0015, round 14). More accurate than RemotePredictor but several times slower.
## Trained on simulated movement only. Presentation only: never use it for authoritative state. Send dashes and teleports as events.
var experts: Array = []
var gate: PackedFloat64Array
var rough: Array[PackedFloat32Array] = []
var cut := INF
var left := PackedFloat64Array() # log of what a line, a parabola and a cubic leave over
func _init(path := "res://assets/movement_gate.json") -> void:
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	gate = PackedFloat64Array(d.gate)
	for e: Dictionary in d.experts:
		var w: Array[PackedFloat32Array] = []
		for a: Array in e.weights: w.append(PackedFloat32Array(a))
		experts.append(w)
	if d.has("rough"):
		cut = d.cut
		for a: Array in d.rough: rough.append(PackedFloat32Array(a))
func _layer(x: PackedFloat32Array, k: PackedFloat32Array, b: PackedFloat32Array, relu: bool) -> PackedFloat32Array:
	var n := b.size(); var y := b.duplicate()
	for i in x.size():
		var q := x[i]
		if q == 0.0: continue
		var o := i * n
		for j in n: y[j] += q * k[o + j]
	if relu: for j in n: y[j] = maxf(0.0, y[j])
	return y
func _net(w: Array, rel: PackedVector2Array, age: PackedFloat64Array, count: int, h: float, speed: float, more := PackedFloat64Array()) -> Vector2:
	var x := PackedFloat32Array()
	for i in range(1, count): x.append(rel[i].x); x.append(rel[i].y)
	for i in range(1, count): x.append(age[i] * 5.0)
	x.append(h * 4.0); x.append(speed / 6.0)
	for q in more: x.append((q + 4.0) / 2.0)
	var o := _layer(_layer(_layer(x, w[0], w[1], true), w[2], w[3], true), w[4], w[5], false)
	return Vector2(o[0], o[1])
## Share of the shaky-movement expert, 0 to 1.
func shakiness(rel: PackedVector2Array, age: PackedFloat64Array, h: float, speed: float) -> float:
	var n := rel.size(); var basis: Array[PackedFloat64Array] = []; var rx := PackedFloat64Array(); var ry := PackedFloat64Array(); var z := gate[5] + gate[3] * speed / 5.0 + gate[4] * h * 4.0
	left.clear()
	for p in rel: rx.append(p.x); ry.append(p.y)
	for d in 4:
		var b := PackedFloat64Array()
		for i in n: b.append(pow(age[i] / age[n - 1], d))
		for c in basis:
			var s := 0.0
			for i in n: s += b[i] * c[i]
			for i in n: b[i] -= c[i] * s
		var l := 0.0
		for i in n: l += b[i] * b[i]
		l = sqrt(l); var px := 0.0; var py := 0.0
		for i in n: b[i] /= l; px += b[i] * rx[i]; py += b[i] * ry[i]
		var ss := 0.0
		for i in n: rx[i] -= b[i] * px; ry[i] -= b[i] * py; ss += rx[i] * rx[i] + ry[i] * ry[i]
		basis.append(b)
		if d > 0: left.append(log(sqrt(ss / (2.0 * (n - 1 - d))) + 0.003)); z += gate[d - 1] * left[d - 1]
	return 1.0 / (1.0 + exp(-clampf(z, -30.0, 30.0)))
## pos: the last 8 snapshots, newest first. age: seconds each is older than the newest (age[0] = 0).
func predict(pos: PackedVector2Array, age: PackedFloat64Array, horizon: float) -> Vector2:
	var h := clampf(horizon, 0.0, 0.25); var v := (pos[0] - pos[1]) / age[1]; var speed := v.length(); var a := v.angle() if speed > 0.2 else 0.0
	var rel := PackedVector2Array()
	for p in pos: rel.append((p - pos[0]).rotated(-a))
	var z := shakiness(rel, age, h, speed)
	var o: Vector2
	if left[2] > cut: o = _net(rough, rel, age, 8, h, speed, left)
	elif z < 0.001: o = _net(experts[0], rel, age, 5, h, speed)
	elif z > 0.999: o = _net(experts[1], rel, age, 8, h, speed)
	else: o = _net(experts[0], rel, age, 5, h, speed).lerp(_net(experts[1], rel, age, 8, h, speed), z)
	return pos[0] + (v.rotated(-a) * h + o * h * 6.0).rotated(a)
