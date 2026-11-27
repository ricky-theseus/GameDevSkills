class_name RewardData
extends Resource

@export var reward_id: StringName = &"coins"
@export var name_en: String = "Supply"
@export var name_zh: String = "补给"
@export_range(1, 999) var amount: int = 10
@export var tint: Color = Color(1, 0.76, 0.24)

var was_claimed: bool = false
