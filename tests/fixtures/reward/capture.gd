extends SceneTree

func _initialize() -> void:
	call_deferred("capture")

func capture() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 1:
		TranslationServer.set_locale(args[1])
	var scene: Node = (load("res://main.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	for i in range(5):
		await process_frame
	await RenderingServer.frame_post_draw
	var image := root.get_texture().get_image()
	if args.is_empty() or image.is_empty():
		push_error("CAPTURE_FAILED")
		quit(1)
		return
	var error := image.save_png(args[0])
	print("CAPTURE_RESULT ", error, " ", image.get_size())
	quit(0 if error == OK else 1)
