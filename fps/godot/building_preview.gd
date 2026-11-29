extends SceneTree

const Actor = preload("res://actor.gd")

func _initialize() -> void:
	call_deferred("_build_scene")

func _build_scene() -> void:
	var environment := WorldEnvironment.new()
	var sky := Environment.new()
	sky.background_mode = Environment.BG_SKY
	sky.sky = Sky.new()
	sky.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	sky.ambient_light_color = Color("#b5c2cb")
	sky.ambient_light_energy = 0.7
	environment.environment = sky
	root.add_child(environment)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -28, 0)
	sun.light_energy = 1.25
	root.add_child(sun)
	var ground := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = Vector2(30, 30)
	ground.mesh = plane
	var ground_material := StandardMaterial3D.new()
	ground_material.albedo_color = Color("#667450")
	ground.material_override = ground_material
	ground.position.y = -0.04
	root.add_child(ground)
	var floor_body := StaticBody3D.new()
	var floor_shape := CollisionShape3D.new()
	var floor_box := BoxShape3D.new()
	floor_box.size = Vector3(30, 0.1, 30)
	floor_shape.shape = floor_box
	floor_shape.position.y = -0.05
	floor_body.add_child(floor_shape)
	root.add_child(floor_body)
	var actor := Actor.new()
	actor.configure({"category":"structures", "unit_type":"cabarn02", "health_fraction":1.0, "mission":"sleep"},
		{"image":"cabarn02", "strength":"100", "armor":"wood", "sight":"3"}, "ctbarn02-unittem", [2,2])
	actor.position = Vector3(0, 0, 7)
	actor.rotation.y = PI * 0.28
	root.add_child(actor)
	var camera := Camera3D.new()
	camera.position = Vector3(-2.4, 1.65, 0)
	camera.current = true
	camera.fov = 48
	root.add_child(camera)
	camera.look_at(Vector3(0, 1.7, 7), Vector3.UP)
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	var viewport_image := root.get_viewport().get_texture().get_image()
	viewport_image.save_png("res://../.temp/civilian-house-fps-preview.png")
	print("BUILDING_PREVIEW_SAVED=", ProjectSettings.globalize_path("res://../.temp/civilian-house-fps-preview.png"))
	quit()
