// Engraved metal as the Unreal build makes it (M_VesperEngraved): a photographic metal with its cuts filled
// with dark enamel, all read from one picture. The picture's blue is the enamel; its red and green are the
// lean of the cut's walls. The mesh's UVs address the picture; the metal's own texture repeats at "grain".
shader_type spatial;

uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D rough_tex : hint_roughness_r, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D metal_tex : hint_default_white, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D mask : hint_default_black, filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 tint = vec3(1.0);
uniform float rough_mul = 1.0;
uniform float normal_strength = 1.0;
uniform float metal = 1.0;
uniform vec2 grain = vec2(1.0);
uniform vec3 ink_color : source_color = vec3(0.085, 0.075, 0.105);
uniform float ink_rough = 0.42;
uniform float ink_specular = 0.08;      // enamel is a dull dielectric: brighter, it shines pale under the lamps
uniform float groove = 0.35;

void fragment() {
	vec2 guv = UV * grain;
	vec4 cut = texture(mask, UV);
	float ink = cut.b;

	ALBEDO = mix(texture(albedo_tex, guv).rgb * tint, ink_color, ink);
	ROUGHNESS = mix(clamp(texture(rough_tex, guv).r * rough_mul, 0.03, 1.0), ink_rough, ink);
	METALLIC = metal * texture(metal_tex, guv).r * (1.0 - ink);
	SPECULAR = mix(0.5, ink_specular, ink);

	// the metal's grain, flat under the enamel, plus the lean of the cut's walls
	// (the pictures are painted with their green running down the page)
	vec2 n = (texture(normal_tex, guv).rg * 2.0 - 1.0) * normal_strength * (1.0 - ink);
	n += (vec2(cut.r, 1.0 - cut.g) * 2.0 - 1.0) * groove;
	NORMAL_MAP = normalize(vec3(n, sqrt(max(0.0, 1.0 - min(dot(n, n), 1.0))))) * 0.5 + 0.5;
}
