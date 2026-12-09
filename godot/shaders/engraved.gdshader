// Engraved metal: the mask's blue channel is the filled engraving (dark enamel), the rest is bare metal.
// Its red and green channels are the relief of the cutting, which a plate may ask for with "groove".
shader_type spatial;

uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 metal_color : source_color = vec3(0.9, 0.7, 0.42);
uniform vec3 fill_color : source_color = vec3(0.02, 0.018, 0.03);
uniform float rough = 0.3;
uniform float fill_rough = 0.45;
uniform float groove = 0.0;         // how deep the relief reads: 0 leaves the plate flat

void fragment() {
	vec4 t = texture(mask, UV);
	float f = t.b;
	ALBEDO = mix(metal_color, fill_color, f);
	METALLIC = 1.0 - f;
	ROUGHNESS = mix(rough, fill_rough, f);
	if (groove > 0.0) {
		// the pictures are painted with their green running down the page
		vec2 lean = (vec2(t.r, 1.0 - t.g) * 2.0 - 1.0) * groove;
		NORMAL_MAP = normalize(vec3(lean, 1.0)) * 0.5 + 0.5;
	}
}
