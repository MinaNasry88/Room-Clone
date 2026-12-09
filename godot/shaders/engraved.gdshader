// Engraved metal: the mask's blue channel is the filled engraving (dark enamel), the rest is bare metal.
shader_type spatial;

uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 metal_color : source_color = vec3(0.9, 0.7, 0.42);
uniform vec3 fill_color : source_color = vec3(0.02, 0.018, 0.03);
uniform float rough = 0.3;

void fragment() {
	float f = texture(mask, UV).b;
	ALBEDO = mix(metal_color, fill_color, f);
	METALLIC = 1.0 - f;
	ROUGHNESS = mix(rough, 0.45, f);
}
