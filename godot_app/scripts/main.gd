extends Node2D
## PacketLab replay viewer: draws the lab topology and animates out/events.jsonl.
## Controls: Space = play/pause, Right = step, R = reset. Drop a .jsonl file on the window to load it.

const ReplayScript := preload("res://scripts/event_replay.gd")
const NetNodeScript := preload("res://scripts/net_node.gd")
const PacketScript := preload("res://scripts/packet.gd")
const EffectScript := preload("res://scripts/effect.gd")

# name -> [kind, ip, position, accent colour]
const DEVICES := {
	"alice":   ["host", "10.0.1.10", Vector2(130, 150), Color(0.35, 0.65, 1.0)],
	"mallory": ["host", "10.0.1.66", Vector2(130, 330), Color(1.0, 0.35, 0.35)],
	"sensor":  ["host", "10.0.1.50", Vector2(130, 510), Color(0.4, 0.85, 0.5)],
	"sw1":     ["switch", "", Vector2(340, 330), Color(0.6, 0.6, 0.95)],
	"r1":      ["router", "10.0.1.1 / 10.0.2.1", Vector2(560, 330), Color(1.0, 0.7, 0.25)],
	"sw2":     ["switch", "", Vector2(790, 330), Color(0.6, 0.6, 0.95)],
	"dns":     ["host", "10.0.2.53", Vector2(1030, 190), Color(0.75, 0.5, 1.0)],
	"web":     ["host", "10.0.2.80", Vector2(1030, 470), Color(0.35, 0.8, 0.8)],
}
const LINKS := [["alice", "sw1"], ["mallory", "sw1"], ["sensor", "sw1"], ["sw1", "r1"],
	["r1", "sw2"], ["sw2", "dns"], ["sw2", "web"]]
const BASE_MS_PER_SECOND := 12.0

var replay: Node
var nodes := {}              # name -> NetNode
var ip_to_node := {}         # ip -> node name
var links: Array = []        # [a, b] pairs
var packets := {}            # pid -> Packet
var fx_layer: Node2D
var pkt_layer: Node2D
var node_layer: Node2D

var play_btn: Button
var speed_label: Label
var status_label: Label
var banner: Label
var banner_tween: Tween
var log_view: RichTextLabel
var file_dialog: FileDialog

func _ready() -> void:
	RenderingServer.set_default_clear_color(Color(1, 1, 1))
	for l in LINKS:
		links.append(l)
	node_layer = Node2D.new()
	pkt_layer = Node2D.new()
	fx_layer = Node2D.new()
	add_child(node_layer)
	add_child(pkt_layer)
	add_child(fx_layer)
	for n in DEVICES:
		var d: Array = DEVICES[n]
		_add_device(n, d[0], d[1], d[2], d[3])
	replay = ReplayScript.new()
	add_child(replay)
	replay.sim_ms_per_second = BASE_MS_PER_SECOND
	replay.event_played.connect(_on_event)
	replay.finished.connect(_on_finished)
	_build_ui()
	get_window().files_dropped.connect(_on_files_dropped)
	var path := _find_events_file()
	if path != "" and replay.load_file(path):
		_after_load()
	else:
		_show_banner("No events file found. Run demo.py, then drop out/events.jsonl here or press Open.", Color(0.75, 0.4, 0.0), 8.0)

# ------------------------------------------------------------------ setup

func _add_device(n: String, kind: String, ip: String, pos: Vector2, color: Color) -> Node2D:
	var nn: Node2D = NetNodeScript.new()
	node_layer.add_child(nn)
	nn.setup(n, kind, ip, pos, color)
	nodes[n] = nn
	for part in ip.split("/"):
		var p := part.strip_edges()
		if p != "":
			ip_to_node[p] = n
	return nn

func _find_events_file() -> String:
	var args := OS.get_cmdline_user_args()
	for i in range(args.size()):
		if args[i].begins_with("--events="):
			return args[i].substr(9)
		if args[i] == "--events" and i + 1 < args.size():
			return args[i + 1]
	var candidates := [
		"res://data/events.jsonl",
		ProjectSettings.globalize_path("res://").path_join("../out/events.jsonl"),
	]
	for c in candidates:
		if FileAccess.file_exists(c):
			return c
	return ""

