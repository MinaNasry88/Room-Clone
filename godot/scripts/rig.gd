extends Camera3D
## The camera: a set of named views it leans between, and a walk round the casket from the whole-casket
## view. Lens lengths are 35 mm-equivalent, as in the Blender scene.

signal arrived(view: String)

const HERO := "hero"
const SIDES := {"front": 0.0, "right": 90.0, "back": 180.0, "left": -90.0}

var views := {}
var view := HERO
var orbit := 0.0              # degrees the walk round has carried the camera, anticlockwise from above
var orbit_goal := 0.0
var shake := 0.0
var moving := false

var _hero_pos: Vector3
var _hero_tgt: Vector3
var _hero_fov := 23.0
var _a := {}
var _b := {}
var _t := 1.0
var _dur := 1.0
var _cur := {}
var _time := 0.0


static func fov_of(lens_mm: float) -> float:
	return rad_to_deg(2.0 * atan(10.125 / lens_mm))   # 36 mm wide sensor, 16:9


func add_view(n: String, pos: Vector3, tgt: Vector3, lens_mm: float, up := Vector3.UP) -> void:
	views[n] = {"pos": pos, "tgt": tgt, "fov": fov_of(lens_mm), "up": up}


func set_hero(pos: Vector3, tgt: Vector3, lens_mm: float) -> void:
	_hero_pos = pos
	_hero_tgt = tgt
	_hero_fov = fov_of(lens_mm)
	_cur = _pose(HERO)
	_apply(_cur)


func _pose(n: String) -> Dictionary:
	if n == HERO:
		var off := (_hero_pos - _hero_tgt).rotated(Vector3.UP, deg_to_rad(orbit))
		return {"pos": _hero_tgt + off, "tgt": _hero_tgt, "fov": _hero_fov, "up": Vector3.UP}
	return views[n]


func go(n: String, dur := 1.4) -> void:
	if n != HERO and not views.has(n):
		return
	_a = _cur.duplicate()
	view = n
	_t = 0.0
	_dur = maxf(dur, 0.01)
	moving = true


## The side of the casket the walk round has brought the camera before.
func facing() -> String:
	# the hero camera stands a little to the right of the side it is "before"
	var a := wrapf(orbit, -180.0, 180.0)
	var best := "front"
	var best_d := 999.0
	for s: String in SIDES:
		var d := absf(wrapf(a - SIDES[s], -180.0, 180.0))
		if d < best_d:
			best_d = d
			best = s
	return best


## Stand before a side: used when stepping back from it.
func stand_before(side: String) -> void:
	if SIDES.has(side):
		var goal: float = SIDES[side]
		orbit_goal = orbit + wrapf(goal - orbit, -180.0, 180.0)
		orbit = orbit_goal if view != HERO else orbit


func turn(deg: float) -> void:
	orbit_goal += deg


func _apply(p: Dictionary) -> void:
	var pos: Vector3 = p.pos
	if shake > 0.00001:
		pos += Vector3(sin(_time * 71.0), sin(_time * 93.0 + 1.3), sin(_time * 57.0 + 2.1)) * shake
	look_at_from_position(pos, p.tgt, p.up)
	fov = p.fov


func _process(dt: float) -> void:
	_time += dt
	shake *= exp(-dt * 7.0)
	orbit = lerpf(orbit, orbit_goal, 1.0 - exp(-dt * 9.0))
	_b = _pose(view)
	if _t < 1.0:
		_t = minf(1.0, _t + dt / _dur)
		var k := _t * _t * _t * (_t * (6.0 * _t - 15.0) + 10.0)
		_cur = {
			"pos": _a.pos.lerp(_b.pos, k), "tgt": _a.tgt.lerp(_b.tgt, k),
			"fov": lerpf(_a.fov, _b.fov, k), "up": _a.up.slerp(_b.up, k).normalized(),
		}
		if _t >= 1.0:
			moving = false
			arrived.emit(view)
	else:
		_cur = _b
	_apply(_cur)
