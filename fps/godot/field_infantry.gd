extends Node3D

var legs: Array[Node3D] = []
var arms: Array[Node3D] = []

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
	block(self,Vector3(0,0.49,0),Vector3(0.22,0.26,0.13),uniform)
	block(self,Vector3(0,0.39,0),Vector3(0.225,0.037,0.14),leather)
	block(self,Vector3(0,0.68,0),Vector3(0.14,0.15,0.13),Color("#b48a69"))
	block(self,Vector3(0,0.761,0),Vector3(0.16,0.055,0.15),trim)
	if agent:
		block(self,Vector3(0,0.62,-0.056),Vector3(0.15,0.075,0.05),leather)
		block(self,Vector3(0.11,0.40,0.025),Vector3(0.072,0.12,0.105),trim)
	else:
		block(self,Vector3(0,0.51,0.095),Vector3(0.19,0.24,0.10),trim)
		for side: int in [-1,1]:
			block(self,Vector3(side*0.072,0.51,-0.067),Vector3(0.027,0.22,0.022),trim)
	for side: int in [-1,1]:
		var leg := joint(Vector3(side*0.06,0.37,0))
		legs.append(leg)
		block(leg,Vector3(0,-0.15,0),Vector3(0.089,0.30,0.104),trim)
		block(leg,Vector3(0,-0.32,-0.018),Vector3(0.10,0.085,0.15),leather)
		var arm := joint(Vector3(side*0.136,0.58,0))
		arms.append(arm)
		block(arm,Vector3(0,-0.092,0),Vector3(0.068,0.20,0.079),uniform)
		block(arm,Vector3(0,-0.21,-0.01),Vector3(0.062,0.056,0.07),leather)

func pose(stride: float, firing: bool):
	for index in 2:
		var swing := stride if index == 0 else -stride
		legs[index].rotation.x = swing
		arms[index].rotation.x = 0.95 if firing else -swing
