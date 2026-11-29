extends Node3D

# Original low-poly first-person artwork, in camera-relative coordinates.
const STEEL := Color("#465063")
const DARK := Color("#282e38")
const WOOD := Color("#935536")
const CSOL_WEAPONS := {
	"akm": "ak47",
	"cheak": "ak47",
	"ak47": "ak47",
	"m4a1": "m4a1",
	"awp": "awp",
	"mp5": "mp5",
	"m60": "m249",
	"para": "m249",
	"m249": "m249",
	"deagle": "deagle",
	"usp": "usp",
	"glock18": "glock18",
	"p90": "p90",
	"xm1014": "xm1014",
	"m3": "xm1014",
}
const CSOL_SUFFIXES := ["weapon", "e", "aa", "b"]
var materials := {}
var rest := Vector3(0.12, -0.099, -0.32)
var beam_emitter: MeshInstance3D
var recoil := 0.0
var gait := 0.0
var lower_jaw: Node3D
var electric_orb: Sprite3D
var orb_frame := 0.0
var csol_skeleton: Skeleton3D
var csol_animation: Dictionary = {}
var csol_animation_frame := 0.0
var csol_sequence_id := -1
var csol_idle_sequence_id := -1
var csol_sequence_loop := true
var csol_meshes: Array[MeshInstance3D] = []

