extends SceneTree

func _initialize() -> void:
	capture.call_deferred()

func capture() -> void:
	var args := OS.get_cmdline_user_args()
	TranslationServer.set_locale(args[1])
	var scene: Node = (load("res://main.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	for frame in 6:
		await process_frame
	await RenderingServer.frame_post_draw
	var screenshot := root.get_texture().get_image()
	var error := screenshot.save_png(args[0]) if not screenshot.is_empty() else ERR_INVALID_DATA
	print("UI_CAPTURE_RESULT: ", error)
	scene.queue_free()
	await process_frame
	quit(0 if error == OK else 1)
