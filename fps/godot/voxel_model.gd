extends RefCounted

static var models := {}

static func read_voxels(path: String) -> PackedByteArray:
	return FileAccess.get_file_as_bytes(path).decompress_dynamic(16000000, FileAccess.COMPRESSION_GZIP)

static func voxel_center(data: PackedByteArray, offset: int) -> Vector3:
	return Vector3(data.decode_s16(offset),data.decode_s16(offset+2),data.decode_s16(offset+4))/8192

static func get_model(image_id: String) -> MultiMesh:
	if models.has(image_id):
		return models[image_id]
	var path := "res://data/vehicles/%s.bin" % image_id
	if not FileAccess.file_exists(path):
		models[image_id] = null
		return null
	var data := read_voxels(path)
	var cube := BoxMesh.new()
	cube.size = Vector3.ONE * data.decode_float(0)
	var material := StandardMaterial3D.new()
	material.vertex_color_use_as_albedo = true
	cube.material = material
	var model := MultiMesh.new()
	model.transform_format = MultiMesh.TRANSFORM_3D
	model.use_colors = true
	model.mesh = cube
	model.instance_count = (data.size()-4)/9
	for i in model.instance_count:
		var offset := 4+i*9
		var pos := voxel_center(data,offset)
		model.set_instance_transform(i,Transform3D(Basis.IDENTITY,pos))
		model.set_instance_color(i,Color8(data[offset+6],data[offset+7],data[offset+8]))
	models[image_id] = model
	return model

static var airframe_shapes := {}

static func airframe_shape(image_id: String) -> ConvexPolygonShape3D:
	if airframe_shapes.has(image_id):
		return airframe_shapes[image_id]
	var centers := PackedVector3Array()
	var data := read_voxels("res://data/vehicles/%s.bin" % image_id)
	for offset in range(4,data.size(),9):
		centers.append(voxel_center(data,offset))
	var shape := ConvexPolygonShape3D.new()
	shape.points = centers
	# Include the volume of the outer voxels around their centre points.
	shape.margin = data.decode_float(0) * 0.5
	airframe_shapes[image_id] = shape
	return shape
