extends Node2D
## One device in the lab (host, switch or router), drawn in code so no art assets are needed.

var node_name := ""
var kind := "host"
var ip := ""
var accent := Color(0.35, 0.65, 1.0)
var glow := 0.0          # red alert glow, 0..1
var bubbles := 0         # number of speech bubbles currently floating above this device

func setup(n: String, k: String, ip_text: String, pos: Vector2, color: Color) -> void:
	node_name = n
	kind = k
	ip = ip_text
	position = pos
	accent = color
	queue_redraw()

func bounce() -> void:
	var tw := create_tween()
	tw.tween_property(self, "scale", Vector2(1.25, 0.8), 0.08)
	tw.tween_property(self, "scale", Vector2.ONE, 0.4).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)

func alert_flash() -> void:
	var tw := create_tween()
	tw.tween_method(_set_glow, 1.0, 0.0, 2.5)

func _set_glow(v: float) -> void:
	glow = v
	queue_redraw()

func _draw() -> void:
	var font: Font = ThemeDB.fallback_font
	if glow > 0.0:
		draw_circle(Vector2.ZERO, 62.0, Color(1.0, 0.1, 0.1, glow * 0.35))
	var dark := Color(0.94, 0.96, 0.99)
	match kind:
		"switch":
			draw_rect(Rect2(-42, -17, 84, 34), dark)
			draw_rect(Rect2(-42, -17, 84, 34), accent, false, 3.0)
			for i in range(4):
				draw_rect(Rect2(-32 + i * 18, -6, 12, 12), accent)
		"router":
			draw_circle(Vector2.ZERO, 34.0, dark)
			draw_arc(Vector2.ZERO, 34.0, 0.0, TAU, 40, accent, 3.0)
			for a in [Vector2.RIGHT, Vector2.LEFT, Vector2.UP, Vector2.DOWN]:
				var tip: Vector2 = a * 22.0
				draw_line(-a * 22.0, tip, accent, 3.0)
				draw_line(tip, tip - a * 7.0 + a.orthogonal() * 5.0, accent, 3.0)
				draw_line(tip, tip - a * 7.0 - a.orthogonal() * 5.0, accent, 3.0)
		_:
			draw_rect(Rect2(-34, -28, 68, 46), dark)
			draw_rect(Rect2(-34, -28, 68, 46), accent, false, 3.0)
			draw_rect(Rect2(-28, -22, 56, 34), accent.lightened(0.6))
			draw_rect(Rect2(-5, 18, 10, 8), accent)
			draw_rect(Rect2(-18, 26, 36, 4), accent)
	draw_string(font, Vector2(-70, 52), node_name, HORIZONTAL_ALIGNMENT_CENTER, 140, 16, Color(0.12, 0.14, 0.22))
	if ip != "":
		draw_string(font, Vector2(-70, 68), ip, HORIZONTAL_ALIGNMENT_CENTER, 140, 12, Color(0.35, 0.4, 0.5))
