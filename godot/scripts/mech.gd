extends RefCounted
## One-degree-of-freedom mechanism physics, ported from the browser game's mech.js.
##
## Every dial, drawer, door and crank on the casket is one of these: a mass on a single axis, driven by a
## "hand spring" while grabbed and by its own forces (detents, return spring, friction, end stops) at all
## times. That is what gives the parts weight: they lag the finger a little, coast when flicked, notch into
## their detents and knock against their stops.

signal changed(x: float, v: float)
signal detent(index: int, speed: float)     ## crossed into another notch
signal limit(speed: float, which: String)   ## a real impact with a stop
signal reached(which: String)               ## arrived at a stop, however gently
signal settled(x: float)                    ## came to rest, not held

const STEP := 1.0 / 240.0

var x := 0.0
var v := 0.0
var min_x := -INF
var max_x := INF
var mass := 1.0
var damping := 4.0          # viscous, per unit mass
var friction := 0.0         # Coulomb, force units
var restitution := 0.25
var detent_pitch := 0.0
var detent_strength := 0.0
var detent_offset := 0.0
var spring_k := 0.0
var spring_rest := 0.0
var ratchet := 0.0          # pitch of a one-way pawl (x may only grow)
var hand_k := 5200.0        # hand spring stiffness, per unit mass
var hand_c := 140.0
var max_lead := 0.0         # heavy parts: the hand may not get further ahead than this
var bounce_min := 0.05      # impacts slower than this are dead stops
var force := Callable()     # (mech) -> extra force
var locked := false
var grabbed := false
var target := 0.0
var moving := false
var idx := 0

var _at := ""
var _still := 0.0


func setup(o: Dictionary) -> RefCounted:
	for k in o:
		set(k, o[k])
	target = x
	idx = detent_index()
	return self


func detent_index() -> int:
	if detent_pitch <= 0.0:
		return 0
	return roundi((x - detent_offset) / detent_pitch)


func grab() -> void:
	grabbed = true
	target = x


func release() -> void:
	grabbed = false


func kick(dv: float) -> void:
	v += dv


func unlock(dv := 0.0) -> void:
	locked = false
	v += dv


func put(nx: float) -> void:
	x = nx
	v = 0.0
	target = nx
	idx = detent_index()
	changed.emit(x, 0.0)


## At rest, not held, and in notch `want` of every `modulus`.
func settled_at(modulus: int, want: int) -> bool:
	return not grabbed and not moving and posmod(idx, modulus) == want


func step(dt: float) -> void:
	if locked:
		v = 0.0
		return
	var f := 0.0
	if grabbed:
		if max_lead > 0.0 and target > x + max_lead:
			target = x + max_lead
		# the hand may lean on a stop, but only gently: no chatter against the limits
		var pad := (0.3 * bounce_min * 240.0) / hand_k
		var tgt: float = clamp(target, min_x - pad, max_x + pad)
		f += mass * (hand_k * (tgt - x) - hand_c * v)
	if detent_pitch > 0.0:
		f -= detent_strength * sin(((x - detent_offset) / detent_pitch) * TAU)
	if spring_k > 0.0:
		f -= spring_k * (x - spring_rest)
	if force.is_valid():
		f += force.call(self)
	f -= damping * mass * v

	# Coulomb friction with sticking
	if friction > 0.0:
		if absf(v) < 1e-3 and absf(f) <= friction:
			f = 0.0
			v = 0.0
		else:
			f -= friction * (signf(v) if absf(v) > 1e-3 else signf(f))

	var px := x
	v += (f / mass) * dt
	x += v * dt

	var lo := min_x
	if ratchet > 0.0:
		lo = maxf(lo, floorf(px / ratchet + 1e-6) * ratchet)
	var at := ""
	if x < lo:
		var sp := -v
		x = lo
		var hard := sp > bounce_min and ratchet == 0.0
		v = sp * restitution if hard else 0.0
		if hard:
			limit.emit(sp, "min")
		if ratchet == 0.0:
			at = "min"
	elif x > max_x:
		var sp2 := v
		x = max_x
		var hard2 := sp2 > bounce_min
		v = -sp2 * restitution if hard2 else 0.0
		if hard2:
			limit.emit(sp2, "max")
		at = "max"
	if at != _at:
		_at = at
		if at != "":
			reached.emit(at)

	if detent_pitch > 0.0:
		var i := detent_index()
		if i != idx:
			idx = i
			detent.emit(i, absf(v))

	var moved := absf(x - px) > 1e-7
	if moved:
		changed.emit(x, v)
		_still = 0.0
		moving = true
	else:
		_still += dt
		if moving and not grabbed and _still > 0.12:
			moving = false
			settled.emit(x)
