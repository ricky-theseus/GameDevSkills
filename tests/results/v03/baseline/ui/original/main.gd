extends Control

func _ready() -> void:
	$Box/Choose.pressed.connect(_choose)
	$Box/Back.pressed.connect(_back)

func _choose() -> void:
	$Box/Status.text = "SELECT"

func _back() -> void:
	$Box/Status.text = "CANCEL"