func part(mesh: PrimitiveMesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var node := MeshInstance3D.new()
	if not materials.has(tint):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = tint
		mat.roughness = 0.82
		materials[tint] = mat
	node.mesh = mesh
	node.material_override = materials[tint]
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	node.position = at
	add_child(node)
	return node

func box(at: Vector3, size: Vector3, tint: Color) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	return part(mesh, at, tint)

func oval(at: Vector3, size: Vector3, tint: Color) -> MeshInstance3D:
	var mesh := SphereMesh.new()
	mesh.radial_segments = 12
	mesh.rings = 6
	var node := part(mesh, at, tint)
	node.scale = size
	return node

func tube(at: Vector3, radius: float, length: float, tint: Color) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = radius
	mesh.bottom_radius = radius
	mesh.height = length
	mesh.radial_segments = 12
	var node := part(mesh, at, tint)
	node.rotation.x = PI / 2
	return node

var hand_scale := 1.0

func hands(heavy: bool, sleeve: Color, paired := false, grip_center := Vector3(0.13,-0.04,0.02), support_z := -0.115):
	var leather := Color("#583b2d") if heavy else Color("#343731")
	var bulk := hand_scale * (1.22 if heavy else 1.0)
	for side in [1,-1]:
		var palm := Vector3(0.037,-0.052,0.064) if side == 1 else Vector3(-0.034,-0.041,support_z)
		if paired:
			palm = Vector3(side*grip_center.x,grip_center.y,grip_center.z)
		var offset := Vector3(side*0.042,-0.057,0.065)*bulk*0.67
		var cuff := oval(palm+offset, Vector3(0.073,0.085,0.17)*bulk,sleeve)
		cuff.rotation.z = side*0.33
		var elbow := Vector3(side*0.14,-0.20,0.32)
		var forearm := elbow-(palm+offset)
		var arm := oval(palm+offset+forearm*0.5,
				Vector3(0.078*bulk,0.083*bulk,forearm.length()+0.06),sleeve)
		arm.quaternion = Quaternion(Vector3.BACK,forearm.normalized())
		var glove := oval(palm,Vector3(0.070,0.077,0.087)*bulk,leather)
		glove.rotation.z = side*0.25
		var thumb := oval(palm+Vector3(-side*0.027,0.018,0.006)*bulk,
				Vector3(0.025,0.035,0.052)*bulk,leather.lightened(0.06))
		thumb.rotation.z = -side*0.55
		if heavy:
			var wrist := oval(palm+offset*0.60,Vector3(0.077,0.074,0.049)*bulk,leather.darkened(0.16))
			wrist.rotation.z = side*0.33
		for i in range(4):
			oval(palm+Vector3(-side*0.024,0.009-i*0.010,-0.025)*bulk,
				Vector3(0.042,0.014,0.023)*bulk,leather.lightened(0.045))

func anna_gauntlets():
	var leather := Color("#423e52")
	var sleeve := Color("#394463")
	for side: int in [-1,1]:
		var palm := Vector3(side*0.074,-0.043,-0.12 if side<0 else -0.018)
		var wrist := palm+Vector3(side*0.010,-0.008,0.042)
		var elbow := wrist+Vector3(side*0.09,-0.13,0.30)
		tapered_segment(elbow,wrist,0.041,0.022,sleeve)
		tapered_segment(wrist+Vector3.BACK*0.02,wrist,0.025,0.023,DARK)
		oval(palm,Vector3(0.061,0.030,0.089),leather)
		for i in 4:
			var spread := float(i)-1.5
			var knuckle := palm+Vector3(side*spread*0.012,0,-0.029)
			var joint := knuckle+Vector3(side*spread*0.004,0.004,-0.026)
			var tip := joint+Vector3(side*spread*0.004,-0.007,-[0.020,0.024,0.020,0.011][i])
			tapered_segment(knuckle,joint,0.0065,0.0058,leather)
			tapered_segment(joint,tip,0.0058,0.004,leather.lightened(0.08))
		tapered_segment(palm,palm+Vector3(-side*0.038,0.003,-0.022),0.010,0.0055,leather)
		oval(palm+Vector3.UP*0.012,Vector3(0.054,0.017,0.066),STEEL)
		var emitter := oval(palm+Vector3.UP*0.020,Vector3(0.028,0.012,0.043),Color("#55d8ff"))
		if side==1:
			beam_emitter = emitter

func paired_pistols(unit: String):
	rest = Vector3(0,-0.115,-0.26)
	position = rest
	var finish := Color("#88919a") if unit == "tany" else STEEL
	for side in [-1,1]:
		var x: float = side*0.13
		box(Vector3(x,-0.025,0.014),Vector3(0.031,0.06,0.038),DARK).rotation.x = -0.18
		box(Vector3(x,0.014,-0.045),Vector3(0.033,0.028,0.134),finish)
		tube(Vector3(x,0.015,-0.112),0.009,0.011,DARK)
		box(Vector3(x,0.031,-0.104),Vector3(0.007,0.008,0.006),DARK)
	hands(false,Color("#485143"),true)

func ak_rifle(partisan: bool):
	var furniture := Color("#765037") if partisan else Color("#995734")
	var sleeve := Color("#526044") if partisan else Color("#4b5354")
	box(Vector3(0,-0.012,0.103),Vector3(0.047,0.064,0.17),furniture).rotation.x = -0.12
	box(Vector3(0,0,-0.008),Vector3(0.044,0.048,0.16),STEEL)
	tube(Vector3(0,0.021,-0.006),0.020,0.155,DARK)
	box(Vector3(0,-0.049,0.037),Vector3(0.029,0.069,0.04),furniture).rotation.x = -0.21
	var magazine := Vector3(0,-0.021,-0.045)
	for angle: float in [0.05,0.23,0.42]:
		var step := Vector3(0,-cos(angle),-sin(angle))*0.028
		box(magazine+step*0.5,Vector3(0.029,0.034,0.044),DARK).rotation.x = angle
		magazine += step
	box(Vector3(0,-0.004,-0.14),Vector3(0.047,0.039,0.12),furniture)
	tube(Vector3(0,0.017,-0.144),0.014,0.106,furniture.lightened(0.07))
	tube(Vector3(0,0.004,-0.235),0.011,0.13,STEEL)
	box(Vector3(0,0.026,-0.277),Vector3(0.009,0.04,0.014),DARK)
	if partisan:
		# A cloth wrap distinguishes the guerrilla's handguard.
		for z: float in [-0.128,-0.145,-0.162]:
			box(Vector3(0,0.001,z),Vector3(0.05,0.052,0.012),Color("#6c7054"))
	hands(false,sleeve)

func marksman_rifle(hero: bool, arctic := false):
	var furniture := Color("#573b33") if hero else WOOD
	if arctic:
		furniture = Color("#667454")
		rest = Vector3(0.128,-0.082,-0.40)
		position = rest
		rotation.y = 0.12
	var finish := Color("#364047") if hero else STEEL
	var optic_x := -0.014
	# Leave the center of the stock open so its silhouette survives at hip height.
	box(Vector3(0,0.008,0.117),Vector3(0.049,0.031,0.16),furniture)
	tapered_segment(Vector3(0,-0.056,0.065),Vector3(0,-0.034,0.187),0.016,0.012,furniture)
	box(Vector3(0,-0.014,0.188),Vector3(0.053,0.074,0.018),DARK)
	box(Vector3.ZERO,Vector3(0.058,0.054,0.19),finish)
	box(Vector3(0,-0.044,0.051),Vector3(0.032,0.080,0.042),furniture).rotation.x = -0.22
	box(Vector3(0,-0.056,-0.046),Vector3(0.036,0.085,0.064),DARK).rotation.x = 0.13
	box(Vector3(0,0.002,-0.158),Vector3(0.049,0.045,0.15),furniture)
	for i in 4:
		box(Vector3(0,0.016,-0.11-i*0.029),Vector3(0.051,0.010,0.015),DARK)
	tube(Vector3(0,0.012,-0.331),0.010,0.23,finish)
	box(Vector3(optic_x,0.041,0),Vector3(0.027,0.036,0.066),DARK)
	tube(Vector3(optic_x,0.067,-0.011),0.018,0.164,DARK)
	tube(Vector3(optic_x,0.067,-0.084),0.025,0.052,finish)
	tube(Vector3(optic_x,0.067,0.074),0.020,0.008,Color("#456571"))
	hands(false,Color("#534853") if hero else Color("#525d46"))

func compact_smg():
	box(Vector3(0,0.0,0.081),Vector3(0.044,0.052,0.135),DARK)
	tube(Vector3(0,0.018,-0.051),0.024,0.18,STEEL)
	box(Vector3(0,-0.017,-0.109),Vector3(0.052,0.048,0.102),DARK)
	box(Vector3(0,-0.057,-0.053),Vector3(0.025,0.085,0.036),STEEL).rotation.x = -0.15
	tube(Vector3(0,0.015,-0.183),0.014,0.093,DARK)
	hands(false,Color("#485143"))

func demolition_pack():
	box(Vector3(0,-0.003,-0.084),Vector3(0.123,0.067,0.14),Color("#71704d"))
	for x in [-0.039,0.039]:
		box(Vector3(x,-0.002,-0.084),Vector3(0.016,0.072,0.143),DARK)
	box(Vector3(0,0.034,-0.084),Vector3(0.045,0.009,0.033),STEEL)
	hands(false,Color("#485143"),true,Vector3(0.074,-0.023,-0.064))

func field_device(weapon: String):
	var shell := Color("#546754")
	var screen := Color("#6edecc")
	if weapon in ["superrepair","miningore","aiguilleattack"]:
		hands(true,Color("#6b593e"))
		box(Vector3(0,-0.003,-0.09),Vector3(0.071,0.071,0.18),Color("#d29436"))
		tube(Vector3(0,0,-0.21),0.029,0.07,DARK)
		for side in [-1,1]:
			box(Vector3(side*0.019,0,-0.258),Vector3(0.013,0.026,0.06),STEEL)
		return
	hands(false,Color("#3e4a50"))
	box(Vector3(0,-0.01,-0.094),Vector3(0.118,0.051,0.151),shell)
	box(Vector3(-0.012,0.017,-0.091),Vector3(0.058,0.003,0.07),DARK)
	box(Vector3(-0.012,0.019,-0.091),Vector3(0.05,0.003,0.055),screen)
	for i in 3:
		oval(Vector3(0.036,0.019,-0.065-i*0.026),Vector3(0.012,0.007,0.012),WOOD)
	if weapon.ends_with("flare") or weapon=="bondemp":
		tube(Vector3(0.041,0,-0.213),0.005,0.13,STEEL)

func tapered_segment(start: Vector3, end: Vector3, base: float, tip: float, tint: Color):
	var mesh := CylinderMesh.new()
	mesh.bottom_radius = base
	mesh.top_radius = tip
	mesh.height = start.distance_to(end)
	mesh.radial_segments = 12
	mesh.rings = 0
	var segment := part(mesh,(start+end)*0.5,tint)
	segment.quaternion = Quaternion(Vector3.UP,start.direction_to(end))

func bow(crossbow: bool):
	var grip := Vector3(-0.025,-0.028,-0.116)
	var nock := Vector3(0.018,-0.024,0.049)
	var axis := Vector3.RIGHT if crossbow else Vector3(0.35,0.94,0)
	var breadth := 0.19 if crossbow else 0.23
	var limb := STEEL if crossbow else WOOD
	if crossbow:
		box(Vector3(0,-0.045,-0.070),Vector3(0.043,0.044,0.34),WOOD)
		grip = Vector3(0,-0.025,-0.20)
		nock = Vector3(0,-0.017,0.049)
	for signum: int in [-1,1]:
		var bend := grip+axis*signum*breadth*0.66
		var tip := grip+axis*signum*breadth+Vector3.BACK*0.055
		tapered_segment(grip,bend,0.013,0.008,limb)
		tapered_segment(bend,tip,0.008,0.004,limb)
		tapered_segment(tip,nock,0.0016,0.0016,Color("#d9c9a3"))
	arrow(nock,grip+Vector3.FORWARD*0.14)
	hands(false,Color("#646040"))

func arrow(nock: Vector3, point: Vector3):
	tapered_segment(nock,point,0.003,0.003,WOOD.lightened(0.25))
	tapered_segment(point,point+Vector3.FORWARD*0.022,0.009,0.001,STEEL)
	for side in [-1,1]:
		var feather := box(nock+Vector3(side*0.004,0.005,-0.022),Vector3(0.003,0.014,0.033),Color("#bb8463"))
		feather.rotation.z = -side*0.42

func animal_muzzle(canine: bool, grazer: bool, pale: bool):
	rest = Vector3(0,-0.15,-0.33)
	position = rest
	var coat := Color("#aa8258") if canine else Color("#798259")
	if pale:
		coat = Color("#7c817e")
	var breadth := 0.064 if canine else 0.094
	var length := 0.19 if canine else 0.24
	if grazer:
		breadth = 0.069
		length = 0.28
		coat = Color("#6c7671")
	if not canine:
		oval(Vector3(0,-0.004,0),Vector3(breadth*1.6,0.072,length),coat)
		if grazer:
			oval(Vector3(0,0.014,0.047),Vector3(0.072,0.065,0.11),coat.lightened(0.12))
		else:
			for side: int in [-1,1]:
				var ridge := oval(Vector3(side*0.048,0.024,0.023),Vector3(0.034,0.034,0.12),coat.darkened(0.18))
				ridge.rotation.y = side*0.17
	for side: int in [-1,1]:
		if canine:
			oval(Vector3(side*breadth*0.49,0,0),Vector3(breadth,0.061,length),coat)
		if not canine:
			oval(Vector3(side*breadth*0.38,0.021,-length*0.30),Vector3(0.012,0.009,0.021),DARK)
	if canine:
		oval(Vector3(0,0.021,-length*0.42),Vector3(0.065,0.043,0.052),Color("#2a2929"))
	lower_jaw = Node3D.new()
	lower_jaw.name = "LowerJaw"
	add_child(lower_jaw)
	lower_jaw.position = Vector3(0,-0.033,0.073)
	var chin := oval(Vector3(0,-0.012,-0.072),Vector3(breadth*1.52,0.042,length),coat.darkened(0.18))
	chin.reparent(lower_jaw,false)
	if not grazer:
		for side: int in [-1,1]:
			for i in 3:
				var tooth := Vector3(side*breadth*0.63,-0.018,-0.057+i*0.032)
				tapered_segment(tooth,tooth+Vector3.DOWN*(0.019 if i==0 else 0.010),0.006,0.001,Color("#d8cbb0"))

func elephant_head():
	rest = Vector3(0,-0.135,-0.22)
	position = rest
	var plate := Color("#596773")
	for side in [-1,1]:
		var root := Vector3(side*0.135,-0.072,0.04)
		var bend := Vector3(side*0.14,-0.047,-0.13)
		var point := Vector3(side*0.125,0.012,-0.235)
		oval(root,Vector3(0.086,0.081,0.11),plate)
		tapered_segment(root,bend,0.029,0.016,Color("#bcad88"))
		tapered_segment(bend,point,0.016,0.001,Color("#e0d4af"))
	var joints := [Vector3(0,-0.065,0.015),Vector3(0,-0.061,-0.07),
		Vector3(0,-0.076,-0.145),Vector3(0,-0.071,-0.21),Vector3(0,-0.043,-0.255)]
	for i in range(joints.size()-1):
		var radius := 0.047-i*0.006
		tapered_segment(joints[i],joints[i+1],radius,radius-0.006,plate)
		oval(joints[i],Vector3(radius*2.1,radius*2.1,0.027),DARK)

func chrono_rifle():
	hands(false,Color("#768997"))
	box(Vector3(0,-0.012,0.036),Vector3(0.066,0.067,0.17),STEEL)
	tube(Vector3(0,0.014,-0.131),0.024,0.19,Color("#66dadd"))
	for i in 4:
		tube(Vector3(0,0.014,-0.080-i*0.041),0.033,0.011,DARK)
	for side in [-1,1]:
		box(Vector3(side*0.033,0.009,-0.163),Vector3(0.011,0.019,0.19),STEEL)
		oval(Vector3(side*0.031,0.009,-0.261),Vector3(0.019,0.025,0.025),Color("#a3f1f6"))

func laser_projector(prism: bool):
	var lens := Color("#ba71ff") if prism else Color("#ee49af")
	var casing := Color("#b1a580") if prism else Color("#565c69")
	hands(false, Color("#4c5061") if prism else Color("#544940"))
	box(Vector3(0,-0.012,0.048),Vector3(0.057,0.068,0.154),casing)
	tube(Vector3(0,0.008,-0.086),0.034,0.17,DARK)
	if prism:
		for side in [-1,1]:
			var bracket := box(Vector3(side*0.036,0.009,-0.16),Vector3(0.014,0.052,0.13),casing)
			bracket.rotation.z = side*0.2
		var crystal := PrismMesh.new()
		crystal.size = Vector3(0.054,0.063,0.11)
		beam_emitter = part(crystal,Vector3(0,0.012,-0.20),lens)
	else:
		for i in 4:
			tube(Vector3(0,0.008,-0.10-i*0.028),0.041,0.012,casing)
		tube(Vector3(0,0.008,-0.20),0.035,0.066,DARK)
		beam_emitter = tube(Vector3(0,0.008,-0.235),0.025,0.006,lens)

func fortress_gauntlets(active: bool):
	var brace := Color("#637384")
	hands(true,Color("#475666"),true,Vector3(0.087,-0.036,-0.055))
	for side in [-1,1]:
		var x: float = side*0.087
		oval(Vector3(x,-0.014,-0.050),Vector3(0.085,0.040,0.10),brace)
		for i in 3:
			box(Vector3(x,-0.001,-0.074+i*0.025),Vector3(0.058,0.010,0.008),DARK)
		if active:
			var emitter := oval(Vector3(x,0.003,-0.094),Vector3(0.031,0.024,0.045),Color("#48dfff"))
			if side==1:
				beam_emitter = emitter

func elite_guard_cannon():
	var casing := Color("#66546f")
	var energy := Color("#9eea64")
	hands(false,Color("#423d55"))
	tapered_segment(Vector3(0,0,0.063),Vector3(0,0.008,-0.079),0.019,0.038,casing)
	var chamber := oval(Vector3(0,0.018,-0.127),Vector3(0.080,0.075,0.115),energy)
	chamber.name = "GuardChamber"
	for side in [-1,1]:
		var x: float = side*0.042
		tapered_segment(Vector3(x,0.009,-0.068),Vector3(x,0.021,-0.178),0.013,0.009,STEEL)
	tube(Vector3(0,0.017,-0.211),0.031,0.081,casing)
	for i in 3:
		tube(Vector3(0,0.017,-0.183-i*0.024),0.035,0.007,DARK)

func arc_projector():
	hands(false,Color("#364457"))
	box(Vector3(0,-0.004,0.015),Vector3(0.072,0.075,0.18),DARK)
	var ceramic := Color("#c5d2d0")
	for side in [-1,1]:
		var x: float = side*0.035
		tube(Vector3(x,0.012,-0.155),0.011,0.17,ceramic)
		for i in 5:
			tube(Vector3(x,0.012,-0.10-i*0.024),0.022,0.012,Color("#99714a"))
		beam_emitter = oval(Vector3(x,0.012,-0.25),Vector3(0.031,0.031,0.039),Color("#76deff"))

func flame_projector():
	hands(true,Color("#55433d"))
	box(Vector3(0,-0.012,0.008),Vector3(0.065,0.07,0.17),DARK)
	tube(Vector3(0,0,-0.158),0.023,0.23,STEEL)
	tube(Vector3(0,0,-0.283),0.031,0.043,Color("#795947"))
	for side in [-1,1]:
		tube(Vector3(side*0.039,-0.029,-0.058),0.023,0.135,Color("#803d35"))
	var glow := oval(Vector3(0,-0.026,-0.304),Vector3(0.012,0.021,0.016),Color("#ffab45"))
	glow.name = "PilotLight"

func command_laser(weapon: String, properties: Dictionary):
	var rgb := str(properties.get("laserinnercolor","255,0,0")).split(",")
	var lens := Color8(int(rgb[0]),int(rgb[1]),int(rgb[2])) if rgb.size() == 3 else Color.RED
	var compact := weapon.begins_with("romanovweapon")
	var casing := Color("#735247") if compact else Color("#53556b")
	hands(false,Color("#54433a") if compact else Color("#3a435a"))
	var breech := Vector3(0,0.005,0.033)
	tapered_segment(Vector3(0,0.012,-0.059),breech,0.031,0.023,casing)
	oval(breech,Vector3(0.046,0.046,0.022),casing)
	tapered_segment(Vector3(0,-0.009,0.022),Vector3(0.012,-0.071,0.067),0.016,0.014,DARK)
	if compact:
		tube(Vector3(0,0.010,-0.006),0.028,0.009,Color("#b09563"))
	else:
		for side in [-1,1]:
			tapered_segment(Vector3(side*0.023,0.014,-0.051),
				Vector3(side*0.019,0.017,0.020),0.004,0.003,lens)
	var tip := -0.16 if compact else -0.29
	for side in [-1,1]:
		var start := Vector3(side*0.025,0.012,-0.018)
		var end := Vector3(side*0.036,0.016,tip)
		tapered_segment(start,end,0.017,0.011,STEEL)
		oval(end,Vector3(0.024,0.028,0.028),lens)
	tube(Vector3(0,0.014,tip*0.5),0.016,-tip,DARK)
	beam_emitter = tube(Vector3(0,0.014,tip),0.014,0.012,lens)
	var glow := beam_emitter.material_override as StandardMaterial3D
	glow.emission_enabled = true
	glow.emission = lens

static func appearance(unit: String, rules: Dictionary) -> String:
	var sprite_id: String = rules.get("image",unit)
	if sprite_id == "gi":
		return "e1"
	if sprite_id == "cons":
		return "e2"
	if sprite_id in ["tany","anna","ldml","marina","anayi"]:
		return sprite_id
	return unit

static func is_conscript_smg(unit: String, weapon: String) -> bool:
	return unit == "e2" and weapon in ["m1carbine","m1carbinee"]

static func weapon_name(unit: String, weapon: String) -> String:
	if weapon in ["archerweapon","archeraa","crossbowweapon"]:
		return "弩" if weapon == "crossbowweapon" else "弓"
	if is_conscript_smg(unit,weapon):
		return "波波沙冲锋枪"
	return weapon.to_upper() if not weapon.is_empty() else "徒手"

func configure(unit: String, weapon: String, properties: Dictionary = {}):
	clear_csol_model()
	hand_scale = 0.82 if unit in ["anna","tany","ldml","marina","anayi"] else 1.0
	position = rest
	if unit in ["adog","usdog","dog","cdog","ydog","yadog","alliednoa","dnoa","dnoaa","dnob"]:
		animal_muzzle(unit.ends_with("dog"),unit=="dnob",unit in ["dog","cdog","ydog"])
		return
	if weapon in ["archerweapon","archeraa","crossbowweapon"]:
		bow(weapon == "crossbowweapon")
		return
	if unit == "indelf":
		elephant_head()
		return
	if unit == "bguard" and weapon in ["lowenoweapon","fortressguardassault"]:
		fortress_gauntlets(weapon == "fortressguardassault")
		return
	if weapon.begins_with("eliteguardgun"):
		elite_guard_cannon()
		return
	if weapon.is_empty():
		hands(false,Color("#505867"),true)
		return
	if CSOL_WEAPONS.has(weapon):
		var gender := "female" if unit in ["anna","tany","ldml","marina","anayi"] else "male"
		var model_name: String = CSOL_WEAPONS[weapon]
		if load_csol_model(model_name, gender):
			return
	if weapon in ["doublepistols","euroheropistols","resistancepistols"]:
		paired_pistols(unit)
		return
	if weapon in ["superneutronrifle","neutronrifle"]:
		chrono_rifle()
		return
	if weapon in ["akm","cheak"]:
		ak_rifle(weapon == "cheak")
		return
	if weapon.begins_with("anayigun"):
		hands(false,Color("#54514c"))
		var housing := Color("#504958")
		tapered_segment(Vector3(0,0.006,0.056),Vector3(0,0.008,-0.102),0.018,0.034,housing)
		var core := oval(Vector3(0,0.014,-0.111),Vector3(0.057,0.056,0.061),Color("#e24345"))
		core.name = "AnayiEmitter"
		for side in [-1,1]:
			var hinge := Vector3(side*0.026,0.008,-0.077)
			var bend := Vector3(side*0.045,0.023,-0.144)
			tapered_segment(hinge,bend,0.012,0.008,STEEL)
			tapered_segment(bend,Vector3(side*0.023,0.031,-0.185),0.008,0.004,housing)
		return
	if weapon == "chiefball":
		hands(false,Color("#596147"),true,Vector3(0.076,-0.052,-0.042))
		electric_orb = Sprite3D.new()
		electric_orb.texture = preload("res://data/electball.png")
		electric_orb.hframes = 20
		electric_orb.pixel_size = 0.004
		electric_orb.position = Vector3(0,0.014,-0.09)
		add_child(electric_orb)
		return
	if weapon == "chiefspawnbomb":
		field_device(weapon)
		return
	if weapon in ["revgcbomber","revgcbombere"]:
		demolition_pack()
		return
	if weapon in ["defusekit","cdefusekit","vietnamdefusekit","vietnamdefusekite","virtualscanner"]:
		field_device(weapon)
		return
	if weapon == "zakaball":
		hands(true,Color("#525345"))
		var core := oval(Vector3(0,0.016,-0.095),Vector3(0.075,0.072,0.15),Color("#b98444"))
		core.name = "RailCore"
		for side in [-1,1]:
			var x: float = side*0.042
			tapered_segment(Vector3(x,-0.005,0.052),Vector3(x,0.022,-0.224),0.020,0.009,STEEL)
			for i in 4:
				box(Vector3(x,0.020,-0.045-i*0.038),Vector3(0.024,0.022,0.014),DARK)
		return
	if weapon == "cherdenkoabweapon":
		command_laser(weapon,properties)
		var visor := box(Vector3(-0.025,0.047,-0.010),Vector3(0.068,0.012,0.052),Color("#8e463b"))
		visor.rotation.z = 0.17
		return
	if weapon in ["awp","awpaa","svd","lyudmilagun","lyudmilagunb"]:
		marksman_rifle(weapon.begins_with("lyudmila"),weapon in ["awp","awpaa"])
		return
	if weapon == "mp5":
		compact_smg()
		return
	if weapon in ["sapper","tysapper","resistancebomb"]:
		demolition_pack()
		return
	if weapon in ["superrepair","miningore","aiguilleattack","bondmakeupkit","bondemp","ironcurtaincontrol","romanovbomb","zakabomb"] or weapon.ends_with("flare"):
		field_device(weapon)
		return
	if weapon.begins_with("newmarinagun") or weapon.begins_with("romanovweapon"):
		command_laser(weapon,properties)
		return
	if weapon in ["sharmacomet","marinalaser"]:
		laser_projector(weapon == "sharmacomet")
		return
	if weapon in ["thunderbolt","aathunderbolt"]:
		arc_projector()
		return
	if weapon in ["euroheroflame","euroheroflamet"]:
		flame_projector()
		return
	if weapon == "darts":
		hands(false,Color("#242735"))
		for i in 3:
			var dart := tube(Vector3(0.016*i,-0.034,-0.051),0.004,0.13,STEEL)
			dart.rotation.y = (i-1)*0.12
		return
	var drum := is_conscript_smg(unit,weapon)
	var optic := has_scope(weapon)
	if unit=="anna" and weapon=="amnacomet":
		anna_gauntlets()
		return
	if weapon in ["amnacomet","windthory","windthoryt","supermindcontrol","supermindblast","superpsiwave","jetmindcontrol"]:
		var crystal := Color("#55d8ff") if unit == "anna" else Color("#ac74dc")
		hands(false, Color("#323c5c"))
		for side in [-1,1]:
			var position_z := -0.13 if side < 0 else 0.052
			box(Vector3(side*0.039,-0.052,position_z),Vector3(0.061,0.03,0.086),STEEL)
			var emitter := oval(Vector3(side*0.041,-0.029,position_z),Vector3(0.031,0.021,0.053),crystal)
			if side == 1:
				beam_emitter = emitter
		return
	if weapon == "katana":
		box(Vector3(0,-0.04,0.035),Vector3(0.027,0.027,0.16),DARK)
		oval(Vector3(0,-0.04,-0.05),Vector3(0.073,0.047,0.018),WOOD)
		var blade := box(Vector3(0,0.012,-0.28),Vector3(0.008,0.029,0.47),Color("#b8c9d5"))
		blade.rotation.x = 0.20
		hands(false, Color("#242735"))
		return
	var stock := WOOD if drum or optic else DARK
	box(Vector3(0,-0.013,0.103),Vector3(0.059,0.075,0.21),stock).rotation.x = -0.1
	box(Vector3.ZERO,Vector3(0.068,0.064,0.21),STEEL)
	box(Vector3(0,-0.049,0.05),Vector3(0.036,0.093,0.046),stock).rotation.x = -0.24
	if drum:
		rest = Vector3(0.13,-0.064,-0.40)
		position = rest
		rotation.z = -0.38
		rotation.y = 0.14
		tube(Vector3(0,0.008,-0.20),0.024,0.24,STEEL)
		for i in range(5):
			box(Vector3(0,0.032,-0.13-i*0.034),Vector3(0.023,0.003,0.014),DARK)
		var center := Vector3(0,-0.068,-0.052)
		var mag := tube(center,0.068,0.078,DARK)
		mag.rotation = Vector3(0,0,PI/2)
		for side in [-1,1]:
			var face := center+Vector3(side*0.040,0,0)
			tube(face,0.061,0.006,STEEL).rotation = mag.rotation
			tube(face+Vector3(side*0.004,0,0),0.023,0.008,DARK).rotation = mag.rotation
		hands(true,Color("#79664c"),false,Vector3.ZERO,-0.17)
		return
	elif optic:
		box(Vector3(0,-0.010,-0.16),Vector3(0.052,0.044,0.25),WOOD)
		tube(Vector3(0,0.012,-0.29),0.014,0.36,STEEL)
		box(Vector3(0,0.045,-0.003),Vector3(0.025,0.035,0.074),DARK)
		tube(Vector3(0,0.072,-0.010),0.022,0.15,DARK)
		tube(Vector3(0,0.072,0.07),0.024,0.009,Color("#364d55"))
	else:
		box(Vector3(0,0,-0.145),Vector3(0.064,0.056,0.13),DARK)
		tube(Vector3(0,0.009,-0.26),0.017,0.21,STEEL)
		box(Vector3(-0.022,-0.065,-0.05),Vector3(0.092,0.093,0.084),Color("#626649"))
		box(Vector3(0,0.043,-0.258),Vector3(0.012,0.046,0.014),DARK)
	if unit == "e1" and weapon in ["m60","para"]:
		var hinge := Vector3(0,-0.009,-0.224)
		for side in [-1,1]:
			var foot := Vector3(side*0.083,-0.126,-0.245) if weapon=="para" else Vector3(side*0.025,-0.028,-0.105)
			tapered_segment(hinge,foot,0.006,0.004,STEEL)
			box(foot,Vector3(0.023,0.008,0.022),DARK)
		if weapon=="para":
			rest = Vector3(0.079,-0.091,-0.34)
			position = rest
	hands(false, Color("#525d46"))

static func has_scope(weapon: String) -> bool:
	return weapon in ["awp","awpaa","simoweapon","svd","lyudmilagun","lyudmilagunb"]

func animate(delta: float, walking: bool):
	if is_instance_valid(electric_orb):
		orb_frame = fmod(orb_frame + delta * 15, electric_orb.hframes)
		electric_orb.frame = int(orb_frame)
	if is_instance_valid(lower_jaw):
		lower_jaw.rotation.x = -recoil*0.48
	recoil = move_toward(recoil,0,delta*7)
	if walking:
		gait += delta*9
	update_csol_animation(delta)
	position = rest + Vector3(sin(gait)*0.003,absf(cos(gait))*0.003,recoil*0.025)
	rotation.x = recoil*0.065

func clear_csol_model():
	for mesh in csol_meshes:
		if is_instance_valid(mesh):
			mesh.queue_free()
	csol_meshes.clear()
	if is_instance_valid(csol_skeleton):
		csol_skeleton.queue_free()
	csol_skeleton = null
	csol_animation.clear()
	csol_sequence_id = -1
	csol_idle_sequence_id = -1

func load_csol_model(model_name: String, gender: String) -> bool:
	var path := "res://assets/csol_runtime/%s_%s.json" % [model_name, gender]
	if not FileAccess.file_exists(path):
		return false
	var document: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path))
	if document.is_empty():
		return false
	var animation_file := FileAccess.get_file_as_bytes("res://assets/csol_runtime/%s" % document.animations_file)
	var bones: Array = document.bones
	csol_skeleton = Skeleton3D.new()
	csol_skeleton.name = "CSOL_%s_%s_Skeleton" % [model_name, gender]
	add_child(csol_skeleton)
	for bone: Dictionary in bones:
		csol_skeleton.add_bone(bone.name)
	for index in bones.size():
		var parent := int(bones[index].parent)
		if parent >= 0:
			csol_skeleton.set_bone_parent(index, parent)
	var idle_data: Dictionary = document.animations[str(int(document.idle_sequence))]
	var idle_pose: Array = read_csol_pose(animation_file, int(idle_data.offset), bones.size(), 0)
	for bone_index in bones.size():
		var bone_pose: Array = idle_pose[bone_index]
		var absolute_pose := Transform3D(
			Basis(Vector3(bone_pose[0][0], bone_pose[1][0], bone_pose[2][0]),
				Vector3(bone_pose[0][1], bone_pose[1][1], bone_pose[2][1]),
				Vector3(bone_pose[0][2], bone_pose[1][2], bone_pose[2][2])),
			Vector3(bone_pose[0][3], bone_pose[1][3], bone_pose[2][3]))
		var parent := int(bones[bone_index].parent)
		var local_pose := absolute_pose if parent < 0 else Transform3D(
			Basis(Vector3(idle_pose[parent][0][0], idle_pose[parent][1][0], idle_pose[parent][2][0]),
				Vector3(idle_pose[parent][0][1], idle_pose[parent][1][1], idle_pose[parent][2][1]),
				Vector3(idle_pose[parent][0][2], idle_pose[parent][1][2], idle_pose[parent][2][2])),
			Vector3(idle_pose[parent][0][3], idle_pose[parent][1][3], idle_pose[parent][2][3])).affine_inverse() * absolute_pose
		csol_skeleton.set_bone_rest(bone_index, local_pose)
	var textures: Array = document.textures
	var material_cache := {}
	for part_data: Dictionary in document.parts:
		var mesh := build_csol_mesh(part_data, textures, material_cache)
		var skin := create_csol_skin(bones)
		var bind_matrices: Array = part_data.bind_matrices
		for bone_index in bones.size():
			skin.set_bind_pose(bone_index, matrices_to_transform(bind_matrices[bone_index]).affine_inverse())
		var skinned_mesh := ArrayMesh.new()
		for surface in mesh.get_surface_count():
			var arrays: Array = mesh.surface_get_arrays(surface)
			var packed_bones := PackedInt32Array()
			var packed_weights := PackedFloat32Array()
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			for vertex_index in vertices.size():
				var bone_index: int = part_data.vertex_bones[vertex_index]
				packed_bones.append(bone_index)
				packed_bones.append(0)
				packed_bones.append(0)
				packed_bones.append(0)
				packed_weights.append(1.0)
				packed_weights.append(0.0)
				packed_weights.append(0.0)
				packed_weights.append(0.0)
			arrays[Mesh.ARRAY_BONES] = packed_bones
			arrays[Mesh.ARRAY_WEIGHTS] = packed_weights
			skinned_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			skinned_mesh.surface_set_material(surface, mesh.surface_get_material(surface))
		var instance := MeshInstance3D.new()
		instance.name = "CSOL_%s_%s" % [part_data.name, gender]
		instance.mesh = skinned_mesh
		instance.skin = skin
		instance.skeleton = NodePath("../%s" % csol_skeleton.name)
		instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(instance)
		csol_meshes.append(instance)
	csol_animation = document.animations
	csol_animation["_bytes"] = animation_file
	csol_animation["_bone_count"] = bones.size()
	csol_idle_sequence_id = int(document.idle_sequence)
	play_csol_sequence(csol_idle_sequence_id, true)
	return true

