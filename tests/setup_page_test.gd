extends SceneTree
func _init() -> void:
	var inst = load("res://scenes/main/setup_screen.tscn").instantiate()
	print("setup_screen 加载 OK")
	print("PageOpponent: ", inst.get_node_or_null("PageOpponent/DiffRow") != null)
	print("NextBtn/BackBtn: ", inst.get_node_or_null("PageOpponent/NextBtn") != null, "/", inst.get_node_or_null("PageOpponent/BackBtn") != null)
	print("PageDice: ", inst.get_node_or_null("PageDice/Parchment/PoolGrid") != null)
	print("BackBtn2: ", inst.get_node_or_null("PageDice/BackBtn2") != null)
	print("StartBtn: ", inst.get_node_or_null("PageDice/StartBtn") != null)
	quit(0)
