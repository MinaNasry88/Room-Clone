extends Node3D
## The room, the table and the casket: loads the meshes exported from Blender, rebuilds their materials from
## the table in vesper.json, and lights the scene.
##
## Blender's frame is metres with Z up; Godot's is Y up: (x, y, z) -> (x, z, -y).

const TEX := "res://assets/textures/"
const PBR := preload("res://shaders/pbr_tint.gdshader")
const ENGRAVED := preload("res://shaders/engraved.gdshader")
const GLASS := preload("res://shaders/glass.gdshader")

## Sheets modelled without thickness, seen from both sides.
const TWO_SIDED := ["M_Paper"]

## Everything that belongs to the casket. These meshes sit on their own light layer, so the moon can reach
## them as a soft wash without the window's bars falling across the faces the player has to read.
const CASKET_COLLECTIONS := ["Casket", "Lid", "Dial", "Drawer", "DrawerL", "Lock", "Signs", "Back", "Lift", "Orrery", "Items"]
const LAYER_ROOM := 1
const LAYER_CASKET := 2

var data: Dictionary
var meshes := {}            # Blender object name -> MeshInstance3D
var materials := {}
var env: Environment
var lights := {}


static func b2g(a) -> Vector3:
	return Vector3(a[0], a[2], -a[1])


func build() -> void:
	data = JSON.parse_string(FileAccess.get_file_as_string("res://assets/vesper.json"))
	_build_materials()
	var scene: Node3D = load("res://assets/vesper.glb").instantiate()
	scene.name = "Vesper"
	add_child(scene)
	for m: MeshInstance3D in scene.find_children("*", "MeshInstance3D", true, false):
		meshes[String(m.name)] = m
		var info: Dictionary = data.objects.get(String(m.name), {})
		var on_casket: bool = info.get("collection", "") in CASKET_COLLECTIONS
		m.layers = LAYER_CASKET if on_casket else LAYER_ROOM
		for i in m.mesh.get_surface_count():
			var src: Material = m.mesh.surface_get_material(i)
			var mat_name := src.resource_name if src else ""
			if materials.has(mat_name):
				m.set_surface_override_material(i, materials[mat_name])
		if String(m.name) in ["Room_SkyCard", "Candle_Flame", "Glass_Lens", "Maze_Glass", "Glass_NicheLens"]:
			m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_build_lights()
	_build_environment()


func mesh_list(names: Array) -> Array:
	var out := []
	for n in names:
		if meshes.has(n):
			out.append(meshes[n])
		else:
			push_warning("Vesper: no mesh named %s" % n)
	return out


# ------------------------------------------------------------------------------------------- materials
func _tex(file: String) -> Texture2D:
	return load(TEX + file) if ResourceLoader.exists(TEX + file) else null


func _pbr(e: Dictionary, maps: Dictionary) -> ShaderMaterial:
	var m := ShaderMaterial.new()
	m.shader = PBR
	m.set_shader_parameter("albedo_tex", _tex(maps.get("Color", "")))
	m.set_shader_parameter("rough_tex", _tex(maps.get("Roughness", "")))
	m.set_shader_parameter("normal_tex", _tex(maps.get("NormalGL", "")))
	if maps.has("Metalness"):
		m.set_shader_parameter("metal_tex", _tex(maps.Metalness))
	var t: Array = e.get("tint", [1, 1, 1])
	m.set_shader_parameter("tint", Vector3(t[0], t[1], t[2]))
	m.set_shader_parameter("desat", e.get("desat", 0.0))
	m.set_shader_parameter("rough_mul", e.get("rough_mul", 1.0))
	m.set_shader_parameter("normal_strength", e.get("normal_strength", 1.0))
	m.set_shader_parameter("metal", 1.0 if e.get("metal", false) else 0.0)
	m.set_shader_parameter("coat", e.get("coat", 0.0))
	m.set_shader_parameter("coat_rough", e.get("coat_rough", 0.1))
	return m


