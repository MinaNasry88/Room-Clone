extends Node3D
## Vesper, the Godot build: the game itself. Owns the stage, the camera, the pointer, the inventory, the
## Vesper Glass and the puzzles. The mouse alone is enough; the keys are shortcuts.
##
##   click a side of the casket   lean in to it          scroll out / the arrow / Esc   step back
##   drag the bare table          walk round the casket  scroll in                      lean in closer
##   drag a mechanism             work it                click a thing                  take it, or read it

const Stage := preload("res://scripts/stage.gd")
const Rig := preload("res://scripts/rig.gd")
const Hud := preload("res://scripts/hud.gd")
const Mech := preload("res://scripts/mech.gd")
const Interact := preload("res://scripts/interact.gd")

const CLICK_SLOP := 6.0
const LENS_R := 0.2                       # the glass's radius, as a fraction of the screen's height
const SOUNDS := ["dial_click", "ring_click", "solve_clunk", "catch_latch", "drawer_thunk", "pickup", "whoosh", "leaf_tick"]

var stage: Node3D
var rig: Camera3D
var hud: CanvasLayer
var flags := {}
var mechs: Array = []
var grips: Array = []                     # everything the pointer can take hold of

var star: RefCounted
var ring: RefCounted
var drawer: RefCounted
var drawer_grip: RefCounted
var medallion: Node3D

var _acc := 0.0
var _held: RefCounted
var _pressed := false
var _dragged := false
var _press_at := Vector2.ZERO
var _pointer := Vector2(800, 450)        # where the pointer was last seen
var _snd := {}
var _hint_key := ""
var _hint_level := 0

var _lens_on := false
var _lens_r := 0.0
var _lens_at := Vector2(0.5, 0.5)
var _lens_rect: ColorRect
var _hidden: Array = []                   # materials of the writing only the glass shows

var _casket_box := AABB(Vector3(-0.2134, 0.0, -0.2134), Vector3(0.4268, 0.38, 0.4268))
var _letter_box := AABB(Vector3(0.238, 0.0, 0.0685), Vector3(0.244, 0.012, 0.203))


func _ready() -> void:
	stage = Stage.new()
	stage.name = "Stage"
	add_child(stage)
	stage.build()

	rig = Rig.new()
	rig.name = "Rig"
	rig.near = 0.02
	rig.far = 40.0
	add_child(rig)
	_build_views()
	rig.make_current()
	# a faint lamp carried with the eye, so whichever side the player leans in to can be read
	var eye := OmniLight3D.new()
	eye.light_color = Color(1.0, 0.9, 0.78)
	eye.light_energy = 0.6
	eye.omni_range = 3.0
	eye.omni_attenuation = 1.0
	eye.light_specular = 0.0
	eye.shadow_enabled = false
	eye.light_cull_mask = Stage.LAYER_CASKET
	rig.add_child(eye)

	hud = Hud.new()
	add_child(hud)
	hud.back_pressed.connect(step_back)
	hud.hint_pressed.connect(hint)
	hud.slot_pressed.connect(_on_slot)

	for s: String in SOUNDS:
		_snd[s] = load("res://assets/audio/%s.wav" % s)

	_build_lens()
	_build_letter_layer()
	_build_front()
	_build_orrery()

	if "--glass" in OS.get_cmdline_user_args():
		give_glass()
	await get_tree().create_timer(1.2).timeout
	hud.caption("A casket on a table, and a letter beside it.", 6.0)


