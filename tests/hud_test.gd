extends SceneTree
func _init() -> void:
	var inst = load("res://scenes/main/battle_screen.tscn").instantiate()
	print("场景加载 OK")
	print("AiHpText: ", inst.get_node_or_null("Banner/AiHpFrame/AiHpText") != null)
	print("PlayerHpText: ", inst.get_node_or_null("Banner/PlayerHpFrame/PlayerHpText") != null)
	print("AiShield/Icon: ", inst.get_node_or_null("Banner/AiShield/Icon") != null)
	print("AiShield/Num: ", inst.get_node_or_null("Banner/AiShield/Num") != null)
	print("PlayerShield/Icon: ", inst.get_node_or_null("Banner/PlayerShield/Icon") != null)
	print("PlayerShield/Num: ", inst.get_node_or_null("Banner/PlayerShield/Num") != null)
	quit(0)
