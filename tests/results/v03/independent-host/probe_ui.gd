extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var packed := load("res://main.tscn") as PackedScene
	if packed == null:
		quit(1)
		return
	var scene := packed.instantiate()
	root.add_child(scene)
	await process_frame
	await process_frame
	var result: Dictionary = {"locales": {}, "buttons": []}
	for locale in ["zh_CN", "en"]:
		TranslationServer.set_locale(locale)
		await process_frame
		var texts: Array = []
		for node in scene.find_children("*", "Control", true, false):
			if node is Label or node is Button or node is RichTextLabel:
				texts.append({"path": str(scene.get_path_to(node)), "type": node.get_class(), "text": node.text, "translated": node.tr(node.text), "visible": node.is_visible_in_tree()})
		result["locales"][locale] = texts
	for node in scene.find_children("*", "Button", true, false):
		var styles: Dictionary = {}
		for state in ["normal", "hover", "pressed", "disabled", "focus"]:
			var style: StyleBox = node.get_theme_stylebox(state)
			styles[state] = {"type": style.get_class()}
			if style is StyleBoxTexture and style.texture != null:
				styles[state]["texture"] = style.texture.resource_path
		result["buttons"].append({"path": str(scene.get_path_to(node)), "focus_mode": node.focus_mode, "styles": styles})
	var owner := root.gui_get_focus_owner()
	result["focus_owner"] = str(scene.get_path_to(owner)) if owner != null else ""
	print("UI_PROBE=" + JSON.stringify(result))
	quit(0)
