class_name RewardConfig
extends Resource

@export var reward_id: StringName = &"spark"
@export var title_key: StringName = &"REWARD_NAME"
@export_range(1, 999) var amount: int = 10
@export var color: Color = Color("ffcb66")
