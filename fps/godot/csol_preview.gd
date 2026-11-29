extends Node3D

const WEAPON_TEXTURE_PATH := "res://assets/csol_runtime/ak47_0.png"

func surface(color: Color, roughness := 0.72) -> StandardMaterial3D:
	var result := StandardMaterial3D.new()
	result.albedo_color = color
	result.roughness = roughness
	return result

func add_box(parent: Node3D, label: String, at: Vector3, size: Vector3, material: Material) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = mesh
	instance.material_override = material
	instance.position = at
	parent.add_child(instance)
	return instance

func add_segment(parent: Node3D, label: String, start: Vector3, finish: Vector3, radius: float, material: Material) -> void:
	var mesh := CapsuleMesh.new()
	mesh.radius = radius
	mesh.height = start.distance_to(finish) + radius * 2.0
	mesh.radial_segments = 12
	mesh.rings = 4
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = mesh
	instance.material_override = material
	instance.position = (start + finish) * 0.5
	instance.quaternion = Quaternion(Vector3.UP, start.direction_to(finish))
	parent.add_child(instance)

func build_ak47(parent: Node3D) -> void:
	var steel := surface(Color("#343a3e"), 0.38)
	var dark := surface(Color("#171b1d"), 0.42)
	var wood := surface(Color("#8a5634"), 0.8)
	var receiver := add_box(parent, "AK47 receiver", Vector3(0, -0.025, -0.075), Vector3(0.115, 0.105, 0.27), steel)
	var textured_steel := surface(Color.WHITE)
	var weapon_image := Image.load_from_file(WEAPON_TEXTURE_PATH)
	textured_steel.albedo_texture = ImageTexture.create_from_image(weapon_image)
	receiver.material_override = textured_steel
	add_box(parent, "AK47 buttstock", Vector3(0, -0.008, 0.152), Vector3(0.09, 0.105, 0.31), wood)
	add_box(parent, "AK47 upper handguard", Vector3(0, 0.04, -0.235), Vector3(0.085, 0.065, 0.25), wood)
	add_box(parent, "AK47 lower handguard", Vector3(0, -0.087, -0.205), Vector3(0.074, 0.085, 0.18), wood)
	var barrel_mesh := CylinderMesh.new()
	barrel_mesh.top_radius = 0.014
	barrel_mesh.bottom_radius = 0.014
	barrel_mesh.height = 0.48
	barrel_mesh.radial_segments = 16
	var barrel := MeshInstance3D.new()
	barrel.name = "AK47 barrel"
	barrel.mesh = barrel_mesh
	barrel.material_override = steel
	barrel.rotation.x = PI * 0.5
	barrel.position = Vector3(0, 0.018, -0.54)
	parent.add_child(barrel)
	add_box(parent, "AK47 front sight", Vector3(0, 0.055, -0.49), Vector3(0.025, 0.085, 0.035), dark)
	add_box(parent, "AK47 rear sight", Vector3(0, 0.065, -0.042), Vector3(0.026, 0.055, 0.04), dark)
	var magazine := add_box(parent, "AK47 curved magazine", Vector3(0, -0.18, -0.055), Vector3(0.085, 0.26, 0.12), dark)
	magazine.rotation.x = -0.22
	var mag_wood := add_box(parent, "Magazine wood panels", Vector3(0, -0.18, -0.055), Vector3(0.012, 0.22, 0.112), wood)
	mag_wood.rotation.x = -0.22
	var grip := add_box(parent, "AK47 pistol grip", Vector3(0, -0.16, 0.053), Vector3(0.075, 0.19, 0.09), dark)
	grip.rotation.x = -0.26
	add_box(parent, "AK47 trigger guard", Vector3(0, -0.107, -0.014), Vector3(0.075, 0.012, 0.086), steel)
	add_box(parent, "AK47 trigger", Vector3(0, -0.13, -0.006), Vector3(0.014, 0.042, 0.012), dark)
	for rib in 4:
		add_box(parent, "Handguard rib %d" % rib, Vector3(0, 0.076, -0.17 - rib * 0.041), Vector3(0.062, 0.012, 0.012), dark)
	add_box(parent, "AK47 muzzle brake", Vector3(0, 0.018, -0.79), Vector3(0.039, 0.038, 0.075), dark)

