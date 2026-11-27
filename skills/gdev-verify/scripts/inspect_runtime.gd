extends SceneTree
## 引擎侧只检查契约显式声明的运行行为，不推断平台或设备通过。

var results: Array = []
var not_checked: Array = []
var scenes: Dictionary = {}

func record(rule: String, target: String, ok: bool, evidence: Variant) -> void:
	results.append({"rule": rule, "target": target, "applicability": "required", "status": "pass" if ok else "fail", "evidence": evidence})

func _initialize() -> void:
	run.call_deferred()

func load_scene(path: String) -> Node:
	if scenes.has(path):
		return scenes[path]
	var resource = load(path)
	if not resource is PackedScene:
		record("runtime-scene", path, false, "不能加载 PackedScene")
		return null
	var instance = resource.instantiate()
	root.add_child(instance)
	scenes[path] = instance
	# process_frame 在节点 _process 前发出；固定跨过三次信号，避免慢首帧耗尽计时等待。
	for frame in 3:
		await process_frame
	await create_timer(0.06).timeout
	record("runtime-scene", path, true, "实例化并进入场景树，等待3次process_frame及60ms；未覆盖所有游戏状态")
	return instance

func resources_in(path: String) -> void:
	var dir = DirAccess.open(path)
	if dir == null:
		return
	for file in dir.get_files():
		if file.begins_with("_gdev_"):
			continue
		var full = path.path_join(file)
		if file.get_extension() in ["tres", "res", "png", "jpg", "webp", "svg", "ogg", "wav", "ttf", "otf"]:
			record("runtime-resource", full, load(full) != null, "引擎加载资源")
	for folder in dir.get_directories():
		if not folder.begins_with("."):
			resources_in(path.path_join(folder))

func run() -> void:
	var runtime = JSON.parse_string(FileAccess.get_file_as_string("res://_gdev_runtime.json"))
	for category in ["scenes", "properties", "ui"]:
		if runtime.get(category, []).is_empty():
			not_checked.append(category + ": no explicit declarations")
	resources_in("res://")
	for path in runtime.get("scenes", []):
		await load_scene(path)
	for declaration in runtime.get("properties", []):
		var instance = await load_scene(declaration.scene)
		var node = instance.get_node_or_null(declaration.node) if instance else null
		var exists = false
		if node:
			for descriptor in node.get_property_list():
				if descriptor.name == declaration.property:
					exists = true
		var actual = node.get(declaration.property) if exists else null
		if exists and typeof(actual) in [TYPE_VECTOR2, TYPE_VECTOR2I, TYPE_VECTOR3, TYPE_VECTOR3I, TYPE_COLOR, TYPE_RECT2]:
			actual = str(actual)
		record("runtime-property", declaration.scene + ":" + declaration.node + ":" + declaration.property, exists and actual == declaration.expected, {"actual": actual, "expected": declaration.expected})
	for declaration in runtime.get("ui", []):
		var instance = await load_scene(declaration.scene)
		var node = instance.get_node_or_null(declaration.node) if instance else null
		if not node is Control:
			record("runtime-ui", str(declaration), false, "缺少 Control")
			continue
		var locales = declaration.get("locales", [TranslationServer.get_locale()])
		for locale in locales:
			TranslationServer.set_locale(locale)
			await process_frame
			await process_frame
			var target = declaration.scene + ":" + declaration.node + ":" + locale
			if declaration.get("require_focus", false):
				node.grab_focus()
				await process_frame
				record("runtime-ui-focus", target, node.is_visible_in_tree() and node.focus_mode != Control.FOCUS_NONE and node.has_focus(), "程序焦点获取；物理键盘/手柄路径需人工验证")
			if declaration.get("require_fit", false):
				var fits = node.size.x >= node.get_combined_minimum_size().x and node.size.y >= node.get_combined_minimum_size().y
				var parent = node.get_parent()
				if parent is Control:
					fits = fits and parent.get_global_rect().encloses(node.get_global_rect())
				if node is Button:
					var text_size = node.get_theme_font("font").get_string_size(node.tr(node.text), HORIZONTAL_ALIGNMENT_LEFT, -1, node.get_theme_font_size("font_size"))
					fits = fits and text_size.x <= node.size.x and text_size.y <= node.size.y
				record("runtime-ui-fit", target, fits, {"size": str(node.size), "minimum": str(node.get_combined_minimum_size()), "scope": "控件最小尺寸、父矩形、Button单行文本；其他文本排版需人工"})
			var glyphs = declaration.get("glyphs", "")
			if not glyphs.is_empty():
				var missing: Array = []
				var font = node.get_theme_font("font")
				for index in glyphs.length():
					if not font.has_char(glyphs.unicode_at(index)):
						missing.append(glyphs[index])
				record("runtime-ui-glyph", target, missing.is_empty(), {"missing": missing})
	var perf = runtime.get("performance", {})
	if not perf.is_empty():
		await load_scene(perf.scene)
		for frame in int(perf.get("warmup_frames", 30)):
			await process_frame
		var durations: Array = []
		for frame in int(perf.get("frames", 120)):
			var start = Time.get_ticks_usec()
			await process_frame
			durations.append((Time.get_ticks_usec() - start) / 1000.0)
		durations.sort()
		var p95 = durations[mini(durations.size() - 1, int(ceil(durations.size() * 0.95)) - 1)]
		var memory = Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0
		if perf.has("max_frame_p95_ms"):
			record("runtime-performance-frame", perf.scene, p95 <= perf.max_frame_p95_ms, {"p95_ms": p95, "budget_ms": perf.max_frame_p95_ms, "scope": "主循环墙钟间隔，包括限帧/调度；headless无GPU结论"})
		if perf.has("max_memory_mb"):
			record("runtime-performance-memory", perf.scene, memory <= perf.max_memory_mb, {"static_memory_mb": memory, "budget_mb": perf.max_memory_mb, "scope": "Godot静态内存计数，非进程RSS或显存"})
	else:
		not_checked.append("performance: no declared budget")
	if runtime.is_empty():
		not_checked.append("scenes/properties/UI: no runtime contract")
	var output = OS.get_cmdline_user_args()[0]
	var file = FileAccess.open(output, FileAccess.WRITE)
	file.store_string(JSON.stringify({"results": results, "not_checked": not_checked, "user_data_dir": OS.get_user_data_dir()}, "\t"))
	file.close()
	var failed = false
	for entry in results:
		failed = failed or entry.status == "fail"
	for instance in scenes.values():
		instance.queue_free()
	await process_frame
	quit(1 if failed else 0)
