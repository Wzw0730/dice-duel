extends SceneTree
func _init() -> void:
	var inst = load("res://scenes/main/battle_screen.tscn").instantiate()
	var ok1 := inst.get_node_or_null("Banner/AiHpFrame/AiShield/Icon") != null
	var ok2 := inst.get_node_or_null("Banner/PlayerHpFrame/PlayerShield/Icon") != null
	var old1 := inst.get_node_or_null("Banner/AiShield") != null
	var old2 := inst.get_node_or_null("Banner/PlayerShield") != null
	print("血条内盾牌 AI/玩家: ", ok1, "/", ok2, "；旧外挂盒已删: ", not old1 and not old2)
	quit(0)
