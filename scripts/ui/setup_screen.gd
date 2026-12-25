## 选骰界面：两页（选对手 → 选骰子）+ 无尽模式入口 + 规则弹窗
extends Control

var diff_buttons: Array = []
var endless_btn: Button          # 无尽模式卡（与普通卡互斥高亮）
var pool_cards := {}            # id -> Control
var rule_popup: Control

@onready var picked_row: VBoxContainer = $PageDice/PickedRow
@onready var start_btn: Button = $PageDice/StartBtn
@onready var pick_label: Label = $PageDice/PickLabel


func _ready() -> void:
	# 全局像素字体
	var pixel_font: FontFile = load("res://assets/fonts/fusion-pixel-12px-proportional-zh_hans.ttf")
	var th := Theme.new()
	th.default_font = pixel_font
	th.default_font_size = 10
	theme = th
	# 按钮连接
	$PageOpponent/BackBtn.pressed.connect(_on_back)
	$PageOpponent/NextBtn.pressed.connect(_on_next)
	$PageDice/BackBtn2.pressed.connect(_on_back_dice)
	$PageDice/StartBtn.pressed.connect(_on_start)
	$PageDice/RandomBtn.pressed.connect(_on_random)
	$PageDice/PickedPanel/ClearBtn.pressed.connect(_on_clear)
	$PageDice/RuleBtn.pressed.connect(_on_rule)
	_build_diff_cards()
	_build_pool()
	_show_page(GameState.setup_page)
	GameState.setup_page = 0
	_refresh()


## ---------- 页面切换 ----------
func _show_page(p: int) -> void:
	$PageOpponent.visible = p == 0
	$PageDice.visible = p == 1


func _on_back() -> void:
	AudioMgr.play("click")
	get_tree().change_scene_to_file("res://scenes/main/title_screen.tscn")


func _on_next() -> void:
	if GameState.diff_index < 0:
		return
	AudioMgr.play("click")
	GameState.setup_page = 1
	_show_page(1)


func _on_back_dice() -> void:
	AudioMgr.play("click")
	_show_page(0)


## ---------- 对手大卡（4 张：3 档对手 + 无尽模式） ----------
func _card_style(b: Button, bg: String, edge: String) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(bg)
	sb.border_color = Color(edge)
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(6)
	b.add_theme_stylebox_override("normal", sb)
	var hover: StyleBoxFlat = sb.duplicate()
	hover.bg_color = Color("8b6037")
	hover.border_color = Color("d8aa3c")
	b.add_theme_stylebox_override("hover", hover)
	# 选中态：金边亮底
	var sel: StyleBoxFlat = sb.duplicate()
	sel.bg_color = Color("8b6037")
	sel.border_color = Color("f2c14e")
	b.add_theme_stylebox_override("pressed", sel)
	b.add_theme_color_override("font_color", Color("f6ecd5"))
	b.add_theme_color_override("font_hover_color", Color("ffe9b0"))


func _card_label(parent: Control, txt: String, rect: Rect2, size: int,
		color: Color, align := HORIZONTAL_ALIGNMENT_LEFT) -> Label:
	var l := Label.new()
	# 顺序关键：先开 autowrap 再设 size——否则 Label 最小宽度被整行文本撑爆，换行失效
	l.text = txt
	l.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	l.custom_minimum_size = Vector2(0, 0)
	l.position = rect.position
	l.size = rect.size
	l.clip_text = true
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.horizontal_alignment = align
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(l)
	return l


func _card_emblem(parent: Control, id: String, x: float, y: float, s: float) -> void:
	var icon := TextureRect.new()
	icon.texture = load(DiceDefs.char_face_path(id))
	icon.ignore_texture_size = true
	icon.stretch_mode = TextureRect.STRETCH_SCALE
	icon.position = Vector2(x, y)
	icon.size = Vector2(s, s)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(icon)


