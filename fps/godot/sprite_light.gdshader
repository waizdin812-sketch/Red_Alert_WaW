shader_type spatial;
render_mode unshaded, cull_disabled;

uniform sampler2D sheet : source_color, filter_nearest;
uniform vec3 lighting;
uniform float center_height;
varying float gain;

void vertex() {
	float elevation = (MODEL_MATRIX[3].y - center_height) * 2.0;
	float brightness = clamp(lighting.x - lighting.y + lighting.z * elevation, 0.0, 2.0);
	gain = brightness / max(lighting.x, 0.0001);
	// Face the camera around the vertical axis while keeping the original sprite UVs.
	vec3 forward = normalize(vec3(INV_VIEW_MATRIX[2].x, 0.0, INV_VIEW_MATRIX[2].z) + vec3(0.0, 0.0, 0.00001));
	vec3 right = cross(vec3(0.0, 1.0, 0.0), forward);
	MODELVIEW_MATRIX = VIEW_MATRIX * mat4(vec4(right, 0.0), vec4(0.0, 1.0, 0.0, 0.0), vec4(forward, 0.0), MODEL_MATRIX[3]);
}

void fragment() {
	vec4 pixel = texture(sheet, UV);
	if (pixel.a < 0.5) { discard; }
	ALBEDO = pixel.rgb * gain;
}
