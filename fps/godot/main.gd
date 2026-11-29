extends Node3D

const NORMAL_FOV := 75.0
const SCOPE_FOV := 24.0

var control_data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/control.txt"))
var warp_target: Actor:
	set(value):
		warp_target = value
		crosshair.warp_progress = 0.0 if is_instance_valid(value) else -1.0
var warp_left := 0.0
var demolition_delay := 0.0
var impact_sprites: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/impact-sprites.txt"))
var control_rules: Dictionary
var allied_gunners: Array[Actor] = []
var controlled_units: Array[Actor] = []
var difficulty := OptionButton.new()
var mission_title := Label.new()
var maps := OptionButton.new()
var map_mode := OptionButton.new()
var map_names := FileAccess.get_file_as_string("res://data/maps.txt").replace("\r", "").split("\n",false)
var multiplayer_maps: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/map-modes.txt"))
var heroes := FileAccess.get_file_as_string("res://data/heroes.txt").split("\n",false)
var countries := OptionButton.new()
var heroes_only := CheckButton.new()
var loadout := Label.new()
var portrait := TextureRect.new()
var preview := SubViewport.new()
var preview_camera := Camera3D.new()
var preview_model: ViewModel
var portrait_slots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/portraits.txt"))
var start := Button.new()
var troops := OptionButton.new()
var menu := VBoxContainer.new()
var info: Dictionary
var cells := {}
var floor_slots := {}
var straight_ramps := {}
var water_cells := {}
var low_bridge_cells := {}
var high_bridge_cells := {}
var player_crosses_water := false
var atlas_side := 1
var foundations: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/foundations.txt"))
var buildings: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/buildings.txt"))
var level: Node3D
var camera: Camera3D
const ViewModel = preload("res://viewmodel.gd")
var held: ViewModel
var active_unit: Dictionary
var slot_name: String
var vehicle_query := PhysicsShapeQueryParameters3D.new()
var body_query := PhysicsShapeQueryParameters3D.new()
const Reports = preload("res://reports.gd")
var reports: Reports
var healing_clock := 0.0
const Ammunition = preload("res://ammunition.gd")
var magazine: Ammunition
var rank_modifiers := {}
var player_rank := 0
var experience_value := 0.0
var model_weapon_id := ""
var player_health := 0.0
var mount: Actor
var foot_slot := ""
var scripted_movers: Array[Actor] = []
var attackers: Array[Actor] = []
var ai_elapsed := 0.0
var check_spawn := false
var deployed := false
var weapon_id: String
var weapon: Dictionary
const Actor = preload("res://actor.gd")
var battle_time := 0.0
var initial_flags: Dictionary
var local_flags: Dictionary
var conditional_triggers: Array[Dictionary] = []
var waves: Array[Dictionary] = []
var remaining := 0
var burst_fired := 0
var fire_pressed := false
var cooldown := 0.0
var crosshair := preload("res://reticle.gd").new()
var status := Label.new()
var pitch := 0.0
var sprite_light_materials := {}
var battlefield_tint := ColorRect.new()
var damage_flash := 0.0

func _ready():
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.16
	capsule.height = 0.8
	body_query.shape = capsule
	body_query.collision_mask = 2
	var tint_material := ShaderMaterial.new()
	tint_material.shader = preload("res://battlefield_light.gdshader")
	battlefield_tint.material = tint_material
	battlefield_tint.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(battlefield_tint)
	battlefield_tint.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	battlefield_tint.hide()
	add_child(menu)
	add_child(crosshair)
	crosshair.hide()
	add_child(status)
	status.position = Vector2(35, 12)
	menu.position = Vector2(35, 35)
	var map_row := HBoxContainer.new()
	menu.add_child(map_row)
	map_row.add_child(map_mode)
	map_row.add_child(maps)
	for label in ["全部地图","任务地图","遭遇战地图"]:
		map_mode.add_item(label)
	map_mode.item_selected.connect(populate_maps)
	menu.add_child(mission_title)
	for label in ["关卡难度 · 简单","关卡难度 · 普通","关卡难度 · 困难"]:
		difficulty.add_item(label)
	difficulty.select(1)
	menu.add_child(difficulty)
	menu.add_child(countries)
	countries.add_item("全部国家")
	countries.set_item_metadata(0, "")
	for line in FileAccess.get_file_as_string("res://data/countries.txt").split("\n",false):
		var pair := line.split("\t")
		countries.add_item(pair[1])
		countries.set_item_metadata(countries.item_count-1,pair[0])
	heroes_only.text = "仅显示国家英雄"
	menu.add_child(heroes_only)
	menu.add_child(troops)
	menu.add_child(loadout)
	var portraits := HBoxContainer.new()
	menu.add_child(portraits)
	portraits.add_child(portrait)
	var weapon_preview := SubViewportContainer.new()
	weapon_preview.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portraits.add_child(weapon_preview)
	preview.size = Vector2i(240,144)
	preview.own_world_3d = true
	weapon_preview.add_child(preview)
	preview.add_child(preview_camera)
	preview_camera.near = 0.025
	preview_camera.fov = NORMAL_FOV
	var light := DirectionalLight3D.new()
	light.rotation_degrees = Vector3(-35,-25,0)
	preview.add_child(light)
	portrait.custom_minimum_size = Vector2(180,144)
	portrait.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	troops.item_selected.connect(show_portrait)
	countries.item_selected.connect(func(_index): populate_troops())
	heroes_only.toggled.connect(func(_enabled): populate_troops())
	start.text = "进入战场"
	menu.add_child(start)
	maps.item_selected.connect(load_map)
	start.pressed.connect(deploy)
	populate_maps(0)

func populate_maps(mode: int):
	maps.clear()
	for entry in map_names:
		if mode==0 or multiplayer_maps[entry]==(mode==2):
			maps.add_item(entry)
			if entry==loaded_map_name:
				maps.select(maps.item_count-1)
	if maps.selected>=0 and maps.get_item_text(maps.selected)!=loaded_map_name:
		load_map(maps.selected)

var occupied_foundations := {}
var foundation_revision := 0
var amphibious_graph := AStar2D.new()
var terrain_graph := AStar2D.new()
var terrain_points := {}

var terrain_mesh: ArrayMesh
var terrain_collision: ConcavePolygonShape3D
var loaded_map_name := ""

func load_map(index: int):
	terrain_mesh = null
	terrain_collision = null
	loaded_map_name = maps.get_item_text(index)
	initial_flags = control_data.local_flags.get(loaded_map_name, {})
	var path := "res://data/" + maps.get_item_text(index) + ".bin"
	demolition_delay = float(control_data.demolition_delays.get(loaded_map_name, 0.0))
	control_rules = control_data.profiles[control_data.maps.get(loaded_map_name, 18)]
	var raw := FileAccess.get_file_as_bytes(path).decompress_dynamic(128*1024*1024, FileAccess.COMPRESSION_GZIP)
	var length := raw.decode_u32(0)
	info = JSON.parse_string(raw.slice(4, 4+length).get_string_from_utf8())
	preload("res://loose_map.gd").apply_settings(loaded_map_name,info,control_rules,control_data.armor_tables[control_rules.armor_table])
	info.skirmish_slots = control_data.skirmish_slots.get(maps.get_item_text(index),0)
	mission_title.text = info.get("title","")
	mission_title.visible = not mission_title.text.is_empty()
	var atlas_info: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/%s-tiles.txt" % info.map.theater))
	atlas_side = int(atlas_info.side)
	amphibious_graph.clear()
	terrain_graph.clear()
	terrain_points.clear()
	water_cells.clear()
	floor_slots.clear()
	straight_ramps.clear()
	cells.clear()
	for i in range(4 + length, raw.size(), 11):
		var cell := Vector2i(raw.decode_u16(i),raw.decode_u16(i+2))
		cells[cell] = raw[i+9]
		var tile := raw.decode_s32(i+4)
		if tile in [-1,65535]:
			tile = 0
		floor_slots[cell] = int(atlas_info.tiles.get("%d/%d" % [tile,raw[i+8]],0))
		var ramp := int(atlas_info.ramp_types[floor_slots[cell]])
		if ramp in [1,2,3,4]:
			straight_ramps[cell] = ramp
		if atlas_info.terrain_types[floor_slots[cell]] == 9:
			water_cells[cell] = true
	low_bridge_cells.clear()
	for packed_cell in control_data.low_bridges.get(loaded_map_name, []):
		var address := int(packed_cell)
		var cell := Vector2i(address%512,address/512)
		if cells.has(cell):
			low_bridge_cells[cell] = true
			water_cells.erase(cell)
	high_bridge_cells.clear()
	var bridges: Dictionary = control_data.high_bridges.get(loaded_map_name, {})
	for kind: String in bridges:
		var intact_frame := 0 if kind.ends_with("1") else 9
		for segment in bridges[kind]:
			var address := int(segment[0])
			var cell := Vector2i(address%512,address/512)
			if int(segment[1])==intact_frame and cells.has(cell):
				high_bridge_cells[cell] = true
	populate_troops()

func populate_troops():
	var country: String = countries.get_item_metadata(countries.selected)
	var selected_code: String = troops.get_item_metadata(troops.selected) if troops.selected >= 0 else ""
	troops.clear()
	for key in info.infantry:
		var unit: Dictionary = info.infantry[key].unit
		var required: String = unit.get("requiredhouses","")
		var eligible: String = required if not required.is_empty() else unit.get("owner","")
		if heroes_only.button_pressed and not key in heroes:
			continue
		if country != "" and (not country in eligible.split(",") or country in str(unit.get("forbiddenhouses","")).split(",")):
			continue
		troops.add_item("%s [%s]" % [info.infantry[key].name, key.to_upper()])
		troops.set_item_metadata(troops.item_count-1, key)
		if key == selected_code:
			troops.select(troops.item_count-1)

	show_portrait(troops.selected)

func show_portrait(index: int):
	if is_instance_valid(preview_model):
		preview_model.free()
	preview.get_parent().visible = index >= 0
	portrait.hide()
	start.disabled = index < 0
	if index < 0:
		loadout.text = "当前地图没有符合筛选条件的步兵"
		return
	var key: String = troops.get_item_metadata(index)
	var appearance := ViewModel.appearance(key,info.infantry[key].unit)
	var slots: Dictionary = info.infantry[key].slots
	var primary: Dictionary = slots.get("primary",{})
	preview_model = ViewModel.new()
	preview_camera.add_child(preview_model)
	preview_model.configure(appearance,primary.get("id",""),primary.get("properties",{}))
	preview.render_target_update_mode = SubViewport.UPDATE_ONCE
	var lines := PackedStringArray()
	for name in ["primary","secondary"]:
		if not slots.has(name):
			continue
		var arm: Dictionary = slots[name]
		var scope_hint := " · 右键开镜" if ViewModel.has_scope(arm.id) else ""
		lines.append("%s  %s · 射程 %s 格%s" % ["主武器" if name=="primary" else "副武器",ViewModel.weapon_name(appearance,arm.id),arm.properties.get("range",0),scope_hint])
	loadout.text = "徒手" if lines.is_empty() else "\n".join(lines)
	var image: String = info.infantry[key].unit.get("image",key)
	if not portrait_slots.has(image):
		return
	var slot := int(portrait_slots[image])
	var texture := AtlasTexture.new()
	texture.atlas = preload("res://data/portraits.png")
	texture.region = Rect2((slot%16)*60,(slot/16)*48,60,48)
	texture.filter_clip = true
	portrait.texture = texture
	portrait.show()

