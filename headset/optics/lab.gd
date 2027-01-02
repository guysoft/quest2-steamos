extends XROrigin3D

const TARGETS := preload("res://targets.gd")
const RAYS := preload("res://rays.gdshader")
const NAMES := ["Forward", "Up", "Magnification", "Radial", "Eye spacing"]
const UNITS := ["mm", "mm", "%", "%", "mm"]
const STEPS := [2.0, 2.0, 0.5, 0.5, 0.5]
const LIMITS := [60, 70, 8, 5, 6]
const ZERO := [0.0, 0.0, 0.0, 0.0, 0.0]

@onready var head: XRCamera3D = $Head
@onready var left: XRController3D = $Left
@onready var right: XRController3D = $Right
@onready var status: Label3D = $Head/Status
@onready var targets: MeshInstance3D = $Targets
var material := ShaderMaterial.new()
var values := ZERO.duplicate()
var selected := 0
var adjusted := true
var focused := false
var centered := false
var armed := false
var stick_free := false
var ctl: FileAccess
var axes := [Vector2.ZERO, Vector2.ZERO, Vector2.ZERO, Vector2.ZERO]
var stick_label := "Stick: neutral"
var pressed := {}
var exit_time := 0.0
var trial := 0
var phase := -1
var first_adjusted := false
var start_ms := 0
var message := ""
var until_ms := 0
var next_sample := 0
var events: FileAccess
var samples: FileAccess
var xr: OpenXRInterface
var last_input := 0


func _ready() -> void:
	xr = XRServer.find_interface("OpenXR") as OpenXRInterface
	if not xr or not xr.is_initialized():
		push_error("OpenXR is not ready")
		get_tree().quit(1)
		return
	var path := OS.get_environment("OPTICS_SESSION")
	events = FileAccess.open(path + "/events.jsonl", FileAccess.WRITE)
	samples = FileAccess.open(path + "/poses.csv", FileAccess.WRITE)
	if not events or not samples:
		push_error("Cannot create session logs")
		get_tree().quit(1)
		return
	ctl = FileAccess.open("/dev/shm/q2ctl", FileAccess.READ)
	samples.store_line("ms,trial,phase,adjusted,fps,confidence,x,y,z,qx,qy,qz,qw,left,lx,ly,lz,lqx,lqy,lqz,lqw,right,rx,ry,rz,rqx,rqy,rqz,rqw,xr_rx,xr_ry,xr_lx,xr_ly,raw_rx,raw_ry,raw_lx,raw_ly")
	material.shader = RAYS
	targets.mesh = TARGETS.new().build()
	targets.material_override = material
	xr.session_stopping.connect(get_tree().quit)
	get_viewport().use_xr = true
	_event("start", {"size": str(xr.get_render_target_size())})


func _focus(active: bool) -> void:
	focused = active
	armed = false
	stick_free = false
	exit_time = 0
	if not active and phase >= 0:
		_cancel("interrupted")
	_event("focus", {"active": active})


func _event(kind: String, extra := {}) -> void:
	var row := {"ms": Time.get_ticks_msec(), "unix": Time.get_unix_time_from_system(), "event": kind, "trial": trial,
		"phase": phase, "adjusted": adjusted, "control": NAMES[selected],
		"delta": values}
	row.merge(extra)
	events.store_line(JSON.stringify(row))
	events.flush()
	samples.flush()
	print("LAB ", JSON.stringify(row))


func _apply() -> void:
	var v: Array = values if adjusted else ZERO
	material.set_shader_parameter("offset_m", Vector2(v[0], v[1]) * 0.001)
	material.set_shader_parameter("magnification", 1.0 + v[2] * 0.01)
	material.set_shader_parameter("radial", v[3] * 0.01)
	material.set_shader_parameter("separation_m", v[4] * 0.001)


func _center() -> void:
	var forward := -head.basis.z
	forward.y = 0
	if forward.length() < 0.4:
		return
	targets.transform = Transform3D(Basis.looking_at(forward.normalized()), head.position)
	centered = true
	_event("center", {"origin": [head.position.x, head.position.y, head.position.z],
		"yaw": targets.rotation.y})


func _pose(node: Node3D) -> String:
	var p := node.position
	var q := node.basis.get_rotation_quaternion()
	return "%.6f,%.6f,%.6f,%.7f,%.7f,%.7f,%.7f" % [p.x,p.y,p.z,q.x,q.y,q.z,q.w]


func _sample(ms: int) -> void:
	var tracker := XRServer.get_tracker("head") as XRPositionalTracker
	var pose := tracker.get_pose("default") if tracker else null
	var confidence := int(pose.tracking_confidence) if pose and pose.has_tracking_data else 0
	var axis_log := ""
	for axis: Vector2 in axes:
		axis_log += ",%.3f,%.3f" % [axis.x, axis.y]
	samples.store_line("%d,%d,%d,%d,%d,%d,%s,%d,%s,%d,%s" % [ms, trial, phase, int(adjusted),
		Engine.get_frames_per_second(), confidence, _pose(head),
		int(left.get_has_tracking_data() and not left.position.is_zero_approx()), _pose(left),
		int(right.get_has_tracking_data() and not right.position.is_zero_approx()), _pose(right)] + axis_log)
	if confidence == 0 and phase >= 0:
		_cancel("tracking_lost")


func _notice(text: String) -> void:
	message = text
	until_ms = Time.get_ticks_msec() + 1800


func _cancel(reason: String) -> void:
	_event(reason)
	phase = -1
	adjusted = false
	_apply()
	_notice("Trial cancelled")