func _flat(mat_name: String, e: Dictionary) -> Material:
	var mask: String = e.get("mask", "")
	if mask.begins_with("T_"):
		var s := ShaderMaterial.new()
		s.shader = ENGRAVED
		s.set_shader_parameter("mask", _tex(mask))
		s.set_shader_parameter("rough", e.get("rough", 0.3))
		return s
	if mask != "":
		# a plain metal that borrows a photographic set without a table entry of its own
		var src := mask.split("_")[0]
		var maps := {}
		for k in ["Color", "Roughness", "NormalGL", "Metalness"]:
			var f := "%s_1K-JPG_%s.%s" % [src, k, "webp" if k == "Color" else "jpg"]
			if ResourceLoader.exists(TEX + f):
				maps[k] = f
		return _pbr({"tint": [1.0, 0.86, 0.62], "metal": true, "rough_mul": 1.4}, maps)

	var m := StandardMaterial3D.new()
	var u: Dictionary = e.get("unreal", {})
	var c: Array = u.get("color", e.get("color", [0.8, 0.8, 0.8, 1.0]))
	m.albedo_color = Color(c[0], c[1], c[2])
	m.metallic = u.get("metallic", e.get("metallic", 0.0))
	m.roughness = u.get("rough", e.get("rough", 0.5))
	m.metallic_specular = 0.5
	var emit: float = u.get("emit", e.get("emit", 0.0))
	if emit > 0.0:
		var ec: Array = e.get("emit_color", c) if not u.has("emit") else c
		m.emission_enabled = true
		m.emission = Color(ec[0], ec[1], ec[2])
		m.emission_energy_multiplier = emit
	if e.get("coat", 0.0) > 0.0:
		m.clearcoat_enabled = true
		m.clearcoat = e.coat
		m.clearcoat_roughness = e.get("coat_rough", 0.05)
	if e.get("transmission", 0.0) > 0.5:
		# clear glass: Godot's lit transparency keeps reflections at full strength, which turns a flat
		# pane milky, so glass has a small shader of its own
		var g := ShaderMaterial.new()
		g.shader = GLASS
		g.set_shader_parameter("tint", Vector3(c[0], c[1], c[2]))
		return g
	if mat_name == "M_Flame" or mat_name == "M_SkyCard":
		m.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		m.albedo_color = Color(c[0], c[1], c[2]) * (emit if mat_name == "M_SkyCard" else 6.0)
	return m


