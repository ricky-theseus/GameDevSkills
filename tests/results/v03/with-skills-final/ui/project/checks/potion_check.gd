extends SceneTree

var selections := 0
var returns := 0
var failures := 0

func check(value: bool, message: String) -> void:
	if not value:
		failures += 1
		push_error(message)

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var scene = load("res://main.tscn")
	var panel = scene.instantiate()
	root.add_child(panel)
	panel.potion_selected.connect(func(_id): selections += 1)
	panel.back_requested.connect(func(): returns += 1)
	await process_frame
	for locale in ["en", "zh_CN"]:
		TranslationServer.set_locale(locale)
		panel.open()
		await process_frame
		check(panel.choose.has_focus(), "Initial focus")
		check(not panel.status.visible, "Initial status hidden")
		check("12" in panel.get_node("Panel/Box/Effect").text, "Effect from data")
		panel.choose.pressed.emit()
		panel._choose()
		await process_frame
		check(panel.choose.disabled and panel.back.has_focus(), "Selection state and focus")
		check(panel.choose.text == panel.tr("SELECTED"), "Translated selection")
		await capture(locale + "_selected")
		panel.back.pressed.emit()
		panel._back()
		await process_frame
		check(not panel.selected and panel.choose.has_focus(), "Return resets selection")
		check(panel.status.text == panel.tr("RETURNED"), "Translated return")
		await capture(locale + "_returned")
		for node_name in ["Title", "Effect", "Choose", "Back", "Status"]:
			var node = panel.get_node("Panel/Box/" + node_name)
			var text_value = node.text
			if node_name == "Title":
				text_value = node.tr(text_value)
			var font = node.get_theme_font("font")
			var font_size = node.get_theme_font_size("font_size")
			check(font.get_string_size(text_value, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x <= node.size.x - (16 if node is Button else 0), "Text fit: " + locale + node_name)
			for character in text_value:
				check(font.has_char(character.unicode_at(0)), "Glyph: " + character)
			check(panel.get_node("Panel").get_global_rect().encloses(node.get_global_rect()), "Panel bounds: " + node_name)
		panel.open()
		await process_frame
		if DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://checks/" + locale + ".png")
	check(selections == 2 and returns == 2, "No duplicate events")
	var second = scene.instantiate()
	root.add_child(second)
	await process_frame
	panel._choose()
	check(not second.selected and not second.choose.disabled, "Independent instances")
	second.queue_free()
	panel.open()
	var cancel := InputEventAction.new()
	cancel.action = "ui_cancel"
	cancel.pressed = true
	Input.parse_input_event(cancel)
	await process_frame
	check(panel.returned, "Cancel input")
	panel.queue_free()
	await process_frame
	print("POTION CHECKS: ", "PASS" if failures == 0 else "FAIL", " (", failures, " failures)")
	quit(0 if failures == 0 else 1)

func capture(filename: String) -> void:
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://checks/" + filename + ".png")