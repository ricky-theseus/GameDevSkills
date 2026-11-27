extends Control

signal potion_selected(potion_id: String)
signal back_requested

var selected := false
var potion: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/potion.json"))

@onready var panel: PanelContainer = $Center/Panel
@onready var choose: Button = $Center/Panel/Box/Choose
@onready var back: Button = $Center/Panel/Box/Back
@onready var effect: Label = $Center/Panel/Box/Effect
@onready var open_button: Button = $Open

func _ready() -> void:
	var skin := Theme.new()
	for state in ["normal", "hover", "pressed", "disabled", "focus"]:
		var texture_name := "button"
		if state == "pressed" or state == "disabled":
			texture_name = "button_pressed"
		elif state == "focus":
			texture_name = "focus"
		var style := _skin(texture_name)
		if state == "hover":
			style.modulate_color = Color(1.2, 1.2, 1.2)
		skin.set_stylebox(state, "Button", style)
	skin.set_stylebox("panel", "PanelContainer", _skin("panel"))
	skin.set_color("font_color", "Button", Color("ffe4b8"))
	skin.set_color("font_disabled_color", "Button", Color("e8bf85"))
	skin.set_color("font_color", "Label", Color("ffe4b8"))
	skin.default_font_size = 16
	theme = skin
	choose.pressed.connect(_choose)
	back.pressed.connect(_back)
	open_button.pressed.connect(open)
	_refresh_text()
	choose.grab_focus()

func _skin(texture_name: String) -> StyleBoxTexture:
	var style := StyleBoxTexture.new()
	style.texture = load("res://ui/kit/%s.png" % texture_name)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		style.set_texture_margin(side, 2)
		style.set_content_margin(side, 8)
	return style

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		_refresh_text()

func _refresh_text() -> void:
	effect.text = tr("POTION_EFFECT").format({"heal": potion.heal})
	choose.text = "SELECTED" if selected else "SELECT"

func _choose() -> void:
	if selected:
		return
	selected = true
	choose.disabled = true
	_refresh_text()
	back.grab_focus()
	potion_selected.emit(str(potion.id))

func _back() -> void:
	panel.hide()
	open_button.show()
	open_button.grab_focus()
	back_requested.emit()

func open() -> void:
	selected = false
	choose.disabled = false
	_refresh_text()
	open_button.hide()
	panel.show()
	choose.grab_focus()

func _unhandled_input(event: InputEvent) -> void:
	if panel.visible and event.is_action_pressed("ui_cancel"):
		_back()
		get_viewport().set_input_as_handled()
