extends Sprite3D

var countdown: Timer
var delay_ticks: int
var flicker_ticks: int

func _ready():
	texture = preload("res://data/bombcurs.png")
	hframes = 13
	billboard = BaseMaterial3D.BILLBOARD_ENABLED
	pixel_size = 0.010

func _physics_process(_delta: float):
	var elapsed := maxi(0,delay_ticks-ceili(countdown.time_left*15))
	var stage := elapsed / maxi(1,delay_ticks / (hframes-1))
	if flicker_ticks > 0 and elapsed % (2*flicker_ticks) >= flicker_ticks:
		stage += 1
	frame = hframes-2 if stage == hframes-1 else mini(stage,hframes-1)
