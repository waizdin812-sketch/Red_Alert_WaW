extends Node3D

var legs: Array[Node3D] = []
var arms: Array[Node3D] = []
var upper_body: Node3D
var muzzle: MeshInstance3D

func block(parent: Node3D, at: Vector3, size: Vector3, tint: Color):
	var shape := BoxMesh.new()
	shape.size = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = tint
	var part := MeshInstance3D.new()
	part.mesh = shape
	part.material_override = mat
	parent.add_child(part)
	part.position = at

func joint(at: Vector3) -> Node3D:
	var pivot := Node3D.new()
	add_child(pivot)
	pivot.position = at
	return pivot

func configure(image: String):
	var agent := image == "irgc"
	var uniform := Color("#48544a") if agent else Color("#9b895d")
	var trim := Color("#49483e") if image != "weedguy2" else Color("#536b7b")
	var leather := Color("#393330")
	upper_body = joint(Vector3(0,0,0))
	block(upper_body,Vector3(0,0.49,0),Vector3(0.22,0.26,0.13),uniform)
	block(upper_body,Vector3(0,0.39,0),Vector3(0.225,0.037,0.14),leather)
	block(upper_body,Vector3(0,0.68,0),Vector3(0.14,0.15,0.13),Color("#b48a69"))
	block(upper_body,Vector3(0,0.761,0),Vector3(0.16,0.055,0.15),trim)
	if agent:
		block(upper_body,Vector3(0,0.62,-0.056),Vector3(0.15,0.075,0.05),leather)
		block(upper_body,Vector3(0.11,0.40,0.025),Vector3(0.072,0.12,0.105),trim)
	else:
		block(upper_body,Vector3(0,0.51,0.095),Vector3(0.19,0.24,0.10),trim)
		for side: int in [-1,1]:
			block(upper_body,Vector3(side*0.072,0.51,-0.067),Vector3(0.027,0.22,0.022),trim)
	for side: int in [-1,1]:
		var leg := joint(Vector3(side*0.06,0.37,0))
		legs.append(leg)
		var thigh := MeshInstance3D.new()
		thigh.mesh = _limb_mesh()
		thigh.material_override = _uniform_material(trim)
		thigh.position.y = -0.15
		thigh.scale = Vector3(0.089,0.30,0.104)
		leg.add_child(thigh)
		block(leg,Vector3(0,-0.32,-0.018),Vector3(0.10,0.085,0.15),leather)
		var arm := joint(Vector3(side*0.136,0.58,0))
		arms.append(arm)
		block(upper_body,Vector3(side*0.136,0.49,0),Vector3(0.068,0.20,0.079),uniform)
		block(upper_body,Vector3(side*0.136,0.37,-0.01),Vector3(0.062,0.056,0.07),leather)
		block(arm,Vector3(0,-0.115,-0.005),Vector3(0.052,0.17,0.06),leather)
		block(arm,Vector3(0,-0.205,-0.075),Vector3(0.04,0.045,0.14),Color("#30333b"))
	block(upper_body,Vector3(0,-0.12,-0.19),Vector3(0.045,0.05,0.24),Color("#363b43"))
	block(upper_body,Vector3(0,-0.12,-0.32),Vector3(0.018,0.018,0.06),Color("#16191e"))
	var flash_mesh := SphereMesh.new()
	flash_mesh.radius = 0.055
	flash_mesh.height = 0.1
	muzzle = MeshInstance3D.new()
	muzzle.mesh = flash_mesh
	var flash_material := StandardMaterial3D.new()
	flash_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flash_material.albedo_color = Color("#ffb24a")
	flash_material.emission_enabled = true
	flash_material.emission = Color("#ff7b28")
	flash_material.emission_energy_multiplier = 2.0
	muzzle.material_override = flash_material
	muzzle.position = Vector3(0,-0.12,-0.37)
	muzzle.visible = false
	upper_body.add_child(muzzle)

func _limb_mesh() -> CapsuleMesh:
	var capsule := CapsuleMesh.new()
	capsule.radius = 0.5
	capsule.height = 1.6
	capsule.radial_segments = 7
	capsule.rings = 3
	return capsule

func _uniform_material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.92
	return material

func pose(stride: float, moving: bool, firing: bool):
	for index in 2:
		var swing := stride if index == 0 else -stride
		legs[index].rotation.x = swing
		arms[index].rotation.x = 0.38 if firing else (-swing*0.55 if moving else 0.0)
		arms[index].rotation.z = (-0.22 if index == 0 else 0.22) if firing else 0.0
	upper_body.rotation.x = -0.12 if firing else 0.0
	muzzle.visible = firing
	if firing:
		muzzle.scale = Vector3.ONE*randf_range(0.8,1.25)
