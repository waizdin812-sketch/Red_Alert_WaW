extends Node3D

const MAP = preload("res://assets/maps/cf_dust.glb")
const HANDS = [
	preload("res://assets/viewmodels/ak47_male.glb"),
	preload("res://assets/viewmodels/ak47_female.glb")
]
const FIRE = preload("res://assets/audio/ak47-1.wav")
const RELOAD = preload("res://assets/audio/ak47_clipin.wav")
const UNIT := 0.0254
const VIEWMODEL_POSITION := Vector3(0.27, -0.15, -0.14)
const VIEWMODEL_YAW := deg_to_rad(96.0)
const VIEWMODEL_CLEARANCE := 0.9
const RELOAD_DURATION := 2.43
const OPPONENT = preload("res://assets/players/leet.glb")
const ANNA = preload("res://assets/players/black_anna.glb")

var player := CharacterBody3D.new()
var camera := Camera3D.new()
var weapon := Node3D.new()
var sound := AudioStreamPlayer.new()
var hud := Label.new()
var ammo := 30
var reserve := 90
var cooldown := 0.0
var reload_left := 0.0
var hand := 0
var spawn := Vector3.ZERO
var yaw := 0.0
var shot_count := 0
var weapon_animation: AnimationPlayer
var opponents: Array[CharacterBody3D] = []
var health := 100
var round_time := 90.0
var round_result := ""
var round_number := 0

func _ready() -> void:
	var world := MAP.instantiate()
	add_child(world)
	for mesh in world.find_children("*", "MeshInstance3D", true, false):
		mesh.create_trimesh_collision()
	var lighting := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color("#9bb7cb")
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#dfebff")
	environment.ambient_light_energy = 0.75
	lighting.environment = environment
	add_child(lighting)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-52, -32, 0)
	sun.light_energy = 0.75
	sun.shadow_enabled = true
	add_child(sun)

	var entries: Array = JSON.parse_string(FileAccess.get_file_as_string("res://assets/maps/cf_dust_spawns.json"))
	var point: PackedFloat64Array = String(entries[0].origin).split_floats(" ")
	spawn = Vector3(point[0], point[2], -point[1]) * UNIT
	yaw = deg_to_rad(float(String(entries[0].angles).split(" ")[1]) - 90.0)
	add_child(player)
	var collider := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.height = 1.72
	capsule.radius = 0.31
	collider.shape = capsule
	player.add_child(collider)
	player.add_child(camera)
	camera.position.y = 0.67
	camera.near = 0.04
	camera.fov = 78
	camera.current = true
	camera.add_child(weapon)
	_equip()
	add_child(sound)
	_respawn()
	call_deferred("_start_round")

	var overlay := CanvasLayer.new()
	add_child(overlay)
	overlay.add_child(hud)
	hud.position = Vector2(25, 24)
	hud.add_theme_font_size_override("font_size", 18)
	hud.add_theme_constant_override("outline_size", 6)
	var crosshair := Label.new()
	crosshair.text = "+"
	crosshair.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	crosshair.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	crosshair.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	crosshair.mouse_filter = Control.MOUSE_FILTER_IGNORE
	crosshair.add_theme_constant_override("outline_size", 4)
	overlay.add_child(crosshair)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

	if "--smoke-test" in OS.get_cmdline_user_args():
		_smoke_test()
	if "--capture" in OS.get_cmdline_user_args():
		await get_tree().create_timer(1.25).timeout
		if not opponents.is_empty():
			camera.look_at(opponents[0].global_position + Vector3.UP * 0.3)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_executable_path().get_base_dir().path_join("cf_dust.png"))
		get_tree().quit()

func _equip() -> void:
	for child in weapon.get_children():
		weapon.remove_child(child)
		child.free()
	var model := HANDS[hand].instantiate() as Node3D
	model.rotation.y = VIEWMODEL_YAW
	weapon.add_child(model)
	weapon_animation = null
	for node in model.find_children("*", "AnimationPlayer", true, false):
		weapon_animation = node
		break
	if weapon_animation:
		if not weapon_animation.animation_finished.is_connected(_finish_weapon_animation):
			weapon_animation.animation_finished.connect(_finish_weapon_animation)
		if reload_left > 0.0:
			_play_weapon_animation("reload")
			if weapon_animation.current_animation == "reload":
				weapon_animation.seek(RELOAD_DURATION - reload_left, true)
		else:
			_play_weapon_animation("idle1")
	weapon.position = VIEWMODEL_POSITION