func _trial_step() -> void:
	phase += 1
	start_ms = Time.get_ticks_msec()
	if phase == 0:
		trial += 1
		first_adjusted = randf() < 0.5
	if phase < 2:
		adjusted = first_adjusted if phase == 0 else not first_adjusted
		_apply()
		_event("interval")
	else:
		_event("vote_requested")


func _action(key: String) -> void:
	last_input = Time.get_ticks_msec()
	if phase >= 0:
		if key == "Y":
			_cancel("cancel")
		elif phase == 2 and key in ["A", "B", "X"]:
			var vote := "tie" if key == "X" else ("adjusted" if (key == "A") == first_adjusted else "baseline")
			_event("vote", {"choice": key, "preferred": vote})
			phase = -1
			adjusted = vote == "adjusted"
			_apply()
			_notice("Saved: " + vote)
		return
	match key:
		"A": adjusted = not adjusted
		"B":
			_event("bookmark")
			_notice("Saved current view")
			return
		"X":
			_center()
			return
		"Y":
			values = ZERO.duplicate()
			adjusted = true
		"test":
			if values == ZERO:
				_notice("Change a value first")
			else:
				_trial_step()
			return
		"next", "prev":
			until_ms = 0
			selected = posmod(selected + (1 if key == "next" else -1), NAMES.size())
		"more", "less":
			until_ms = 0
			var step: float = STEPS[selected] * (1 if key == "more" else -1)
			values[selected] = clampf(values[selected] + step, -LIMITS[selected], LIMITS[selected])
			adjusted = true
	_apply()
	_event(key)


func _read_sticks() -> void:
	axes[0] = right.get_vector2("primary")
	axes[1] = left.get_vector2("primary")
	if not ctl:
		return
	# The v59 bridge publishes two seqlocked slots, left then right.
	# Read independently of SteamVR's action bindings for comparison.
	ctl.seek(0)
	# Read the full page: short seeks within libc's input buffer can
	# otherwise keep repeating the initial sample indefinitely.
	var data := ctl.get_buffer(4096)
	ctl.seek(0)
	var check := ctl.get_buffer(4096)
	if data.size() != 4096 or check.size() != 4096 or data.decode_u32(0) & 1 or data.decode_u32(0) != check.decode_u32(0):
		return
	axes[2] = Vector2(data.decode_double(216), data.decode_double(224))
	axes[3] = Vector2(data.decode_double(88), data.decode_double(96))


func _stick_action() -> String:
	var source := 0
	for i in range(1, axes.size()):
		if axes[i].length_squared() > axes[source].length_squared():
			source = i
	var stick: Vector2 = axes[source]
	if stick.length() < 0.25:
		stick_free = true
		stick_label = "Stick: neutral"
		return ""
	stick_label = "%s  X %+.2f  Y %+.2f" % [["XR R", "XR L", "Raw R", "Raw L"][source], stick.x, stick.y]
	if not stick_free or stick.length() < 0.5:
		return ""
	stick_free = false
	if absf(stick.x) > absf(stick.y):
		return "more" if stick.x > 0 else "less"
	return "prev" if stick.y > 0 else "next"


func _controls(delta: float) -> void:
	var buttons := {"A": right.is_button_pressed("ax_button"), "B": right.is_button_pressed("by_button"),
		"X": left.is_button_pressed("ax_button"), "Y": left.is_button_pressed("by_button"),
		"test": right.get_float("trigger") > 0.65}
	_read_sticks()
	var move := _stick_action()
	var alternate := left.get_float("trigger") > 0.6 and phase < 0
	if alternate:
		stick_label = "A +    B -    X next    Y previous"
	if not armed:
		armed = not buttons.values().has(true)
		pressed = buttons
		return
	for key in buttons:
		if buttons[key] and not pressed.get(key, false):
			var shortcuts := {"A": "more", "B": "less", "X": "next", "Y": "prev"}
			_action(shortcuts.get(key, key) if alternate else key)
	pressed = buttons
	if move != "" and not alternate and phase < 0:
		_action(move)
	if left.get_float("grip") > 0.75 and right.get_float("grip") > 0.75:
		exit_time += delta
		if exit_time > 1.2:
			_event("quit")
			get_tree().quit()
	else:
		exit_time = 0


func _process(delta: float) -> void:
	if not events or not samples:
		return
	var ms := Time.get_ticks_msec()
	if ms - last_input > 1200000:
		_event("idle_exit")
		get_tree().quit()
		return
	if focused != (xr.get_session_state() == 5): # XR_SESSION_STATE_FOCUSED
		_focus(not focused)
	if not focused:
		return
	if not centered:
		_center()
		if not centered:
			status.text = "Look straight ahead to start"
			return
	_controls(delta)
	if ms >= next_sample:
		_sample(ms)
		next_sample = ms + 30
	var elapsed := ms - start_ms
	if phase in [0, 1] and elapsed >= 10000:
		_trial_step()
		elapsed = 0
	if phase == 2:
		status.text = "More stable?   A first   B second   X tie\nY cancel"
	elif phase >= 0:
		var cue := "Face forward" if elapsed < 2000 else ("Turn left / right" if elapsed < 6000 else "Nod up / down")
		status.text = "%d / 2    %s    %ds\nY cancel" % [phase + 1, cue, ceili((10000-elapsed)/1000.0)]
	else:
		var title := "%s   %s: %+.1f %s" % ["TEST" if adjusted else "BASE", NAMES[selected], values[selected] if adjusted else 0.0, UNITS[selected]]
		status.text = title + "\n" + (message if ms < until_ms else stick_label) + "\nStick: up/down select, left/right adjust\nA compare   B save   X center   Y zero\nHold L trigger: edit   R: test   Grips: exit"
