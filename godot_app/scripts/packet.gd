extends Node2D
## A packet travelling between devices. Moves through a queue of waypoints.

var pid := 0
var label := ""
var color := Color(0.3, 0.6, 1.0)
var last_t := 0.0
var end_pos := Vector2.ZERO
var _wps: Array = []
var _from := Vector2.ZERO
var _el := 0.0
var _active := false

func go(to: Vector2, dur: float, cb: Callable = Callable()) -> void:
	_wps.append({"p": to, "d": maxf(dur, 0.05), "cb": cb})
	end_pos = to

func _process(delta: float) -> void:
	queue_redraw()
	if _wps.is_empty():
		return
	var wp: Dictionary = _wps[0]
	if not _active:
		_from = position
		_el = 0.0
		_active = true
	_el += delta
	var k := clampf(_el / float(wp["d"]), 0.0, 1.0)
	position = _from.lerp(wp["p"], k)
	if k >= 1.0:
		_wps.pop_front()
		_active = false
		var cb: Callable = wp["cb"]
		if cb.is_valid():
			cb.call()

func _draw() -> void:
	var bob := sin(Time.get_ticks_msec() / 110.0 + float(pid)) * 2.5
	var r := Rect2(-15, -10 + bob, 30, 20)
	draw_rect(r, color)
	draw_rect(r, Color(0.12, 0.16, 0.28, 0.9), false, 2.0)
	draw_line(r.position, r.position + Vector2(15, 11), Color(1, 1, 1, 0.85), 1.5)
	draw_line(r.position + Vector2(30, 0), r.position + Vector2(15, 11), Color(1, 1, 1, 0.85), 1.5)
	var font: Font = ThemeDB.fallback_font
	draw_string(font, Vector2(-40, -15 + bob), label, HORIZONTAL_ALIGNMENT_CENTER, 80, 11, Color(0.12, 0.14, 0.22))