func _play_weapon_animation(clip: StringName) -> void:
	if weapon_animation and weapon_animation.has_animation(clip):
		weapon_animation.play(clip)
		weapon_animation.seek(0.0)
		weapon_animation.advance(0.0)

func _finish_weapon_animation(_clip: StringName) -> void:
	_play_weapon_animation("idle1")

func _respawn() -> void:
	player.position = spawn
	player.velocity = Vector3.ZERO
	player.rotation.y = yaw
	camera.rotation.x = 0.0

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.physical_keycode:
			KEY_ESCAPE:
				Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
			KEY_V:
				hand = 1 - hand
				_equip()
			KEY_F5:
				_start_round()
			KEY_ENTER:
				if not round_result.is_empty():
					_start_round()
			KEY_R:
				_start_reload()
	if event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-event.relative.x * 0.002)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.002, -1.5, 1.5)

func _physics_process(delta: float) -> void:
	if round_number == 0:
		return
	if not round_result.is_empty():
		hud.text = "%s    |    ENTER  PLAY AGAIN" % round_result
		return
	round_time = maxf(0.0, round_time - delta)
	_update_opponents(delta)
	if health <= 0 or round_time <= 0.0:
		round_result = "ROUND LOST"
		return
	var direction := Vector3.ZERO
	if Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		direction.x = int(Input.is_physical_key_pressed(KEY_D)) - int(Input.is_physical_key_pressed(KEY_A))
		direction.z = int(Input.is_physical_key_pressed(KEY_S)) - int(Input.is_physical_key_pressed(KEY_W))
	direction = player.basis * direction.normalized()
	var speed := 2.4 if Input.is_physical_key_pressed(KEY_SHIFT) else 5.8
	player.velocity.x = move_toward(player.velocity.x, direction.x * speed, 38.0 * delta)
	player.velocity.z = move_toward(player.velocity.z, direction.z * speed, 38.0 * delta)
	player.velocity.y -= 18.0 * delta
	if player.is_on_floor() and Input.is_physical_key_pressed(KEY_SPACE) and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.velocity.y = 5.3
	player.move_and_slide()
	if player.position.y < spawn.y - 45.0:
		_respawn()
	cooldown = maxf(cooldown - delta, 0.0)
	if reload_left > 0.0:
		reload_left -= delta
		if reload_left <= 0.0:
			var rounds := mini(30 - ammo, reserve)
			ammo += rounds
			reserve -= rounds
	elif Input.mouse_mode == Input.MOUSE_MODE_CAPTURED and Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT):
		_fire()
	_update_viewmodel(delta)
	hud.text = "CF DUST    HP %d    AK-47 %02d / %02d    ENEMIES %d    %02d s%s\nWASD  MOVE    R  RELOAD    V  HANDS    F5  RESTART" % [
		health, ammo, reserve, opponents.size(), int(ceil(round_time)), "   RELOADING" if reload_left > 0.0 else ""
	]

