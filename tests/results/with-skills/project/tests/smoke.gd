extends SceneTree

const MENU = preload("res://main.tscn")
const REWARD = preload("res://rewards/reward.tscn")
const CONFIG = preload("res://rewards/spark.tres")

var _failures: Array[String] = []
var _checks: int = 0
var _events: Array[Dictionary] = []

func _initialize() -> void:
	_run.call_deferred()

func _check(condition: bool, message: String) -> void:
	_checks += 1
	if condition:
		print("PASS: ", message)
	else:
		_failures.append(message)
		print("FAIL: ", message)

func _settle() -> void:
	for frame in 4:
		await process_frame

func _key(code: Key, shift: bool = false) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.physical_keycode = code
	event.shift_pressed = shift
	event.pressed = true
	root.push_input(event)
	await process_frame
	event = event.duplicate()
	event.pressed = false
	root.push_input(event)
	await _settle()

func _click(button: Button) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = button.get_global_rect().get_center()
	event.global_position = event.position
	event.pressed = true
	root.push_input(event)
	await process_frame
	event = event.duplicate()
	event.pressed = false
	root.push_input(event)
	await _settle()

func _record(reward_id: StringName, amount: int) -> void:
	_events.append({"id": reward_id, "amount": amount})

func _run() -> void:
	root.size = Vector2i(320, 180)
	TranslationServer.set_locale("en")
	var menu = MENU.instantiate()
	root.add_child(menu)
	await _settle()
	var first: Reward = menu.get_node("Margin/Column/Rewards/First")
	var second: Reward = menu.get_node("Margin/Column/Rewards/Second")
	var language: Button = menu.get_node("Margin/Column/Language")
	first.reward_claimed.connect(_record)
	second.reward_claimed.connect(_record)
	_check(first.config == second.config, "two instances use the same Resource")
	_check(first.config == CONFIG, "configuration identity is retained")
	_check(not first.is_claimed and not second.is_claimed, "new instances start independently unclaimed")
	_check(first.get_claim_button().has_focus(), "menu opens with first usable button focused")
	_check(first.get_claim_button().text == "Claim", "English claim translation rendered as state")
	_check(menu.get_node("Margin/Column/Title").text == "APP_TITLE", "static label keeps translation key")
	_check(menu.get_node("Margin/Column/Title").tr("APP_TITLE") == "REWARD GARDEN", "English title resolves")
	_check(first.get_node("Margin/Column/Header/Icon").size == Vector2(16, 16), "original icon uses a 16 by 16 native cell")
	for locale in ["en", "zh"]:
		menu.set_locale(locale)
		await _settle()
		_check(first.get_claim_button().has_focus(), "language switch preserves focused reward: " + locale)
		_check(language.get_global_rect().end.y <= 180.0, "menu container fits base viewport height: " + locale)
		_check(second.get_global_rect().end.x <= 320.0, "reward columns fit base viewport width: " + locale)
		_check(first.get_claim_button().get_combined_minimum_size().x <= first.get_claim_button().size.x, "claim text minimum width fits allocated button: " + locale)
	_check(first.get_claim_button().text == TranslationServer.translate("CLAIM"), "Chinese claim text follows translation resource")
	_check(second.get_node("Margin/Column/Amount").text == "+10 星火", "dynamic value changes to Chinese")
	await _key(KEY_TAB)
	_check(second.get_claim_button().has_focus(), "Tab moves to second reward")
	await _key(KEY_TAB)
	_check(language.has_focus(), "Tab moves to language toggle")
	await _key(KEY_ENTER)
	_check(TranslationServer.get_locale().begins_with("en"), "Enter activates language toggle")
	_check(language.has_focus(), "activating language toggle retains focus")
	await _key(KEY_TAB, true)
	_check(second.get_claim_button().has_focus(), "Shift-Tab traverses backwards")
	await _key(KEY_LEFT)
	_check(first.get_claim_button().has_focus(), "arrow key follows explicit focus route")
	await _click(first.get_claim_button())
	_check(first.is_claimed and not second.is_claimed, "mouse claims only clicked instance")
	_check(menu.total == 10, "parent receives reward amount once")
	_check(_events.size() == 1 and _events[0] == {"id": &"spark", "amount": 10}, "signal carries configured id and amount")
	_check(first.get_claim_button().disabled, "claimed button becomes disabled")
	_check(second.get_claim_button().has_focus(), "focus leaves disabled button")
	first.request_claim()
	first.get_claim_button().pressed.emit()
	_check(menu.total == 10 and _events.size() == 1, "repeat claim and duplicate UI event are idempotent")
	_check(CONFIG.amount == 10 and CONFIG.reward_id == &"spark", "claim does not mutate shared configuration")
	menu.set_locale("zh")
	await _settle()
	_check(first.get_claim_button().text == "已领取", "claimed text updates after language switch")
	_check(second.get_claim_button().text == TranslationServer.translate("CLAIM"), "other instance retains available state in Chinese")
	_check(menu.get_node("Margin/Column/Total").text == "总计：10 星火", "total updates after language switch")
	await _key(KEY_ENTER)
	_check(second.is_claimed and menu.total == 20, "keyboard claims remaining instance")
	_check(_events.size() == 2, "two separate claims emit exactly two events")
	_check(language.has_focus(), "language remains reachable when rewards are exhausted")
	await _key(KEY_TAB)
	_check(language.has_focus(), "focus ring excludes both disabled rewards")
	menu.queue_free()
	await _settle()
	_check(not is_instance_valid(menu), "menu is freed after exit")
	for cycle in 3:
		var reopened = MENU.instantiate()
		root.add_child(reopened)
		await _settle()
		var reopened_first: Reward = reopened.get_node("Margin/Column/Rewards/First")
		_check(reopened_first.get_claim_button().has_focus(), "reopen focuses usable entry: " + str(cycle))
		_check(reopened.total == 0 and not reopened_first.is_claimed, "new session resets node state: " + str(cycle))
		reopened_first.get_claim_button().pressed.emit()
		_check(reopened.total == 10, "reopened menu has no duplicate subscription: " + str(cycle))
		reopened.queue_free()
		await _settle()
	var alternate_host := Control.new()
	alternate_host.name = "AlternateHost"
	root.add_child(alternate_host)
	var standalone: Reward = REWARD.instantiate()
	standalone.config = CONFIG
	alternate_host.add_child(standalone)
	await _settle()
	standalone.reward_claimed.connect(_record)
	var before: int = _events.size()
	for cycle in 3:
		alternate_host.remove_child(standalone)
		standalone.request_claim()
		_check(not standalone.is_claimed, "detached instance cannot claim: " + str(cycle))
		alternate_host.add_child(standalone)
		await _settle()
	standalone.get_claim_button().pressed.emit()
	_check(standalone.is_claimed and _events.size() == before + 1, "second host works after repeated tree reentry")
	_check(standalone.get_claim_button().pressed.get_connections().size() == 1, "tree reentry preserves a single local button connection")
	var invalid: Reward = REWARD.instantiate()
	alternate_host.add_child(invalid)
	await _settle()
	invalid.request_claim()
	_check(invalid.get_claim_button().disabled and not invalid.is_claimed, "missing configuration fails closed")
	alternate_host.queue_free()
	await _settle()
	_check(not is_instance_valid(standalone), "host cleanup releases reusable reward")
	_check(CONFIG.amount == 10, "configuration remains unchanged after all sessions")
	print("RESULT: ", _checks, " checks; ", _failures.size(), " failures")
	quit(0 if _failures.is_empty() else 1)