func ramp_rise(cell: Vector2i, uv: Vector2) -> float:
	match straight_ramps.get(cell,0):
		1: return uv.x*0.5
		2: return uv.y*0.5
		3: return (1.0-uv.x)*0.5
		4: return (1.0-uv.y)*0.5
	return 0.0

func build_terrain_mesh() -> ArrayMesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	for cell: Vector2i in cells:
		var y: float = cells[cell]*0.5
		var p := Vector3(cell.x,y,cell.y)
		var slot := int(floor_slots.get(cell,0))
		var base_uv := Vector2(slot % atlas_side,slot / atlas_side)
		for uv: Vector2 in [Vector2.ZERO,Vector2.RIGHT,Vector2.ONE,Vector2.ZERO,Vector2.ONE,Vector2.DOWN]:
			surface.set_uv((base_uv+(uv*31+Vector2.ONE*0.5)/32)/atlas_side)
			surface.set_color(Color.WHITE)
			surface.add_vertex(p+Vector3(uv.x,ramp_rise(cell,uv),uv.y))
		surface.set_color(Color(0.68,0.68,0.68))
		surface.set_uv((base_uv+Vector2.ONE*0.5)/atlas_side)
		for dir in [Vector2i.RIGHT,Vector2i.DOWN,Vector2i.LEFT,Vector2i.UP]:
			var low: float = cells.get(cell+dir,cells[cell])*0.5
			if low >= y and not straight_ramps.has(cell):
				continue
			var a := p
			var b := p
			match dir:
				Vector2i.RIGHT:
					a += Vector3.RIGHT
					b += Vector3(1,0,1)
				Vector2i.DOWN:
					a += Vector3(1,0,1)
					b += Vector3.BACK
				Vector2i.LEFT:
					a += Vector3.BACK
				Vector2i.UP:
					a = p + Vector3.RIGHT
					b = p
			if not cells.has(cell+dir):
				continue
			var uv_a := Vector2(a.x-p.x,a.z-p.z)
			var uv_b := Vector2(b.x-p.x,b.z-p.z)
			a.y += ramp_rise(cell,uv_a)
			b.y += ramp_rise(cell,uv_b)
			var bottom_a := Vector3(a.x,low+ramp_rise(cell+dir,uv_a-Vector2(dir)),a.z)
			var bottom_b := Vector3(b.x,low+ramp_rise(cell+dir,uv_b-Vector2(dir)),b.z)
			if a.y<=bottom_a.y and b.y<=bottom_b.y:
				continue
			if (a.y-bottom_a.y)*(b.y-bottom_b.y)<0:
				var seam := a.lerp(b,(a.y-bottom_a.y)/((a.y-bottom_a.y)-(b.y-bottom_b.y)))
				if a.y<bottom_a.y:
					a = seam
					bottom_a = seam
				else:
					b = seam
					bottom_b = seam
			quad(surface,b,a,bottom_a,bottom_b)
	return surface.commit()

func deploy():
	if troops.selected < 0:
		return
	active_unit = info.infantry[troops.get_item_metadata(troops.selected)]
	player_crosses_water = Actor.can_cross_water(active_unit.unit)
	magazine = Ammunition.new(active_unit.unit)
	sprite_light_materials.clear()
	occupied_foundations.clear()
	amphibious_graph.clear()
	terrain_graph.clear()
	terrain_points.clear()
	foundation_revision += 1
	level = Node3D.new()
	add_child(level)
	reports = Reports.new()
	level.add_child(reports)
	var scenery := preload("res://scenery.gd").new()
	level.add_child(scenery)
	scenery.populate(loaded_map_name,cells,occupied_foundations)
	var ground := MeshInstance3D.new()
	if not terrain_mesh:
		terrain_mesh = build_terrain_mesh()
		terrain_collision = terrain_mesh.create_trimesh_shape()
		terrain_collision.backface_collision = true
	ground.mesh = terrain_mesh
	var light: Array = control_data.lighting[loaded_map_name]
	var mat := ShaderMaterial.new()
	mat.shader = preload("res://terrain_light.gdshader")
	mat.set_shader_parameter("atlas",load("res://data/terrain/%s.png" % info.map.theater))
	mat.set_shader_parameter("ambient",float(light[3]))
	mat.set_shader_parameter("ground",float(light[4]))
	mat.set_shader_parameter("level",float(light[5]))
	ground.material_override = mat
	level.add_child(ground)
	for elevated in [false,true]:
		var spans := high_bridge_cells if elevated else low_bridge_cells
		if spans.is_empty():
			continue
		var deck := SurfaceTool.new()
		deck.begin(Mesh.PRIMITIVE_TRIANGLES)
		for cell: Vector2i in spans:
			var corner := Vector3(cell.x,cells[cell]*0.5+(2.0 if elevated else 0.012),cell.y)
			quad(deck,corner,corner+Vector3.BACK,corner+Vector3.BACK+Vector3.RIGHT,corner+Vector3.RIGHT)
		var deck_view := MeshInstance3D.new()
		deck_view.mesh = deck.commit()
		var deck_material := StandardMaterial3D.new()
		deck_material.cull_mode = BaseMaterial3D.CULL_DISABLED
		deck_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		deck_material.albedo_color = Color("#796d59")
		deck_view.material_override = deck_material
		level.add_child(deck_view)
		if elevated:
			deck_view.create_trimesh_collision()
			var deck_shape: ConcavePolygonShape3D = deck_view.get_child(0).get_child(0).shape
			deck_shape.backface_collision = true
	var ground_body := StaticBody3D.new()
	var ground_shape := CollisionShape3D.new()
	ground_shape.shape = terrain_collision
	ground_body.add_child(ground_shape)
	ground.add_child(ground_body)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-56, -32, 0)
	level.add_child(sun)
	healing_clock = 0
	rank_modifiers.clear()
	player_rank = 0
	experience_value = 0
	player_health = maxf(1,float(active_unit.unit.get("strength",100)))
	allied_gunners.clear()
	controlled_units.clear()
	attackers.clear()
	scripted_movers.clear()
	ai_elapsed = 0.0
	remaining = 0
	cooldown = 0
	for unit in info.placements:
		spawn_actor(unit)
	spawn_skirmish_infantry()
	prepare_reinforcements()
	crosshair.show()
	camera = Camera3D.new()
	level.add_child(camera)
	camera.near = 0.025
	slot_name = ""
	var initial_slot := "primary" if active_unit.slots.has("primary") else "secondary"
	equip(initial_slot)
	var spawn: Vector2i = cells.keys()[0]
	var spawn_points: Array = info.waypoints.values()
	if info.waypoints.has("0"):
		spawn_points.push_front(info.waypoints["0"])
	for point in spawn_points:
		var cell := Vector2i(int(point[0]),int(point[1]))
		if cells.has(cell):
			spawn = cell
			break
	camera.position = Vector3(spawn.x+0.5,cells[spawn]*0.5+0.7,spawn.y+0.5)
	check_spawn = true
	pitch = 0
	var tint := Vector3(float(light[0]),float(light[1]),float(light[2]))
	battlefield_tint.material.set_shader_parameter("tint",tint)
	battlefield_tint.visible = not tint.is_equal_approx(Vector3.ONE)
	menu.hide()
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func spawn_skirmish_infantry():
	var limit := int(info.get("skirmish_slots",0))
	if limit < 2:
		return
	var starters: Array[String] = []
	for code: String in info.infantry:
		var entry: Dictionary = info.infantry[code]
		if entry.unit.get("allowedtostartinmultiplayer","no") in ["yes","true","1"] and entry.slots.has("primary"):
			starters.append(code)
	if starters.is_empty():
		return
	for i in range(1,limit):
		var point: Array = info.waypoints.get(str(i),[])
		if point.size()!=2:
			continue
		var code := starters.pick_random() as String
		spawn_actor({"unit_type":code,"category":"infantry","x":point[0],"y":point[1],
			"owner":"<player%d>" % (i+1),"health_fraction":1.0,"mission":"hunt","facing":0})

func is_hidden_marker(rules: Dictionary) -> bool:
	return rules.get("image","") == "noanim" and rules.get("legaltarget","yes") in ["no","false","0"] and rules.get("insignificant","no") in ["yes","true","1"]

func apply_actor_lighting(actor: Actor):
	if not actor.sprite and not actor.vehicle_visual:
		return
	var light: Array = control_data.lighting[loaded_map_name]
	if float(light[4]) == 0 and float(light[5]) == 0:
		return
	if actor.vehicle_visual:
		actor.enable_vehicle_lighting(Vector3(float(light[3]),float(light[4]),float(light[5])))
		return
	var sprite := actor.sprite
	var key := [sprite.texture.get_rid(),sprite.position.y]
	if not sprite_light_materials.has(key):
		var material := ShaderMaterial.new()
		material.shader = preload("res://sprite_light.gdshader")
		material.set_shader_parameter("sheet",sprite.texture)
		material.set_shader_parameter("lighting",Vector3(float(light[3]),float(light[4]),float(light[5])))
		material.set_shader_parameter("center_height",sprite.position.y)
		sprite_light_materials[key] = material
	sprite.material_override = sprite_light_materials[key]

