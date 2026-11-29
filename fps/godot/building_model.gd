extends RefCounted

const RESIDENTIAL_MODELS := [
	"res://assets/city_cc0/residential/casa_simples.glb",
	"res://assets/city_cc0/residential/casa_sobrado.glb",
	"res://assets/city_cc0/residential/casas_geminadas.glb",
	"res://assets/city_cc0/residential/predio_alto.glb",
	"res://assets/city_cc0/residential/predio_apartamentos.glb",
]

static func create(_texture: Texture2D, bounds: Vector3, image_id: String, forced_model := "") -> Node3D:
	if not image_id.begins_with("ca"):
		return null
	var scene_path: String = forced_model if not forced_model.is_empty() else RESIDENTIAL_MODELS[absi(image_id.hash()) % RESIDENTIAL_MODELS.size()]
	var packed_scene := load(scene_path) as PackedScene
	if not packed_scene:
		return null
	var instance := packed_scene.instantiate() as Node3D
	if not instance:
		return null
	var source_bounds := _combined_bounds(instance)
	if source_bounds.size.x <= 0.001 or source_bounds.size.z <= 0.001:
		instance.queue_free()
		return null
	var width_scale := bounds.x * 1.6 / source_bounds.size.x
	var depth_scale := bounds.z * 1.6 / source_bounds.size.z
	var horizontal_scale := minf(width_scale, depth_scale)
	var height_scale := bounds.y * 1.5 / source_bounds.size.y
	instance.scale = Vector3(horizontal_scale, height_scale, horizontal_scale)
	instance.position.x = -(source_bounds.position.x + source_bounds.size.x * 0.5) * horizontal_scale
	instance.position.z = -(source_bounds.position.z + source_bounds.size.z * 0.5) * horizontal_scale
	instance.position.y = -source_bounds.position.y * height_scale
	return instance

static func _combined_bounds(root: Node3D) -> AABB:
	var result := AABB()
	var has_mesh := false
	var pending: Array[Dictionary] = [{"node": root, "transform": Transform3D.IDENTITY}]
	while not pending.is_empty():
		var entry: Dictionary = pending.pop_back()
		var node: Node = entry.node
		var node_transform: Transform3D = entry.transform
		if node is MeshInstance3D and node.mesh:
			var mesh_bounds: AABB = node.mesh.get_aabb()
			var transformed := node_transform * mesh_bounds
			result = result.merge(transformed) if has_mesh else transformed
			has_mesh = true
		for child in node.get_children():
			if child is Node3D:
				pending.append({"node": child, "transform": node_transform * child.transform})
	return result
