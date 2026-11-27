class_name Reward
extends PanelContainer

signal reward_claimed(reward_id: StringName, amount: int)

@export var config: RewardConfig
var is_claimed: bool = false

@onready var _title: Label = $Margin/Column/Header/Title
@onready var _icon: Control = $Margin/Column/Header/Icon
@onready var _amount: Label = $Margin/Column/Amount
@onready var _claim_button: Button = $Margin/Column/Claim

func _ready() -> void:
	if config != null:
		_icon.color = config.color
	_refresh_text()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func request_claim() -> void:
	if not is_inside_tree() or is_claimed or config == null or config.amount <= 0:
		return
	is_claimed = true
	_refresh_text()
	reward_claimed.emit(config.reward_id, config.amount)

func get_claim_button() -> Button:
	return _claim_button

func _refresh_text() -> void:
	var available: bool = config != null and config.amount > 0
	_title.text = tr(config.title_key) if available else tr(&"UNAVAILABLE")
	_amount.text = tr(&"VALUE") % config.amount if available else "—"
	_claim_button.text = tr(&"CLAIMED") if is_claimed else tr(&"CLAIM")
	_claim_button.disabled = is_claimed or not available

func _on_claim_pressed() -> void:
	request_claim()
