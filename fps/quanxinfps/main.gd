extends Node3D

const MAP = preload("res://assets/maps/cf_dust.glb")
const HANDS = [
	preload("res://assets/viewmodels/ak47_male.glb"),
	preload("res://assets/viewmodels/ak47_female.glb")
]
const FIRE = preload("res://assets/audio/ak47-1.wav")
const RELOAD = preload("res://assets/audio/ak47_clipin.wav")
const UNIT := 0.0254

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
		await get_tree().create_timer(0.8).timeout
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(OS.get_executable_path().get_base_dir().path_join("cf_dust.png"))
		get_tree().quit()

func _equip() -> void:
	for child in weapon.get_children():
		weapon.remove_child(child)
		child.free()
	var model := HANDS[hand].instantiate() as Node3D
	model.rotation.y = PI / 2
	weapon.add_child(model)
	weapon_animation = model.find_child("*", true, false) as AnimationPlayer
	for node in model.find_children("*", "AnimationPlayer", true, false):
		weapon_animation = node
		break
	if weapon_animation:
		if not weapon_animation.animation_finished.is_connected(_finish_weapon_animation):
			weapon_animation.animation_finished.connect(_finish_weapon_animation)
		_play_weapon_animation("idle1")
	weapon.position = Vector3(0.18, -0.03, -0.10)

func _play_weapon_animation(clip: StringName) -> void:
	if weapon_animation and weapon_animation.has_animation(clip):
		weapon_animation.play(clip)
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
				_respawn()
			KEY_R:
				_start_reload()
	if event is InputEventMouseButton and event.pressed:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		player.rotate_y(-event.relative.x * 0.002)
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * 0.002, -1.5, 1.5)

func _physics_process(delta: float) -> void:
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
	weapon.position.z = move_toward(weapon.position.z, -0.10, delta * 0.62)
	hud.text = "CF DUST     AK-47     %02d / %02d%s\nWASD  MOVE    R  RELOAD    V  HANDS    F5  RESPAWN" % [
		ammo, reserve, "   RELOADING" if reload_left > 0.0 else ""
	]

func _start_reload() -> void:
	if reload_left > 0.0 or ammo == 30 or reserve == 0:
		return
	reload_left = 2.43
	_play_weapon_animation("reload")
	sound.stream = RELOAD
	sound.play()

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
	weapon.position.z += 0.035
	var origin := camera.global_position
	var query := PhysicsRayQueryParameters3D.create(origin, origin - camera.global_basis.z * 120.0)
	query.exclude = [player.get_rid()]
	var hit := get_world_3d().direct_space_state.intersect_ray(query)
	if not hit.is_empty():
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
	var passed := shot_count == 1 and ammo == 30 and reserve == 89 and weapon.get_child_count() == 1
	print("SMOKE floor=", player.is_on_floor(), " shots=", shot_count, " ammo=", ammo, " reserve=", reserve)
	get_tree().quit(0 if passed else 1)




