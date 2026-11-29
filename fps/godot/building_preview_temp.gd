extends SceneTree

const Actor = preload("res://actor.gd")

func _initialize() -> void:
	var window := get_root()
	var viewport := SubViewport.new()
	viewport.size = Vector2i(1280, 720)
	viewport.own_world_3d = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	window.add_child(viewport)
	var scene := Node3D.new()
	viewport.add_child(scene)
	var environment_node := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color("#b5c2cb")
	environment.ambient_light_energy = 0.7
	environment_node.environment = environment
	scene.add_child(environment_node)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -28, 0)
	sun.light_energy = 1.25
	scene.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(60, 60)
	ground.mesh = plane
	var ground_material := StandardMaterial3D.new()
	ground_material.albedo_color = Color("#667450")
	ground.material_override = ground_material
	ground.position.y = -0.04
	scene.add_child(ground)
	var actor := Actor.new()
	actor.configure({"category":"structures", "unit_type":"cahse01", "health_fraction":1.0, "mission":"sleep"},
		{"image":"cahse01", "strength":"100", "armor":"wood", "sight":"3"}, "cthse01-unittem", [3,2])
	actor.position = Vector3(0, 0, 4)
	actor.rotation.y = 0.38
	scene.add_child(actor)
	var camera := Camera3D.new()
	camera.position = Vector3(-1.8, 1.65, 0)
	camera.current = true
	camera.fov = 58
	scene.add_child(camera)
	camera.look_at_from_position(camera.position, Vector3(0, 1.1, 4), Vector3.UP)
	await process_frame
	await process_frame
	var image := viewport.get_texture().get_image()
	var error := image.save_png("D:/wenjian/moxing/qt5/Red_Alert_WaW/fps/.temp/civilian-house-fps-preview-new.png")
	print("SAVED", error, image.get_size())
	quit()


