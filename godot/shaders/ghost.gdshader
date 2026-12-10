// A thing that is not there: the shape of it shows only inside the Vesper Glass, which is a circle on the
// screen, as a shell of cold light that is brightest where it turns away from the eye.
shader_type spatial;
render_mode unshaded, blend_add, depth_draw_never, cull_back, shadows_disabled;

uniform vec3 color : source_color = vec3(0.62, 0.9, 1.0);
uniform float gain = 0.0;
uniform vec2 lens = vec2(0.5);     // centre of the glass, screen UV
uniform float lens_r = 0.0;        // its radius, as a fraction of the screen's height
uniform float aspect = 1.7778;

void vertex() {
	VERTEX += NORMAL * 0.0005;      // a hair outside the thing itself, for when the two stand together
}

void fragment() {
	float d = length((SCREEN_UV - lens) * vec2(aspect, 1.0));
	float m = 1.0 - smoothstep(lens_r * 0.74, lens_r * 0.83, d);
	if (lens_r < 0.001 || m < 0.01 || gain < 0.002) {
		discard;
	}
	float rim = pow(1.0 - clamp(dot(normalize(NORMAL), normalize(VIEW)), 0.0, 1.0), 2.0);
	float pulse = 0.85 + 0.15 * sin(TIME * 2.2);
	ALBEDO = color * (0.22 + 1.1 * rim) * m * pulse * gain;
}
