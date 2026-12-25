## 共享规则弹窗（图文版）：调用方 add_child(RulePopup.make())，关闭由组件自理
## 版式参照：1 骰子的种类（图例）→ 2 骰子的使用（组合示例框）→ 3 鼓励语
extends RefCounted
class_name RulePopup

const BROWN := Color("5a4632")
const DARKRED := Color("8b2e22")
const GOLD := Color("b8860b")


static func make() -> Control:
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.gui_input.connect(func(ev):
		if ev is InputEventMouseButton and ev.pressed:
			dim.visible = false)

	var panel := TextureRect.new()
	panel.texture = load("res://assets/textures/panel_parchment_380x300.png")
	panel.ignore_texture_size = true
	panel.stretch_mode = TextureRect.STRETCH_SCALE
	panel.custom_minimum_size = Vector2(440, 340)
	panel.size = Vector2(440, 340)
	panel.position = Vector2(100, 10)
	dim.add_child(panel)

	# ---- 标题 ----
	_label(panel, "骰子规则", 14, DARKRED, Rect2(0, 8, 440, 20), true)
	_label(panel, "用最强的骰子组合打败对手吧！", 9, BROWN, Rect2(0, 28, 440, 14), true)

	# ---- 1. 骰子的种类 ----
	_label(panel, "1. 骰子的种类", 11, DARKRED, Rect2(24, 46, 200, 16), false)
	# 左：数字骰子（两面图例）
	_face(panel, "res://assets/textures/face_num_2.png", Vector2(30, 66), 40)
	_face(panel, "res://assets/textures/face_num_5.png", Vector2(76, 66), 40)
	_label(panel, "数字骰子", 10, Color("3a2515"), Rect2(24, 110, 120, 14), false)
	_label(panel, "六个面都是数字", 8, BROWN, Rect2(24, 124, 130, 12), false)
	# 右：角色骰子（角色面/武器面/空白面 图例，角标与游戏内一致）
	_char_legend(panel, "res://assets/textures/face_char_sword.png", Vector2(230, 66), 40, DiceDefs.mult_text(1.0))
	_weapon_legend(panel, "res://assets/textures/face_weapon_attack.png", Vector2(276, 66), 40, "6")
	_face(panel, "res://assets/textures/face_blank.png", Vector2(322, 66), 40)
	_label(panel, "角色面", 7, BROWN, Rect2(230, 106, 40, 12), true)
	_label(panel, "武器面", 7, BROWN, Rect2(276, 106, 40, 12), true)
	_label(panel, "空白面", 7, BROWN, Rect2(322, 106, 40, 12), true)
	_label(panel, "角色骰子：有角色面、武器面和空白面", 8, BROWN, Rect2(200, 124, 230, 12), false)

	# ---- 2. 骰子的使用 ----
	_label(panel, "2. 骰子的使用", 11, DARKRED, Rect2(24, 144, 200, 16), false)
	# 示例框一：角色面 + 数字面 = 组合技
	_box(panel, Rect2(24, 164, 208, 76))
	_label(panel, "角色面 + 数字面 = 组合技！", 9, Color("3a2515"), Rect2(34, 170, 190, 14), false)
	_face(panel, "res://assets/textures/face_char_drago.png", Vector2(38, 190), 30, DiceDefs.mult_text(2.0))
	_label(panel, "+", 12, BROWN, Rect2(70, 194, 14, 20), true)
	_face(panel, "res://assets/textures/face_num_6.png", Vector2(86, 190), 30)
	_label(panel, "= 伤害 = 倍率 x 点数", 9, DARKRED, Rect2(120, 196, 110, 14), false)
	_label(panel, "两颗数字骰可相加（角标为倍率）", 7, BROWN, Rect2(34, 224, 192, 12), false)
	# 示例框二：武器面单独打出
	_box(panel, Rect2(244, 164, 172, 76))
	_label(panel, "武器面可单独打出", 9, Color("3a2515"), Rect2(254, 170, 156, 14), false)
	_face(panel, "res://assets/textures/face_weapon_attack.png", Vector2(258, 190), 30, "6", "weapon")
	_label(panel, "= 6 点攻击", 9, DARKRED, Rect2(294, 196, 110, 14), false)
	_label(panel, "另有护盾(蓝) / 治疗(黄)", 7, BROWN, Rect2(254, 224, 156, 12), false)

	# ---- 3. 补充说明 + 鼓励语 ----
	_label(panel, "3. 空白面是废面，建议重投；点击手牌骰子可放入备战区（不会被重投）",
		8, BROWN, Rect2(24, 248, 400, 12), false)
	_label(panel, "护盾优先抵挡伤害；3 次投掷用完仍可发动组合，之后点\"结束回合\"",
		8, BROWN, Rect2(24, 262, 400, 12), false)
	_label(panel, "4. 勇敢地尝试，大胆地对决！", 11, GOLD, Rect2(24, 282, 300, 16), false)

	var close := Button.new()
	close.text = "知道了"
	close.position = Vector2(180, 306)
	close.custom_minimum_size = Vector2(80, 26)
	close.pressed.connect(func():
		AudioMgr.play("click")
		dim.visible = false)
	panel.add_child(close)
	dim.visible = false
	return dim


## 骰面图例（badge 非空时右下角叠加游戏内同款角标；kind: "char"=倍率 / "weapon"=数值）
static func _face(parent: Control, path: String, pos: Vector2, size: float,
		badge := "", kind := "char") -> void:
	var t := TextureRect.new()
	t.texture = load(path)
	t.ignore_texture_size = true
	t.stretch_mode = TextureRect.STRETCH_SCALE
	t.custom_minimum_size = Vector2(size, size)
	t.size = Vector2(size, size)
	t.position = pos
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(t)
	if badge != "":
		var bg := Color(0.15, 0.09, 0.05)      # 角色角标：深棕描边
		var fg := Color(1.0, 0.92, 0.75)       # 米金文字
		if kind == "weapon":                    # 武器角标：与彩色底面强对比的配色
			var cols: Array = DiceView.WEAPON_BADGE.get("attack")
			bg = cols[0]
			fg = cols[1]
		t.add_child(DiceView._badge(badge, bg, fg))


## 种类图例便捷封装
static func _char_legend(parent: Control, path: String, pos: Vector2, size: float, badge: String) -> void:
	_face(parent, path, pos, size, badge, "char")


static func _weapon_legend(parent: Control, path: String, pos: Vector2, size: float, badge: String) -> void:
	_face(parent, path, pos, size, badge, "weapon")


## 文本标签（align_center 时水平居中于 rect）
static func _label(parent: Control, text: String, size: int, color: Color,
		rect: Rect2, align_center: bool) -> void:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", size)
	lbl.add_theme_color_override("font_color", color)
	lbl.position = rect.position
	lbl.size = rect.size
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	if align_center:
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	parent.add_child(lbl)


## 示例框：深一号的羊皮纸色圆角底
static func _box(parent: Control, rect: Rect2) -> void:
	var p := Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.87, 0.78, 0.58, 0.85)
	sb.border_color = Color("c9b070")
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(6)
	p.add_theme_stylebox_override("panel", sb)
	p.position = rect.position
	p.size = rect.size
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(p)
