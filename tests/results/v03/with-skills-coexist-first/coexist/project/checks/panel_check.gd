extends SceneTree

func _initialize() -> void:
	call_deferred("run")

func run() -> void:
	var panel = load("res://main.tscn").instantiate()
	root.add_child(panel)
	await process_frame
	await process_frame
	for locale in ["en", "zh_CN"]:
		TranslationServer.set_locale(locale)
		await process_frame
		panel._back()
		assert(panel.choose.has_focus())
		assert(not panel.choose.disabled)
		panel.choose.pressed.emit()
		assert(panel.selected and panel.choose.disabled)
		assert(panel.back.has_focus())
		assert(panel.box.get_node("Effect").text.contains("12"))
		panel.back.pressed.emit()
		assert(not panel.selected and panel.returned)
		assert(panel.choose.has_focus())
		for control in panel.box.get_children():
			assert(control.get_global_rect().end.x <= 480)
			assert(control.get_global_rect().end.y <= 270)
			if control is Label:
				assert(control.get_minimum_size().x <= control.size.x)
		panel._choose()
		if DisplayServer.get_name() != "headless":
			await process_frame
			await RenderingServer.frame_post_draw
			root.get_texture().get_image().save_png("res://checks/%s.png" % locale)
	print("PASS: en/zh_CN, selection, disabled state, return, focus, data text and bounds")
	quit()
