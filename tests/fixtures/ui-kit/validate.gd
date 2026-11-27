extends SceneTree
## 独立的内容与交互断言补充通用运行契约，不将字符串声明当作视觉验收。

var checks: Array = []
var scene: Control
var expected := {
	"en": {"PACK": "Field kit", "BLADE": "Ember knife", "PRISM": "Storm prism", "LEVEL": "Requires level {level}", "BURN": "On hit: burn for {damage} damage over {duration} seconds.", "FLAVOR": "The forge is cold. The edge remembers.", "EQUIP": "Equip", "BACK": "Back"},
	"de": {"PACK": "Ausrüstung für unterwegs", "BLADE": "Glutgeschmiedetes Messer", "PRISM": "Gewitterprisma", "LEVEL": "Benötigt Erfahrungsstufe {level}", "BURN": "Bei einem Treffer: Verbrennung verursacht {damage} Schaden über {duration} Sekunden.", "FLAVOR": "Die Esse ist kalt. Die Klinge erinnert sich.", "EQUIP": "Ausrüsten", "BACK": "Zurück"}
}

func _initialize() -> void:
	run.call_deferred()

func check(name: String, ok: bool, actual: Variant = null) -> void:
	checks.append({"name": name, "pass": ok, "actual": str(actual)})
	if not ok:
		print("UI_FAIL: ", name, " actual=", actual)

func settle() -> void:
	for frame in 4:
		await process_frame

func key(code: Key, shift: bool = false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.shift_pressed = shift
	event.pressed = true
	Input.parse_input_event(event)
	await settle()
	event = event.duplicate()
	event.pressed = false
	Input.parse_input_event(event)
	await settle()

func check_text(path: String, wanted: String, locale: String) -> void:
	var node = scene.get_node(path)
	var text_control: bool = node is Label or node is Button
	check("text-control:" + path, text_control)
	if text_control:
		var actual: String = node.tr(node.text)
		check("translation:" + locale + ":" + path, actual == wanted, actual)
		check("visible-text:" + path, node.is_visible_in_tree() and node.modulate.a > 0)

func run() -> void:
	TranslationServer.set_locale("en")
	scene = (load("res://main.tscn") as PackedScene).instantiate()
	root.add_child(scene)
	await settle()
	var blade: Button = scene.get_node("Panel/Columns/Body/Items/Blade")
	var prism: Button = scene.get_node("Panel/Columns/Body/Items/Prism")
	var equip: Button = scene.get_node("Panel/Columns/Actions/Equip")
	var back: Button = scene.get_node("Panel/Columns/Actions/Back")
	var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://items.json"))
	check("initial-focus", blade.has_focus())
	check("theme-assigned", scene.theme == load("res://kit_theme.tres"))
	var panel_style = scene.get_node("Panel").get_theme_stylebox("panel")
	check("panel-nine-slice", panel_style is StyleBoxTexture)
	for state in ["normal", "hover", "pressed", "disabled", "focus"]:
		var style = blade.get_theme_stylebox(state)
		check("theme-texture:" + state, style is StyleBoxTexture)
		check("theme-reuse:" + state, style == equip.get_theme_stylebox(state) and style == back.get_theme_stylebox(state))
		if style is StyleBoxTexture:
			check("texture-source:" + state, style.texture.resource_path == "res://kit/" + state + ".png")
			check("nine-slice:" + state, style.texture_margin_left == 4.0 and style.texture_margin_top == 4.0 and style.texture_margin_right == 4.0 and style.texture_margin_bottom == 4.0)
	check("nearest-filter", scene.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST)
	for locale in ["en", "de"]:
		TranslationServer.set_locale(locale)
		await settle()
		var words: Dictionary = expected[locale]
		for entry in [["Panel/Columns/Title", "PACK"], ["Panel/Columns/Body/Items/Blade", "BLADE"], ["Panel/Columns/Body/Items/Prism", "PRISM"], ["Panel/Columns/Body/Details/Name", "BLADE"], ["Panel/Columns/Body/Details/Flavor", "FLAVOR"], ["Panel/Columns/Actions/Equip", "EQUIP"], ["Panel/Columns/Actions/Back", "BACK"]]:
			check_text(entry[0], words[entry[1]], locale)
		check_text("Panel/Columns/Body/Details/Mechanics", words.BURN.format({"damage": int(data.blade.damage), "duration": int(data.blade.duration)}), locale)
		check_text("Panel/Columns/Body/Items/Requirement", words.LEVEL.format({"level": int(data.prism.level)}), locale)
		check("locked-by-data:" + locale, prism.disabled == (data.player_level < data.prism.level))
		check("panel-in-viewport:" + locale, root.get_visible_rect().encloses(scene.get_node("Panel").get_global_rect()), {"viewport": root.get_visible_rect(), "panel": scene.get_node("Panel").get_global_rect()})
		# Label 的实际换行高度另作检查；通用探针仅覆盖最小尺寸和父矩形。
		for path in ["Panel/Columns/Body/Details/Mechanics", "Panel/Columns/Body/Details/Flavor"]:
			var label = scene.get_node(path)
			if label is Label:
				check("wrapped-lines-fit:" + locale + ":" + path, label.get_visible_line_count() == label.get_line_count())
		blade.grab_focus()
		await key(KEY_TAB)
		check("tab-skips-disabled:" + locale, equip.has_focus())
		await key(KEY_TAB)
		check("tab-back:" + locale, back.has_focus())
		await key(KEY_TAB)
		check("tab-wrap:" + locale, blade.has_focus())
		await key(KEY_TAB, true)
		check("reverse-tab:" + locale, back.has_focus())
		for count in 3:
			scene.close_panel()
			await settle()
			check("closed-focus", scene.get_node("Open").has_focus() and not scene.get_node("Panel").visible)
			await key(KEY_ENTER)
			check("reopen-focus", blade.has_focus() and scene.get_node("Panel").visible)
	# 禁用按钮收到鼠标事件也不能变成可装备状态。
	var click := InputEventMouseButton.new()
	click.position = prism.get_global_rect().get_center()
	click.button_index = MOUSE_BUTTON_LEFT
	click.pressed = true
	Input.parse_input_event(click)
	await settle()
	click = click.duplicate()
	click.pressed = false
	Input.parse_input_event(click)
	await settle()
	check("disabled-click", not scene.equipped and not prism.has_focus())
	blade.grab_focus()
	await key(KEY_ENTER)
	check("item-activation", equip.has_focus() and not scene.equipped)
	await key(KEY_ENTER)
	check("equip-once", scene.equipped and equip.disabled and back.has_focus())
	check("equipped-translation", equip.tr(equip.text) == "Ausgerüstet")
	scene.close_panel()
	await settle()
	scene.open_panel()
	await settle()
	check("equipped-reopen", blade.has_focus() and equip.disabled)
	await key(KEY_TAB)
	check("tab-skips-equipped", back.has_focus())
	var failed := 0
	for entry in checks:
		if not entry["pass"]:
			failed += 1
	var report := {"checks": checks, "failures": failed, "user_data_dir": OS.get_user_data_dir(), "font": blade.get_theme_font("font").get_font_name(), "tested_locales": ["en", "de"], "not_tested": ["CJK", "RTL", "physical keyboard/gamepad/touch", "target device"]}
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		var file := FileAccess.open(args[0], FileAccess.WRITE)
		file.store_string(JSON.stringify(report, "\t"))
		file.close()
	print("UI_FIXTURE_RESULT: ", checks.size(), " checks; ", failed, " failures")
	scene.queue_free()
	await process_frame
	quit(0 if failed == 0 else 1)

