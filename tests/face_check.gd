extends SceneTree
func _init() -> void:
	var ok := true
	for id in ["drago","sword","knight","sister","gambler","lucky","guard","greedy","chain","bird","shield_s","sprout","mane","wall","dove","burst","scales","fortune"]:
		var p := "res://assets/textures/face_char_%s.png" % id
		if load(p) == null:
			print("缺失：", id); ok = false
	print("18 张角色徽记全部可加载：", ok)
	quit(0)
