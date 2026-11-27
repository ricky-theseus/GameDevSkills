class_name Reward
extends PanelContainer

signal claimed(data: RewardData)

@export var data: RewardData
# 配置可以共享；领取状态只属于当前场景实例。
var is_claimed: bool:
	get:
		return data.was_claimed
	set(value):
		data.was_claimed = value
var claim_count: int = 0

@onready var title: Label = $Content/Title
@onready var amount: Label = $Content/Visual/Amount
@onready var icon: TextureRect = $Content/Visual/Icon
@onready var claim_button: Button = $Content/Claim

func _ready() -> void:
	assert(data != null, "Reward requires RewardData")
	claim_button.pressed.connect(claim)
	_draw_icon()
	refresh_text()

func claim() -> void:
	if is_claimed:
		return
	is_claimed = true
	claim_count += 1
	refresh_text()
	claimed.emit(data)

func refresh_text() -> void:
	if not is_node_ready():
		return
	title.text = data.name_zh if TranslationServer.get_locale().begins_with("zh") else data.name_en
	amount.text = "+%d" % data.amount
	claim_button.text = tr("CLAIMED") if is_claimed else tr("CLAIM")
	# 已领取按钮保持焦点可达，让键盘用户能读到状态。
	claim_button.modulate = Color(0.65, 0.85, 0.72) if is_claimed else Color.WHITE

func _notification(what: int) -> void:
	if what == NOTIFICATION_TRANSLATION_CHANGED:
		refresh_text()

func _draw_icon() -> void:
	# 原创 16×16 几何图案，TextureRect 以整数倍显示。
	var pixels := Image.create(16, 16, false, Image.FORMAT_RGBA8)
	pixels.fill(Color.TRANSPARENT)
	for y in range(16):
		for x in range(16):
			var distance := absi(x - 7) + absi(y - 7)
			if distance <= 6:
				pixels.set_pixel(x, y, data.tint.darkened(0.35) if distance >= 5 else data.tint)
	pixels.set_pixel(6, 5, Color.WHITE)
	pixels.set_pixel(7, 5, Color.WHITE)
	icon.texture = ImageTexture.create_from_image(pixels)