# ---------------------------------------------------------------------------------------------- views
func _build_views() -> void:
	var b := Stage.b2g
	var cams: Dictionary = stage.data.cameras
	# the Blender hero camera, a little wider and aimed lower so the letter is in the picture
	rig.set_hero(b.call(cams.Cam_Hero.loc), b.call([0.07, -0.04, 0.125]), 42.0)
	rig.add_view("front", b.call([0.06, -1.08, 0.34]), b.call([0.0, -0.19, 0.185]), 50.0)
	rig.add_view("close", b.call([0.03, -0.68, 0.265]), b.call([0.0, -0.19, 0.232]), 50.0)
	rig.add_view("drawer", b.call([0.05, -0.66, 0.44]), b.call([0.0, -0.25, 0.10]), 50.0)
	rig.add_view("right", b.call([1.08, -0.06, 0.34]), b.call([0.19, 0.0, 0.185]), 50.0)
	rig.add_view("left", b.call([-1.08, 0.06, 0.34]), b.call([-0.19, 0.0, 0.185]), 50.0)
	rig.add_view("back", b.call([-0.06, 1.08, 0.34]), b.call([0.0, 0.19, 0.185]), 50.0)
	rig.add_view("top", b.call(cams.Cam_Top.loc), b.call(cams.Cam_Top.target), cams.Cam_Top.lens)
	var L: Dictionary = stage.data.letter
	var a: float = L.rot_z
	var at: Vector3 = b.call(L.origin)
	rig.add_view("letter", at + Vector3(0.0, 0.5, 0.0), at, 50.0, b.call([-sin(a), cos(a), 0.0]))


func go(view: String, dur := 1.4) -> void:
	if rig.view == view:
		return
	rig.go(view, dur)
	hud.set_back(view != Rig.HERO)
	play("whoosh", 0.25)


## Scroll out, the arrow, or Esc.
func step_back() -> void:
	match rig.view:
		Rig.HERO:
			return
		"close", "drawer":
			go("front", 1.2)
		_:
			rig.stand_before("front" if rig.view in ["letter", "top"] else rig.view)
			go(Rig.HERO)


## Scroll in.
func lean_in() -> void:
	match rig.view:
		Rig.HERO:
			go(rig.facing())
		"front":
			go("drawer" if flags.get("hours", false) and not flags.get("medallion", false) else "close", 1.2)


# -------------------------------------------------------------------------------------------- pointer
func _ray(at: Vector2) -> Array:
	return [rig.project_ray_origin(at), rig.project_ray_normal(at)]


func _grip_under(at: Vector2) -> RefCounted:
	if rig.moving:
		return null
	if _click_target(at) == "medallion":
		return null                       # a thing to take comes before the drawer it lies in
	var r := _ray(at)
	for g in grips:
		if rig.view in g.views and g.pick(r[0], r[1]):
			return g
	return null


## What a click here would do: "" for nothing.
func _click_target(at: Vector2) -> String:
	if rig.moving:
		return ""
	if rig.view == "letter":
		return "fold"
	var r := _ray(at)
	var o: Vector3 = r[0]
	var d: Vector3 = r[1]
	if medallion and medallion.visible and rig.view in ["front", "close", "drawer"]:
		if Interact.bounds(medallion).grow(0.004).intersects_ray(o, d) != null:
			return "medallion"
	var hit_box = _casket_box.intersects_ray(o, d)
	var hit_letter = _letter_box.intersects_ray(o, d)
	if hit_letter != null and (hit_box == null or o.distance_to(hit_letter) < o.distance_to(hit_box)):
		return "letter"
	if hit_box != null and rig.view == Rig.HERO:
		var p: Vector3 = hit_box
		var e := _casket_box.end
		if absf(p.y - e.y) < 1e-4:
			return "top"
		if absf(p.z - e.z) < 1e-4:
			return "front"
		if absf(p.x - e.x) < 1e-4:
			return "right"
		if absf(p.x - _casket_box.position.x) < 1e-4:
			return "left"
		return "back"
	return ""


func _click(at: Vector2) -> void:
	var t := _click_target(at)
	match t:
		"":
			pass
		"fold":
			step_back()
		"medallion":
			if drawer.x < 0.045:
				hud.caption("The drawer is barely open.", 4.0)
			else:
				take_medallion()
		"letter":
			go("letter")
			if not flags.get("read", false):
				flags.read = true
		_:
			go(t)


func _input(e: InputEvent) -> void:
	if e is InputEventMouse:
		_pointer = e.position


