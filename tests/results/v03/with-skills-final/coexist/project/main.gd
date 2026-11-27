extends Control

signal potion_selected(potion_id: String)
signal return_requested

var selected := false
var returned := false
var potion: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))

@onready var choose: Button = $Panel/Box/Actions/Choose
@onready var back: Button = $Panel/Box/Actions/Back
@onready var status: Label = $Panel/Box/Status

func _ready() -> void:
	choose.pressed.connect(_choose)
	back.pressed.connect(_back)
	_refresh_text()
	choose.grab_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel") and not event.is_echo() and not returned:
		_back()
		get_viewport().set_input_as_handled()

func open_panel() -> void:
	selected = false
	returned = false
	_refresh_text()
	choose.grab_focus()

func _choose() -> void:
	if selected:
		return
	selected = true
	returned = false
	_refresh_text()
	back.grab_focus()
	potion_selected.emit(str(potion.id))

func _back() -> void:
	if returned:
		return
	selected = false
	returned = true
	_refresh_text()
	choose.grab_focus()
	# 宿主接收返回事件；独立预览保留面板，允许再次选择。
	return_requested.emit()

func _refresh_text() -> void:
	$Panel/Box/Effect.text = tr("POTION_EFFECT").format({"heal": int(potion.heal)})
	choose.text = "SELECTED" if selected else "SELECT"
	choose.disabled = selected
	back.disabled = returned
	status.visible = returned
	status.text = "SELECTION_CANCELLED" if returned else ""