func spawn_actor(unit: Dictionary):
	var cell := Vector2i(int(unit.x),int(unit.y))
	if not cells.has(cell):
		return
	var actor := Actor.new()
	var infantry: Dictionary = info.infantry.get(unit.unit_type,{})
	var rules: Dictionary = info.types.get(unit.unit_type,infantry.get("unit",{}))
	var image: String = rules.get("image",unit.unit_type)
	var building_image: String = buildings.get(str(info.map.theater)+"/"+image,"") if unit.category == "structures" else ""
	actor.configure(unit,rules,building_image,foundations.get(image,[]))
	apply_actor_lighting(actor)
	actor.friendly = unit.owner in info.friendly_houses
	if is_hidden_marker(rules):
		actor.hide()
		actor.collision_layer = 0
		actor.collision_mask = 0
		actor.counts_for_victory = false
	else:
		actor.counts_for_victory = not (int(info.skirmish_slots) > 0 and unit.owner == "neutral"
		and actor.is_structure and rules.get("insignificant","no") in ["yes","true","1"])
	actor.position = Vector3(cell.x+0.5,cells[cell]*0.5,cell.y+0.5)
	if unit.category == "infantry":
		# Map infantry occupy quarter-cell positions around the cell centre.
		match int(unit.get("subcell", 0)):
			1: actor.position += Vector3(0.25, 0, 0.25)
			2: actor.position += Vector3(0.25, 0, -0.25)
			3: actor.position += Vector3(-0.25, 0, 0.25)
			4: actor.position += Vector3(-0.25, 0, -0.25)
	if unit.get("on_bridge",false) and high_bridge_cells.has(cell):
		actor.position.y += 2.0
	elif unit.category in ["infantry","units"]:
		actor.position.y += ramp_rise(cell,Vector2(actor.position.x,actor.position.z)-Vector2(cell))
	actor.airborne = unit.category == "aircraft" and unit.get("reinforcement",false)
	if actor.airborne:
		var altitude := float(rules.get("flightlevel",info.flight_level))/256.0
		actor.position.y += altitude
		actor.attack_building.connect(aircraft_strike.bind(actor))
		var script: Dictionary = unit.get("team_script",{})
		var index := 0
		while script.has(str(index)):
			var order := str(script[str(index)]).split(",")
			if order.size()==2 and order[0]=="37":
				actor.leave_after_route = true
				actor.left_scenario.connect(on_aircraft_departure.bind(actor))
				break
			if order.size()==2 and order[0]=="46":
				var ordinal := int(order[1]) & 0xffff
				var target: Actor
				var start := actor.position if actor.flight_route.is_empty() else actor.flight_route.back() as Vector3
				if ordinal < control_rules.building_types.size():
					for node in level.get_children():
						if node is Actor and node.is_structure and node.type_code == control_rules.building_types[ordinal] and node.friendly != (unit.owner in info.friendly_houses) and not node.is_queued_for_deletion():
							if target == null or start.distance_squared_to(node.position)<start.distance_squared_to(target.position):
								target = node
				if target != null:
					actor.flight_route.append(target.position+Vector3.UP*altitude)
					actor.flight_targets.append(target)
				index += 1
				continue
			if order.size()!=2 or order[0]!="3":
				break
			var point: Array = info.waypoints.get(order[1],[])
			if point.size()!=2:
				break
			var destination := Vector2i(int(point[0]),int(point[1]))
			if not cells.has(destination):
				break
			actor.flight_route.append(Vector3(destination.x+0.5,cells[destination]*0.5+altitude,destination.y+0.5))
			actor.flight_targets.append(null)
			index += 1
	if actor.follows_ground_orders:
		var script: Dictionary = unit.get("team_script",{})
		for i in script.size():
			var order := str(script.get(str(i),"")).split(",")
			if order.size()!=2 or order[0]!="3":
				break
			var point: Array = info.waypoints.get(order[1],[])
			if point.size()!=2:
				break
			var center := Vector2i(int(point[0]),int(point[1]))
			var dest: Vector2i = center+unit.get("formation_offset",Vector2i.ZERO)
			if not cells.has(dest) or occupied_foundations.has(dest) or (water_cells.has(dest) and not actor.crosses_water):
				dest = center
			if not cells.has(dest):
				break
			actor.ground_waypoints.append(Vector3(dest.x+0.5,cells[dest]*0.5,dest.y+0.5))
		if not actor.ground_waypoints.is_empty():
			scripted_movers.append(actor)
		elif actor.mission == "guard":
			actor.ground_waypoints.append(actor.position+Vector3(0,0,-0.6))
			actor.ground_waypoints.append(actor.position+Vector3(0.6,0,0))
			actor.ground_waypoints.append(actor.position+Vector3(0,0,0.6))
			actor.ground_waypoints.append(actor.position+Vector3(-0.6,0,0))
	actor.guard_post = actor.position
	actor.rotation.y = -float(unit.facing)*TAU/256
	var slots: Dictionary = info.armaments.get(unit.unit_type,infantry.get("slots",{}))
	actor.vehicle_veterancy = float(unit.get("initial_veterancy",0))/100.0
	actor.vehicle_kill_value = actor.vehicle_veterancy*float(rules.get("cost",0))*float(info.veterancy.ratio)
	if actor.vehicle_veterancy >= 2:
		slots = slots.duplicate()
		for key in slots.keys():
			if str(key).begins_with("elite"):
				slots[str(key).trim_prefix("elite")] = slots[key]
	actor.weapon_slots = slots
	if actor.friendly and not actor.airborne and (slots.has("primary") or slots.has("secondary")):
		allied_gunners.append(actor)
	actor.set_physics_process(actor.leave_after_route or not actor.flight_route.is_empty() or not actor.ground_waypoints.is_empty() or (actor.friendly and actor.magazine.capacity > 0) or (not actor.friendly and not actor.is_structure and actor.magazine.capacity > 0))
	if actor.friendly and actor.is_vehicle and rules.get("gunner","no") == "yes" and int(active_unit.unit.get("size",1)) <= int(rules.get("sizelimit",1)):
		actor.passenger_slot = "weapon%d" % (1 + int(active_unit.unit.get("ifvmode",0)))
		actor.passenger_weapon = slots.get(actor.passenger_slot,{})
	for slot in ["primary","secondary"]:
		if actor.friendly:
			break
		var arm: Dictionary = slots.get(slot,{})
		var values: Dictionary = info.direct_hits.get(arm.get("id",""),{})
		if info.projectile_targets.get(arm.get("id",""),{}).get("ground",false) and values.get(active_unit.unit.get("armor","none"),0) > 0:
			actor.attack = arm
			actor.attack_delay = randf_range(0.2,0.65)
			attackers.append(actor)
			break
	level.add_child(actor)
	if actor.is_structure:
		update_foundation(actor,1)
	if not actor.friendly and actor.counts_for_victory:
		remaining += 1

func aircraft_strike(target: Actor, aircraft: Actor):
	for slot in ["primary","secondary"]:
		var arm: Dictionary = aircraft.weapon_slots.get(slot,{})
		if arm.is_empty() or not info.projectile_targets[arm.id].ground:
			continue
		var damage := float(info.direct_hits[arm.id].get(target.armor,0))
		if damage <= 0:
			continue
		if aircraft.magazine.spend(arm.properties):
			reports.play_report(arm.properties.get("report",""),aircraft.position)
			damage_actor(target,damage,false)
			blast_damage(target.position,target,arm.id,arm.properties,false)
		break

func prepare_reinforcements():
	battle_time = 0
	waves.clear()
	local_flags = initial_flags.duplicate()
	conditional_triggers.clear()
	var controlled := {}
	for raw in info.actions.values():
		var fields := str(raw).split(",")
		for i in range(1,fields.size()-7,8):
			if fields[i] in ["53","54"]:
				controlled[fields[i+2]] = true
	for key in info.triggers:
		var trigger: PackedStringArray = info.triggers[key].split(",")
		var event: PackedStringArray = str(info.events.get(key,"")).split(",")
		if trigger.size()<7 or (trigger[3]!="0" and not controlled.has(key)) or trigger[4+difficulty.selected]!="1":
			continue
		if event.size()!=1+3*int(event[0]) or event.size()==1:
			continue
		var trigger_time := 0.0
		var conditions := {}
		var supported := true
		for i in range(1,event.size(),3):
			match event[i]:
				"13","47": trigger_time = maxf(trigger_time,float(event[i+2]))
				"36","37": conditions[event[i+2]] = event[i]=="36"
				"8": pass
				_: supported = false
		if not supported:
			continue
		var actions: PackedStringArray = str(info.actions.get(key,"")).split(",")
		var pending: Array[Dictionary] = []
		for index in range(1,actions.size()-7,8):
			if actions[index] in ["53","54"]:
				pending.append({"target":actions[index+2],"enable":actions[index]=="53"})
				continue
			if actions[index] in ["56","57"]:
				pending.append({"flag":actions[index+2],"value":actions[index]=="56"})
				continue
			if actions[index] not in ["7","80","107"]:
				continue
			var team: Dictionary = info.teams.get(actions[index+2],{})
			if team.is_empty() or team.members.is_empty():
				continue
			var waypoint := 0
			var letters := str(team.settings.get("waypoint","")) if actions[index]=="7" else actions[index+7]
			if letters.is_empty():
				continue
			for ch in letters:
				waypoint = waypoint*26 + ch.unicode_at(0)-96
			var point: Array = info.waypoints.get(str(waypoint-1),[])
			if point.size()==2 and cells.has(Vector2i(int(point[0]),int(point[1]))):
				pending.append({"time":trigger_time,"team":team,"chrono":actions[index]=="107","point":Vector2i(int(point[0]),int(point[1]))})

		if not controlled.has(key) and conditions.is_empty() and not pending.any(func(action): return action.has("flag") or action.has("target")):
			waves.append_array(pending)
		elif not pending.is_empty():
			conditional_triggers.append({"key":key,"enabled":trigger[3]=="0","delay":trigger_time,"time":trigger_time,"conditions":conditions,"actions":pending})

func flags_match(conditions: Dictionary, flags: Dictionary) -> bool:
	for flag in conditions:
		if flags.get(flag,false)!=conditions[flag]:
			return false
	return true

func resolve_local_triggers(pending: Array[Dictionary], flags: Dictionary, time: float, scheduled: Array[Dictionary]):
	for trigger in pending.duplicate():
		if not trigger.enabled or time<trigger.time or not flags_match(trigger.conditions,flags):
			continue
		pending.erase(trigger)
		for action in trigger.actions:
			if action.has("target"):
				for target in pending:
					if target.key==action.target and target.enabled!=action.enable:
						target.enabled = action.enable
						target.time = time+target.delay
			elif action.has("flag"):
				flags[action.flag] = action.value
			else:
				scheduled.append(action)

func has_future_enemy_wave() -> bool:
	var hostile := func(w):
		if w.team.settings.get("house","") in info.friendly_houses:
			return false
		for member in w.team.members:
			if not is_hidden_marker(info.types.get(member.unit_type,{})):
				return true
		return false
	if waves.any(hostile):
		return true
	var pending := conditional_triggers.duplicate(true)
	var flags := local_flags.duplicate()
	var time := battle_time
	var scheduled: Array[Dictionary] = []
	while not pending.is_empty():
		var next_time := INF
		for trigger in pending:
			if trigger.enabled and flags_match(trigger.conditions,flags):
				next_time = minf(next_time,maxf(time,trigger.time))
		if is_inf(next_time):
			break
		time = next_time
		resolve_local_triggers(pending,flags,time,scheduled)
		if scheduled.any(hostile):
			return true
		scheduled.clear()
	return false

