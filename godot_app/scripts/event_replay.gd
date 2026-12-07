extends Node
## Plays back out/events.jsonl written by the Python network core.
## Add as an Autoload (or child node), connect to `event_played`, and animate from there:
##   tx -> spawn a packet at ev.node      hop -> move it to the next node (ev.node)
##   rx -> bounce + sparkles              drop / firewall_block -> cartoon puff
##   alert -> red warning bubble on ev.src / ev.dst     refused -> small "no" bubble
## Event fields are documented in docs/simulation_and_interface.md.
signal event_played(ev: Dictionary)
signal finished

var events: Array = []
var index := 0
var playing := false
var sim_ms_per_second := 12.0    # how fast simulated time runs; lower = slower animation
var gap_cap_ms := 120.0          # idle stretches in the log (e.g. 6 s of waiting) are squeezed to this
var _clock_ms := 0.0

func load_file(path: String) -> bool:
	var f := FileAccess.open(path, FileAccess.READ)
	if f == null:
		push_error("Cannot open %s" % path)
		return false
	events.clear()
	while not f.eof_reached():
		var line := f.get_line().strip_edges()
		if line == "":
			continue
		var parsed = JSON.parse_string(line)
		if parsed is Dictionary:
			events.append(parsed)
	reset()
	return true

func play() -> void:
	playing = true

func pause() -> void:
	playing = false

func reset() -> void:
	index = 0
	_clock_ms = 0.0
	playing = false

func get_time_ms() -> float:
	return _clock_ms

func at_end() -> bool:
	return index >= events.size()

func step() -> void:
	## Step-forward button: jump the clock to the next event and play it.
	if index < events.size():
		_clock_ms = max(_clock_ms, float(events[index]["t"]))
		_emit_next()

func _process(delta: float) -> void:
	if not playing:
		return
	_clock_ms += delta * sim_ms_per_second
	if index < events.size():
		# Skip dead time: never wait longer than gap_cap_ms for the next event.
		var next_t := float(events[index]["t"])
		if next_t - _clock_ms > gap_cap_ms:
			_clock_ms = next_t - gap_cap_ms
	while index < events.size() and float(events[index]["t"]) <= _clock_ms:
		_emit_next()

func _emit_next() -> void:
	event_played.emit(events[index])
	index += 1
	if index >= events.size():
		playing = false
		finished.emit()