func _unhandled_input(e: InputEvent) -> void:
	if e is InputEventMouseButton:
		if e.button_index == MOUSE_BUTTON_LEFT:
			if e.pressed:
				_held = _grip_under(e.position)
				if _held:
					var r := _ray(e.position)
					_held.grab(r[0], r[1])
				else:
					_pressed = true
					_dragged = false
					_press_at = e.position
			else:
				if _held:
					_held.release()
					_held = null
				elif _pressed and not _dragged:
					_click(e.position)
				_pressed = false
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_DOWN:
			if not rig.moving:
				step_back()
		elif e.pressed and e.button_index == MOUSE_BUTTON_WHEEL_UP:
			if not rig.moving:
				lean_in()
	elif e is InputEventMouseMotion:
		if _held:
			var r := _ray(e.position)
			_held.drag(r[0], r[1])
		elif _pressed:
			if e.position.distance_to(_press_at) > CLICK_SLOP:
				_dragged = true
			if _dragged and rig.view == Rig.HERO:
				rig.turn(-e.relative.x * 0.22)
	elif e is InputEventKey and e.pressed and not e.echo:
		match e.keycode:
			KEY_ESCAPE:
				step_back()
			KEY_L:
				toggle_lens()
			KEY_H:
				hint()
			KEY_1:
				go(Rig.HERO)
			KEY_2:
				go("front")
			KEY_3:
				go("top")
			KEY_4:
				go("close")
			KEY_5:
				go("drawer")
			KEY_6:
				go("right")
			KEY_7:
				go("letter")
			KEY_8:
				go("left")
			KEY_0:
				go("back")


func _process(dt: float) -> void:
	_acc += clampf(dt, 0.0, 0.05)
	while _acc >= Mech.STEP:
		for m in mechs:
			m.step(Mech.STEP)
		_acc -= Mech.STEP
	for g in grips:
		g.apply()
	_update_lens(dt)
	_update_cursor()


func _update_cursor() -> void:
	if hud.over_ui(Vector2.ZERO):
		return
	var at := _pointer
	var shape := Input.CURSOR_ARROW
	if _held:
		shape = Input.CURSOR_DRAG
	elif _grip_under(at) != null:
		shape = Input.CURSOR_POINTING_HAND
	elif _click_target(at) not in ["", "fold"]:
		shape = Input.CURSOR_POINTING_HAND
	Input.set_default_cursor_shape(shape)


func play(sound: String, volume := 1.0, pitch := 1.0) -> void:
	if not _snd.has(sound) or _snd[sound] == null:
		return
	var p := AudioStreamPlayer.new()
	p.stream = _snd[sound]
	p.volume_db = linear_to_db(clampf(volume, 0.01, 1.5))
	p.pitch_scale = pitch
	add_child(p)
	p.finished.connect(p.queue_free)
	p.play()


func _add_mech(o: Dictionary) -> RefCounted:
	var m: RefCounted = Mech.new().setup(o)
	mechs.append(m)
	return m


