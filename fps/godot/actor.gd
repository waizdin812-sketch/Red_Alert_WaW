extends StaticBody3D

signal attack_building(target)
signal left_scenario

var leave_after_route := false
var health: float
var full_health: float
var armor: String
static var all_actions: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/infantry-actions.txt"))
var actions := {}
var walking_for := 0.0
var walk_clock := 0.0
var fire_clock := -1.0
const FieldInfantry = preload("res://field_infantry.gd")
var field_model: FieldInfantry
var sprite: Sprite3D
var mission := ""
var crosses_water := false
var follows_ground_orders := false
var ground_waypoints: Array[Vector3] = []
var terrain_route := PackedVector2Array()
var foundation_extent := Vector2.ZERO
var route_revision := -1
var route_index := 0
var route_goal := Vector2i(-1,-1)
var guard_post: Vector3
var weapon_slots: Dictionary
var attack: Dictionary
var burst_fired := 0
var unit_rules: Dictionary
# Available WaW sprites using the same ArtMD infantry sequence as the absent SHP.
const SEQUENCE_FALLBACK := {"spawork":"slav", "ak01":"lic01", "ak02":"lid01",
	"ak03":"lic01", "ak04":"jihad2", "ak05":"lid01", "ak06":"lic01"}

var friendly := false
var counts_for_victory := true
var vehicle_kill_value := 0.0
var vehicle_veterancy := 0.0
var passenger_slot := ""
var passenger_weapon: Dictionary
var airborne := false
var flight_targets: Array = []
var type_code: String
var flight_route: Array[Vector3] = []
const Ammunition = preload("res://ammunition.gd")
var magazine: Ammunition
var is_structure := false
var charge_planted := false
var movement_shape: CollisionShape3D
var distant_visual: MultiMeshInstance3D
var vehicle_visual: MultiMeshInstance3D
var height_lighting: Vector3
var is_vehicle := false
var attack_delay := 0.0
var eye_height := 0.55

static func can_cross_water(rules: Dictionary) -> bool:
	return rules.get("speedtype","foot") in ["amphibious","hover","winged","float"] or rules.get("jumpjet","no") in ["yes","true","1"]

func configure(unit: Dictionary, rules: Dictionary, building_image := "", foundation: Array = []):
	follows_ground_orders = unit.category == "infantry" or (unit.category == "units" and rules.get("naval","no") not in ["yes","true","1"] and rules.get("speedtype","track") in ["track","wheel"])
	mission = unit.get("mission","")
	crosses_water = can_cross_water(rules)
	type_code = unit.unit_type
	unit_rules = rules
	magazine = Ammunition.new(rules)
	set_physics_process(false)
	is_structure = unit.category == "structures"
	is_vehicle = unit.category == "units"
	collision_layer = 2
	var size := Vector3(0.35, 0.82, 0.35)
	var color := Color("#927953")
	match unit.category:
		"units":
			size = Vector3(0.9, 0.72, 1.2)
			color = Color("#657657")
		"structures":
			size = Vector3(1.8, 1.9, 1.8)
			color = Color("#857969")
		"aircraft":
			size = Vector3(1.2, 0.45, 1.05)
			color = Color("#738996")
	var building_texture: Texture2D
	if unit.category == "structures":
		if foundation.size() == 2:
			size.x = float(foundation[0])
			size.z = float(foundation[1])
		if not building_image.is_empty():
			building_texture = load("res://data/structures/%s.png" % building_image)
			if building_texture:
				# A 60 px tile diagonal corresponds to sqrt(2) world cells.
				size.y = building_texture.get_height()*sqrt(2.0)/60.0
	if is_structure:
		foundation_extent = Vector2(size.x,size.z)*0.5
	eye_height = size.y*0.7
	armor = rules.get("armor","none")
	full_health = float(rules.get("strength",100))
	health = maxf(1, full_health*float(unit.health_fraction))
	var visual := MeshInstance3D.new()
	var collision := CollisionShape3D.new()
	if unit.category == "infantry":
		var capsule := CapsuleMesh.new()
		capsule.radius = size.x/2
		capsule.height = size.y
		visual.mesh = capsule
		var shape := CapsuleShape3D.new()
		shape.radius = capsule.radius
		shape.height = capsule.height
		collision.shape = shape
	else:
		var box := BoxMesh.new()
		box.size = size
		visual.mesh = box
		var shape := BoxShape3D.new()
		shape.size = size
		collision.shape = shape
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	visual.material_override = material
	collision.position.y = size.y/2
	visual.position = collision.position
	var image_id: String = rules.get("image",unit.unit_type)
	if unit.category == "infantry" and not all_actions.has(image_id):
		image_id = SEQUENCE_FALLBACK.get(image_id,image_id)
	var path := "res://data/infantry/%s.png" % image_id
	if not building_image.is_empty():
		path = "res://data/structures/%s.png" % building_image
	if (unit.category == "infantry" or not building_image.is_empty()) and ResourceLoader.exists(path):
		sprite = Sprite3D.new()
		sprite.texture = building_texture if building_texture else load(path)
		sprite.hframes = 8 if unit.category == "infantry" else 1
		if unit.category == "infantry":
			actions = all_actions.get(image_id,{})
			var rows := 0
			for span in actions.values():
				rows = maxi(rows,int(span[0])+int(span[1]))
			sprite.vframes = maxi(rows,1)
		sprite.billboard = BaseMaterial3D.BILLBOARD_FIXED_Y
		sprite.pixel_size = size.y * sprite.vframes / sprite.texture.get_height()
		sprite.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		sprite.position = visual.position
		add_child(sprite)
		visual.free()
	elif unit.category == "infantry" and image_id in ["weedguy","weedguy2","irgc"]:
		field_model = FieldInfantry.new()
		field_model.configure(image_id)
		add_child(field_model)
		visual.free()
	else:
		var model: MultiMesh
		if unit.category in ["units","aircraft"]:
			model = preload("res://voxel_model.gd").get_model(image_id)
		if model:
			var vehicle := MultiMeshInstance3D.new()
			vehicle_visual = vehicle
			vehicle.multimesh = model
			vehicle.scale = Vector3.ONE * maxf(size.x,size.z)
			add_child(vehicle)
			var distant := preload("res://voxel_model.gd").get_model(image_id+".distant")
			if distant:
				distant_visual = MultiMeshInstance3D.new()
				distant_visual.multimesh = distant
				distant_visual.scale = vehicle.scale
				vehicle.visibility_range_end = 9.0
				vehicle.visibility_range_end_margin = 0.0
				distant_visual.visibility_range_begin = vehicle.visibility_range_end
				distant_visual.visibility_range_begin_margin = 0.0
				add_child(distant_visual)
			if unit.category == "aircraft":
				collision.shape = preload("res://voxel_model.gd").airframe_shape(image_id)
				collision.scale = vehicle.scale
				collision.position = Vector3.ZERO
			visual.free()
		else:
			add_child(visual)
		set_process(false)
	movement_shape = collision
	add_child(collision)

