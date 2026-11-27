extends SceneTree

var _failed: bool = false
var _checks: int = 0

func _initialize() -> void:
	_run.call_deferred()

func _check(condition: bool, message: String) -> void:
	_checks += 1
	print("PASS: " if condition else "FAIL: ", message)
	_failed = _failed or not condition

func _settle() -> void:
	for frame in 4:
		await process_frame

func _run() -> void:
	root.size = Vector2i(320, 180)
	TranslationServer.set_locale("zh")
	var menu = load("res://main.tscn").instantiate()
	root.add_child(menu)
	await _settle()
	var first = menu.get_node("Margin/Column/Rewards/First")
	var second = menu.get_node("Margin/Column/Rewards/Second")
	var button: Button = first.get_claim_button()
	_check(button.text == "领取奖励", "Chinese claim label uses requested text")
	_check(second.get_claim_button().text == "领取奖励", "second instance receives same translation")
	_check(button.get_combined_minimum_size().x <= button.size.x, "longer translation fits button minimum width")
	_check(button.has_focus(), "initial focus remains on first reward")
	_check(menu.get_node("Margin/Column/Language").get_global_rect().end.y <= 180, "menu fits base viewport height")
	button.pressed.emit()
	await _settle()
	_check(menu.total == 10, "configured amount is unchanged")
	_check(button.text == "已领取", "claimed label is unchanged")
	_check(not second.is_claimed, "second instance remains unclaimed")
	_check(second.get_claim_button().has_focus(), "focus still moves after claim")
	menu.set_locale("en")
	await _settle()
	_check(second.get_claim_button().text == "Claim", "English claim label is unchanged")
	_check(menu.get_node("Margin/Column/Total").text == "Total: 10 sparks", "English total is unchanged")
	menu.queue_free()
	await _settle()
	print("RESULT: ", _checks, " checks; ", "FAIL" if _failed else "PASS")
	quit(1 if _failed else 0)