func create_csol_skin(bones: Array) -> Skin:
	var skin := Skin.new()
	for index in bones.size():
		skin.add_bind(index, Transform3D.IDENTITY)
	return skin

func trigger_fire():
	if not csol_animation.is_empty():
		play_csol_action("shoot")

func trigger_reload():
	if not csol_animation.is_empty():
		play_csol_action("reload")

func build_csol_mesh(part_data: Dictionary, textures: Array, material_cache: Dictionary) -> ArrayMesh:
	var vertices := PackedVector3Array()
	for vertex: Array in part_data.vertices:
		vertices.append(Vector3(vertex[0], vertex[1], vertex[2]))
	var normals := PackedVector3Array()
	for normal: Array in part_data.normals:
		normals.append(Vector3(normal[0], normal[1], normal[2]))
	var uvs := PackedVector2Array()
	for uv: Array in part_data.uvs:
		uvs.append(Vector2(uv[0], uv[1]))
	var mesh := ArrayMesh.new()
	for texture_variant in part_data.texture_ids.size():
		var texture_id: int = part_data.texture_ids[texture_variant]
		var arrays: Array = []
		arrays.resize(Mesh.ARRAY_MAX)
		arrays[Mesh.ARRAY_VERTEX] = vertices
		arrays[Mesh.ARRAY_NORMAL] = normals
		arrays[Mesh.ARRAY_TEX_UV] = uvs
		var indices := PackedInt32Array()
		var surface_material_ids := []
		for triangle in part_data.material_ids.size() / 3:
			if int(part_data.material_ids[triangle * 3]) != texture_variant:
				continue
			indices.append_array(PackedInt32Array(part_data.indices.slice(triangle * 3, triangle * 3 + 3)))
		arrays[Mesh.ARRAY_INDEX] = indices
		mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		var cache_key := "%s:%d" % [textures[texture_id].texture, int(textures[texture_id].flags)]
		if not material_cache.has(cache_key):
			var image := Image.load_from_file("res://assets/csol_runtime/%s" % textures[texture_id].texture)
			var material := StandardMaterial3D.new()
			material.albedo_texture = ImageTexture.create_from_image(image)
			material.roughness = 0.72
			if (int(textures[texture_id].flags) & 0x40) != 0:
				material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA_SCISSOR
				material.alpha_scissor_threshold = 0.5
			if (int(textures[texture_id].flags) & 0x20) != 0:
				material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
				material.blend_mode = BaseMaterial3D.BLEND_MODE_ADD
			material_cache[cache_key] = material
		mesh.surface_set_material(mesh.get_surface_count() - 1, material_cache[cache_key])
	return mesh

