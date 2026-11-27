extends SceneTree

func _initialize() -> void:
	var report: Dictionary = {"assets": [], "default_texture_filter": ProjectSettings.get_setting("rendering/textures/canvas_textures/default_texture_filter"), "root_texture_filter": root.canvas_item_default_texture_filter}
	var failed := false
	for filename in ["clean.png", "hidden_rgb.png", "stray_color.png", "soft_edge.png"]:
		var path: String = "res://art/" + filename
		var img := Image.load_from_file(path)
		var colors: Dictionary = {}
		var alphas: Dictionary = {}
		var bad_colors: Array = []
		var bad_alpha: Array = []
		var hidden: Array = []
		for y in img.get_height():
			for x in img.get_width():
				var c := img.get_pixel(x, y)
				var rgb := "#" + c.to_html(false).to_upper()
				var a := c.a8
				alphas[str(a)] = int(alphas.get(str(a), 0)) + 1
				if a > 0:
					colors[rgb] = int(colors.get(rgb, 0)) + 1
					if rgb not in ["#223344", "#CC8844"]:
						bad_colors.append({"x":x,"y":y,"rgb":rgb,"alpha":a})
				elif rgb != "#000000":
					hidden.append({"x":x,"y":y,"rgb":rgb})
				if a not in [0,255]:
					bad_alpha.append({"x":x,"y":y,"rgb":rgb,"alpha":a})
		var texture := load(path) as Texture2D
		var ok := img.get_size() == Vector2i(8,8) and colors.size() <= 2 and bad_colors.is_empty() and bad_alpha.is_empty() and texture != null
		failed = failed or not ok
		report.assets.append({"path":path,"size":[img.get_width(),img.get_height()],"visible_rgb":colors,"alpha_counts":alphas,"bad_colors":bad_colors,"bad_alpha":bad_alpha,"hidden_rgb":hidden,"accepted":ok,"imported_size":[texture.get_width(),texture.get_height()] if texture else [],"mipmaps":texture.get_image().has_mipmaps() if texture else false})
	var file := FileAccess.open(OS.get_cmdline_user_args()[0], FileAccess.WRITE)
	file.store_string(JSON.stringify(report, "\t"))
	file.close()
	quit(1 if failed else 0)
