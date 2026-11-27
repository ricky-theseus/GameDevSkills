extends Control

signal potion_selected(potion_id: String)
signal back_requested

var selected := false
var returned := false
var potion: Dictionary = {}
@onready var choose: Button = $Panel/Box/Choose
@onready var back: Button = $Panel/Box/Back
@onready var status: Label = $Panel/Box/Status

func _ready() -> void:
	potion = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))
	choose.pressed.connect(_choose)
	back.pressed.connect(_back)
	_refresh_text()
	choose.grab_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func _unhandled_input(event: InputEvent) -> void:
	if is_visible_in_tree() and event.is_action_pressed("ui_cancel") and not event.is_echo():
		_back()
		get_viewport().set_input_as_handled()

func _refresh_text() -> void:
	$Panel/Box/Effect.text = tr("POTION_EFFECT").format({"heal": int(potion.get("heal", 12))})
	choose.text = tr("SELECTED") if selected else tr("SELECT")
	status.text = tr("RETURNED") if returned else ""
	status.visible = returned

func _choose() -> void:
	if selected:
		return
	selected = true
	returned = false
	choose.disabled = true
	_refresh_text()
	back.grab_focus()
	potion_selected.emit(str(potion.id))

func _back() -> void:
	if returned:
		return
	selected = false
	returned = true
	choose.disabled = false
	_refresh_text()
	choose.grab_focus()
	back_requested.emit()

func open() -> void:
	selected = false
	returned = false
	choose.disabled = false
	show()
	_refresh_text()
	choose.grab_focus()
