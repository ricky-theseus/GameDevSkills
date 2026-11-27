extends Control

var total: int = 0

@onready var _rewards: Array[Reward] = [$Margin/Column/Rewards/First, $Margin/Column/Rewards/Second]
@onready var _total_label: Label = $Margin/Column/Total
@onready var _language_button: Button = $Margin/Column/Language

func _ready() -> void:
	for reward in _rewards:
		reward.reward_claimed.connect(_on_reward_claimed)
	_refresh_text()
	_update_focus()
	_rewards[0].get_claim_button().grab_focus.call_deferred()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func set_locale(locale: String) -> void:
	TranslationServer.set_locale(locale)

func _on_reward_claimed(_reward_id: StringName, amount: int) -> void:
	total += amount
	_refresh_text()
	_update_focus()
	var focused: Control = get_viewport().gui_get_focus_owner()
	if focused == null or (focused is Button and focused.disabled):
		for reward in _rewards:
			if not reward.get_claim_button().disabled:
				reward.get_claim_button().grab_focus.call_deferred()
				return
		_language_button.grab_focus.call_deferred()

func _update_focus() -> void:
	var buttons: Array[Button] = []
	for reward in _rewards:
		if not reward.get_claim_button().disabled:
			buttons.append(reward.get_claim_button())
	buttons.append(_language_button)
	for i in buttons.size():
		var current: Button = buttons[i]
		var next: NodePath = current.get_path_to(buttons[(i + 1) % buttons.size()])
		var previous: NodePath = current.get_path_to(buttons[(i - 1 + buttons.size()) % buttons.size()])
		current.focus_next = next
		current.focus_previous = previous
		current.focus_neighbor_right = next
		current.focus_neighbor_bottom = next
		current.focus_neighbor_left = previous
		current.focus_neighbor_top = previous

func _refresh_text() -> void:
	_total_label.text = tr(&"TOTAL") % total
	_language_button.text = tr(&"SWITCH_LANGUAGE")

func _on_language_pressed() -> void:
	set_locale("en" if TranslationServer.get_locale().begins_with("zh") else "zh")
