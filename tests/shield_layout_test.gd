extends SceneTree
func _init() -> void:
	var inst = load("res://scenes/main/battle_screen.tscn").instantiate()
	root.add_child(inst)
	var s = inst.get_node("Banner/PlayerHpFrame/PlayerShield")
	s.visible = true
	inst._layout_shield(s, inst.get_node("Banner/PlayerHpFrame/PlayerShield/Num"), 3, inst.get_node("Banner/PlayerHpFrame/PlayerHpText").get_theme_font("font"), 8, 80.0, false)
	print("玩家盾贴左测试: offset_left=", s.offset_left, " (期望 80-3-(11+数字宽) ≈ 60 左右)")
	inst._layout_shield(inst.get_node("Banner/AiHpFrame/AiShield"), inst.get_node("Banner/AiHpFrame/AiShield/Num"), 12, inst.get_node("Banner/AiHpFrame/AiHpText").get_theme_font("font"), 8, 120.0, true)
	print("AI盾贴右测试: offset_left=", inst.get_node("Banner/AiHpFrame/AiShield").offset_left, " (期望 120+3=123 左右)")
	quit(0)