func advance_reinforcements(delta: float):
	battle_time += delta
	resolve_local_triggers(conditional_triggers,local_flags,battle_time,waves)
	for i in range(waves.size()-1,-1,-1):
		var wave: Dictionary = waves[i]
		if battle_time < wave.time:
			continue
		waves.remove_at(i)
		var offsets: Array[Vector2i] = [Vector2i.ZERO]
		var needed := 0
		var spacing := 1
		for member in wave.team.members:
			if member.category == "units":
				spacing = 2
			needed += int(member.count)
		var radius := 1
		while offsets.size()<needed and radius<=needed:
			for x in range(-radius,radius+1):
				for y in range(-radius,radius+1):
					var offset := Vector2i(x,y)*spacing
					if maxi(absi(x),absi(y))==radius and cells.has(wave.point+offset):
						offsets.append(offset)
			radius += 1
		var n := 0
		var veterancy := 100 * (clampi(int(wave.team.settings.get("veteranlevel",1)),1,3) - 1)
		for member in wave.team.members:
			for j in int(member.count):
				var cell: Vector2i = wave.point+offsets[n%offsets.size()]
				spawn_actor({"unit_type":member.unit_type,"category":member.category,
					"owner":wave.team.settings.get("house",""),"mission":"hunt","reinforcement":true,"health_fraction":1.0,
					"x":cell.x,"y":cell.y,"formation_offset":cell-wave.point,"facing":0,"initial_veterancy":veterancy,"team_script":wave.team.get("script",{})})
				if wave.get("chrono",false):
					var animation: String = info.types.get(member.unit_type,{}).get("warpin",control_rules.warp_in)
					if impact_sprites.has(animation):
						play_map_animation(Vector3(cell.x+0.5,cells[cell]*0.5+0.025,cell.y+0.5),animation,true)
				n += 1
		update_status()

func toggle_mount():
	if is_instance_valid(mount):
		camera.position = mount.position + Vector3.UP*0.7
		mount = null
		resolve_spawn()
		slot_name = ""
		equip(foot_slot)
		return
	var origin := camera.global_position
	var ray := PhysicsRayQueryParameters3D.create(origin,origin-camera.global_basis.z*2.0)
	var hit := get_world_3d().direct_space_state.intersect_ray(ray)
	var vehicle := hit.get("collider") as Actor
	if not is_instance_valid(vehicle) or vehicle.passenger_weapon.is_empty():
		return
	mount = vehicle
	foot_slot = slot_name
	fire_pressed = false
	warp_target = null
	burst_fired = 0
	deployed = false
	weapon_id = vehicle.passenger_weapon.id
	weapon = vehicle.passenger_weapon.properties
	camera.position = vehicle.position + Vector3.UP*1.0
	camera.fov = NORMAL_FOV
	crosshair.scoped = false
	held.hide()
	update_status()

func equip(slot: String, refresh := false):
	if is_instance_valid(mount):
		return
	if not refresh and not slot_name.is_empty() and (slot == slot_name or not active_unit.slots.has(slot)):
		return
	fire_pressed = false
	burst_fired = 0
	warp_target = null
	var previous_slot := slot_name
	var was_deployed := deployed
	slot_name = slot
	deployed = slot == "secondary" and active_unit.unit.get("deployer","no") == "yes" and active_unit.unit.get("deployfire","no") == "yes"
	if not previous_slot.is_empty() and deployed != was_deployed:
		var sound: String = active_unit.unit.get("deploysound" if deployed else "undeploysound","")
		reports.play_report(sound,camera.global_position)
	var entry: Dictionary = active_unit.slots.get(slot,{})
	var base_id: String = entry.get("id","")
	if player_rank >= 2:
		entry = active_unit.slots.get("elite"+slot,entry)
	weapon_id = entry.get("id","")
	model_weapon_id = base_id if weapon_id == base_id+"e" else weapon_id
	weapon = entry.get("properties",{})
	camera.fov = NORMAL_FOV
	crosshair.scoped = false
	if is_instance_valid(held):
		held.hide()
		held.queue_free()
	held = ViewModel.new()
	camera.add_child(held)
	held.configure(ViewModel.appearance(troops.get_item_metadata(troops.selected),active_unit.unit),model_weapon_id,weapon)
	held.play_csol_action("draw")
	update_status()

func quad(surface: SurfaceTool,a: Vector3,b: Vector3,c: Vector3,d: Vector3):
	for vertex in [a,b,c,a,c,d]:
		surface.add_vertex(vertex)

func _unhandled_input(event):
	if not is_instance_valid(camera):
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_E:
			toggle_mount()
		elif event.keycode == KEY_1:
			equip("primary")
		elif event.keycode == KEY_2:
			equip("secondary")
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT and event.pressed:
		fire_pressed = true
	if event is InputEventMouseMotion:
		var sensitivity := 0.002*tan(deg_to_rad(camera.fov)*0.5)/tan(deg_to_rad(NORMAL_FOV)*0.5)
		camera.rotate_y(-event.relative.x*sensitivity)
		pitch = clampf(pitch-event.relative.y*sensitivity,-1.45,1.45)
		camera.rotation.x = pitch
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_RIGHT:
		if not is_instance_valid(mount) and ViewModel.has_scope(model_weapon_id):
			crosshair.scoped = not crosshair.scoped
			camera.fov = SCOPE_FOV if crosshair.scoped else NORMAL_FOV
			held.visible = not crosshair.scoped
	if event is InputEventKey and event.pressed and event.keycode == KEY_ESCAPE:
		leave_battle()

func leave_battle():
	battlefield_tint.hide()
	reports.stop_all()
	fire_pressed = false
	warp_target = null
	allied_gunners.clear()
	controlled_units.clear()
	attackers.clear()
	scripted_movers.clear()
	mount = null
	camera = null
	level.queue_free()
	menu.show()
	crosshair.hide()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE

func update_status():
	var wielder: String = "" if is_instance_valid(mount) else troops.get_item_metadata(troops.selected)
	var weapon_label := ViewModel.weapon_name(ViewModel.appearance(wielder,active_unit.unit) if not wielder.is_empty() else "",weapon_id)
	if is_instance_valid(mount):
		weapon_label += "  [E 离车]"
		if mount.vehicle_veterancy >= 1:
			weapon_label += "  精英载具" if mount.vehicle_veterancy >= 2 else "  老兵载具"
	elif active_unit.slots.has("secondary") and active_unit.slots.has("primary"):
		weapon_label += "  [1 主武器 / 2 副武器]"
	var supply = mount.magazine if is_instance_valid(mount) else magazine
	if supply.capacity > 0:
		weapon_label += "  弹药 %d/%d" % [supply.rounds,supply.capacity]
	if not is_instance_valid(mount) and player_rank > 0:
		weapon_label += "  精英" if player_rank >= 2 else "  老兵"
	if deployed:
		weapon_label += "  已部署"
	var objective := "剩余目标 %d" % remaining
	if remaining == 0 and has_future_enemy_wave():
		objective = "等待敌军增援"
	status.text = "%s   ·   %s   ·   生命 %d   ·   %s" % [active_unit.name, weapon_label, ceili(player_health), objective]

func rearm_time(props: Dictionary, unit: Dictionary, fired: int, vehicle: bool) -> float:
	if fired == 0 or str(unit.get("userofasburstdelays","no")) in ["yes","true","1"]:
		return maxf(1,float(props.get("rof",1)))/15
	var delay := int(unit.get("burstdelay%d" % (fired-1),-1)) if vehicle and fired<=4 else -1
	return (randi_range(3,5) if delay<0 else delay)/15.0

func shoot():
	var reach := float(weapon.get("range",0))
	if cooldown > 0 or reach <= 0:
		return
	var supply = mount.magazine if is_instance_valid(mount) else magazine
	if not supply.spend(weapon):
		burst_fired = 0
		return
	if supply.capacity >= 0:
		update_status()
	burst_fired = (burst_fired+1) % maxi(1,int(weapon.get("burst",1)))
	var gunner_rules: Dictionary = mount.unit_rules if is_instance_valid(mount) else active_unit.unit
	cooldown = rearm_time(weapon,gunner_rules,burst_fired,is_instance_valid(mount))
	if burst_fired == 0 or str(gunner_rules.get("userofasburstdelays","no")) in ["yes","true","1"]:
		cooldown *= firing_modifier("rof")
	held.recoil = 1.0
	held.trigger_fire()
	var muzzle_start := camera.to_global(Vector3(0.095,-0.07,-0.36))
	if held.visible and is_instance_valid(held.beam_emitter):
		muzzle_start = held.beam_emitter.global_position
	var muzzle_end := muzzle_start-camera.global_basis.z*maxf(1.0,minf(reach*0.12,2.5))
	show_weapon_discharge(muzzle_start,muzzle_end,weapon)
	reports.play_report(weapon.get("report",""),camera.global_position)
	var origin := camera.global_position
	if weapon.get("anim","") == control_rules.repair_pulse.animation:
		apply_repair_pulse(origin)
	if weapon.get("projectile","") in ["chiefballp","anayigunp","revgcproj","eliteguardcannon","archerweaponp"]:
		var orb := preload("res://aimed_orb.gd").new()
		if weapon.projectile == "archerweaponp":
			var arrow := ViewModel.new()
			arrow.position = Vector3.ZERO
			arrow.arrow(Vector3.BACK*0.12,Vector3.FORWARD*0.12)
			orb.arrow_model = arrow
		if weapon.projectile == "anayigunp":
			orb.texture = preload("res://data/anayiball.png")
			orb.hframes = 20
			orb.frame_rate = 5.0
		if weapon.projectile == "revgcproj":
			orb.texture = preload("res://data/ltbomb.png")
			orb.hframes = 15
		if weapon.projectile == "eliteguardcannon":
			orb.texture = preload("res://data/virusball.png")
			orb.hframes = 9
		if weapon.projectile in ["revgcproj","eliteguardcannon","archerweaponp"]:
			var aim := PhysicsRayQueryParameters3D.create(origin,origin-camera.global_basis.z*reach)
			if is_instance_valid(mount):
				aim.exclude = [mount.get_rid()]
			var aimed_at := get_world_3d().direct_space_state.intersect_ray(aim)
			orb.arc_span = maxf(0.01,origin.distance_to(aimed_at.get("position",aim.to)))
		orb.direction = -camera.global_basis.z
		orb.speed = float(weapon.get("speed",100)) * 15.0 / 256.0
		orb.reach = reach
		orb.minimum_range = float(weapon.get("minimumrange",0))
		if is_instance_valid(mount):
			orb.excluded.append(mount.get_rid())
		level.add_child(orb)
		orb.global_position = origin
		orb.collided.connect(on_aimed_orb_collision.bind(weapon_id,weapon,firing_modifier("firepower"),firing_vehicle()))
		return
	var query := PhysicsRayQueryParameters3D.create(origin, origin-camera.global_basis.z*reach)
	if is_instance_valid(mount):
		query.exclude = [mount.get_rid()]
	query.hit_from_inside = true
	var result := get_world_3d().direct_space_state.intersect_ray(query)
	var electric := str(weapon.get("iselectricbolt","no")) in ["true","yes","1"]
	if electric or str(weapon.get("islaser","no")) in ["true","yes","1"]:
		var end: Vector3 = result.get("position",origin-camera.global_basis.z*reach)
		var start := camera.to_global(Vector3(0.095,-0.07,-0.36))
		if held.visible and is_instance_valid(held.beam_emitter):
			start = held.beam_emitter.global_position
		if electric:
			draw_electric_bolt(start,end)
		else:
			draw_laser(start,end)
	if result.is_empty() or origin.distance_to(result.position) < float(weapon.get("minimumrange",0)):
		return
	impact(result.position,result.collider as Actor)
	show_impact_animation(result.position,str(weapon.get("warhead","")))

