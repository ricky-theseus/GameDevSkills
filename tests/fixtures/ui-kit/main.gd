extends Control
## 文案由 PO 提供；机制变量只读取此原创示例的数据。

var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://items.json"))
var equipped := false

@onready var panel: PanelContainer = $Panel
@onready var blade: Button = $Panel/Columns/Body/Items/Blade
@onready var prism: Button = $Panel/Columns/Body/Items/Prism
@onready var mechanics: Label = $Panel/Columns/Body/Details/Mechanics
@onready var requirement: Label = $Panel/Columns/Body/Items/Requirement
@onready var equip: Button = $Panel/Columns/Actions/Equip
@onready var back: Button = $Panel/Columns/Actions/Back

func _ready() -> void:
	blade.pressed.connect(func(): equip.grab_focus())
	equip.pressed.connect(equip_item)
	back.pressed.connect(close_panel)
	$Open.pressed.connect(open_panel)
	refresh_text()
	open_panel()

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED and is_node_ready():
		refresh_text()

func refresh_text() -> void:
	mechanics.text = tr("BURN").format({"damage": int(data.blade.damage), "duration": int(data.blade.duration)})
	requirement.text = tr("LEVEL").format({"level": int(data.prism.level)})
	prism.disabled = data.player_level < data.prism.level
	equip.text = "EQUIPPED" if equipped else "EQUIP"

func open_panel() -> void:
	panel.show()
	$Open.hide()
	blade.grab_focus.call_deferred()

func close_panel() -> void:
	panel.hide()
	$Open.show()
	$Open.grab_focus()

func equip_item() -> void:
	if equipped:
		return
	equipped = true
	equip.disabled = true
	blade.focus_next = blade.get_path_to(back)
	blade.focus_neighbor_bottom = blade.get_path_to(back)
	refresh_text()
	back.grab_focus()

