extends Control

signal potion_selected(potion_id: String)
signal back_requested

var selected := false
var returned := false
var potion: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))

@onready var box: VBoxContainer = $Center/Panel/Box
@onready var choose: Button = $Center/Panel/Box/Choose
@onready var back: Button = $Center/Panel/Box/Back

func _ready() -> void:
	_apply_button_styles()
	choose.pressed.connect(_choose)
	back.pressed.connect(_back)
	_refresh()
	choose.grab_focus()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh()

func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		_back()
		get_viewport().set_input_as_handled()

func _refresh() -> void:
	box.get_node("Effect").text = tr("POTION_EFFECT").format({"heal": int(potion.heal)})
	choose.text = tr("SELECTED") if selected else tr("SELECT")
	choose.disabled = selected
	box.get_node("Status").text = tr("STATUS_SELECTED" if selected else ("STATUS_BACK" if returned else "STATUS_READY"))

func _choose() -> void:
	if selected:
		return
	selected = true
	returned = false
	_refresh()
	back.grab_focus()
	potion_selected.emit(str(potion.id))

func _back() -> void:
	selected = false
	returned = true
	_refresh()
	choose.grab_focus()
	back_requested.emit()

func _apply_button_styles() -> void:
	for state in ["normal", "hover", "pressed", "disabled", "focus"]:
		var style := StyleBoxTexture.new()
		var asset := "button"
		if state == "pressed" or state == "disabled":
			asset = "button_pressed"
		elif state == "focus":
			asset = "focus"
		style.draw_center = state != "focus"
		style.texture = load("res://ui/kit/%s.png" % asset)
		for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
			style.set_texture_margin(side, 2.0)
			style.set_content_margin(side, 8.0)
		if state == "hover":
			style.modulate_color = Color(1.2, 1.15, 1.05)
		theme.set_stylebox(state, "Button", style)