func show_weapon_discharge(start: Vector3, end: Vector3, properties: Dictionary):
	var flash := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 0.075
	mesh.height = 0.15
	mesh.radial_segments = 8
	mesh.rings = 4
	flash.mesh = mesh
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.no_depth_test = true
	material.albedo_color = Color("#ffd98a")
	material.emission_enabled = true
	material.emission = Color("#ff9b38")
	material.emission_energy_multiplier = 3.0
	flash.material_override = material
	level.add_child(flash)
	flash.global_position = start
	flash.scale = Vector3.ONE * randf_range(0.8,1.2)
	var flare := flash.create_tween()
	flare.tween_property(flash,"scale",Vector3.ONE*0.08,0.075)
	flare.tween_callback(flash.queue_free)
	var tracer := MeshInstance3D.new()
	var beam := CylinderMesh.new()
	beam.top_radius = 0.008
	beam.bottom_radius = 0.018
	beam.height = maxf(start.distance_to(end),0.01)
	beam.radial_segments = 5
	tracer.mesh = beam
	var tracer_material := StandardMaterial3D.new()
	tracer_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	tracer_material.albedo_color = Color("#ffd28a")
	tracer_material.emission_enabled = true
	tracer_material.emission = Color("#ff9e45")
	tracer_material.emission_energy_multiplier = 1.6
	tracer.material_override = tracer_material
	level.add_child(tracer)
	tracer.global_position = start.lerp(end,0.5)
	tracer.look_at_from_position(tracer.global_position,end,Vector3.UP)
	tracer.rotate_object_local(Vector3.RIGHT,PI*0.5)
	var fade := tracer.create_tween()
	fade.tween_property(tracer,"transparency",1.0,0.09)
	fade.tween_callback(tracer.queue_free)

func apply_repair_pulse(origin: Vector3):
	var pulse: Dictionary = control_rules.repair_pulse
	var radius := float(pulse.radius)
	if radius <= 0:
		return
	for node in level.get_children():
		if not node is Actor or node.is_queued_for_deletion():
			continue
		var target: Actor = node
		var distance := origin.distance_to(target.global_position)
		if distance > radius or pulse.immunity in str(target.unit_rules.get("immuneto","")).split(","):
			continue
		var modifier := float(pulse.modifiers.get(target.armor,1))
		var amount := int(pulse.damage * lerpf(1.0,float(pulse.edge),distance/radius) * modifier)
		if amount != 0:
			damage_actor(target,amount,true,firing_vehicle())

func draw_electric_bolt(start: Vector3, end: Vector3):
	var mesh := ImmediateMesh.new()
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	var segments := clampi(ceili(start.distance_to(end)*3),3,40)
	var defaults := [Color.WHITE,Color("#88adff"),Color.BLUE]
	var custom := str(weapon.get("iscustomcolor","no")) in ["yes","true","1"]
	mesh.surface_begin(Mesh.PRIMITIVE_LINES,material)
	for strand in 3:
		var color: Color = defaults[strand]
		var rgb := str(weapon.get("eboltcolor%d" % (strand+1),"")).split(",")
		if custom and rgb.size()==3:
			color = Color8(int(rgb[0]),int(rgb[1]),int(rgb[2]))
		var previous := start
		for i in range(1,segments+1):
			var point := start.lerp(end,float(i)/segments)
			if i < segments:
				point += camera.global_basis.x*randf_range(-0.045,0.045)+camera.global_basis.y*randf_range(-0.045,0.045)
			mesh.surface_set_color(color)
			mesh.surface_add_vertex(previous)
			mesh.surface_add_vertex(point)
			previous = point
	mesh.surface_end()
	var bolt := MeshInstance3D.new()
	bolt.mesh = mesh
	bolt.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	level.add_child(bolt)
	bolt.create_tween().tween_callback(bolt.queue_free).set_delay(0.13)

func draw_laser(start: Vector3, end: Vector3):
	var length := start.distance_to(end)
	if length < 0.01:
		return
	var color := Color.RED
	var rgb := str(weapon.get("laserinnercolor","255,0,0")).split(",")
	if rgb.size()==3:
		color = Color8(int(rgb[0]),int(rgb[1]),int(rgb[2]))
	if str(weapon.get("ishousecolor","no")) in ["true","yes","1"]:
		var house: String = countries.get_item_metadata(countries.selected)
		if house.is_empty():
			house = str(active_unit.unit.get("requiredhouses",info.get("player_house",""))).get_slice(",",0)
		var hsv := str(control_rules.house_colors.get(house,"")).split(",")
		if hsv.size()==3:
			color = Color.from_hsv(float(hsv[0])/255,float(hsv[1])/255,float(hsv[2])/255)
	var mesh := CylinderMesh.new()
	mesh.radial_segments = 8
	mesh.rings = 0
	mesh.top_radius = maxf(0.008,float(weapon.get("lasersize",1))*0.007)
	mesh.bottom_radius = mesh.top_radius
	mesh.height = length
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.albedo_color = color
	mesh.material = material
	var beam := MeshInstance3D.new()
	beam.mesh = mesh
	beam.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	level.add_child(beam)
	beam.position = (start+end)*0.5
	beam.quaternion = Quaternion(Vector3.UP,start.direction_to(end))
	var fade := beam.create_tween()
	fade.tween_property(material,"albedo_color:a",0.0,maxf(1,float(weapon.get("laserduration",15)))/15.0)
	fade.tween_callback(beam.queue_free)

func firing_vehicle() -> WeakRef:
	return weakref(mount) if is_instance_valid(mount) else null

func firing_modifier(ability: String) -> float:
	if not is_instance_valid(mount):
		return float(rank_modifiers.get(ability,1))
	if mount.vehicle_veterancy < 1:
		return 1.0
	var rank_key := "eliteabilities" if mount.vehicle_veterancy >= 2 else "veteranabilities"
	var abilities: String = mount.unit_rules.get(rank_key,"")
	return float(control_rules.veteran_modifiers.get(ability,1)) if ability in abilities.split(",") else 1.0

func on_aimed_orb_collision(point: Vector3, collider: Object, id: String, properties: Dictionary, firepower := 1.0, vehicle: WeakRef = null):
	if is_instance_valid(camera):
		resolve_impact(point,collider as Actor,id,properties,firepower,vehicle)

func impact(point: Vector3, direct: Actor):
	resolve_impact(point,direct,weapon_id,weapon,firing_modifier("firepower"),firing_vehicle())

func resolve_impact(point: Vector3, direct: Actor, id: String, properties: Dictionary, firepower := 1.0, vehicle: WeakRef = null):
	if is_instance_valid(direct) and direct.is_structure and vehicle == null and properties.get("sabotagecursor","no")=="yes" and active_unit.unit.get("c4","no")=="yes":
		if not direct.friendly and not direct.charge_planted and direct.unit_rules.get("canc4","yes") not in ["no","false","0"]:
			direct.charge_planted = true
			var timer := Timer.new()
			timer.one_shot = true
			direct.add_child(timer)
			timer.timeout.connect(func():
				if is_instance_valid(camera) and direct.get_parent()==level and not direct.is_queued_for_deletion():
					damage_actor(direct,direct.health,true,vehicle)
					check_victory())
			timer.start(maxf(0.001,demolition_delay))
		return
	var targets: Dictionary = info.projectile_targets.get(id,{"air":false,"ground":true})
	var airborne_hit := is_instance_valid(direct) and direct.airborne
	if not targets.get("air" if airborne_hit else "ground",false):
		return
	var result: int = crosshair.Hit.MISS
	var damage_table: Dictionary = info.direct_hits.get(id,{})
	if firepower != 1.0:
		damage_table = info.promoted_hits.get(id,damage_table)
	var warhead: String = properties.get("warhead","")
	if warhead in control_rules.ivan_charge.disarm and is_instance_valid(direct):
		var timer := direct.get_node_or_null("IvanCharge") as Timer
		if is_instance_valid(timer) and timer.get_meta("detachable",true) and not timer.is_queued_for_deletion():
			timer.stop()
			timer.queue_free()
			return
	if control_rules.ivan_charge.planting.has(warhead):
		if is_instance_valid(direct) and damage_table.get(direct.armor,0) > 0:
			attach_ivan_charge(direct,warhead,properties,vehicle)
		return
	if control_rules.temporal.has(warhead):
		if is_instance_valid(direct) and not direct.friendly and direct.armor in control_rules.temporal[warhead] and direct.unit_rules.get("warpable","yes") not in ["no","false","0"]:
			warp_target = direct
			warp_left = direct.full_health*10
		return
	if control_rules.has(warhead):
		if not is_instance_valid(direct) or direct.friendly or direct.is_queued_for_deletion():
			return
		if direct.unit_rules.get("immunetopsionics","no") in ["yes","true","1"] or direct.armor not in control_rules[warhead].armors:
			return
		if not control_rules[warhead].permanent:
			var capacity := int(properties.get("damage",1))
			var unlimited := str(properties.get("infinitemindcontrol","no")) in ["yes","true","1"]
			var release_oldest := str(active_unit.unit.get("multimindcontrol.releasevictim",control_rules.release_oldest)) in ["yes","true","1"]
			if not unlimited and controlled_units.size() >= capacity:
				if controlled_units.is_empty() or (capacity != 1 and not release_oldest):
					return
				var released: Actor = controlled_units.pop_front()
				allied_gunners.erase(released)
				released.friendly = false
				if released.counts_for_victory:
					remaining += 1
				if not released.attack.is_empty():
					attackers.append(released)
			controlled_units.append(direct)
		if not direct.weapon_slots.is_empty():
			allied_gunners.append(direct)
		direct.friendly = true
		attackers.erase(direct)
		if direct.counts_for_victory:
			remaining -= 1
		update_status()
	elif is_instance_valid(direct) and accepts_warhead(direct,warhead):
		var amount := float(damage_table.get(direct.armor,properties.get("damage",0)))
		result = damage_actor(direct,direct_damage(amount,warhead,direct.health,direct.full_health),true,vehicle)
	var particle: Dictionary = control_rules.impact_particles.get(properties.get("attachedparticlesystem",""),{})
	if not particle.is_empty():
		var damage := int(float(particle.damage)*firepower)
		if is_instance_valid(direct) and accepts_warhead(direct,particle.warhead):
			var amount := mini(int(particle.blast.maximum),int(damage*float(particle.blast.modifiers.get(direct.armor,1))))
			result = maxi(result,damage_actor(direct,amount,true,vehicle))
		result = maxi(result,apply_blast(point,direct,particle.blast,damage,particle.warhead,true,vehicle))
	show_impact_animation(point,warhead)
	var fragment: Dictionary = control_rules.orb_fragments.get(properties.get("projectile",""),{})
	if is_instance_valid(direct) and not fragment.is_empty():
		apply_orb_fragments(point,direct,fragment,vehicle)
	result = maxi(result,blast_damage(point,direct,id,properties,true,firepower,vehicle))
	crosshair.show_hit(result)
	check_victory()