## 卡片槽位（DiffRow 内相对坐标）：2×2 网格，每张 250×118
## 行列间距统一 6px，整组在 618 宽的 DiffRow 内水平居中（左右边距 56）
const CARD_SLOTS := [Vector2(56, 0), Vector2(312, 0), Vector2(56, 124), Vector2(312, 124)]


func _build_diff_cards() -> void:
	var row: Control = $PageOpponent/DiffRow
	for i in DiceDefs.DIFFS.size():
		var cfg: Dictionary = DiceDefs.DIFFS[i]
		var b := Button.new()
		b.position = CARD_SLOTS[i]
		b.custom_minimum_size = Vector2(250, 118)
		b.size = Vector2(250, 118)
		b.toggle_mode = true
		_card_style(b, "6d4828", "3a2515")
		b.pressed.connect(_on_diff.bind(i))
		# 左侧半身像 64×80
		var bust := TextureRect.new()
		bust.texture = load("res://assets/textures/bust_%s.png" % cfg["bust"])
		bust.ignore_texture_size = true
		bust.stretch_mode = TextureRect.STRETCH_SCALE
		bust.position = Vector2(8, 10)
		bust.size = Vector2(64, 80)
		bust.mouse_filter = Control.MOUSE_FILTER_IGNORE
		b.add_child(bust)
		# 右侧：名字 / 血量 / 描述（164px 宽文字区，autowrap 生效）
		_card_label(b, cfg["name"], Rect2(78, 8, 164, 24), 12, Color("f2c14e"))
		_card_label(b, "血量 %d" % cfg["hp"], Rect2(78, 34, 164, 16), 9, Color("e86a5a"))
		_card_label(b, cfg["desc"], Rect2(78, 52, 164, 34), 8, Color(0.96, 0.92, 0.82))
		# 底部 3 枚对手骰徽记（预览对手骰组）
		var xs := [91.0, 123.0, 155.0]
		for j in cfg["dice"].size():
			_card_emblem(b, cfg["dice"][j]["id"], xs[j], 88, 24)
		row.add_child(b)
		diff_buttons.append(b)
	# 第 4 张：无尽模式（紫金配色，点击直接进选骰页）
	var eb := Button.new()
	eb.position = CARD_SLOTS[3]
	eb.custom_minimum_size = Vector2(250, 118)
	eb.size = Vector2(250, 118)
	eb.toggle_mode = true
	_card_style(eb, "51376e", "2c1d40")
	eb.pressed.connect(_on_endless)
	# 左侧影主半身像 64×80（与其他卡同布局）
	var ebust := TextureRect.new()
	ebust.texture = load("res://assets/textures/bust_endless.png")
	ebust.ignore_texture_size = true
	ebust.stretch_mode = TextureRect.STRETCH_SCALE
	ebust.position = Vector2(8, 10)
	ebust.size = Vector2(64, 80)
	ebust.mouse_filter = Control.MOUSE_FILTER_IGNORE
	eb.add_child(ebust)
	_card_label(eb, "无尽模式", Rect2(78, 8, 164, 24), 14, Color("f2c14e"))
	_card_label(eb, "双方 HP 无限\n挑战三项最高纪录", Rect2(78, 34, 164, 34), 8,
		Color(0.96, 0.92, 0.82))
	# 底部 3 枚徽记 24px（与其他卡同位）
	var exs := [91.0, 123.0, 155.0]
	var eids := ["greedy", "lucky", "burst"]
	for j in eids.size():
		_card_emblem(eb, eids[j], exs[j], 88, 24)
	endless_btn = eb
	row.add_child(eb)


func _on_diff(idx: int) -> void:
	GameState.diff_index = idx
	GameState.endless = false
	AudioMgr.play("click")
	for i in diff_buttons.size():
		diff_buttons[i].button_pressed = i == idx
	endless_btn.button_pressed = false
	$PageOpponent/NextBtn.disabled = false