func _start_round() -> void:
	for opponent in opponents:
		opponent.free()
	opponents.clear()
	round_number += 1
	round_result = ""
	round_time = 90.0
	health = 100
	ammo = 30
	reserve = 90
	reload_left = 0.0
	cooldown = 0.0
	_respawn()
	_play_weapon_animation("draw")
	var entries: Array = JSON.parse_string(FileAccess.get_file_as_string("res://assets/maps/cf_dust_spawns.json"))
	for index in [1, 2, 4]:
		var point := String(entries[index].origin).split_floats(" ")
		var opponent := CharacterBody3D.new()
		opponent.collision_layer = 2
		opponent.collision_mask = 3
		var collision := CollisionShape3D.new()
		var shape := CapsuleShape3D.new()
		shape.height = 1.72
		shape.radius = 0.31
		collision.shape = shape
		opponent.add_child(collision)
		var character_scene: PackedScene = ANNA if index == 2 else OPPONENT
		var character := character_scene.instantiate() as Node3D
		opponent.add_child(character)
		for animation in character.find_children("*", "AnimationPlayer", true, false):
			opponent.set_meta("animation", animation)
			break
		var start := Vector3(point[0], point[2], -point[1]) * UNIT
		var ground_query := PhysicsRayQueryParameters3D.create(start + Vector3.UP, start - Vector3.UP * 5.0, 1)
		ground_query.exclude = [player.get_rid()]
		var ground := get_world_3d().direct_space_state.intersect_ray(ground_query)
		if not ground.is_empty() and ground.normal.y > 0.5:
			start.y = ground.position.y + 0.9
		opponent.position = start
		opponent.set_meta("health", 72)
		opponent.set_meta("attack", 1.3)
		opponent.set_meta("phase", index * 1.0)
		opponent.set_meta("animation_state", "")
		add_child(opponent)
		opponents.append(opponent)
	player.collision_mask = 3

func _update_opponents(delta: float) -> void:
	for opponent in opponents:
		var eye := opponent.global_position + Vector3.UP * 0.47
		var offset := camera.global_position - eye
		var distance := offset.length()
		var direction := Vector3(offset.x, 0.0, offset.z).normalized()
		var phase := float(opponent.get_meta("phase")) + delta
		opponent.set_meta("phase", phase)
		var delay := maxf(0.0, float(opponent.get_meta("attack")) - delta)
		var motion := Vector3.ZERO
		var fired := false
		if distance < 25.0:
			var query := PhysicsRayQueryParameters3D.create(eye, player.global_position + Vector3.UP * 0.35, 1)
			query.exclude = [opponent.get_rid()]
			var hit := get_world_3d().direct_space_state.intersect_ray(query)
			if hit.get("collider") == player:
				if distance > 8.0:
					motion = direction * 2.7
				elif distance > 4.0:
					var strafe := direction.cross(Vector3.UP) * sin(phase * 1.4)
					motion = strafe * 1.35
				var target_yaw := atan2(direction.x, direction.z) - PI / 2
				opponent.rotation.y = lerp_angle(opponent.rotation.y, target_yaw, minf(1.0, delta * 7.0))
				if delay <= 0.0:
					health = maxi(0, health - 9)
					delay = 1.05
					fired = true
		var horizontal_velocity := Vector3(opponent.velocity.x, 0.0, opponent.velocity.z)
		var moving := motion.length_squared() > 0.04 or horizontal_velocity.length_squared() > 0.16
		_update_opponent_animation(opponent, fired, moving)
		opponent.set_meta("attack", delay)
		var acceleration := 9.0 if motion.length_squared() > 0.01 else 12.0
		opponent.velocity.x = move_toward(opponent.velocity.x, motion.x, acceleration * delta)
		opponent.velocity.z = move_toward(opponent.velocity.z, motion.z, acceleration * delta)
		opponent.velocity.y -= 18.0 * delta
		opponent.move_and_slide()

func _update_opponent_animation(opponent: CharacterBody3D, fired: bool, moving: bool) -> void:
	if not opponent.has_meta("animation"):
		return
	var animation: AnimationPlayer = opponent.get_meta("animation")
	if fired and animation.has_animation("ref_shoot_ak47"):
		animation.play("ref_shoot_ak47")
		opponent.set_meta("animation_state", "ref_shoot_ak47")
		return
	if animation.is_playing() and String(animation.current_animation) == "ref_shoot_ak47":
		return
	var next_state := "run" if moving else "ref_aim_ak47"
	if not animation.has_animation(next_state):
		next_state = "idle1"
	if String(opponent.get_meta("animation_state")) != next_state:
		if next_state == "run" or next_state == "ref_aim_ak47":
			animation.get_animation(next_state).loop_mode = Animation.LOOP_LINEAR
		animation.play(next_state)
		opponent.set_meta("animation_state", next_state)