func attach_ivan_charge(target: Actor, warhead: String, properties: Dictionary, vehicle: WeakRef = null):
	var configuration: Dictionary = control_rules.ivan_charge
	var immunity: String = configuration.planting[warhead]
	if target.has_node("IvanCharge") or target.is_queued_for_deletion():
		return
	if not immunity.is_empty() and immunity in str(target.unit_rules.get("immuneto","")).split(","):
		return
	var timer := Timer.new()
	var marker := preload("res://ivan_marker.gd").new()
	marker.countdown = timer
	marker.delay_ticks = int(configuration.delay)
	marker.flicker_ticks = int(configuration.flicker)
	target.add_child(marker)
	marker.position.y = target.eye_height + 0.25
	timer.name = "IvanCharge"
	timer.set_meta("detachable",str(properties.get("ivanbomb.detachable","yes")) not in ["no","false","0"])
	timer.tree_exiting.connect(marker.queue_free)
	timer.one_shot = true
	timer.process_callback = Timer.TIMER_PROCESS_PHYSICS
	target.add_child(timer)
	timer.timeout.connect(func():
		timer.queue_free()
		if not is_instance_valid(camera) or target.is_queued_for_deletion() or target.get_parent()!=level:
			return
		var point := target.global_position
		var result := damage_actor(target,float(configuration.hits.get(target.armor,configuration.damage)),true,vehicle)
		result = maxi(result,apply_blast(point,target,configuration.blast,int(configuration.damage),"",true,vehicle))
		crosshair.show_hit(result)
		check_victory())
	timer.start(maxf(0.001,float(configuration.delay)/15.0))

func apply_orb_fragments(point: Vector3, direct: Actor, fragment: Dictionary, vehicle: WeakRef = null):
	var nearby: Array[Actor] = []
	for node in level.get_children():
		if not node is Actor or node == direct or node.friendly or node.is_queued_for_deletion():
			continue
		if not fragment.get("air" if node.airborne else "ground",false):
			continue
		if point.distance_to(node.global_position) <= float(fragment.range) and fragment.hits.get(node.armor,0) > 0:
			nearby.append(node)
	nearby.sort_custom(func(a: Actor,b: Actor): return point.distance_squared_to(a.global_position) < point.distance_squared_to(b.global_position))
	for i in mini(nearby.size(),int(fragment.count)):
		var orb := preload("res://orb_fragment.gd").new()
		orb.target = nearby[i]
		orb.arcing = fragment.arcing
		if fragment.image == "anayiball":
			orb.texture = preload("res://data/anayiball.png")
			orb.hframes = 20
			orb.frame_rate = 5.0
		orb.damage = float(fragment.hits[nearby[i].armor])
		orb.speed = float(fragment.speed) * 15.0 / 256.0
		if orb.speed <= 0:
			orb.free()
			continue
		level.add_child(orb)
		orb.global_position = point
		orb.launch_position = point
		orb.arrived.connect(on_orb_arrived.bind(fragment.warhead,vehicle))

func on_orb_arrived(target: Actor, amount: float, warhead: String, vehicle: WeakRef = null):
	if not is_instance_valid(camera) or target.get_parent() != level or target.friendly:
		return
	show_impact_animation(target.global_position + Vector3.UP*target.eye_height,warhead)
	crosshair.show_hit(damage_actor(target,amount,true,vehicle))
	check_victory()

func show_impact_animation(point: Vector3, warhead: String):
	var animation: String = control_rules.impact_animations.get(warhead,"")
	if animation.is_empty():
		return
	reports.play_report(reports.impact_reports.get(animation,""),point)
	play_map_animation(point,animation)

func play_map_animation(point: Vector3, animation: String, flat := false):
	var effect := Sprite3D.new()
	var sprite: Dictionary = impact_sprites[animation]
	effect.texture = load("res://data/%s.png" % animation)
	effect.hframes = int(sprite.columns)
	effect.vframes = int(sprite.rows)
	effect.pixel_size = 0.012
	if flat:
		# A Westwood isometric ground diamond spans 60 by 30 pixels.
		effect.pixel_size = sqrt(2.0)/60.0
		effect.scale.y = 2.0
		effect.rotation.x = -PI/2
	else:
		effect.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	effect.modulate.a = 0.75 if sprite.translucent else 1.0
	level.add_child(effect)
	effect.global_position = point
	var frame_seconds := 60.0 / maxf(1,float(sprite.rate))
	var playback := effect.create_tween()
	playback.tween_method(effect.set_frame,0,int(sprite.frames)-1,(int(sprite.frames)-1)*frame_seconds)
	playback.tween_callback(effect.queue_free).set_delay(frame_seconds)

func accepts_warhead(target: Actor, warhead: String) -> bool:
	var filter: Dictionary = control_rules.damage_filters.get(warhead,{})
	if target.friendly and not filter.get("allies",true):
		return false
	var immunity: String = filter.get("immunity","")
	return immunity.is_empty() or immunity not in str(target.unit_rules.get("immuneto","")).split(",")

func blast_damage(point: Vector3, direct: Actor, id: String, properties: Dictionary, player_attack := true, firepower := 1.0, vehicle: WeakRef = null) -> int:
	var base := int(properties.get("damage",0))
	if base > 0:
		base = int(base*firepower)
	return apply_blast(point,direct,info.blasts.get(id,{}),base,properties.get("warhead",""),player_attack,vehicle)

func apply_blast(point: Vector3, direct: Actor, blast: Dictionary, base: int, warhead := "", player_attack := true, vehicle: WeakRef = null) -> int:
	var result := 0
	if not blast.is_empty():
		var radius := int(float(blast.radius)*256)
		for node in level.get_children():
			if not node is Actor or node == direct or node.is_queued_for_deletion():
				continue
			var target: Actor = node
			if not accepts_warhead(target,warhead):
				continue
			var distance := int(point.distance_to(target.global_position)*256)
			if distance > radius or radius == 0:
				continue
			var amount := base
			if base < 0:
				if distance >= 8:
					continue
			else:
				amount = int(lerpf(base,base*float(blast.edge),float(distance)/radius))
				amount = mini(int(blast.maximum),int(amount*float(blast.modifiers.get(target.armor,1))))
			result = maxi(result,damage_actor(target,amount,player_attack,vehicle))
	return result

func check_victory():
	if remaining == 0 and not has_future_enemy_wave():
		leave_battle()
		status.text = "战斗胜利 · 全部目标已清除"

func on_aircraft_departure(actor: Actor):
	if not is_instance_valid(camera) or actor.is_queued_for_deletion() or actor.get_parent()!=level:
		return
	remove_battle_actor(actor)
	check_victory()

func remove_battle_actor(actor: Actor):
	if actor == mount:
		toggle_mount()
	attackers.erase(actor)
	scripted_movers.erase(actor)
	allied_gunners.erase(actor)
	controlled_units.erase(actor)
	if actor.is_structure:
		update_foundation(actor,-1)
	actor.queue_free()
	if not actor.friendly and actor.counts_for_victory:
		remaining -= 1
	update_status()

func direct_damage(amount: float, warhead: String, health: float, maximum: float) -> float:
	var threshold := float(control_rules.erase_below.get(warhead,0))
	return health if amount > 0 and health < maximum*threshold else amount

func damage_actor(actor: Actor, damage: float, player_attack := true, vehicle: WeakRef = null) -> int:
	if actor.is_queued_for_deletion():
		return crosshair.Hit.MISS
	actor.health = minf(actor.full_health,actor.health-damage)
	if actor.health <= 0:
		if player_attack and not actor.friendly:
			if vehicle == null:
				gain_experience(actor)
			else:
				var gunner_vehicle := vehicle.get_ref() as Actor
				if is_instance_valid(gunner_vehicle) and not gunner_vehicle.is_queued_for_deletion():
					credit_gunner_kill(gunner_vehicle,actor)
		remove_battle_actor(actor)
		return crosshair.Hit.MISS if actor.friendly else crosshair.Hit.KILL
	return crosshair.Hit.DAMAGE if damage > 0 and not actor.friendly else crosshair.Hit.MISS

func credit_gunner_kill(vehicle: Actor, victim: Actor):
	var unit := vehicle.unit_rules
	var from_passengers: bool = unit.get("experience.frompassengers","yes") in ["yes","true","1"]
	var trainable: bool = unit.get("trainable","yes") not in ["no","false","0"]
	if trainable and vehicle.vehicle_veterancy < 2 and from_passengers:
		var threshold := float(unit.get("cost",0))*float(info.veterancy.ratio)
		if threshold <= 0:
			return
		var award := maxf(0,float(victim.unit_rules.get("cost",0)))
		vehicle.vehicle_kill_value = minf(threshold*float(info.veterancy.cap),vehicle.vehicle_kill_value+award)
		vehicle.vehicle_veterancy = vehicle.vehicle_kill_value/threshold
		if vehicle.vehicle_veterancy >= 2:
			var elite: Dictionary = vehicle.weapon_slots.get("elite"+vehicle.passenger_slot,{})
			if not elite.is_empty():
				vehicle.passenger_weapon = elite
				if vehicle == mount:
					weapon_id = elite.id
					weapon = elite.properties
	elif (vehicle.vehicle_veterancy >= 2 or not from_passengers) and unit.get("experience.promotepassengers","no") in ["yes","true","1"]:
		gain_experience(victim,float(unit.get("experience.passengermodifier",1)))

func gain_experience(victim: Actor, modifier := 1.0):
	if active_unit.unit.get("trainable","yes") in ["no","false","0"]:
		return
	var rules: Dictionary = info.get("veterancy",{})
	var threshold := float(active_unit.unit.get("cost",0))*float(rules.get("ratio",0))
	var cap := clampi(int(rules.get("cap",2)),0,2)
	if threshold <= 0 or player_rank >= cap:
		return
	var award := maxi(0,int(float(victim.unit_rules.get("cost",0))*modifier))
	experience_value = minf(experience_value+award,threshold*cap)
	var rank := floori(experience_value/threshold)
	if rank > player_rank:
		player_rank = rank
		rank_modifiers.clear()
		var abilities: String = active_unit.unit.get("eliteabilities" if rank == 2 else "veteranabilities","")
		for ability in abilities.split(",",false):
			var key := ability.strip_edges()
			if key == "self_heal":
				rank_modifiers[key] = true
			elif control_rules.veteran_modifiers.has(key):
				rank_modifiers[key] = control_rules.veteran_modifiers[key]
		if rank == 2:
			refresh_promoted_weapon.call_deferred(level)

func refresh_promoted_weapon(battle: Node3D):
	if is_instance_valid(camera) and level == battle:
		equip(slot_name,true)

