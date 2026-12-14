extends Node2D
## Short-lived cartoon effects: puff, sparkle, ripple, block, bubble.

var kind := "puff"
var text := ""
var color := Color.WHITE
var duration := 0.8
var t := 0.0
var on_done := Callable()

func start() -> void:
	var tw := create_tween()
	tw.tween_method(_set_t, 0.0, 1.0, duration)
	tw.tween_callback(_finish)

func _set_t(v: float) -> void:
	t = v
	queue_redraw()

func _finish() -> void:
	if on_done.is_valid():
		on_done.call()
	queue_free()

func _draw() -> void:
	var fade := 1.0 - t
	match kind:
		"puff":
			for i in range(7):
				var a := TAU * float(i) / 7.0
				draw_circle(Vector2.from_angle(a) * (6.0 + 26.0 * t), 12.0 * (0.6 + t), Color(0.62, 0.64, 0.7, fade))
			draw_string(ThemeDB.fallback_font, Vector2(-30, -30 - 20.0 * t), "poof!", HORIZONTAL_ALIGNMENT_CENTER, 60, 14, Color(0.3, 0.32, 0.4, fade))
		"sparkle":
			for i in range(8):
				var d := Vector2.from_angle(TAU * float(i) / 8.0 + 0.3)
				var c := d * (10.0 + 38.0 * t)
				var s := 6.0 * fade
				var col := Color(1.0, 0.65, 0.1, fade)
				draw_line(c - Vector2(s, 0), c + Vector2(s, 0), col, 2.0)
				draw_line(c - Vector2(0, s), c + Vector2(0, s), col, 2.0)
		"ripple":
			draw_arc(Vector2.ZERO, 12.0 + 70.0 * t, 0.0, TAU, 48, Color(color.r, color.g, color.b, fade), 3.0)
		"block":
			var s := 18.0 * minf(1.0, t * 5.0 + 0.2)
			draw_circle(Vector2.ZERO, s + 4.0, Color(0.9, 0.1, 0.1, fade))
			draw_line(Vector2(-s, -s) * 0.6, Vector2(s, s) * 0.6, Color(1, 1, 1, fade), 4.0)
			draw_line(Vector2(-s, s) * 0.6, Vector2(s, -s) * 0.6, Color(1, 1, 1, fade), 4.0)
		"bubble":
			var font: Font = ThemeDB.fallback_font
			var size := 13
			var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x + 16.0
			var alpha := 1.0 if t < 0.7 else (1.0 - t) / 0.3
			var rect := Rect2(-w / 2.0, -12.0 - 14.0 * t, w, 24.0)
			var sb := StyleBoxFlat.new()
			sb.bg_color = Color(color.r, color.g, color.b, 0.92 * alpha)
			sb.set_corner_radius_all(9)
			sb.draw(get_canvas_item(), rect)
			draw_string(font, Vector2(rect.position.x + 8.0, rect.position.y + 17.0), text,
				HORIZONTAL_ALIGNMENT_LEFT, -1, size, Color(1, 1, 1, alpha))
