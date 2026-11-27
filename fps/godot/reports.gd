extends Node3D

const MAX_VOICES := 20
var rules: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/reports.txt"))
var impact_reports: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/impact-reports.txt"))
var streams := {}
var voices: Array[AudioStreamPlayer3D] = []
var next := 0

func play_report(report_list: String, source: Vector3):
	if report_list.is_empty():
		return
	var name: String = Array(report_list.split(",",false)).pick_random().strip_edges()
	if not rules.has(name):
		return
	var rule: Dictionary = rules[name]
	var sample_id: String = rule.samples.pick_random()
	if not streams.has(sample_id):
		var data := FileAccess.get_file_as_bytes("res://data/audio/%s.bin" % sample_id)
		streams[sample_id] = AudioStreamWAV.load_from_buffer(data)
	if not streams[sample_id]:
		return
	var voice: AudioStreamPlayer3D
	if voices.size() < MAX_VOICES:
		voice = AudioStreamPlayer3D.new()
		voice.unit_size = 3
		add_child(voice)
		voices.append(voice)
	else:
		voice = voices[next]
		next = (next+1)%MAX_VOICES
		for available in voices:
			if not available.playing:
				voice = available
				break
	voice.stop()
	voice.global_position = source
	voice.volume_db = linear_to_db(maxf(0.001,float(rule.volume))) - 5
	voice.stream = streams[sample_id]
	voice.play()

func stop_all():
	for voice in voices:
		voice.stop()
		voice.stream = null
	streams.clear()
