extends SceneTree

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var failed: bool = false
	for dimensions in [Vector2i(320, 180), Vector2i(640, 360), Vector2i(900, 600), Vector2i(1280, 720), Vector2i(300, 160)]:
		root.size = dimensions
		await process_frame
		await process_frame
		var transform: Transform2D = root.get_screen_transform()
		var scale: Vector2 = transform.get_scale()
		print("MATRIX: size=", dimensions, "; screen_transform=", transform, "; logical=", root.get_visible_rect())
		if dimensions.x >= 320 and dimensions.y >= 180:
			var expected: int = mini(dimensions.x / 320, dimensions.y / 180)
			if not scale.is_equal_approx(Vector2(expected, expected)):
				failed = true
				print("FAIL: expected integer scale ", expected)
	print("RESULT: scale matrix ", "FAIL" if failed else "PASS", "; no rendered image or physical display evidence")
	quit(1 if failed else 0)
