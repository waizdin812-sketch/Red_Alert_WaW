extends Control

enum Hit { MISS, DAMAGE, KILL }
var hit := Hit.MISS
var hit_time := 0.0

func show_hit(result: Hit):
	if result == Hit.MISS:
		return
	if hit_time <= 0 or result >= hit:
		hit = result
		hit_time = 0.25 if result == Hit.KILL else 0.14
		set_process(true)
		queue_redraw()

func _process(delta: float):
	hit_time -= delta
	if hit_time <= 0:
		hit = Hit.MISS
		set_process(false)
	queue_redraw()

var warp_progress := -1.0:
	set(value):
		if warp_progress != value:
			warp_progress = value
			queue_redraw()

var scoped := false:
	set(value):
		scoped = value
		queue_redraw()

func _ready():
	set_process(false)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

func _draw():
	var center := size * 0.5
	if scoped:
		var radius := minf(size.x,size.y)*0.45
		var far := size.length()
		for i in 96:
			var a := Vector2.from_angle(TAU*i/96)
			var b := Vector2.from_angle(TAU*(i+1)/96)
			draw_colored_polygon(PackedVector2Array([center+a*radius,center+b*radius,
					center+b*far,center+a*far]),Color(0.008,0.012,0.016,0.96))
		draw_arc(center,radius,0,TAU,96,Color.BLACK,3,true)
		for axis in [Vector2.UP,Vector2.DOWN,Vector2.LEFT,Vector2.RIGHT]:
			draw_line(center+axis*2,center+axis*radius,Color.BLACK,1)
			draw_line(center+axis*radius*0.56,center+axis*radius,Color.BLACK,3)
	else:
		for axis in [Vector2.UP,Vector2.DOWN,Vector2.LEFT,Vector2.RIGHT]:
			draw_line(center+axis*3,center+axis*9,Color(0,0,0,0.8),3)
			draw_line(center+axis*3,center+axis*8,Color.WHITE,1)
	draw_circle(center,1,Color.WHITE)
	if warp_progress >= 0:
		draw_arc(center,15,0,TAU,48,Color(0.05,0.13,0.16,0.85),3,true)
		if warp_progress > 0:
			draw_arc(center,15,-PI/2,-PI/2+TAU*warp_progress,48,Color("#86f0ff"),3,true)
	if hit != Hit.MISS:
		var tint := Color("#ffac60") if hit == Hit.KILL else Color.WHITE
		tint.a = clampf(hit_time*14,0,1)
		for i in 4:
			var axis := Vector2.from_angle(PI/4+i*PI/2)
			draw_line(center+axis*5,center+axis*12,Color(0,0,0,tint.a),4,true)
			draw_line(center+axis*5,center+axis*12,tint,2,true)
