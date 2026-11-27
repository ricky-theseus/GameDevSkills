extends SceneTree

var selections := 0
var returns := 0

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var panel = load("res://main.tscn").instantiate()
	root.add_child(panel)
	panel.potion_selected.connect(func(id):
		assert(id == "ember_tonic")
		selections += 1)
	panel.back_requested.connect(func(): returns += 1)
	for locale in ["en", "zh_CN"]:
		TranslationServer.set_locale(locale)
		await process_frame
		await process_frame
		assert(panel.choose.has_focus())
		assert(panel.get_node("Panel/Box/Effect").text.contains("12"))
		panel.choose.pressed.emit()
		assert(panel.selected and panel.choose.disabled and panel.back.has_focus())
		var count := selections
		panel._choose()
		assert(selections == count)
		TranslationServer.set_locale("zh_CN" if locale == "en" else "en")
		assert(panel.choose.text == panel.tr("SELECTED"))
		TranslationServer.set_locale(locale)
		await process_frame
		if DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://.validation/" + locale + "_selected.png")
		panel.back.pressed.emit()
		assert(not panel.selected and not panel.choose.disabled and panel.choose.has_focus())
		assert(panel.get_node("Panel/Box/Status").text == panel.tr("BACK_STATUS"))
		for path in ["Panel/Box/Title", "Panel/Box/Effect", "Panel/Box/Actions/Choose", "Panel/Box/Actions/Back"]:
			var control = panel.get_node(path)
			var font = control.get_theme_font("font")
			var label = control.tr(control.text)
			assert(font.get_string_size(label, HORIZONTAL_ALIGNMENT_LEFT, -1, control.get_theme_font_size("font_size")).x <= control.size.x)
			for character in label:
				assert(font.has_char(character.unicode_at(0)))
	var other = load("res://main.tscn").instantiate()
	root.add_child(other)
	await process_frame
	other._choose()
	assert(not panel.selected)
	other.queue_free()
	await process_frame
	panel.choose.grab_focus()
	var cancel := InputEventKey.new()
	cancel.keycode = KEY_ESCAPE
	cancel.pressed = true
	Input.parse_input_event(cancel)
	await process_frame
	assert(returns == 3)
	assert(selections == 2)
	print("PASS: bilingual text/glyphs/fit, selection guard, return, Escape, focus, independent instances")
	quit()
