extends RefCounted

const FIELDS := ["range","minimumrange","rof","burst","speed","damage"]
static var defaults: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/weapon-defaults.txt"))

static func apply_settings(map_name: String, scenario: Dictionary, rules: Dictionary, armor_table: Dictionary):
	var root := OS.get_executable_path().get_base_dir().get_base_dir()
	var path := root.path_join(map_name)
	if not FileAccess.file_exists(path):
		path = root.path_join("maps").path_join(map_name)
	if not FileAccess.file_exists(path):
		return
	var file := FileAccess.open(path, FileAccess.READ)
	if not file:
		return
	var weapons := {}
	for entry: Dictionary in scenario.infantry.values():
		for slot: Dictionary in entry.slots.values():
			weapons[slot.id] = true
	for slots: Dictionary in scenario.armaments.values():
		for slot: Dictionary in slots.values():
			weapons[slot.id] = true
	var overrides := {}
	var waypoints := {}
	var mission_sections := {"triggers":{},"events":{},"actions":{}}
	var present_sections := {}
	var has_map := false
	var has_waypoints := false
	var section := ""
	# Weapon identifiers and numeric properties are ASCII in legacy map encodings.
	for raw in file.get_buffer(file.get_length()).get_string_from_ascii().split("\n",false):
		var line := raw.get_slice(";",0).strip_edges()
		if line.begins_with("["):
			section = line.trim_prefix("[").trim_suffix("]").strip_edges().to_lower()
			if mission_sections.has(section):
				present_sections[section] = true
			has_map = has_map or section == "map"
			has_waypoints = has_waypoints or section == "waypoints"
		elif section == "waypoints" or weapons.has(section) or mission_sections.has(section):
			var equals := line.find("=")
			if equals < 1:
				continue
			var key := line.left(equals).strip_edges().to_lower()
			var value := line.substr(equals+1).strip_edges()
			if mission_sections.has(section):
				mission_sections[section][key] = value.to_lower()
			elif section == "waypoints":
				if key.is_valid_int() and value.is_valid_int() and int(value)>=0:
					var packed := int(value)
					waypoints[str(int(key))] = [packed%1000,packed/1000]
			elif key in FIELDS and value.is_valid_float():
				if not overrides.has(section):
					overrides[section] = {}
				overrides[section][key] = value
	for key in mission_sections:
		if has_map or present_sections.has(key):
			scenario[key] = mission_sections[key]
	if has_map or has_waypoints:
		scenario.waypoints = waypoints
	var updated_damage := {}
	for entry: Dictionary in scenario.infantry.values():
		update_slots(entry.slots,overrides,updated_damage)
	for slots: Dictionary in scenario.armaments.values():
		update_slots(slots,overrides,updated_damage)

	for id in updated_damage:
		var properties: Dictionary = updated_damage[id]
		var modifiers: Dictionary = armor_table.get(properties.get("warhead",""),{})
		var damage := int(properties.get("damage",0))
		var boosted := int(damage*float(rules.veteran_modifiers.firepower)) if damage>0 else damage
		for armor in scenario.direct_hits[id]:
			var scale := float(modifiers.get(armor,1))
			scenario.direct_hits[id][armor] = damage if damage<0 else mini(rules.max_damage,int(damage*scale))
			if boosted!=damage:
				if not scenario.promoted_hits.has(id):
					scenario.promoted_hits[id] = {}
				scenario.promoted_hits[id][armor] = mini(rules.max_damage,int(boosted*scale))
		if boosted==damage:
			scenario.promoted_hits.erase(id)

static func update_slots(slots: Dictionary, overrides: Dictionary, updated_damage: Dictionary):
	for slot: Dictionary in slots.values():
		var base: Dictionary = defaults.get(slot.id,{})
		var values: Dictionary = overrides.get(slot.id,{})
		var old_damage := int(slot.properties.get("damage",0))
		for key in FIELDS:
			if values.has(key):
				slot.properties[key] = values[key]
			elif base.has(key):
				slot.properties[key] = base[key]
			elif defaults.has(slot.id):
				slot.properties.erase(key)
		if old_damage!=int(slot.properties.get("damage",0)):
			updated_damage[slot.id] = slot.properties
