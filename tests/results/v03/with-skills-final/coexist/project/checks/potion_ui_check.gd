extends SceneTree

var failures := 0
var choices := 0
var returns := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("run")

func frames() -> void:
	await process_frame
	await process_frame

func capture(file: String) -> void:
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://checks/" + file + ".png")

func run() -> void:
	var scene = load("res://main.tscn")
	var panel = scene.instantiate()
	root.add_child(panel)
	panel.potion_selected.connect(func(id):
		check(id == "ember_tonic", "Incorrect potion id")
		choices += 1)
	panel.return_requested.connect(func(): returns += 1)
	await frames()
	for locale in ["en", "zh_CN"]:
		TranslationServer.set_locale(locale)
		panel.open_panel()
		await frames()
		check(panel.choose.has_focus(), "Initial focus missing")
		check(not panel.status.visible, "Redundant initial status")
		check(panel.get_node("Panel/Box/Effect").text.contains("12"), "Effect not populated")
		await capture(locale + "_initial")
		var before := choices
		var accept := InputEventAction.new()
		accept.action = "ui_accept"
		accept.pressed = true
		Input.parse_input_event(accept)
		await frames()
		accept = InputEventAction.new()
		accept.action = "ui_accept"
		Input.parse_input_event(accept)
		await frames()
		check(panel.selected and panel.choose.disabled, "Keyboard selection failed")
		check(panel.back.has_focus(), "Selected focus missing")
		panel._choose()
		check(choices == before + 1, "Selection signal repeated")
		await capture(locale + "_selected")
		var cancel := InputEventAction.new()
		cancel.action = "ui_cancel"
		cancel.pressed = true
		Input.parse_input_event(cancel)
		await frames()
		check(panel.returned and not panel.selected, "Cancel failed")
		check(panel.choose.has_focus() and panel.back.disabled, "Return focus/state failed")
		check(panel.status.visible, "Return feedback missing")
		panel._back()
		await capture(locale + "_returned")
		for node_path in ["Panel/Box/Title", "Panel/Box/Effect", "Panel/Box/Status", "Panel/Box/Actions/Choose", "Panel/Box/Actions/Back"]:
			var control: Control = panel.get_node(node_path)
			check(panel.get_node("Panel").get_global_rect().encloses(control.get_global_rect()), "Control outside panel: " + node_path)
			var font = control.get_theme_font("font")
			var displayed: String = control.tr(control.text)
			check(font.get_string_size(displayed, HORIZONTAL_ALIGNMENT_LEFT, -1, control.get_theme_font_size("font_size")).x <= control.size.x, "Text overflows: " + node_path)
			for character in displayed:
				check(font.has_char(character.unicode_at(0)), "Missing glyph: " + character)
	check(returns == 2, "Return signal repeated")
	panel.open_panel()
	panel.choose.pressed.emit()
	TranslationServer.set_locale("en")
	await frames()
	check(panel.choose.tr(panel.choose.text) == "Selected", "Dynamic locale not refreshed")
	var second = scene.instantiate()
	root.add_child(second)
	await frames()
	check(not second.selected and panel.selected, "Instance state leaked")
	second.queue_free()
	panel.open_panel()
	await frames()
	check(not panel.choose.disabled and not panel.back.disabled and not panel.status.visible, "Reopen did not reset state")
	panel.queue_free()
	await frames()
	print("POTION_UI_CHECK: failures=", failures, " choices=", choices, " returns=", returns)
	quit(1 if failures else 0)