# ------------------------------------------------------------------------------------ 1. the hours
## A silvered ring of the twelve hours turns round a star dial whose red jewel is a pointer. Bring the
## sixth hour beneath the mark at the top and set the jewel upon it, and the drawer under the face lets go.
func _build_front() -> void:
	var b := Stage.b2g
	var centre: Vector3 = b.call([0.0, -0.19, 0.232])
	var out := Vector3(0, 0, 1)             # out of the front face

	var star_part := Interact.make_part(stage, centre, stage.mesh_list(
		["Dial_StarDisc", "Dial_Star", "Dial_StarInner", "Dial_Knob", "Dial_Jewel", "Dial_JewelSeat"]))
	star = _add_mech({"x": 5.0 * PI / 4.0, "damping": 13.0, "friction": 0.4, "detent_pitch": PI / 4.0, "detent_strength": 150.0})
	star.detent.connect(func(_i, sp): play("dial_click", clampf(0.45 + sp * 0.15, 0.4, 1.0), 0.82))
	var sg := Interact.Turn.new()
	sg.part = star_part
	sg.mech = star
	sg.centre = centre
	sg.axis = out
	sg.up = Vector3.UP
	sg.outer = 0.0585
	sg.views = ["front", "close"]
	grips.append(sg)

	var ring_part := Interact.make_part(stage, centre, stage.mesh_list(["Dial_HoursRing", "Dial_HoursMarks"]))
	ring = _add_mech({"x": 0.0, "damping": 15.0, "friction": 0.5, "detent_pitch": TAU / 12.0, "detent_strength": 110.0})
	ring.detent.connect(func(_i, sp): play("ring_click", clampf(0.4 + sp * 0.2, 0.35, 1.0)))
	var rg := Interact.Turn.new()
	rg.part = ring_part
	rg.mech = ring
	rg.centre = centre
	rg.axis = out
	rg.up = Vector3.UP
	rg.inner = 0.0585
	rg.outer = 0.0885
	rg.views = ["front", "close"]
	grips.append(rg)

	star.settled.connect(func(_x): _check_hours())
	ring.settled.connect(func(_x): _check_hours())

	var drawer_part := Interact.make_part(stage, b.call([0.0, -0.19, 0.102]), stage.mesh_list(
		["Drawer_Front", "Drawer_Knobs", "Nameplate", "NameplateText", "Drawer_Tray", "Drawer_Velvet"]))
	var at_rest := Interact.bounds(drawer_part)
	medallion = Interact.make_part(drawer_part, b.call([0.012, -0.127, 0.0949]), stage.mesh_list(["Med_Body", "Med_Leaf", "Med_Arm"]))
	drawer = _add_mech({"x": 0.0, "min_x": 0.0, "max_x": 0.104, "damping": 7.0, "friction": 0.5, "restitution": 0.22, "locked": true})
	drawer.limit.connect(func(sp, _w): play("drawer_thunk", clampf(sp * 2.5, 0.15, 1.0)))
	drawer.changed.connect(func(x, _v):
		if x > 0.05 and not flags.get("looked", false):
			flags.looked = true
			go("drawer", 1.6))
	drawer_grip = Interact.Slide.new()
	drawer_grip.part = drawer_part
	drawer_grip.mech = drawer
	drawer_grip.axis = out
	drawer_grip.setup(at_rest)
	drawer_grip.views = ["front", "close", "drawer"]
	grips.append(drawer_grip)


func _check_hours() -> void:
	if flags.get("hours", false):
		return
	if ring.settled_at(12, 6) and star.settled_at(8, 0):
		_solve_hours()


func _solve_hours() -> void:
	flags.hours = true
	star.locked = true
	ring.locked = true
	if _held:
		_held.release()
		_held = null
	play("solve_clunk", 0.9)
	rig.shake = 0.0012
	await get_tree().create_timer(0.35).timeout
	drawer.unlock(0.24)
	play("catch_latch")
	hud.caption("Somewhere beneath the star, a catch lets go.", 7.0)
	_hint_level = 0


func take_medallion() -> void:
	if flags.get("medallion", false):
		return
	flags.medallion = true
	medallion.visible = false
	play("pickup")
	hud.add_item("medallion", load("res://assets/textures/T_Item_Medallion.png"), "Medallion")
	hud.caption("A brass medallion, heavier than it looks.", 6.0)
	_hint_level = 0


# ------------------------------------------------------------------------------------ 9. the orrery
## Modelled risen. Until the crank lifts the lid it waits sunk in its well, under the maze.
func _build_orrery() -> void:
	var names: Array = []
	for n: String in stage.data.objects:
		if stage.data.objects[n].collection == "Orrery":
			names.append(n)
	var part := Interact.make_part(stage, Stage.b2g(stage.data.orrery.mount), stage.mesh_list(names))
	part.position.y -= stage.data.orrery.sunk


# ------------------------------------------------------------------------------------ Vesper Glass
## The glass is a round lens that follows the pointer, as in the browser game. Inside it the scene is
## magnified and cooled, and writing that is not otherwise there shows through.
func _build_lens() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 1
	add_child(layer)
	_lens_rect = ColorRect.new()
	_lens_rect.set_anchors_preset(Control.PRESET_FULL_RECT)
	_lens_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = preload("res://shaders/lens.gdshader")
	_lens_rect.material = m
	_lens_rect.visible = false
	layer.add_child(_lens_rect)


