shader_type canvas_item;
render_mode unshaded, blend_disabled;

uniform sampler2D battlefield : hint_screen_texture, repeat_disable, filter_nearest;
uniform vec3 tint = vec3(1.0);

void fragment() {
	COLOR = vec4(texture(battlefield, SCREEN_UV).rgb * tint, 1.0);
}
