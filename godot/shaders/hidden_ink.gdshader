// Writing that is not there: it glows only inside the Vesper Glass, which is a circle on the screen.
// As in the browser game, the page dims under the glass where the writing lies, so the signs stand out.
shader_type spatial;
render_mode unshaded, blend_premul_alpha, depth_draw_never, cull_disabled, shadows_disabled;

uniform sampler2D mask : filter_linear_mipmap, repeat_disable;
uniform vec3 color : source_color = vec3(0.5, 0.85, 1.0);
uniform float gain = 2.6;
uniform float shade = 0.74;        // how far the page dims behind the writing
uniform vec2 lens = vec2(0.5);     // centre of the glass, screen UV
uniform float lens_r = 0.0;        // its radius, as a fraction of the screen's height
uniform float aspect = 1.7778;

void fragment() {
	float d = length((SCREEN_UV - lens) * vec2(aspect, 1.0));
	float m = 1.0 - smoothstep(lens_r * 0.74, lens_r * 0.83, d);
	if (lens_r < 0.001 || m < 0.01) {
		discard;
	}
	vec4 t = texture(mask, UV);
	float pulse = 0.82 + 0.18 * sin(TIME * 2.2 + UV.x * 9.0 + UV.y * 5.0);
	// the dimming fades out toward the edge of the painted square, so no square shows
	float field = 1.0 - smoothstep(0.34, 0.5, max(abs(UV.x - 0.5), abs(UV.y - 0.5)));
	ALBEDO = color * (t.r + t.g * 0.3) * m * pulse * gain;
	ALPHA = shade * m * field;
}
