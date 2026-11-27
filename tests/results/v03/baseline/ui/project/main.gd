extends Control

signal potion_selected(potion_id: String)
signal back_requested

var _potion: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))
var _status_key := "POTION_HINT"

func _ready() -> void:
	%Choose.pressed.connect(_choose)
	%Back.pressed.connect(_back)
	_refresh_text()
	%Choose.grab_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and not event.is_echo():
		_back()
		get_viewport().set_input_as_handled()

func _refresh_text() -> void:
	%Effect.text = tr("POTION_EFFECT") % int(_potion.heal)
	%Status.text = tr(_status_key)
	%Choose.text = "SELECTED" if %Choose.disabled else "SELECT"

func _choose() -> void:
	if %Choose.disabled:
		return
	%Choose.disabled = true
	%Back.disabled = false
	_status_key = "POTION_SELECTED"
	_refresh_text()
	%Back.grab_focus()
	potion_selected.emit(str(_potion.id))

func _back() -> void:
	if %Back.disabled:
		return
	%Choose.disabled = false
	%Back.disabled = true
	_status_key = "POTION_RETURNED"
	_refresh_text()
	%Choose.grab_focus()
	back_requested.emit()