func play_csol_sequence(sequence_id: int, loop: bool):
	var key := str(sequence_id)
	if not csol_animation.has(key):
		return
	csol_sequence_id = sequence_id
	csol_sequence_loop = loop
	csol_animation_frame = 0.0

func play_csol_action(action: String):
	for key: String in csol_animation:
		if String(csol_animation[key].name).to_lower().begins_with(action):
			play_csol_sequence(int(key), false)
			return

func update_csol_animation(delta: float):
	if csol_animation.is_empty() or csol_sequence_id < 0:
		return
	var sequence: Dictionary = csol_animation[str(csol_sequence_id)]
	if int(sequence.frame_count) <= 0:
		return
	csol_animation_frame += delta * float(sequence.fps)
	if csol_animation_frame >= int(sequence.frame_count):
		if csol_sequence_loop:
			csol_animation_frame = fmod(csol_animation_frame, int(sequence.frame_count))
		else:
			play_csol_sequence(csol_idle_sequence_id, true)
			sequence = csol_animation[str(csol_sequence_id)]
			csol_animation_frame = 0.0
	var animation_file: PackedByteArray = csol_animation["_bytes"]
	var bone_count := int(csol_animation["_bone_count"])
	var matrices := read_csol_pose(animation_file, int(sequence.offset), bone_count, mini(int(csol_animation_frame), int(sequence.frame_count) - 1))
	for index in matrices.size():
		var matrix: Array = matrices[index]
		var transform := matrices_to_transform(matrix)
		var parent := csol_skeleton.get_bone_parent(index)
		var local_pose := transform if parent < 0 else matrices_to_transform(matrices[parent]).affine_inverse() * transform
		var rest := csol_skeleton.get_bone_rest(index)
		csol_skeleton.set_bone_pose(index, rest.affine_inverse() * local_pose)

func matrices_to_transform(matrix: Array) -> Transform3D:
	return Transform3D(
		Basis(Vector3(matrix[0][0], matrix[1][0], matrix[2][0]),
			Vector3(matrix[0][1], matrix[1][1], matrix[2][1]),
			Vector3(matrix[0][2], matrix[1][2], matrix[2][2])),
		Vector3(matrix[0][3], matrix[1][3], matrix[2][3]))

func read_csol_pose(data: PackedByteArray, base_offset: int, bone_count: int, frame: int) -> Array:
	var pose := []
	var start := base_offset + frame * bone_count * 64
	for bone_index in bone_count:
		var matrix := []
		for row in 4:
			var values := []
			for column in 4:
				values.append(data.decode_float(start + bone_index * 64 + (row * 4 + column) * 4))
			matrix.append(values)
		pose.append(matrix)
	return pose