func _build_letter_layer() -> void:
	var L: Dictionary = stage.data.letter
	var H: Dictionary = L.hidden
	var a: float = L.rot_z
	var gx := Vector3(cos(a), 0.0, -sin(a))          # along the handwriting
	var gy := Vector3(-sin(a), 0.0, -cos(a))         # up the page
	var side: float = H.size / 100.0
	var quad := MeshInstance3D.new()
	var qm := QuadMesh.new()
	qm.size = Vector2(side, side)
	quad.mesh = qm
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://shaders/hidden_ink.gdshader")
	mat.set_shader_parameter("mask", load("res://assets/textures/" + String(H.texture)))
	quad.material_override = mat
	quad.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	stage.add_child(quad)
	var origin: Vector3 = Stage.b2g(L.origin)
	var c: Array = H.centre
	quad.global_transform = Transform3D(Basis(gx, gy, Vector3.UP), origin + gx * (c[0] / 100.0) + gy * (c[1] / 100.0) + Vector3.UP * 0.0026)
	_hidden.append(mat)


func give_glass() -> void:
	if flags.get("glass", false):
		return
	flags.glass = true
	hud.add_item("glass", load("res://assets/textures/T_Item_Glass.png"), "Vesper Glass (L)")


func toggle_lens() -> void:
	if not flags.get("glass", false):
		return
	_lens_on = not _lens_on
	hud.set_active("glass", _lens_on)
	if _lens_on:
		_lens_at = _pointer / Vector2(get_viewport().get_visible_rect().size)
		if not flags.get("lens_used", false):
			flags.lens_used = true
			hud.caption("Through the glass the room goes cold and blue.", 5.0)


func _update_lens(dt: float) -> void:
	var goal := LENS_R if _lens_on else 0.0
	_lens_r = lerpf(_lens_r, goal, 1.0 - exp(-dt * 9.0))
	if _lens_r < 0.002:
		_lens_r = 0.0
	var vp := get_viewport()
	var size := Vector2(vp.get_visible_rect().size)
	var aspect := size.x / maxf(size.y, 1.0)
	if _lens_on:
		var want := _pointer / size
		_lens_at = _lens_at.lerp(want, 1.0 - exp(-dt * 16.0))
	_lens_rect.visible = _lens_r > 0.0
	var lm: ShaderMaterial = _lens_rect.material
	lm.set_shader_parameter("lens", _lens_at)
	lm.set_shader_parameter("lens_r", _lens_r)
	lm.set_shader_parameter("aspect", aspect)
	for m: ShaderMaterial in _hidden:
		m.set_shader_parameter("lens", _lens_at)
		m.set_shader_parameter("lens_r", _lens_r)
		m.set_shader_parameter("aspect", aspect)


func _on_slot(item: String) -> void:
	match item:
		"glass":
			toggle_lens()
		"medallion":
			hud.caption("A brass medallion. It deserves a closer look, in a later build.", 6.0)


# --------------------------------------------------------------------------------------------- hints
## Tiered: each press on the same puzzle says a little more.
func hint() -> void:
	var key := "hours"
	var lines: Array = [
		"The letter on the table is worth reading first. Click it.",
		"Two things turn on the front face: the silvered ring of the hours, and the star within it. Click the front of the casket, then drag them round.",
		"Bring the sixth hour beneath the mark, and set the jewel upon it.",
	]
	if flags.get("medallion", false):
		key = "end"
		lines = ["That is as far as this build goes: the medallion is the second puzzle."]
	elif flags.get("hours", false):
		key = "drawer"
		lines = ["The drawer under the front face is loose. Draw it out and take what lies inside."]
	if key != _hint_key:
		_hint_key = key
		_hint_level = 0
	hud.caption(lines[mini(_hint_level, lines.size() - 1)], 8.0)
	_hint_level += 1