func advance_guard(actor: Actor, elapsed: float, distance: float, reach: float):
	if not actor.ground_waypoints.is_empty() or not actor.follows_ground_orders or actor.mission not in ["guard","area guard","hunt"]:
		return
	var sight := float(actor.unit_rules.get("sight",5))
	var radius := maxf(reach,float(actor.unit_rules.get("guardrange",sight)))
	if actor.mission == "area guard":
		radius = maxf(radius,sight*2)
	var destination := camera.position
	if actor.mission != "hunt":
		if actor.guard_post.distance_to(destination) > radius:
			destination = actor.guard_post
		elif actor.position.distance_to(actor.guard_post) > 0.35 and distance > reach:
			destination = actor.guard_post
	elif distance <= reach:
		return
	step_toward(actor,destination,elapsed)

func update_foundation(actor: Actor, change: int):
	var center := Vector2i(floori(actor.position.x),floori(actor.position.z))
	var extent := Vector2i((actor.foundation_extent+Vector2(0.16,0.16)).floor())
	for x in range(-extent.x,extent.x+1):
		for z in range(-extent.y,extent.y+1):
			var cell := center+Vector2i(x,z)
			var count := int(occupied_foundations.get(cell,0))+change
			if count>0:
				occupied_foundations[cell] = count
			else:
				occupied_foundations.erase(cell)
			if terrain_points.has(cell):
				var id: int = terrain_points[cell]
				if terrain_graph.has_point(id):
					terrain_graph.set_point_disabled(id,count>0 or water_cells.has(cell))
				if amphibious_graph.has_point(id):
					amphibious_graph.set_point_disabled(id,count>0)
	foundation_revision += 1

func route_layer_offset(cell: Vector2i, height: float) -> int:
	if high_bridge_cells.has(cell) and height >= float(cells[cell])*0.5+1.5:
		return cells.size()
	return 0

func plan_terrain_route(actor: Actor, goal: Vector2i, goal_height: float):
	var graph := amphibious_graph if actor.crosses_water else terrain_graph
	if graph.get_point_count()==0:
		for cell: Vector2i in cells:
			var id := graph.get_point_count()
			terrain_points[cell] = id
			graph.add_point(id,Vector2(cell)+Vector2(0.5,0.5))
		for cell: Vector2i in cells:
			for direction in [Vector2i.RIGHT,Vector2i.DOWN]:
				var neighbor: Vector2i = cell+direction
				if cells.has(neighbor) and absi(cells[cell]-cells[neighbor])<=1:
					graph.connect_points(terrain_points[cell],terrain_points[neighbor])
		for cell: Vector2i in high_bridge_cells:
			if terrain_points.has(cell):
				graph.add_point(terrain_points[cell]+cells.size(),Vector2(cell)+Vector2(0.5,0.5))
		for cell: Vector2i in high_bridge_cells:
			if not terrain_points.has(cell):
				continue
			var deck_id: int = terrain_points[cell]+cells.size()
			for direction in [Vector2i.RIGHT,Vector2i.DOWN,Vector2i.UP,Vector2i.LEFT]:
				var neighbor: Vector2i = cell+direction
				if not terrain_points.has(neighbor):
					continue
				var other: int = terrain_points[neighbor]
				if high_bridge_cells.has(neighbor) and absi(cells[cell]-cells[neighbor])<=1:
					if deck_id < other+cells.size():
						graph.connect_points(deck_id,other+cells.size())
				if absi(cells[cell]+4-cells[neighbor])<=1:
					graph.connect_points(deck_id,other)
		for cell in terrain_points:
			if occupied_foundations.has(cell) or (not actor.crosses_water and water_cells.has(cell)):
				graph.set_point_disabled(terrain_points[cell])
	var start := Vector2i(floori(actor.position.x),floori(actor.position.z))
	actor.route_goal = goal
	actor.route_index = 0
	if terrain_points.has(start) and terrain_points.has(goal):
		actor.terrain_route = graph.get_point_path(terrain_points[start]+route_layer_offset(start,actor.position.y),terrain_points[goal]+route_layer_offset(goal,goal_height))

func step_toward(actor: Actor, destination: Vector3, elapsed: float):
	var goal := Vector2i(floori(destination.x),floori(destination.z))
	var goal_height := destination.y
	if actor.route_revision!=foundation_revision:
		actor.route_revision = foundation_revision
		actor.route_goal = Vector2i(-1,-1)
	if actor.route_goal!=goal:
		actor.terrain_route.clear()
		actor.route_index = 0
	while actor.route_index<actor.terrain_route.size():
		var point := actor.terrain_route[actor.route_index]
		if point.distance_to(Vector2(actor.position.x,actor.position.z))>0.03:
			destination = Vector3(point.x,actor.position.y,point.y)
			break
		actor.route_index+=1
	var offset := destination-actor.position
	offset.y = 0
	var speed := float(actor.unit_rules.get("speed",0))*0.5
	var stride := offset.limit_length(minf(0.14,speed*elapsed))
	if stride.length_squared() < 0.00001:
		return
	body_query.exclude = [actor.get_rid()]
	var blocked_by_terrain := false
	for direction: Vector3 in [stride,Vector3(stride.x,0,0),Vector3(0,0,stride.z)]:
		if direction.is_zero_approx():
			continue
		var next := actor.position+direction
		var cell := Vector2i(floori(next.x),floori(next.z))
		next.y = walk_height(cell,actor.position.y,actor.crosses_water,Vector2(next.x,next.z)-Vector2(cell))
		if is_inf(next.y):
			blocked_by_terrain = true
			continue
		if actor.is_vehicle:
			vehicle_query.shape = actor.movement_shape.shape
			vehicle_query.collision_mask = 2
			vehicle_query.exclude = [actor.get_rid()]
			vehicle_query.transform = Transform3D(Basis(Vector3.UP,atan2(-direction.x,-direction.z)),next)*actor.movement_shape.transform
			if not get_world_3d().direct_space_state.intersect_shape(vehicle_query,1).is_empty():
				blocked_by_terrain = true
				continue
		elif not clear_at(next+Vector3.UP*0.7):
			blocked_by_terrain = true
			continue
		actor.walking_for = 0.13
		actor.position = next
		actor.rotation.y = atan2(-direction.x,-direction.z)
		break
	body_query.exclude = []
	if blocked_by_terrain and actor.route_index>=actor.terrain_route.size() and (actor.route_goal!=goal or actor.route_index>0):
		plan_terrain_route(actor,goal,goal_height)

func allied_fire(elapsed: float):
	var enemies: Array[Actor] = []
	var gathered := false
	for actor: Actor in allied_gunners.duplicate():
		if actor == mount or actor.is_queued_for_deletion() or actor.mission in ["sleep","harmless"]:
			continue
		if not actor.is_physics_processing():
			actor.magazine.replenish(elapsed)
		actor.attack_delay -= elapsed
		if actor.attack_delay > 0:
			continue
		var source := actor.global_position+Vector3.UP*actor.eye_height
		var impact_point := Vector3.ZERO
		var closest := INF
		var pursuit: Actor
		var pursuit_distance := float(actor.unit_rules.get("sight",5))
		var target: Actor
		var arm: Dictionary
		var seen_enemy: Actor
		var nearest_seen := INF
		if not gathered:
			for node in level.get_children():
				if node is Actor and not node.friendly and not node.is_queued_for_deletion():
					enemies.append(node)
			gathered = true
		var weapons: Array[Dictionary] = []
		var max_distance := pursuit_distance
		for slot in ["primary","secondary"]:
			var candidate: Dictionary = actor.weapon_slots.get(slot,{})
			if not candidate.is_empty() and not control_rules.has(candidate.properties.get("warhead","")):
				weapons.append(candidate)
				max_distance = maxf(max_distance,float(candidate.properties.get("range",0)))
		var max_squared := max_distance*max_distance
		for node in enemies:
			if node.is_queued_for_deletion():
				continue
			var aim: Vector3 = node.global_position+Vector3.UP*node.eye_height
			var squared := source.distance_squared_to(aim)
			if squared > max_squared or squared >= closest*closest:
				continue
			var distance := sqrt(squared)
			if distance <= float(actor.unit_rules.get("sight",5)):
				var sight_ray := PhysicsRayQueryParameters3D.create(source,aim)
				sight_ray.exclude = [actor.get_rid()]
				if get_world_3d().direct_space_state.intersect_ray(sight_ray).get("collider") == node and distance < nearest_seen:
					seen_enemy = node
					nearest_seen = distance
			for candidate in weapons:
				var props: Dictionary = candidate.properties
				if info.direct_hits[candidate.id].get(node.armor,0)<=0:
					continue
				if not info.projectile_targets[candidate.id].get("air" if node.airborne else "ground",false):
					continue
				if distance>float(props.get("range",0)):
					if distance <= pursuit_distance:
						pursuit = node
						pursuit_distance = distance
					continue
				if distance<float(props.get("minimumrange",0)):
					continue
				var ray := PhysicsRayQueryParameters3D.create(source,aim)
				ray.exclude = [actor.get_rid()]
				var hit := get_world_3d().direct_space_state.intersect_ray(ray)
				if hit.get("collider") == node:
					impact_point = hit.position
					target = node
					arm = candidate
					closest = distance
					break
		if not target:
			if seen_enemy and actor.mission in ["guard","area guard","hunt","attack","moveattack"] and actor.ground_waypoints.is_empty():
				step_toward(actor,seen_enemy.position,elapsed)
			if pursuit and actor.follows_ground_orders and actor.ground_waypoints.is_empty():
				step_toward(actor,pursuit.position,elapsed)
			continue
		if not actor.magazine.spend(arm.properties):
			continue
		actor.fire_clock = 0
		actor.aim_target = mount if is_instance_valid(mount) else camera
		actor.rotation.y = atan2(-(target.global_position.x-actor.global_position.x),-(target.global_position.z-actor.global_position.z))
		show_weapon_discharge(source,impact_point,arm.properties)
		actor.burst_fired = (actor.burst_fired+1) % maxi(1,int(arm.properties.get("burst",1)))
		actor.attack_delay = rearm_time(arm.properties,actor.unit_rules,actor.burst_fired,actor.is_vehicle)
		reports.play_report(arm.properties.get("report",""),source)
		var amount := float(info.direct_hits[arm.id][target.armor])
		damage_actor(target,direct_damage(amount,arm.properties.get("warhead",""),target.health,target.full_health),false)
		blast_damage(impact_point,target,arm.id,arm.properties,false)
		if remaining == 0:
			check_victory()
			return

