// Glass that is meant to be seen: a spectacle lens lying on the table. Unlike the clear glass over the
// maze, it keeps a faint tint of its own, thickens toward the edge of sight, and takes a little of the
// room's reflection on its polished face (only a little: at full strength the lens turns milky).
shader_type spatial;
render_mode blend_mix, depth_draw_never, cull_back, shadows_disabled;

uniform vec3 tint : source_color = vec3(0.8, 0.93, 0.84);
uniform float face_on = 0.07;       // how much of it shows looked at squarely
uniform float edge_on = 0.45;       // and at a glancing angle

void fragment() {
	float f = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.5);
	ALBEDO = tint * 0.25;
	ALPHA = mix(face_on, edge_on, f);
	ROUGHNESS = 0.05;
	METALLIC = 0.0;
	SPECULAR = 0.22;
}