func _build_materials() -> void:
	for mat_name: String in data.materials:
		var e: Dictionary = data.materials[mat_name]
		materials[mat_name] = _pbr(e, e.maps) if e.kind == "tex" else _flat(mat_name, e)
		if mat_name in TWO_SIDED and materials[mat_name] is ShaderMaterial:
			var both := Shader.new()
			both.code = PBR.code.replace("shader_type spatial;", "shader_type spatial;
render_mode cull_disabled;")
			materials[mat_name].shader = both


# ---------------------------------------------------------------------------------------------- lights
func _aim(n: Node3D, pos: Vector3, dir: Vector3) -> void:
	var up := Vector3.UP if absf(dir.normalized().dot(Vector3.UP)) < 0.98 else Vector3.FORWARD
	n.look_at_from_position(pos, pos + dir, up)


func _build_lights() -> void:
	var L: Dictionary = data.lights

	# the lamp over the table: the key light, warm, with a soft-edged shadow
	var key := SpotLight3D.new()
	key.name = "Key_Lamp"
	add_child(key)
	_aim(key, b2g(L.Key_Lamp.loc), b2g(L.Key_Lamp.dir))
	key.light_color = Color(1.0, 0.78, 0.55)
	key.light_energy = 15.0
	key.spot_range = 5.0
	key.spot_angle = 26.0
	key.spot_angle_attenuation = 0.6
	key.spot_attenuation = 1.6
	key.light_size = 0.05
	key.light_specular = 0.5
	key.shadow_enabled = true
	key.shadow_bias = 0.02
	key.shadow_normal_bias = 0.6
	key.shadow_blur = 1.2
	lights.key = key

	# the candle
	var candle := OmniLight3D.new()
	candle.name = "Candle_Light"
	add_child(candle)
	candle.position = b2g(L.Candle_Light.loc)
	candle.light_color = Color(1.0, 0.55, 0.2)
	candle.light_energy = 0.55
	candle.omni_range = 1.6
	candle.omni_attenuation = 1.8
	candle.light_size = 0.008
	candle.shadow_enabled = true
	candle.shadow_bias = 0.02
	lights.candle = candle

	# a low warm fill from the player's side, so the front face never goes black
	var fill := SpotLight3D.new()
	fill.name = "Fill"
	add_child(fill)
	_aim(fill, b2g(L.Fill.loc), b2g(L.Fill.dir))
	fill.light_color = Color(1.0, 0.85, 0.7)
	fill.light_energy = 3.2
	fill.spot_range = 4.0
	fill.spot_angle = 40.0
	fill.spot_attenuation = 1.0
	fill.light_specular = 0.3
	fill.shadow_enabled = false
	lights.fill = fill

	# the moon through the window. It throws the window's bars across the room and the table, but not
	# across the casket: the casket is lit instead by an unshadowed copy of it, as an even cool wash.
	var moon_dir := b2g(L.Moon_Sun.dir)
	var moon := DirectionalLight3D.new()
	moon.name = "Moon"
	add_child(moon)
	_aim(moon, Vector3.ZERO, moon_dir)
	moon.light_color = Color(0.6, 0.74, 1.0)
	moon.light_energy = 1.5
	moon.light_angular_distance = 1.2
	moon.shadow_enabled = true
	moon.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_4_SPLITS
	moon.directional_shadow_max_distance = 12.0
	moon.shadow_bias = 0.03
	moon.shadow_normal_bias = 1.0
	moon.light_cull_mask = LAYER_ROOM
	lights.moon = moon

	var wash := DirectionalLight3D.new()
	wash.name = "Moon_Wash"
	add_child(wash)
	_aim(wash, Vector3.ZERO, moon_dir)
	wash.light_color = Color(0.6, 0.74, 1.0)
	wash.light_energy = 0.8
	wash.light_specular = 0.6
	wash.shadow_enabled = false
	wash.light_cull_mask = LAYER_CASKET
	lights.wash = wash


func _build_environment() -> void:
	env = Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.002, 0.003, 0.006)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.32, 0.36, 0.5)
	env.ambient_light_energy = 0.12
	env.reflected_light_source = Environment.REFLECTION_SOURCE_BG
	env.tonemap_mode = Environment.TONE_MAPPER_ACES
	env.tonemap_exposure = 1.0
	env.tonemap_white = 6.0
	env.ssao_enabled = true
	env.ssao_radius = 0.06
	env.ssao_intensity = 1.6
	env.ssil_enabled = true
	env.ssil_radius = 0.4
	env.sdfgi_enabled = true
	env.sdfgi_min_cell_size = 0.02
	env.sdfgi_cascades = 4
	env.sdfgi_use_occlusion = true
	env.sdfgi_energy = 1.0
	env.ssr_enabled = true
	env.ssr_max_steps = 96
	env.glow_enabled = true
	env.glow_intensity = 0.28
	env.glow_bloom = 0.03
	env.glow_hdr_threshold = 1.8
	env.glow_hdr_luminance_cap = 6.0
	env.volumetric_fog_enabled = true
	env.volumetric_fog_density = 0.02
	env.volumetric_fog_albedo = Color(0.8, 0.86, 1.0)
	env.volumetric_fog_length = 12.0
	env.volumetric_fog_ambient_inject = 0.0
	var we := WorldEnvironment.new()
	we.environment = env
	add_child(we)

	# what the brass reflects: the room, captured once
	var probe := ReflectionProbe.new()
	probe.name = "RoomProbe"
	add_child(probe)
	probe.position = Vector3(0.0, 0.55, 0.2)
	probe.size = Vector3(5.7, 3.3, 5.4)
	probe.origin_offset = Vector3(0.0, -0.1, 0.5)
	probe.box_projection = true
	probe.interior = true
	probe.update_mode = ReflectionProbe.UPDATE_ONCE
	probe.ambient_mode = ReflectionProbe.AMBIENT_DISABLED
	probe.intensity = 1.0
