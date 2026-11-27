extends Node2D
## 原创工程的行为断言通过契约属性公开，所有存档仅写隔离 user://。
var nested_isolated: bool = false
var cancelled_safe: bool = false
var corrupt_save_safe: bool = false
var migration_safe: bool = false
var camera_sample_safe: bool = false
var modal_focus_safe: bool = false
var generation: int = 0
var callbacks: int = 0
var samples: int = 0
var camera_ok: bool = true

func _ready() -> void:
	var source = load("res://data.tres")
	var first = source.duplicate(true)
	var second = source.duplicate(true)
	first.nested.amount = 99
	nested_isolated = second.nested.amount == 7 and source.nested.amount == 7
	$Menu/Modal/Button.grab_focus()
	modal_focus_safe = $Menu/Modal/Button.has_focus()
	save_checks()
	var token = generation
	delayed(token)
	generation += 1
	await get_tree().create_timer(0.03).timeout
	cancelled_safe = callbacks == 0

func delayed(token: int) -> void:
	await get_tree().create_timer(0.01).timeout
	if token == generation:
		callbacks += 1

func _process(_delta: float) -> void:
	samples += 1
	# 分数世界坐标在渲染前落到像素网格，移动相机与精灵同样采样。
	var world = Vector2(samples * 0.37, samples * 0.19)
	$Pixel.position = world.round()
	$Camera2D.position = (world * 0.5).round()
	camera_ok = camera_ok and $Pixel.position == $Pixel.position.round() and $Camera2D.position == $Camera2D.position.round()
	camera_sample_safe = camera_ok and samples >= 2

func decode(text: String) -> Dictionary:
	var parser = JSON.new()
	if parser.parse(text) != OK or not parser.data is Dictionary:
		return {"version": 2, "currency": 0}
	var old: Dictionary = parser.data
	if old.get("version", 1) == 1:
		return {"version": 2, "currency": int(old.get("coins", 0))}
	return old

func save_checks() -> void:
	var path = "user://engineering-save.json"
	var file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string("{broken")
	file.close()
	corrupt_save_safe = decode(FileAccess.get_file_as_string(path)) == {"version": 2, "currency": 0}
	file = FileAccess.open(path, FileAccess.WRITE)
	file.store_string('{"version":1,"coins":23}')
	file.close()
	migration_safe = decode(FileAccess.get_file_as_string(path)) == {"version": 2, "currency": 23}
