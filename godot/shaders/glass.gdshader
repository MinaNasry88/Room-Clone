// Clear glass over a mechanism: all but invisible face on, a faint cool sheen toward the edge of sight.
shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec3 tint : source_color = vec3(0.8, 0.9, 1.0);
uniform float face_on = 0.02;
uniform float edge_on = 0.3;

void fragment() {
	float f = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 4.0);
	ALBEDO = tint * mix(0.25, 0.6, f);
	ALPHA = mix(face_on, edge_on, f);
}
