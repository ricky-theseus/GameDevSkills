extends Control

var color: Color = Color("ffcb66"):
	set(value):
		color = value
		queue_redraw()

func _draw() -> void:
	draw_rect(Rect2(0, 0, 16, 16), Color("25354d"))
	draw_rect(Rect2(4, 2, 8, 12), color)
	draw_rect(Rect2(2, 4, 12, 8), color)
	draw_rect(Rect2(5, 4, 2, 3), Color("fff3cf"))