func _on_endless() -> void:
	AudioMgr.play("click")
	GameState.endless = true
	GameState.diff_index = 1      # AI 用中等骰组（老手 · 薇拉）
	for i in diff_buttons.size():
		diff_buttons[i].button_pressed = false
	endless_btn.button_pressed = true
	$PageOpponent/NextBtn.disabled = false


## 骰卡内部排版：左上图标 + 右侧名称 + 下方三行信息（避免文字被图标遮挡）
func _fill_card(card: Button, def: Dictionary) -> void:
	var icon := TextureRect.new()
	icon.texture = load(DiceDefs.char_face_path(def["id"]))
	icon.position = Vector2(6, 5)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	card.add_child(icon)
	_card_label(card, def["name"], Rect2(34, 10, 52, 14), 9, Color("f2c14e"))
	var sub := "%s%d | 空白%d\n倍率 %s" % [
		DiceDefs.WEAPON_CN[def["weapon"]["type"]], def["weapon"]["v"], def["n_blank"],
		DiceDefs.mult_text(def["mult"])]
	_card_label(card, sub, Rect2(6, 34, 84, 22), 8, Color(0.94, 0.9, 0.8))


## ---------- 骰池 12 选 3 ----------
func _build_pool() -> void:
	var grid: GridContainer = $PageDice/Parchment/PoolGrid
	for def in DiceDefs.PLAYER_POOL:
		var card := Button.new()
		card.custom_minimum_size = Vector2(92, 64)
		card.toggle_mode = true
		card.set_meta("id", def["id"])
		card.pressed.connect(_on_card.bind(def["id"]))
		grid.add_child(card)
		pool_cards[def["id"]] = card
		_fill_card(card, def)


func _on_card(id: String) -> void:
	AudioMgr.play("click")
	if GameState.picked.has(id):
		GameState.picked.erase(id)
	elif GameState.picked.size() < 3:
		GameState.picked.append(id)
	_refresh()


func _refresh() -> void:
	# 骰卡选中态
	for id in pool_cards:
		pool_cards[id].button_pressed = GameState.picked.has(id)
	# 已选预览：与骰池一致的卡片，纵向排列，点击移除
	for c in picked_row.get_children():
		c.queue_free()
	for pid in GameState.picked:
		var def: Dictionary = {}
		for d in DiceDefs.PLAYER_POOL:
			if d["id"] == pid:
				def = d
				break
		var card := Button.new()
		card.custom_minimum_size = Vector2(92, 64)
		card.tooltip_text = "%s（点击移除）" % def["name"]
		card.pressed.connect(_on_card.bind(pid))
		picked_row.add_child(card)
		_fill_card(card, def)
	pick_label.text = "已选 %d/3" % GameState.picked.size()
	start_btn.disabled = GameState.picked.size() < 3


func _on_start() -> void:
	AudioMgr.play("click")
	get_tree().change_scene_to_file("res://scenes/main/battle_screen.tscn")


## 随机骰子：随机选 3 颗（集合与上一次不同）
func _on_random() -> void:
	AudioMgr.play("click")
	var ids: Array = []
	for d in DiceDefs.PLAYER_POOL:
		ids.append(d["id"])
	var prev: Array = GameState.picked.duplicate()
	prev.sort()
	var picks: Array = []
	while true:
		picks = ids.duplicate()
		picks.shuffle()
		picks = picks.slice(0, 3)
		var cur: Array = picks.duplicate()
		cur.sort()
		if cur != prev:   # 与上次集合不同才通过
			break
	GameState.picked = picks
	_refresh()


func _on_clear() -> void:
	GameState.picked.clear()
	AudioMgr.play("click")
	_refresh()


## ---------- 规则弹窗（与标题页/对局共用图文版） ----------
func _on_rule() -> void:
	AudioMgr.play("click")
	if rule_popup == null:
		rule_popup = RulePopup.make()
		add_child(rule_popup)
	rule_popup.visible = true
