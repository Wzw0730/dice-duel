extends SceneTree
func _init() -> void:
	var inst = load("res://scenes/main/title_screen.tscn").instantiate()
	print("title_screen 加载 OK")
	print("StartBtn: ", inst.get_node_or_null("StartBtn") != null)
	print("RuleBtn: ", inst.get_node_or_null("RuleBtn") != null)
	print("WinsLabel: ", inst.get_node_or_null("WinsLabel") != null)
	quit(0)
