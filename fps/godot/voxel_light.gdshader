shader_type spatial;

uniform float gain = 1.0;

void fragment() {
	ALBEDO = COLOR.rgb * gain;
	ROUGHNESS = 1.0;
}
