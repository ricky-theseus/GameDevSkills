extends SceneTree

var failures := 0
var selected_count := 0
var back_count := 0

func check(ok: bool, message: String) -> void:
	if not ok:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	root.size = Vector2i(480, 270)
	for locale in ["en", "zh_CN"]:
		TranslationServer.set_locale(locale)
		var panel = load("res://main.tscn").instantiate()
		root.add_child(panel)
		panel.potion_selected.connect(func(id):
			check(id == "ember_tonic", "Wrong potion ID")
			selected_count += 1)
		panel.back_requested.connect(func(): back_count += 1)
		await process_frame
		await process_frame
		var choose: Button = panel.get_node("%Choose")
		var back: Button = panel.get_node("%Back")
		check(choose.has_focus(), "Initial focus")
		check("12" in panel.get_node("%Effect").text, "Data-driven effect")
		check(panel.get_node("Center/Panel").get_global_rect().end.y <= 270, "Panel overflow")
		check(panel.get_node("Center/Panel").get_global_rect().end.x <= 480, "Panel width overflow")
		if DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://checks/" + locale + "_initial.png")
		var tab := InputEventKey.new()
		tab.keycode = KEY_TAB
		tab.pressed = true
		Input.parse_input_event(tab)
		await process_frame
		check(back.has_focus(), "Tab navigation")
		choose.grab_focus()
		var before := selected_count
		var mouse := InputEventMouseButton.new()
		mouse.button_index = MOUSE_BUTTON_LEFT
		mouse.position = choose.get_global_rect().get_center()
		mouse.pressed = true
		Input.parse_input_event(mouse)
		mouse = mouse.duplicate()
		mouse.pressed = false
		Input.parse_input_event(mouse)
		await process_frame
		check(selected_count == before + 1, "Mouse activation")
		panel._choose()
		check(selected_count == before + 1, "Duplicate selection")
		check(choose.disabled and back.has_focus(), "Selection state/focus")
		TranslationServer.set_locale("zh_CN" if locale == "en" else "en")
		await process_frame
		check(panel.get_node("%Status").text == tr("POTION_SELECTED"), "Live translation")
		TranslationServer.set_locale(locale)
		await process_frame
		if DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://checks/" + locale + "_selected.png")
		before = back_count
		var cancel := InputEventKey.new()
		cancel.keycode = KEY_ESCAPE
		cancel.pressed = true
		Input.parse_input_event(cancel)
		await process_frame
		panel._back()
		check(back_count == before + 1, "Cancel event / duplicate return")
		check(not choose.disabled and back.disabled and choose.has_focus(), "Return state/focus")
		check(panel.get_node("%Status").text == tr("POTION_RETURNED"), "Return copy")
		var accept := InputEventKey.new()
		accept.keycode = KEY_ENTER
		accept.pressed = true
		Input.parse_input_event(accept)
		accept = accept.duplicate()
		accept.pressed = false
		Input.parse_input_event(accept)
		await process_frame
		check(choose.disabled and back.has_focus(), "Enter activation after return")
		var second = load("res://main.tscn").instantiate()
		root.add_child(second)
		check(not second.get_node("%Back").disabled, "Instance independence")
		second.queue_free()
		panel.queue_free()
		await process_frame
	print("POTION_CHECK: failures=", failures, " selections=", selected_count, " returns=", back_count)
	quit(0 if failures == 0 else 1)


