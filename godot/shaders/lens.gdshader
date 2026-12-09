// The Vesper Glass, as in the browser game: a round glass that follows the pointer. Inside it the scene is
// magnified, cooled and fringed at the rim; round it runs a knurled brass rim and a soft shadow.
shader_type canvas_item;

uniform sampler2D screen : hint_screen_texture, filter_linear, repeat_disable;
uniform vec2 lens = vec2(0.5);
uniform float lens_r = 0.0;
uniform float aspect = 1.7778;

void fragment() {
	vec2 uv = SCREEN_UV;
	vec2 asp = vec2(aspect, 1.0);
	vec2 d = (uv - lens) * asp;
	float r = lens_r > 0.001 ? length(d) / lens_r : 99.0;
	vec3 col;
	if (r < 1.0) {
		float k = mix(0.80, 0.84, r * r);
		vec2 suv = lens + (uv - lens) * k;
		vec2 dir = normalize(d + 1e-6) / asp;
		float ca = 0.0035 * r * r;
		col.r = texture(screen, suv + dir * ca).r;
		col.g = texture(screen, suv).g;
		col.b = texture(screen, suv - dir * ca).b;
		float l = dot(col, vec3(0.3, 0.6, 0.1));
		col = mix(col, l * vec3(0.50, 0.72, 1.20), 0.62) * 0.9;
		col *= 1.0 - 0.7 * smoothstep(0.80, 1.0, r);
		col += vec3(0.20, 0.42, 0.9) * 0.05 * pow(r, 5.0);
	} else {
		col = texture(screen, uv).rgb;
		if (r < 1.11) {
			float t = (r - 1.0) / 0.11;
			float bevel = sin(t * 3.14159);
			float ang = atan(-d.y, d.x);
			float spec = pow(max(0.0, sin(ang + 0.9)), 10.0) + 0.5 * pow(max(0.0, sin(ang + 3.9)), 18.0);
			float knurl = 0.85 + 0.15 * sin(ang * 140.0) * step(0.55, t);
			col = vec3(0.50, 0.33, 0.11) * (0.18 + 0.95 * bevel) * knurl + vec3(1.0, 0.86, 0.6) * spec * bevel * 1.4;
		} else if (r < 1.4) {
			col *= mix(0.45, 1.0, smoothstep(1.11, 1.4, r));
		}
	}
	COLOR = vec4(col, 1.0);
}