func enable_vehicle_lighting(light: Vector3):
	height_lighting = light
	var material := ShaderMaterial.new()
	material.shader = preload("res://voxel_light.gdshader")
	vehicle_visual.material_override = material
	if distant_visual:
		distant_visual.material_override = material
	set_notify_transform(true)

func _notification(what: int):
	if what == NOTIFICATION_TRANSFORM_CHANGED and vehicle_visual and vehicle_visual.material_override and is_inside_tree():
		var elevation := global_position.y*2.0
		var brightness := clampf(height_lighting.x-height_lighting.y+height_lighting.z*elevation,0,2)
		vehicle_visual.material_override.set_shader_parameter("gain",brightness/maxf(0.0001,height_lighting.x))

func _process(delta: float):
	if field_model:
		walk_clock = walk_clock+delta if walking_for>0 else 0.0
		walking_for = maxf(0,walking_for-delta)
		field_model.pose(sin(walk_clock*12)*0.48,fire_clock>=0)
		if fire_clock>=0:
			fire_clock = -1 if fire_clock>=0.24 else fire_clock+delta
		return
	if sprite == null or sprite.hframes == 1:
		return
	var camera := get_viewport().get_camera_3d()
	if camera:
		var local_eye := to_local(camera.global_position)
		var row := 0
		if fire_clock >= 0 and actions.has("fireup"):
			var span: Array = actions.fireup
			row = int(span[0])+mini(int(fire_clock*15),int(span[1])-1)
			fire_clock += delta
			if fire_clock*15 >= int(span[1]):
				fire_clock = -1
		elif walking_for > 0 and actions.has("walk"):
			var span: Array = actions.walk
			row = int(span[0])+int(walk_clock*5)%int(span[1])
			walk_clock += delta
		else:
			walk_clock = 0
		walking_for = maxf(0,walking_for-delta)
		sprite.frame = row*8+posmod(roundi(atan2(local_eye.x, -local_eye.z)*4/PI),8)

func _physics_process(delta: float):
	if friendly:
		magazine.replenish(delta)
	var travel := float(unit_rules.get("speed",0))*0.5*delta
	while travel > 0 and not flight_route.is_empty():
		var destination := flight_route[0]
		var offset := destination-position
		if offset.x*offset.x+offset.z*offset.z > 0.000001:
			rotation.y = atan2(-offset.x,-offset.z)
		position = position.move_toward(destination,travel)
		travel -= offset.length()
		if position.is_equal_approx(destination):
			flight_route.pop_front()
			if not flight_targets.is_empty():
				var target = flight_targets.pop_front()
				if is_instance_valid(target) and not target.is_queued_for_deletion():
					attack_building.emit(target)
	if flight_route.is_empty() and leave_after_route:
		set_physics_process(false)
		left_scenario.emit()
		return
	if flight_route.is_empty() and not (friendly and magazine.capacity > 0):
		set_physics_process(false)
