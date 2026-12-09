extends RefCounted
## How the pointer takes hold of a mechanism: a rotary part is dragged round its own axis, a sliding part
## along its own line, each in its own plane of motion. Picking is done with geometry, not physics bodies.


## Gathers meshes under one pivot so they move as a single part. The meshes keep their place in the world.
static func make_part(parent: Node3D, pivot: Vector3, meshes: Array) -> Node3D:
	var p := Node3D.new()
	parent.add_child(p)
	p.global_position = pivot
	for m in meshes:
		if m == null:
			continue
		var xf: Transform3D = m.global_transform
		m.get_parent().remove_child(m)
		p.add_child(m)
		m.global_transform = xf
	return p


## The box, in the world, round every mesh under a node.
static func bounds(node: Node3D) -> AABB:
	var out := AABB()
	var first := true
	var list: Array = node.find_children("*", "MeshInstance3D", true, false)
	if node is MeshInstance3D:
		list.append(node)
	for m in list:
		var b: AABB = m.global_transform * m.get_aabb()
		out = b if first else out.merge(b)
		first = false
	return out


class Turn:
	var part: Node3D
	var mech: RefCounted
	var centre: Vector3
	var axis: Vector3            # out of the face, toward the viewer
	var up: Vector3
	var inner := 0.0             # the ring of the face that takes hold of this part
	var outer := 0.1
	var min_track := 0.006       # nearer the centre than this, the angle is not trusted
	var model_x := 0.0           # the mech value the part was modelled at
	var turn := 1.0              # +1: x grows clockwise as the viewer sees it
	var views: Array = []
	var cursor := Input.CURSOR_POINTING_HAND
	var _last := 0.0

	## [hit, clockwise angle from up, radius]
	func polar(o: Vector3, d: Vector3) -> Array:
		var denom := d.dot(axis)
		if absf(denom) < 1e-4:
			return [false, 0.0, 0.0]
		var t := (centre - o).dot(axis) / denom
		if t <= 0.0:
			return [false, 0.0, 0.0]
		var p := o + d * t - centre
		var right := up.cross(axis)
		return [true, atan2(p.dot(right), p.dot(up)), p.length()]

	func pick(o: Vector3, d: Vector3) -> bool:
		if mech.locked:
			return false
		var h := polar(o, d)
		return h[0] and h[2] >= inner and h[2] < outer

	func grab(o: Vector3, d: Vector3) -> void:
		mech.grab()
		_last = polar(o, d)[1]

	func drag(o: Vector3, d: Vector3) -> void:
		var h := polar(o, d)
		if not h[0]:
			return
		if h[2] > min_track:
			mech.target += turn * wrapf(h[1] - _last, -PI, PI)
		_last = h[1]

	func release() -> void:
		mech.release()

	func apply() -> void:
		part.basis = Basis(axis, -turn * (mech.x - model_x))


class Slide:
	var part: Node3D
	var mech: RefCounted
	var axis: Vector3            # the way the part travels as x grows
	var plane_n := Vector3.UP    # the drag is read on a plane with this normal, through the grab point
	var box: AABB                # the part's box at x = 0
	var views: Array = []
	var cursor := Input.CURSOR_POINTING_HAND
	var _base: Vector3
	var _grab: Vector3
	var _last := 0.0

	func setup(at_rest: AABB) -> void:
		_base = part.global_position
		box = at_rest

	func hit(o: Vector3, d: Vector3) -> Variant:
		var b := AABB(box.position + axis * mech.x, box.size)
		return b.intersects_ray(o, d)

	func pick(o: Vector3, d: Vector3) -> bool:
		return not mech.locked and hit(o, d) != null

	func _coord(o: Vector3, d: Vector3) -> Variant:
		var denom := d.dot(plane_n)
		if absf(denom) < 1e-4:
			return null
		var t := (_grab - o).dot(plane_n) / denom
		if t <= 0.0:
			return null
		return (o + d * t).dot(axis)

	func grab(o: Vector3, d: Vector3) -> void:
		mech.grab()
		var h = hit(o, d)
		_grab = h if h != null else part.global_position
		var c = _coord(o, d)
		_last = c if c != null else 0.0

	func drag(o: Vector3, d: Vector3) -> void:
		var c = _coord(o, d)
		if c == null:
			return
		mech.target += c - _last
		_last = c

	func release() -> void:
		mech.release()

	func apply() -> void:
		part.global_position = _base + axis * mech.x
