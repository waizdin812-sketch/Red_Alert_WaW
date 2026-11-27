extends RefCounted

var capacity: int
var rounds: int
var ticks: int
var empty_ticks: int
var elapsed := 0.0

func _init(rules: Dictionary):
	capacity = int(rules.get("ammo",-1))
	rounds = capacity
	ticks = int(rules.get("reload",0))
	empty_ticks = int(rules.get("emptyreload",0))

func spend(properties: Dictionary) -> bool:
	if capacity < 0:
		return true
	var cost := maxi(0,int(properties.get("ammo",1)))
	if rounds < cost:
		return false
	if cost > 0:
		rounds -= cost
		elapsed = 0
	return true

func replenish(delta: float) -> bool:
	if rounds >= capacity:
		return false
	var before := rounds
	elapsed += delta
	while rounds < capacity:
		var period := (empty_ticks if rounds == 0 and empty_ticks > 0 else ticks)/15.0
		if period <= 0 or elapsed < period:
			break
		elapsed -= period
		rounds += 1
	return rounds != before
