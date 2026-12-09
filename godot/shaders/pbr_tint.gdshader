// A photographic PBR set, tinted: the colour map (optionally drained of its own colour first) times a tint,
// roughness scaled, an optional metalness map, and a clear coat for polished wood.
shader_type spatial;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D metal_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint = vec3(1.0);
uniform float desat = 0.0;
uniform float rough_mul = 1.0;
uniform float normal_strength = 1.0;
uniform float metal = 0.0;
uniform float coat = 0.0;
uniform float coat_rough = 0.1;

void fragment() {
	vec3 c = texture(albedo_tex, UV).rgb;
	c = mix(c, vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), desat);
	ALBEDO = c * tint;
	ROUGHNESS = clamp(texture(rough_tex, UV).r * rough_mul, 0.03, 1.0);
	METALLIC = metal * texture(metal_tex, UV).r;
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
	CLEARCOAT = coat;
	CLEARCOAT_ROUGHNESS = coat_rough;
}
