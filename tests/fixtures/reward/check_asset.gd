extends SceneTree

func _initialize() -> void:
	var texture := load("res://assets/coin.png") as Texture2D
	if texture == null or texture.get_size() != Vector2(16, 16):
		push_error("ASSET_IMPORT_FAILED")
		quit(1)
		return
	print("ASSET_IMPORT_PASS")
	quit(0)
