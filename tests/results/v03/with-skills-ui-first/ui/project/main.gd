extends Control

signal potion_selected(potion_id: String)
signal back_requested

var selected := false
var status_key := "READY"
var potion: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))

@onready var choose: Button = $Panel/Box/Actions/Choose
@onready var back: Button = $Panel/Box/Actions/Back

func _ready() -> void:
	choose.pressed.connect(_choose)
	back.pressed.connect(_back)
	_refresh_text()
	choose.grab_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func _refresh_text() -> void:
	$Panel/Box/Effect.text = tr("POTION_EFFECT").format({"heal": int(potion.heal)})
	$Panel/Box/Status.text = tr(status_key)
	choose.text = tr("SELECTED" if selected else "SELECT")
	choose.disabled = selected

func _choose() -> void:
	if selected:
		return
	selected = true
	status_key = "CHOSEN_STATUS"
	_refresh_text()
	back.grab_focus()
	potion_selected.emit(str(potion.id))

func _back() -> void:
	selected = false
	status_key = "BACK_STATUS"
	_refresh_text()
	choose.grab_focus()
	back_requested.emit()

func _unhandled_key_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed("ui_cancel") and not event.is_echo():
		_back()
		get_viewport().set_input_as_handled()
