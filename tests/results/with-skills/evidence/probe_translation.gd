extends SceneTree

func _initialize() -> void:
	var translation = load("res://i18n/en.tres")
	print("PROBE: runtime load type=", translation.get_class(), "; CLAIM=", translation.get_message("CLAIM"))
	quit()