func build_hand(parent: Node3D, side: int, female: bool, skin: Material, sleeve: Material, glove: Material) -> void:
	var scale := 0.88 if female else 1.0
	var palm := Vector3(0.20, -0.12, -0.14) if side > 0 else Vector3(-0.115, -0.115, -0.30)
	var cuff := add_box(parent, "Uniform sleeve cuff", palm + Vector3(0, -0.005, 0.13), Vector3(0.135, 0.16, 0.25) * scale, sleeve)
	cuff.rotation.x = -0.18
	add_segment(parent, "Forearm", palm + Vector3(0, -0.005, 0.16), palm + Vector3(0, -0.025, 0.45), 0.078 * scale, sleeve)
	var hand := add_box(parent, "Gloved palm", palm, Vector3(0.118, 0.09, 0.16) * scale, glove)
	hand.rotation.x = -0.1
	for finger in 4:
		var spread := (float(finger) - 1.5) * 0.027 * scale
		var base := palm + Vector3(spread, -0.004, -0.07 * scale)
		var joint := base + Vector3(0, 0.006, -0.05 * scale)
		var finger_tip := joint + Vector3(-side * 0.014 * scale, 0.005, -0.058 * scale)
		add_segment(parent, "Finger %d first joint" % finger, base, joint, 0.017 * scale, glove)
		add_segment(parent, "Finger %d second joint" % finger, joint, finger_tip, 0.014 * scale, glove)
	var thumb_base := palm + Vector3(-side * 0.055 * scale, 0.005, -0.015)
	var thumb_tip := thumb_base + Vector3(-side * 0.062 * scale, 0.013, -0.078 * scale)
	add_segment(parent, "Thumb", thumb_base, thumb_tip, 0.023 * scale, glove)
	for seam in 3:
		add_box(parent, "Cuff seam %d" % seam, palm + Vector3(0, 0.075 * scale, 0.045 + seam * 0.012), Vector3(0.108, 0.009, 0.007) * scale, surface(Color("#b4a181")))

func build_loadout(label: String, female: bool, offset: float) -> void:
	var assembly := Node3D.new()
	assembly.name = label
	assembly.position = Vector3(offset, -0.09, -0.10)
	assembly.rotation.y = -0.82
	assembly.scale = Vector3.ONE * (0.92 if female else 1.0)
	add_child(assembly)
	build_ak47(assembly)
	var skin := surface(Color("#d5a27e") if female else Color("#bc8969"))
	var sleeve := surface(Color("#514c3c") if female else Color("#444c48"))
	var glove := surface(Color("#25292a"), 0.62)
	build_hand(assembly, 1, female, skin, sleeve, glove)
	build_hand(assembly, -1, female, skin, sleeve, glove)

func _ready() -> void:
	var environment := WorldEnvironment.new()
	var world := Environment.new()
	world.background_mode = Environment.BG_COLOR
	world.background_color = Color("#182433")
	environment.environment = world
	add_child(environment)
	var camera := Camera3D.new()
	add_child(camera)
	camera.position = Vector3(0.0, 0.42, 2.25)
	camera.fov = 42
	camera.look_at(Vector3(0.0, -0.11, -0.34), Vector3.UP)
	camera.current = true
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35, -25, 0)
	light.light_energy = 1.2
	add_child(light)
	var fill := OmniLight3D.new()
	fill.position = Vector3(-0.5, 0.7, 1.0)
	fill.light_energy = 0.75
	add_child(fill)
	build_loadout("Male loadout", false, -0.46)
	build_loadout("Female loadout", true, 0.46)
	for item in [["MALE HANDS", -0.46], ["FEMALE HANDS", 0.46]]:
		var title := Label3D.new()
		title.text = item[0]
		title.font_size = 40
		title.pixel_size = 0.0015
		title.modulate = Color("#e7edf2")
		title.position = Vector3(item[1], 0.42, -0.15)
		add_child(title)
	var floor := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(5, 5)
	floor.mesh = plane
	floor.rotation.x = -PI * 0.5
	floor.position.y = -0.49
	var floor_material := surface(Color("#263443"))
	floor.material_override = floor_material
	add_child(floor)
	await get_tree().create_timer(0.2).timeout
	await RenderingServer.frame_post_draw
	var image := get_viewport().get_texture().get_image()
	image.save_png("D:/wenjian/moxing/qt5/Red_Alert_WaW/fps/.temp/csol-ak47-runtime-preview.png")
	get_tree().quit()
