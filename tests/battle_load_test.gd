extends SceneTree
func _init() -> void:
	var ps: PackedScene = load("res://scenes/main/battle_screen.tscn")
	var inst = ps.instantiate()
	print("battle_screen.tscn 加载 OK，根节点：", inst.name)
	print("AiReveal 存在：", inst.get_node_or_null("Table/AiReveal") != null)
	print("TableZone 存在：", inst.get_node_or_null("Table/TableZone") != null)
	print("HandZone 存在：", inst.get_node_or_null("Table/HandZone") != null)
	print("ZoneLabel 存在：", inst.get_node_or_null("Table/ZoneLabel") != null)
	quit(0)
