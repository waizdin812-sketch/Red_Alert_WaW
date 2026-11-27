extends Sprite3D

signal arrived(target, damage: float)

var target: Node3D
var damage: float
var speed: float
var arcing := false
var launch_position: Vector3
var flight_time := 0.0
var frame_rate := 15.0
var age := 0.0

func _ready():
	if texture == null:
		texture = preload("res://data/electball.png")
	hframes = 20
	pixel_size = 0.004
	billboard = BaseMaterial3D.BILLBOARD_ENABLED

func _physics_process(delta: float):
	age += delta
	if not is_instance_valid(target) or target.is_queued_for_deletion() or age > 10.0:
		queue_free()
		return
	frame = int(age * frame_rate) % hframes
	var destination := target.global_position + Vector3.UP * float(target.get("eye_height"))
	if arcing:
		if flight_time <= 0:
			flight_time = maxf(delta,launch_position.distance_to(destination) / speed)
		var progress := minf(age / flight_time,1.0)
		global_position = launch_position.lerp(destination,progress)
		global_position.y += launch_position.distance_to(destination) * progress * (1.0-progress)
	else:
		global_position = global_position.move_toward(destination, speed * delta)
	if global_position.is_equal_approx(destination):
		queue_free()
		arrived.emit(target, damage)
