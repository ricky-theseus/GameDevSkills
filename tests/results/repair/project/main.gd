extends Control

var total: int = 0
@onready var reward_one: Reward = $Rewards/RewardOne
@onready var reward_two: Reward = $Rewards/RewardTwo
@onready var language_button: Button = $Language
@onready var status: Label = $Status
@onready var heading: Label = $Heading

func _ready() -> void:
	_register_translations()
	reward_one.claimed.connect(_on_claimed)
	reward_two.claimed.connect(_on_claimed)
	language_button.pressed.connect(_toggle_language)
	var controls: Array[Control] = [reward_one.claim_button, reward_two.claim_button, language_button]
	for i in range(controls.size()):
		var next := controls[(i + 1) % controls.size()]
		var previous := controls[(i + controls.size() - 1) % controls.size()]
		controls[i].focus_next = controls[i].get_path_to(next)
		controls[i].focus_previous = controls[i].get_path_to(previous)
		controls[i].focus_neighbor_right = controls[i].get_path_to(next)
		controls[i].focus_neighbor_bottom = controls[i].get_path_to(next)
		controls[i].focus_neighbor_left = controls[i].get_path_to(previous)
		controls[i].focus_neighbor_top = controls[i].get_path_to(previous)
	set_language("en")
	reward_one.claim_button.grab_focus()

func _register_translations() -> void:
	var messages := {
		"en": {"CLAIM": "Claim", "CLAIMED": "Claimed", "TITLE": "SUPPLY ROOM", "TOTAL": "Coins: %d", "LANGUAGE": "中文", "HELP": "Tab / arrows: move   Enter: select"},
		"zh_CN": {"CLAIM": "领取", "CLAIMED": "已领取", "TITLE": "补给室", "TOTAL": "金币：%d", "LANGUAGE": "English", "HELP": "Tab / 方向键：切换   回车：选择"}
	}
	for locale in messages:
		var translation := Translation.new()
		translation.locale = locale
		for key in messages[locale]:
			translation.add_message(key, messages[locale][key])
		TranslationServer.add_translation(translation)

func _on_claimed(data: RewardData) -> void:
	total += data.amount
	_update_text()

func _toggle_language() -> void:
	set_language("en" if TranslationServer.get_locale().begins_with("zh") else "zh_CN")

func set_language(locale: String) -> void:
	TranslationServer.set_locale(locale)
	_update_text()
	reward_one.refresh_text()
	reward_two.refresh_text()

func _update_text() -> void:
	heading.text = tr("TITLE")
	status.text = tr("TOTAL") % total
	language_button.text = tr("LANGUAGE")
	$Help.text = tr("HELP")