func _after_load() -> void:
	_reset_view()
	# Learn IP -> device names from the log (covers topologies other than the default one).
	for ev in replay.events:
		if ev.get("kind", "") == "tx":
			_learn_ip(str(ev.get("src", "")), str(ev.get("src_name", "")))
			_learn_ip(str(ev.get("dst", "")), str(ev.get("dst_name", "")))
	_update_status()
	_show_banner("Loaded %d events. Press Play (or Space)." % replay.events.size(), Color(0.1, 0.4, 0.75), 3.0)
	play_btn.text = "Play"

func _learn_ip(ip: String, n: String) -> void:
	if ip != "" and n != "" and not ip_to_node.has(ip):
		ip_to_node[ip] = n
		_ensure_node(n)

func _ensure_node(n: String) -> Node2D:
	if nodes.has(n):
		return nodes[n]
	var extra := 0
	for k in nodes:
		if not DEVICES.has(k):
			extra += 1
	var pos := Vector2(430 + 90 * (extra % 7), 540 - 60 * int(extra / 7))
	return _add_device(n, "host", "", pos, Color(0.7, 0.7, 0.7))

func _build_ui() -> void:
	var ui := CanvasLayer.new()
	add_child(ui)
	var bar := PanelContainer.new()
	ui.add_child(bar)
	bar.theme = _light_theme()
	bar.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	var hb := HBoxContainer.new()
	hb.add_theme_constant_override("separation", 8)
	bar.add_child(hb)
	play_btn = _button(hb, "Play", _toggle_play)
	_button(hb, "Step", _on_step)
	_button(hb, "Reset", _on_reset)
	_button(hb, "Open...", _on_open)
	var sl := Label.new()
	sl.text = "  Speed"
	hb.add_child(sl)
	var slider := HSlider.new()
	slider.min_value = 0.25
	slider.max_value = 4.0
	slider.step = 0.25
	slider.value = 1.0
	slider.custom_minimum_size = Vector2(160, 0)
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.value_changed.connect(_on_speed)
	hb.add_child(slider)
	speed_label = Label.new()
	speed_label.text = "1.0x"
	hb.add_child(speed_label)
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	hb.add_child(spacer)
	status_label = Label.new()
	hb.add_child(status_label)

	banner = Label.new()
	banner.set_anchors_preset(Control.PRESET_CENTER_TOP)
	banner.offset_top = 52.0
	banner.offset_left = -400.0
	banner.offset_right = 400.0
	banner.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	banner.add_theme_font_size_override("font_size", 22)
	banner.modulate.a = 0.0
	ui.add_child(banner)

	var log_panel := PanelContainer.new()
	ui.add_child(log_panel)
	log_panel.theme = _light_theme()
	log_panel.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	log_panel.offset_top = -130.0
	log_panel.offset_bottom = 0.0
	log_view = RichTextLabel.new()
	log_view.bbcode_enabled = true
	log_view.scroll_following = true
	log_view.add_theme_font_size_override("normal_font_size", 13)
	log_panel.add_child(log_view)

	file_dialog = FileDialog.new()
	file_dialog.file_mode = FileDialog.FILE_MODE_OPEN_FILE
	file_dialog.access = FileDialog.ACCESS_FILESYSTEM
	file_dialog.filters = PackedStringArray(["*.jsonl ; Event log"])
	file_dialog.size = Vector2i(700, 450)
	file_dialog.file_selected.connect(_on_file_chosen)
	ui.add_child(file_dialog)

func _light_theme() -> Theme:
	var th := Theme.new()
	var ink := Color(0.12, 0.14, 0.22)
	var panel := StyleBoxFlat.new()
	panel.bg_color = Color(0.96, 0.97, 0.99)
	panel.border_color = Color(0.82, 0.85, 0.9)
	panel.set_border_width_all(1)
	panel.set_content_margin_all(6)
	th.set_stylebox("panel", "PanelContainer", panel)
	th.set_color("font_color", "Label", ink)
	th.set_color("default_color", "RichTextLabel", ink)
	for state in ["normal", "hover", "pressed", "focus"]:
		var sb := StyleBoxFlat.new()
		sb.bg_color = Color(0.88, 0.91, 0.97) if state != "hover" else Color(0.8, 0.86, 0.96)
		sb.set_corner_radius_all(6)
		sb.set_content_margin_all(6)
		if state == "focus":
			sb.bg_color = Color(0, 0, 0, 0)
			sb.set_border_width_all(2)
			sb.border_color = Color(0.3, 0.5, 0.85)
		th.set_stylebox(state, "Button", sb)
	for c in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		th.set_color(c, "Button", ink)
	return th