func enemy_fire(delta: float):
	ai_elapsed += delta
	if ai_elapsed < 0.075:
		return
	var elapsed := ai_elapsed
	ai_elapsed = 0
	update_enemy_infantry(elapsed)
	for i in range(scripted_movers.size()-1,-1,-1):
		var mover := scripted_movers[i]
		var dest := mover.ground_waypoints[0]
		if mover.position.distance_to(dest)<=0.35:
			mover.ground_waypoints.pop_front()
			if mover.ground_waypoints.is_empty():
				scripted_movers.remove_at(i)
		else:
			step_toward(mover,dest,elapsed)
	allied_fire(elapsed)
	if not is_instance_valid(camera):
		return
	var before := player_health
	for index in range(attackers.size()-1,-1,-1):
		if not is_instance_valid(attackers[index]) or attackers[index].is_queued_for_deletion():
			attackers.remove_at(index)
			continue
		var actor := attackers[index]
		if actor == warp_target or actor.mission in ["sleep","harmless"]:
			continue
		actor.magazine.replenish(elapsed)
		actor.attack_delay -= elapsed
		var props: Dictionary = actor.attack.properties
		var source := actor.global_position+Vector3.UP*actor.eye_height
		var aim := mount.global_position + Vector3.UP*mount.eye_height if is_instance_valid(mount) else camera.global_position
		var distance := source.distance_to(aim)
		var reach := float(props.get("range",0))
		advance_guard(actor,elapsed,distance,reach)
		if actor.attack_delay > 0 or distance > reach or distance < float(props.get("minimumrange",0)):
			continue
		var ray := PhysicsRayQueryParameters3D.create(source,aim)
		ray.exclude = [actor.get_rid()]
		var obstruction := get_world_3d().direct_space_state.intersect_ray(ray)
		if not obstruction.is_empty() and obstruction.collider != mount:
			advance_guard(actor,elapsed,distance,0.0)
			continue
		actor.aim_target = mount if is_instance_valid(mount) else camera
		if not actor.magazine.spend(props):
			actor.burst_fired = 0
			continue
		actor.fire_clock = 0
		actor.rotation.y = atan2(-(camera.global_position.x-actor.global_position.x),-(camera.global_position.z-actor.global_position.z))
		show_weapon_discharge(source,aim,props)
		reports.play_report(props.get("report",""),source)
		var hits: Dictionary = info.direct_hits[actor.attack.id]
		if is_instance_valid(mount):
			var amount := float(hits.get(mount.armor,0))
			damage_actor(mount,direct_damage(amount,props.get("warhead",""),mount.health,mount.full_health),false)
		else:
			var damage := int(hits.get(active_unit.unit.get("armor","none"),0))
			if deployed:
				damage = int(damage*float(control_rules.deployed_damage.get(props.get("warhead",""),1)))
			if damage > 0:
				damage = maxi(1,int(damage/maxf(0.001,float(rank_modifiers.get("stronger",1)))))
			player_health -= direct_damage(damage,props.get("warhead",""),player_health,float(active_unit.unit.get("strength",100)))
			if damage > 0:
				damage_flash = 0.28
		actor.burst_fired = (actor.burst_fired+1) % maxi(1,int(props.get("burst",1)))
		actor.attack_delay = rearm_time(props,actor.unit_rules,actor.burst_fired,actor.is_vehicle)
		if player_health <= 0:
			leave_battle()
			status.text = "战斗失败 · 步兵已阵亡"
			return
	if before != player_health:
		update_status()

func update_enemy_infantry(elapsed: float):
	if not is_instance_valid(camera):
		return
	var player_actor: Actor = mount if is_instance_valid(mount) else null
	var target_position := player_actor.position if player_actor else camera.position
	for node in level.get_children():
		if not node is Actor:
			continue
		var actor := node as Actor
		if actor.friendly or actor.is_structure or not actor.follows_ground_orders or actor.is_queued_for_deletion():
			continue
		var distance := actor.position.distance_to(target_position)
		var vision := float(actor.unit_rules.get("sight",5))
		if actor.mission in ["sleep","harmless"]:
			continue
		if actor.mission in ["guard","area guard"]:
			var leash := vision if actor.mission == "guard" else vision*2.0
			if actor.guard_post.distance_to(target_position) > leash and actor.position.distance_to(actor.guard_post) > 0.35:
				step_toward(actor,actor.guard_post,elapsed)
			elif actor.mission == "guard" and actor.position.distance_to(actor.guard_post) <= 0.35:
				actor.idle_clock += elapsed
				if actor.idle_clock >= 4.0:
					actor.idle_clock = 0.0
					var patrol_angle := randf() * TAU
					var patrol_distance := randf_range(0.5,1.5)
					var patrol_goal := actor.guard_post + Vector3(cos(patrol_angle),0,sin(patrol_angle))*patrol_distance
					if cells.has(Vector2i(floori(patrol_goal.x),floori(patrol_goal.z))):
						step_toward(actor,patrol_goal,elapsed)
		elif actor.mission in ["hunt","attack","moveattack"] and distance > 1.2 and distance <= maxf(vision,float(actor.unit_rules.get("guardrange",vision))):
			step_toward(actor,target_position,elapsed)
		elif actor.mission in ["hunt","attack","moveattack"] and distance > 1.2:
			var unseen := INF
			var visible_target: Actor
			for candidate in level.get_children():
				if not candidate is Actor or candidate.friendly or candidate.is_queued_for_deletion():
					continue
				var candidate_distance := actor.position.distance_to(candidate.position)
				if candidate_distance > vision or candidate_distance >= unseen:
					continue
				var ray := PhysicsRayQueryParameters3D.create(actor.global_position+Vector3.UP*actor.eye_height,
					candidate.global_position+Vector3.UP*candidate.eye_height)
				ray.exclude = [actor.get_rid()]
				if get_world_3d().direct_space_state.intersect_ray(ray).get("collider") == candidate:
					visible_target = candidate
					unseen = candidate_distance
			if visible_target:
				step_toward(actor,visible_target.position,elapsed)

func heal_player(delta: float):
	var rules: Dictionary = active_unit.unit
	if not rank_modifiers.has("self_heal") and rules.get("selfhealing","no") not in ["yes","true","1"]:
		return
	var cap := float(rules.get("strength",100))
	if player_health >= cap:
		healing_clock = 0
		return
	var period := float(rules.get("selfhealing.rate",rules.get("selfhealingrate",control_rules.self_heal_minutes)))*60.0
	var amount := int(rules.get("selfhealing.amount",rules.get("selfhealingamount",1)))
	if period <= 0 or amount <= 0:
		return
	healing_clock += delta
	var ticks := floori(healing_clock/period)
	if ticks > 0:
		healing_clock -= ticks*period
		player_health = minf(cap,player_health+amount*ticks)
		if player_health >= cap:
			healing_clock = 0
		update_status()

func sustain_warp(delta: float, firing: bool):
	if not is_instance_valid(warp_target) or warp_target.is_queued_for_deletion() or not firing:
		warp_target = null
		return
	var origin := camera.global_position
	var ray := PhysicsRayQueryParameters3D.create(origin, origin-camera.global_basis.z*float(weapon.get("range",0)))
	ray.hit_from_inside = true
	if is_instance_valid(mount):
		ray.exclude = [mount.get_rid()]
	if get_world_3d().direct_space_state.intersect_ray(ray).get("collider") != warp_target:
		warp_target = null
		return
	warp_left -= float(weapon.get("damage",0))*15*delta
	crosshair.warp_progress = clampf(1.0-warp_left/(warp_target.full_health*10),0,1)
	if warp_left <= 0:
		damage_actor(warp_target,warp_target.health,true,firing_vehicle())
		warp_target = null
		check_victory()

func _physics_process(delta: float):
	if not is_instance_valid(camera):
		return
	if check_spawn:
		check_spawn = false
		resolve_spawn()
	advance_reinforcements(delta)
	if is_instance_valid(mount) and mount.magazine.capacity > 0:
		update_status()
	if magazine.replenish(delta):
		update_status()
	heal_player(delta)
	if damage_flash > 0:
		damage_flash = maxf(0,damage_flash-delta*1.7)
		battlefield_tint.material.set_shader_parameter("tint",Color(1.0,1.0-damage_flash*0.9,1.0-damage_flash*0.9))
		battlefield_tint.show()
	else:
		battlefield_tint.hide()
		battlefield_tint.material.set_shader_parameter("tint",Color.WHITE)
	enemy_fire(delta)
	if not is_instance_valid(camera):
		return
	cooldown = maxf(0,cooldown-delta)
	var tapped := fire_pressed
	fire_pressed = false
	var firing := Input.is_mouse_button_pressed(MOUSE_BUTTON_LEFT)
	if is_instance_valid(warp_target) or crosshair.warp_progress >= 0:
		sustain_warp(delta,firing)
		if not is_instance_valid(camera):
			return
	elif burst_fired > 0 or firing or tapped:
		shoot()
		if not is_instance_valid(camera):
			return
	if is_instance_valid(mount):
		return
	var input := Vector3(int(Input.is_key_pressed(KEY_D))-int(Input.is_key_pressed(KEY_A)),0,
		int(Input.is_key_pressed(KEY_S))-int(Input.is_key_pressed(KEY_W)))
	if deployed:
		input = Vector3.ZERO
	held.animate(delta, input.length_squared() > 0)
	var step := input.normalized().rotated(Vector3.UP,camera.rotation.y)*delta*float(active_unit.unit.get("speed",4))*0.5*float(rank_modifiers.get("faster",1))
	move_player(step)

func clear_at(eye: Vector3) -> bool:
	body_query.transform = Transform3D(Basis.IDENTITY,eye-Vector3.UP*0.3)
	return get_world_3d().direct_space_state.intersect_shape(body_query,1).is_empty()

func resolve_spawn():
	var origin := Vector2i(floori(camera.position.x),floori(camera.position.z))
	if (player_crosses_water or not water_cells.has(origin)) and clear_at(camera.position):
		return
	var best_distance := INF
	var best := camera.position
	for cell: Vector2i in cells:
		var distance := origin.distance_squared_to(cell)
		if distance >= best_distance or (not player_crosses_water and water_cells.has(cell)):
			continue
		var point := Vector3(cell.x+0.5,cells[cell]*0.5+0.7,cell.y+0.5)
		if clear_at(point):
			best = point
			best_distance = distance
	camera.position = best

func walk_height(cell: Vector2i, previous: float, crosses_water: bool, uv := Vector2(0.5,0.5)) -> float:
	if not cells.has(cell):
		return INF
	var ground := float(cells[cell])*0.5
	if high_bridge_cells.has(cell) and absf(ground+2.0-previous)<=0.51:
		return ground+2.0
	ground += ramp_rise(cell,uv)
	if absf(ground-previous)>0.51 or (not crosses_water and water_cells.has(cell)):
		return INF
	return ground

func move_player(step: Vector3):
	if step.is_zero_approx():
		return
	var steps := maxi(1,ceili(step.length()/0.14))
	var stride := step/steps
	for i in steps:
		for axis in [Vector3(stride.x,0,0),Vector3(0,0,stride.z)]:
			if axis.is_zero_approx():
				continue
			var next: Vector3 = camera.position+axis
			var cell := Vector2i(floori(next.x),floori(next.z))
			next.y = walk_height(cell,camera.position.y-0.7,player_crosses_water,Vector2(next.x,next.z)-Vector2(cell))+0.7
			if not is_inf(next.y) and clear_at(next):
				camera.position = next
