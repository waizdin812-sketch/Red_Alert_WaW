shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D atlas : source_color, filter_linear;
uniform float ambient = 1.0;
uniform float ground = 0.0;
uniform float level = 0.0;
varying float elevation;

void vertex() {
	elevation = VERTEX.y * 2.0;
}

void fragment() {
	// The battlefield pass already applies the map's ambient light and RGB tint.
	float brightness = clamp(ambient - ground + level * elevation, 0.0, 2.0);
	ALBEDO = texture(atlas, UV).rgb * COLOR.rgb * (brightness / max(ambient, 0.0001));
}