func _button(parent: Node, text: String, cb: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.pressed.connect(cb)
	parent.add_child(b)
	return b

# ------------------------------------------------------------------ drawing the static scene

func _draw() -> void:
	var font: Font = ThemeDB.fallback_font
	_zone(Rect2(40, 95, 400, 465), Color(0.2, 0.35, 0.6), "LAN  10.0.1.0/24", font)
	_zone(Rect2(690, 95, 550, 465), Color(0.3, 0.5, 0.35), "Server network  10.0.2.0/24", font)
	for l in links:
		if nodes.has(l[0]) and nodes.has(l[1]):
			draw_line(nodes[l[0]].position, nodes[l[1]].position, Color(0.62, 0.67, 0.78), 4.0)

func _zone(r: Rect2, c: Color, title: String, font: Font) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(c.r, c.g, c.b, 0.12)
	sb.border_color = Color(c.r, c.g, c.b, 0.6)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(16)
	sb.draw(get_canvas_item(), r)
	draw_string(font, r.position + Vector2(14, 22), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 15, Color(c.r, c.g, c.b, 1.0).darkened(0.25))

# ------------------------------------------------------------------ controls

func _toggle_play() -> void:
	if replay.playing:
		replay.pause()
	else:
		if replay.at_end():
			_reset_view()
		replay.play()
	play_btn.text = "Pause" if replay.playing else "Play"

func _on_step() -> void:
	replay.pause()
	play_btn.text = "Play"
	if replay.at_end():
		_reset_view()
	replay.step()

func _on_reset() -> void:
	_reset_view()
	play_btn.text = "Play"

func _on_open() -> void:
	file_dialog.popup_centered()

func _on_file_chosen(path: String) -> void:
	if replay.load_file(path):
		_after_load()

func _on_files_dropped(files: PackedStringArray) -> void:
	if files.size() > 0 and replay.load_file(files[0]):
		_after_load()

func _on_speed(v: float) -> void:
	replay.sim_ms_per_second = BASE_MS_PER_SECOND * v
	speed_label.text = "%.2fx" % v

func _on_finished() -> void:
	play_btn.text = "Play"
	_show_banner("End of log. Press Play to watch again.", Color(0.1, 0.4, 0.75), 4.0)

func _unhandled_key_input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		match event.keycode:
			KEY_SPACE:
				_toggle_play()
			KEY_RIGHT:
				_on_step()
			KEY_R:
				_on_reset()

func _process(_delta: float) -> void:
	_update_status()

func _update_status() -> void:
	if status_label == null or replay == null:
		return
	status_label.text = "t = %.1f ms   event %d / %d" % [replay.get_time_ms(), replay.index, replay.events.size()]

func _reset_view() -> void:
	replay.reset()
	for p in packets.values():
		if is_instance_valid(p):
			p.queue_free()
	packets.clear()
	for c in fx_layer.get_children():
		c.queue_free()
	for n in nodes.values():
		n.bubbles = 0
		n.glow = 0.0
		n.scale = Vector2.ONE
		n.queue_redraw()
	if log_view != null:
		log_view.clear()
	if banner != null:
		banner.modulate.a = 0.0

# ------------------------------------------------------------------ event handling

func _on_event(ev: Dictionary) -> void:
	_log_line(ev)
	var kind := str(ev.get("kind", ""))
	var node_name := str(ev.get("node", ""))
	match kind:
		"tx":
			_ensure_node(node_name)
			_remove_packet(int(ev.get("pid", -1)))
			var p := _spawn_packet(ev, node_name)
			nodes[node_name].bounce()
			if p == null:
				return
		"hop":
			var p := _packet_for(ev)
			if p != null:
				var arrived: Node2D = nodes[node_name]
				p.go(arrived.position, _seg_dur(p, ev), func(): arrived.bounce())
		"rx":
			var p := _packet_for(ev)
			var target := _ensure_node(node_name)
			if p != null:
				var pid: int = p.pid
				p.go(target.position, _seg_dur(p, ev), func():
					target.bounce()
					_fx("sparkle", target.position, 0.7)
					_remove_packet(pid))
			else:
				target.bounce()
		"drop":
			var p := _packet_for(ev, false)
			var why := str(ev.get("status", "drop")).replace("_", " ")
			if p != null:
				var pid: int = p.pid
				p.go(p.end_pos, 0.05, func():
					_fx("puff", p.position, 0.8)
					_remove_packet(pid))
			_bubble(node_name, why, Color(0.8, 0.35, 0.2))
		"firewall_block":
			var p := _packet_for(ev)
			var target := _ensure_node(node_name)
			if p != null:
				var pid: int = p.pid
				p.go(target.position, _seg_dur(p, ev), func():
					_fx("block", target.position, 0.9)
					_remove_packet(pid))
			else:
				_fx("block", target.position, 0.9)
			_bubble(node_name, "blocked", Color(0.85, 0.15, 0.15))
		"refused":
			_bubble(node_name, "no! port %s closed" % str(ev.get("dport", "")), Color(0.75, 0.3, 0.3))
		"arp_request":
			var n := _ensure_node(node_name)
			_fx("ripple", n.position, 0.8, Color(0.9, 0.65, 0.0))
			_bubble(node_name, "ARP: " + str(ev.get("detail", "")), Color(0.7, 0.6, 0.15))
		"arp_reply":
			_arp_reply(ev)
		"mac_learn":
			_bubble(node_name, "learned MAC", Color(0.25, 0.5, 0.35))
		"retry":
			_bubble(node_name, "retry", Color(0.85, 0.5, 0.1))
		"dns_query", "dns_answer", "dns_cache_hit":
			_bubble(node_name, kind.replace("_", " ") + ": " + str(ev.get("detail", "")), Color(0.5, 0.35, 0.8))
		"http_start", "http_request", "http_response", "http_done":
			_bubble(node_name, kind.replace("_", " "), Color(0.2, 0.55, 0.6))
		"sensor_reading":
			_bubble(node_name, str(ev.get("detail", "")), Color(0.25, 0.6, 0.35))
		"attack_start":
			_bubble(node_name, "ATTACK", Color(0.85, 0.15, 0.15))
			_show_banner(str(ev.get("detail", "")), Color(0.8, 0.1, 0.1), 3.0)
		"marker":
			_show_banner(str(ev.get("detail", "")), Color(0.55, 0.42, 0.0), 3.5)
		"fault":
			_show_banner("Fault injected: " + str(ev.get("detail", "")), Color(0.8, 0.4, 0.0), 3.0)
		"alert":
			_alert(ev)
		_:
			pass

func _alert(ev: Dictionary) -> void:
	var sev := str(ev.get("status", ""))
	for ip in [str(ev.get("src", "")), str(ev.get("dst", ""))]:
		var n: String = ip_to_node.get(ip, "")
		if n != "" and nodes.has(n):
			nodes[n].alert_flash()
			_bubble(n, "! IDS ALERT (%s)" % sev, Color(0.9, 0.1, 0.1))
	_show_banner("IDS alert: " + str(ev.get("detail", "")), Color(0.8, 0.1, 0.1), 4.0)

func _arp_reply(ev: Dictionary) -> void:
	var from_name := str(ev.get("node", ""))
	var to_name: String = ip_to_node.get(str(ev.get("dst", "")), "")
	var forged := str(ev.get("status", "")) == "forged"
	var col := Color(1.0, 0.25, 0.25) if forged else Color(0.85, 0.7, 0.15)
	_ensure_node(from_name)
	if forged:
		_bubble(from_name, "forged ARP!", Color(0.85, 0.15, 0.15))
	if to_name == "" or not nodes.has(to_name):
		return
	var route := _route(from_name, to_name)
	var p := _make_packet(-1, "ARP reply", col, nodes[from_name].position)
	var unit := 1.0 / maxf(replay.sim_ms_per_second, 0.1)
	for i in range(1, route.size()):
		var dest: Node2D = nodes[route[i]]
		if i == route.size() - 1:
			p.go(dest.position, maxf(unit * 0.5, 0.15), func():
				dest.bounce()
				p.queue_free())
		else:
			p.go(dest.position, maxf(unit * 0.5, 0.15))
	if route.size() < 2:
		p.queue_free()

func _route(a: String, b: String) -> Array:
	var prev := {a: ""}
	var q := [a]
	while not q.is_empty():
		var cur: String = q.pop_front()
		if cur == b:
			break
		for l in links:
			var other := ""
			if l[0] == cur:
				other = l[1]
			elif l[1] == cur:
				other = l[0]
			if other != "" and not prev.has(other):
				prev[other] = cur
				q.append(other)
	if not prev.has(b):
		return [a, b]
	var out: Array = []
	var n := b
	while n != "":
		out.push_front(n)
		n = prev[n]
	return out

# ------------------------------------------------------------------ helpers

func _packet_color(ev: Dictionary) -> Color:
	var proto := str(ev.get("proto", ""))
	var flags := str(ev.get("flags", ""))
	if proto == "ARP":
		return Color(0.85, 0.7, 0.15)
	if proto == "UDP":
		return Color(0.25, 0.7, 0.4)
	if flags.contains("R"):
		return Color(0.85, 0.25, 0.25)
	if flags.contains("S") and not flags.contains("A"):
		return Color(0.9, 0.5, 0.15)
	return Color(0.25, 0.5, 0.9)

func _packet_label(ev: Dictionary) -> String:
	var proto := str(ev.get("proto", ""))
	var flags := str(ev.get("flags", ""))
	var port := int(ev.get("dport", 0))
	if proto == "TCP":
		return "TCP %s>%d" % [flags, port]
	if proto == "UDP":
		return "UDP>%d" % port
	return proto

func _make_packet(pid: int, label: String, color: Color, pos: Vector2) -> Node2D:
	var p: Node2D = PacketScript.new()
	pkt_layer.add_child(p)
	p.pid = pid
	p.label = label
	p.color = color
	p.position = pos
	p.end_pos = pos
	return p

func _spawn_packet(ev: Dictionary, at_node: String) -> Node2D:
	var p := _make_packet(int(ev.get("pid", -1)), _packet_label(ev), _packet_color(ev), nodes[at_node].position)
	p.last_t = float(ev.get("t", 0.0))
	if p.pid >= 0:
		packets[p.pid] = p
	return p

func _packet_for(ev: Dictionary, create := true) -> Node2D:
	var pid := int(ev.get("pid", -1))
	_ensure_node(str(ev.get("node", "")))
	if packets.has(pid) and is_instance_valid(packets[pid]):
		return packets[pid]
	if not create or pid < 0:
		return null
	return _spawn_packet(ev, str(ev["node"]))

func _remove_packet(pid: int) -> void:
	if packets.has(pid):
		if is_instance_valid(packets[pid]):
			packets[pid].queue_free()
		packets.erase(pid)

func _seg_dur(p: Node2D, ev: Dictionary) -> float:
	var t := float(ev.get("t", 0.0))
	var d := maxf((t - p.last_t) / maxf(replay.sim_ms_per_second, 0.1), 0.07)
	p.last_t = t
	return d

func _fx(kind: String, pos: Vector2, dur: float, color := Color.WHITE) -> Node2D:
	var e: Node2D = EffectScript.new()
	e.kind = kind
	e.duration = dur
	e.color = color
	e.position = pos
	fx_layer.add_child(e)
	e.start()
	return e

func _bubble(node_name: String, text: String, color: Color) -> void:
	if not nodes.has(node_name):
		return
	var n: Node2D = nodes[node_name]
	var slot: int = n.bubbles % 4
	n.bubbles += 1
	var e: Node2D = EffectScript.new()
	e.kind = "bubble"
	e.text = text
	e.color = color
	e.duration = 1.8
	e.position = n.position + Vector2(0, -50 - 26 * slot)
	e.on_done = func(): n.bubbles = maxi(0, n.bubbles - 1)
	fx_layer.add_child(e)
	e.start()

func _show_banner(text: String, color: Color, hold: float) -> void:
	if banner == null:
		return
	if banner_tween != null and banner_tween.is_valid():
		banner_tween.kill()
	banner.text = text
	banner.add_theme_color_override("font_color", color)
	banner.modulate.a = 1.0
	banner_tween = create_tween()
	banner_tween.tween_interval(hold)
	banner_tween.tween_property(banner, "modulate:a", 0.0, 0.6)

func _log_line(ev: Dictionary) -> void:
	if log_view == null:
		return
	var kind := str(ev.get("kind", ""))
	var col := "5a6580"
	match kind:
		"alert", "firewall_block", "attack_start":
			col = "d02020"
		"drop", "refused", "retry", "fault":
			col = "c46a00"
		"marker":
			col = "8a6d00"
		"rx":
			col = "1a8a46"
	var detail := str(ev.get("detail", "")).replace("[", "[lb]")
	log_view.append_text("[color=#%s]%8.1f ms  %s %s %s %s[/color]\n" % [
		col, float(ev.get("t", 0.0)), kind.rpad(14), str(ev.get("node", "")).rpad(8), str(ev.get("proto", "")), detail])
	if log_view.get_paragraph_count() > 250:
		log_view.remove_paragraph(0)