func _start_reload() -> void:
	if reload_left > 0.0 or ammo == 30 or reserve == 0:
		return
	reload_left = RELOAD_DURATION
	_play_weapon_animation("reload")
	sound.stream = RELOAD
	sound.play()

func _aim_pixel() -> Vector2:
	return camera.get_viewport().get_visible_rect().get_center()

func _update_viewmodel(delta: float) -> void:
	var pixel := _aim_pixel()
	var eye := camera.project_ray_origin(pixel)
	var forward := camera.project_ray_normal(pixel)
	var probe := PhysicsRayQueryParameters3D.create(eye, eye + forward * VIEWMODEL_CLEARANCE, 1)
	probe.exclude = [player.get_rid()]
	var wall := get_world_3d().direct_space_state.intersect_ray(probe)
	var obstruction := 0.0
	if not wall.is_empty():
		obstruction = 1.0 - eye.distance_to(wall.position) / VIEWMODEL_CLEARANCE
	weapon.position.y = lerpf(weapon.position.y, VIEWMODEL_POSITION.y - obstruction * 0.55, minf(delta * 18.0, 1.0))
	weapon.position.z = move_toward(weapon.position.z, VIEWMODEL_POSITION.z, delta * 0.62)
	weapon.visible = obstruction < 0.8

func _fire() -> void:
	if cooldown > 0.0 or reload_left > 0.0:
		return
	if ammo == 0:
		_start_reload()
		return
	ammo -= 1
	shot_count += 1
	_play_weapon_animation("shoot1")
	cooldown = 0.1
	sound.stream = FIRE
	sound.play()
	weapon.position.z = VIEWMODEL_POSITION.z + 0.035
	var pixel := _aim_pixel()
	var origin := camera.project_ray_origin(pixel)
	var query := PhysicsRayQueryParameters3D.create(origin, origin + camera.project_ray_normal(pixel) * 120.0)
	query.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
		var victim = hit.collider
		if victim is CharacterBody3D and victim in opponents:
			var remaining := int(victim.get_meta("health")) - 36
			victim.set_meta("health", remaining)
			if remaining <= 0:
				opponents.erase(victim)
				victim.queue_free()
				if opponents.is_empty():
					round_result = "ROUND WON"
		var spark := OmniLight3D.new()
		spark.light_color = Color("#ffc485")
		spark.omni_range = 0.55
		add_child(spark)
		spark.global_position = hit.position + hit.normal * 0.06
		get_tree().create_timer(0.07).timeout.connect(spark.queue_free)
	camera.rotation.x = minf(camera.rotation.x + 0.009, 1.5)

func _smoke_test() -> void:
	await get_tree().create_timer(1.0).timeout
	if not player.is_on_floor():
		push_error("Player did not land on the imported BSP mesh")
		get_tree().quit(1)
		return
	_fire()
	_start_reload()
	hand = 1
	_equip()
	await get_tree().create_timer(2.6).timeout
	var passed := shot_count == 1 and ammo == 30 and reserve == 89 and opponents.size() == 3
	var took_damage := health < 100
	passed = passed and took_damage
	passed = passed and weapon_animation != null and weapon_animation.has_animation("reload")
	for opponent in opponents.duplicate():
		var target := camera.global_position - camera.global_basis.z * 1.2 - Vector3.UP * 0.25
		opponent.global_position = target
		await get_tree().physics_frame
		await get_tree().physics_frame
		camera.look_at(opponent.global_position)
		for shot in 2:
			cooldown = 0.0
			_fire()
	var won := round_result == "ROUND WON"
	_start_round()
	var restarted := round_number == 2 and opponents.size() == 3 and ammo == 30
	round_time = 0.0
	await get_tree().physics_frame
	await get_tree().physics_frame
	var lost := round_result == "ROUND LOST"
	passed = passed and won and restarted and lost
	print("SMOKE took_damage=", took_damage, " won=", won, " restarted=", restarted, " lost=", lost, " shots=", shot_count)
	await get_tree().create_timer(0.2).timeout
	get_tree().quit(0 if passed else 1)






