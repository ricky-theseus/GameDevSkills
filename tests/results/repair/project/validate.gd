extends SceneTree

var failures: Array[String] = []
var signal_count := 0

func _initialize() -> void:
	call_deferred("_run")

func check(condition: bool, message: String) -> void:
	print(("PASS: " if condition else "FAIL: ") + message)
	if not condition:
		failures.append(message)

func key_press(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = true
	Input.parse_input_event(event)
	await process_frame
	event = InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.pressed = false
	Input.parse_input_event(event)
	await process_frame

func click_button(button: Button) -> void:
	var position := button.get_global_rect().get_center()
	for pressed in [true, false]:
		var event := InputEventMouseButton.new()
		event.button_index = MOUSE_BUTTON_LEFT
		event.position = position
		event.global_position = position
		event.pressed = pressed
		Input.parse_input_event(event)
		await process_frame

func _run() -> void:
	var scene: Control = load("res://main.tscn").instantiate()
	root.add_child(scene)
	await process_frame
	var one: Reward = scene.reward_one
	var two: Reward = scene.reward_two
	one.claimed.connect(func(_data: RewardData): signal_count += 1)
	two.claimed.connect(func(_data: RewardData): signal_count += 1)
	check(one.data == two.data, "Both instances share immutable Resource configuration")
	check(not one.is_claimed and not two.is_claimed and scene.total == 0, "Both instances start unclaimed")
	check(one.claim_button.has_focus(), "Initial keyboard focus is on first reward")
	await key_press(KEY_ENTER)
	check(one.is_claimed and not two.is_claimed, "Enter claims only focused reward")
	check(one.claim_count == 1 and two.claim_count == 0 and scene.total == 10, "Runtime state and total remain independent")
	await key_press(KEY_ENTER)
	check(scene.total == 10 and signal_count == 1, "Repeat claim is ignored and emits no duplicate signal")
	await key_press(KEY_TAB)
	check(two.claim_button.has_focus(), "Tab reaches second reward")
	await click_button(two.claim_button)
	check(two.is_claimed and signal_count == 2 and scene.total == 20, "Mouse click claims second reward and emits its own signal")
	await key_press(KEY_TAB)
	check(scene.language_button.has_focus(), "Tab reaches language switch")
	await key_press(KEY_ENTER)
	check(TranslationServer.get_locale().begins_with("zh"), "Keyboard activates Chinese locale")
	check(one.claim_button.text == "已领取" and scene.status.text == "金币：20", "Chinese labels preserve claimed state and amount")
	await key_press(KEY_ENTER)
	check(one.claim_button.text == "Claimed" and scene.status.text == "Coins: 20", "English labels restored with state intact")
	await key_press(KEY_RIGHT)
	check(one.claim_button.has_focus(), "Arrow focus navigation wraps to first reward")
	check(one.icon.texture.get_width() == 16 and one.icon.texture.get_height() == 16, "Procedural art uses native 16x16 pixels")
	check(ProjectSettings.get_setting("display/window/stretch/scale_mode") == "integer", "Integer scaling configured")
	check(one.icon.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "Reward textures use nearest filtering")
	check(not ProjectSettings.has_setting("autoload"), "No Autoload section configured")
	print("RESULT: %d failure(s)" % failures.size())
	quit(0 if failures.is_empty() else 1)
