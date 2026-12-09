// Metal with a design cut into it. The metal is a photographic PBR set, as in pbr_tint. The mask's blue
// channel is where the graver has been, read as a hollow: its floor is darker and duller than the face, and
// its walls lean, so each line has a lit edge and a shadowed one, as a real cut does.
shader_type spatial;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D metal_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mask : hint_default_black, filter_linear_mipmap_anisotropic, repeat_disable;
uniform vec3 tint = vec3(1.0);
uniform float rough_mul = 1.0;
uniform float normal_strength = 1.0;
uniform float metal = 1.0;
uniform vec2 grain = vec2(1.0);             // how often the metal's own texture repeats across the plate's UVs
uniform vec2 mask_px = vec2(1024.0, 512.0); // the mask's size, to step one pixel across it
uniform float cut_depth = 0.5;              // how steeply the walls of the cut lean, for the lamps in the room
uniform float cut_shade = 0.28;             // how much darker its floor is than the face
uniform float cut_rough = 0.2;              // and how much duller: the floor is left as the graver made it
uniform float wall_shadow = 0.75;           // the wall turned from the light falls this far into shadow
uniform float wall_light = 0.7;             // the wall turned to it shows this much bright, bare metal
uniform vec2 light_from = vec2(-0.6, 0.8);  // the side the walls are lit from: x to the right, y up the plate

void fragment() {
	vec2 guv = UV * grain;
	vec3 c = texture(albedo_tex, guv).rgb * tint;
	float rough = clamp(texture(rough_tex, guv).r * rough_mul, 0.03, 1.0);
	vec3 n = texture(normal_tex, guv).rgb * 2.0 - 1.0;
	n.xy *= normal_strength;

	// the hollow, and its slope: stepped at least a screen pixel wide, so thin lines keep their two edges
	float m = texture(mask, UV).b;
	vec2 px = max(vec2(1.5) / mask_px, 0.6 * fwidth(UV));
	float dx = texture(mask, UV + vec2(px.x, 0.0)).b - texture(mask, UV - vec2(px.x, 0.0)).b;
	float dy = texture(mask, UV + vec2(0.0, px.y)).b - texture(mask, UV - vec2(0.0, px.y)).b;
	vec2 lean = vec2(dx, -dy);              // a wall faces into the cut; the plate's up is the picture's up
	n.xy += cut_depth * lean;

	// the floor of the cut, then shadow on the wall turned from the light and a bright edge on the other:
	// freshly cut metal, which scatters the light where the polished face would only mirror the room
	c *= 1.0 - cut_shade * m;
	float side = dot(lean, normalize(light_from)) * 2.0;
	float dark = clamp(-side, 0.0, 1.0);
	float bright = clamp(side, 0.0, 1.0);
	c *= 1.0 - wall_shadow * dark;
	c = mix(c, vec3(1.0), wall_light * bright);

	ALBEDO = c;
	ROUGHNESS = clamp(rough + cut_rough * m, 0.03, 1.0);
	METALLIC = metal * texture(metal_tex, guv).r * (1.0 - 0.75 * wall_light * bright);
	NORMAL_MAP = normalize(n) * 0.5 + 0.5;
	AO = 1.0 - 0.2 * m;
	AO_LIGHT_AFFECT = 0.5;
}
