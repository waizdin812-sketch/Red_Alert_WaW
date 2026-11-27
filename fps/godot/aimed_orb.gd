extends Sprite3D

signal collided(point: Vector3, collider: Object)

var direction: Vector3
var speed: float
var reach: float
var arc_span := 0.0
var minimum_range: float
var excluded: Array[RID] = []
var traveled := 0.0
var arrow_model: Node3D
var frame_rate := 15.0
var age := 0.0

func _ready():
	if is_instance_valid(arrow_model):
		add_child(arrow_model)
		return
	if texture == null:
		texture = preload("res://data/electball.png")
		hframes = 20
	pixel_size = 0.006
	billboard = BaseMaterial3D.BILLBOARD_ENABLED

func _physics_process(delta: float):
	age += delta
	frame = int(age * frame_rate) % hframes
	var step := minf(speed * delta, reach - traveled)
	var endpoint := global_position + direction * step
	if arc_span > 0:
		var before := traveled / arc_span
		var after := (traveled + step) / arc_span
		endpoint.y += arc_span * (after*(1.0-after) - before*(1.0-before))
	if is_instance_valid(arrow_model) and step > 0:
		arrow_model.quaternion = Quaternion(Vector3.FORWARD,global_position.direction_to(endpoint))
	var ray := PhysicsRayQueryParameters3D.create(global_position,endpoint)
	ray.exclude = excluded
	ray.hit_from_inside = true
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	if not hit.is_empty():
		queue_free()
		if traveled + global_position.distance_to(hit.position) >= minimum_range:
			collided.emit(hit.position,hit.collider)
		return
	global_position = endpoint
	traveled += step
	if traveled >= reach or step <= 0:
		queue_free()
