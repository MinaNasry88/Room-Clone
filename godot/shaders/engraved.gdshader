// Engraved metal: the mask's blue channel is the filled engraving (dark enamel), the rest is bare metal.
shader_type spatial;

uniform sampler2D mask : filter_linear_mipmap_anisotropic, repeat_enable;
uniform vec3 metal_color : source_color = vec3(0.9, 0.7, 0.42);
uniform vec3 fill_color : source_color = vec3(0.02, 0.018, 0.03);
uniform float rough = 0.3;
// A silvered face is frosted, not polished: well under 1 here keeps it from mirroring the room.
uniform float metallic = 1.0;
// Silvering goes warm and dull toward the edges of a plate with age. "face" is the plate's rectangle in UV
// (left, top, right, bottom) and face_aspect its width over its height.
uniform float tarnish = 0.0;
uniform vec3 tarnish_color : source_color = vec3(0.6, 0.5, 0.36);
uniform vec4 face = vec4(0.0, 0.0, 1.0, 1.0);
uniform float face_aspect = 1.0;

void fragment() {
	float f = texture(mask, UV).b;
	vec3 metal = metal_color;
	if (tarnish > 0.0) {
		vec2 q = clamp((UV - face.xy) / (face.zw - face.xy), 0.0, 1.0);
		float edge = min(min(q.x, 1.0 - q.x) * face_aspect, min(q.y, 1.0 - q.y));    // in plate heights
		metal = mix(metal, metal * tarnish_color, tarnish * (1.0 - smoothstep(0.0, 0.42, edge)));
	}
	ALBEDO = mix(metal, fill_color, f);
	METALLIC = metallic * (1.0 - f);
	ROUGHNESS = mix(rough, 0.45, f);
}
