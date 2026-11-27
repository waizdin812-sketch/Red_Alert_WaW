extends StaticBody3D

const CELL_PER_PIXEL := 1.41421356 / 60.0
static var placements: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/scenery.txt"))

func populate(map_name: String, heights: Dictionary, occupied: Dictionary):
	collision_layer = 2
	var groups: Dictionary = placements.get(map_name,{})
	var trunk := CylinderShape3D.new()
	trunk.radius = 0.14
	trunk.height = 0.85
	for key: String in groups:
		var texture := load("res://data/scenery/%s.png" % key) as Texture2D
		var material := StandardMaterial3D.new()
		material.albedo_texture = texture
		material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
		material.billboard_mode = BaseMaterial3D.BILLBOARD_FIXED_Y
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		var quad := QuadMesh.new()
		quad.size = texture.get_size()*CELL_PER_PIXEL
		quad.material = material
		var batch := MultiMesh.new()
		batch.transform_format = MultiMesh.TRANSFORM_3D
		batch.mesh = quad
		batch.instance_count = groups[key].size()
		var count := 0
		for packed in groups[key]:
			var cell := Vector2i(int(packed)%1000,int(packed)/1000)
			if not heights.has(cell):
				continue
			var base := Vector3(cell.x+0.5,float(heights[cell])*0.5,cell.y+0.5)
			batch.set_instance_transform(count,Transform3D(Basis.IDENTITY,base+Vector3.UP*quad.size.y*0.5))
			count += 1
			if key.begins_with("tree") or key.begins_with("ntree") or key.begins_with("lt_") or key.begins_with("pole"):
				var collision := CollisionShape3D.new()
				collision.shape = trunk
				collision.position = base+Vector3.UP*trunk.height*0.5
				add_child(collision)
				occupied[cell] = int(occupied.get(cell,0))+1
		batch.visible_instance_count = count
		var instances := MultiMeshInstance3D.new()
		instances.multimesh = batch
		add_child(instances)
