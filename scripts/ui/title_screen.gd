## 标题页：游戏名 + 开始游戏/查看规则（骰子装饰已并入背景 bg_title.png）
extends Control

var rule_popup: Control
var settings_popup: Control
var ach_popup: Control

const RES_OPTS := ["标准 1280x720", "高清 1920x1080", "全屏"]


func _ready() -> void:
	var pixel_font: FontFile = load("res://assets/fonts/fusion-pixel-12px-proportional-zh_hans.ttf")
	var th := Theme.new()
	th.default_font = pixel_font
	th.default_font_size = 10
	theme = th
	_style_button($StartBtn, 14)
	_style_button($RuleBtn, 12)
	_style_icon_button($AchieveBtn)
	_style_icon_button($SettingsBtn)
	$AchieveBtn.icon = load("res://assets/textures/icon_trophy.png")
	$SettingsBtn.icon = load("res://assets/textures/icon_gear.png")
	$StartBtn.pressed.connect(_on_start)
	$RuleBtn.pressed.connect(_on_rule)
	$SettingsBtn.pressed.connect(_on_settings)
	$AchieveBtn.pressed.connect(_on_achievements)
	_refresh_ach_btn()


func _style_button(b: Button, font_size: int) -> void:
	b.add_theme_font_size_override("font_size", font_size)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("6d4828")
	sb.border_color = Color("3a2515")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	b.add_theme_stylebox_override("normal", sb)
	var hover: StyleBoxFlat = sb.duplicate()
	hover.bg_color = Color("8b6037")
	hover.border_color = Color("d8aa3c")
	b.add_theme_stylebox_override("hover", hover)
	var press: StyleBoxFlat = sb.duplicate()
	press.bg_color = Color("54361d")
	press.border_color = Color("3a2515")
	b.add_theme_stylebox_override("pressed", press)
	b.add_theme_color_override("font_color", Color("f6ecd5"))
	b.add_theme_color_override("font_hover_color", Color("ffe9b0"))
	b.add_theme_color_override("font_pressed_color", Color("e8d0a0"))
	b.add_theme_color_override("font_disabled_color", Color("9a8a70"))


## 图标按钮：圆形木色底（与文字按钮同色系），悬停亮起金边
func _style_icon_button(b: Button) -> void:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("6d4828")
	sb.border_color = Color("3a2515")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(16)   # 32×32 → 正圆
	sb.content_margin_left = 4
	sb.content_margin_right = 4
	sb.content_margin_top = 4
	sb.content_margin_bottom = 4
	b.add_theme_stylebox_override("normal", sb)
	var hover: StyleBoxFlat = sb.duplicate()
	hover.bg_color = Color("8b6037")
	hover.border_color = Color("d8aa3c")
	b.add_theme_stylebox_override("hover", hover)
	var press: StyleBoxFlat = sb.duplicate()
	press.bg_color = Color("54361d")
	press.border_color = Color("3a2515")
	b.add_theme_stylebox_override("pressed", press)
	b.expand_icon = true
	b.icon_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.focus_mode = Control.FOCUS_NONE


func _on_start() -> void:
	AudioMgr.play("click")
	get_tree().change_scene_to_file("res://scenes/main/setup_screen.tscn")


func _on_rule() -> void:
	AudioMgr.play("click")
	if rule_popup == null:
		rule_popup = RulePopup.make()
		add_child(rule_popup)
	rule_popup.visible = true


## ---------- 成就按钮 + 面板 ----------
func _on_achievements() -> void:
	AudioMgr.play("click")
	if ach_popup == null:
		ach_popup = _make_ach_popup()
		add_child(ach_popup)
	_refresh_ach_panel()
	ach_popup.visible = true


func _refresh_ach_btn() -> void:
	$AchieveBtn.tooltip_text = "成就 %d/%d" % [Achievements.unlocked_count(), Achievements.DEFS.size()]


## 面板骨架：暗层 + 羊皮纸，内容行每次打开时重建
func _make_ach_popup() -> Control:
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.gui_input.connect(func(ev):
		if ev is InputEventMouseButton and ev.pressed:
			dim.visible = false
			_refresh_ach_btn())

	var panel := TextureRect.new()
	panel.texture = load("res://assets/textures/panel_parchment_380x300.png")
	panel.ignore_texture_size = true
	panel.stretch_mode = TextureRect.STRETCH_SCALE
	panel.custom_minimum_size = Vector2(440, 340)
	panel.size = Vector2(440, 340)
	panel.position = Vector2(100, 10)
	dim.add_child(panel)

	var title := Label.new()
	title.text = "成 就"
	title.add_theme_font_size_override("font_size", 14)
	title.add_theme_color_override("font_color", Color("8b2e22"))
	title.position = Vector2(190, 8)
	panel.add_child(title)

	var stats := Label.new()
	stats.name = "Stats"
	stats.add_theme_font_size_override("font_size", 9)
	stats.add_theme_color_override("font_color", Color("5a4632"))
	stats.position = Vector2(0, 30)
	stats.size = Vector2(440, 14)
	stats.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel.add_child(stats)

	var content := Control.new()
	content.name = "Content"
	content.position = Vector2(0, 50)
	panel.add_child(content)

	var close := Button.new()
	close.text = "知道了"
	close.position = Vector2(180, 306)
	close.custom_minimum_size = Vector2(80, 26)
	close.pressed.connect(func():
		AudioMgr.play("click")
		dim.visible = false
		_refresh_ach_btn())
	panel.add_child(close)
	dim.visible = false
	return dim


## 重建成就列表：两列（左 生涯+战斗 / 右 对手+无尽），解锁金色、未解锁灰色
func _refresh_ach_panel() -> void:
	if ach_popup == null:
		return
	var panel: TextureRect = ach_popup.get_child(0)
	var stats: Label = panel.get_node("Stats")
	stats.text = "累计胜场 %d · 最高连胜 %d" % [GameState.wins, GameState.best_streak]
	var content: Control = panel.get_node("Content")
	for c in content.get_children():
		c.queue_free()
	var col_x := [24.0, 224.0]
	var col := 0
	var y := 0.0
	var last_cat := ""
	for def in Achievements.DEFS:
		if def["cat"] != last_cat:   # 分类换列：左列生涯+战斗，右列对手+无尽
			if last_cat != "" and col == 0 and (def["cat"] == "对手" or def["cat"] == "无尽"):
				col = 1
				y = 0.0
			var hdr := Label.new()
			hdr.text = "— %s —" % def["cat"]
			hdr.add_theme_font_size_override("font_size", 9)
			hdr.add_theme_color_override("font_color", Color("8b2e22"))
			hdr.position = Vector2(col_x[col], y)
			hdr.size = Vector2(190, 14)
			content.add_child(hdr)
			y += 18.0
			last_cat = def["cat"]
		var got: bool = GameState.unlocked.has(def["id"])
		var name_c := Color("b8860b") if got else Color("9a8a70")
		var desc_c := Color("6a5a40") if got else Color("a89880")
		var nm := Label.new()
		nm.text = ("★ %s" % def["name"]) if got else def["name"]
		nm.add_theme_font_size_override("font_size", 9)
		nm.add_theme_color_override("font_color", name_c)
		nm.position = Vector2(col_x[col], y)
		nm.size = Vector2(190, 12)
		content.add_child(nm)
		var ds := Label.new()
		ds.text = def["desc"]
		ds.add_theme_font_size_override("font_size", 7)
		ds.add_theme_color_override("font_color", desc_c)
		ds.position = Vector2(col_x[col] + 10, y + 12)
		ds.size = Vector2(180, 11)
		content.add_child(ds)
		y += 26.0


## ---------- 游戏设置弹窗（分辨率） ----------
func _on_settings() -> void:
	AudioMgr.play("click")
	if settings_popup == null:
		settings_popup = _make_settings_popup()
		add_child(settings_popup)
	_refresh_settings()
	settings_popup.visible = true


func _make_settings_popup() -> Control:
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	dim.gui_input.connect(func(ev):
		if ev is InputEventMouseButton and ev.pressed:
			dim.visible = false)

	var panel := TextureRect.new()
	panel.texture = load("res://assets/textures/panel_parchment_380x300.png")
	panel.custom_minimum_size = Vector2(380, 300)
	panel.position = Vector2(130, 30)
	dim.add_child(panel)

	var title := Label.new()
	title.text = "游戏设置"
	title.add_theme_font_size_override("font_size", 14)
	title.add_theme_color_override("font_color", Color("8b2e22"))
	title.position = Vector2(160, 12)
	panel.add_child(title)

	var hint := Label.new()
	hint.text = "分辨率（立即生效并记忆）"
	hint.add_theme_font_size_override("font_size", 9)
	hint.add_theme_color_override("font_color", Color("5a4632"))
	hint.position = Vector2(70, 44)
	panel.add_child(hint)

	var opts: Array = []
	for i in RES_OPTS.size():
		var b := Button.new()
		b.toggle_mode = true
		b.position = Vector2(60, 66 + i * 46)
		b.custom_minimum_size = Vector2(260, 38)
		b.add_theme_font_size_override("font_size", 12)
		b.pressed.connect(_on_window_mode.bind(i))
		panel.add_child(b)
		opts.append(b)
	dim.set_meta("opts", opts)

	# 静音开关
	var mute_btn := Button.new()
	mute_btn.position = Vector2(60, 206)
	mute_btn.custom_minimum_size = Vector2(260, 36)
	mute_btn.add_theme_font_size_override("font_size", 12)
	mute_btn.pressed.connect(_on_mute_toggle)
	panel.add_child(mute_btn)
	dim.set_meta("mute_btn", mute_btn)

	var close := Button.new()
	close.text = "知道了"
	close.position = Vector2(150, 250)
	close.custom_minimum_size = Vector2(80, 26)
	close.pressed.connect(func():
		AudioMgr.play("click")
		dim.visible = false)
	panel.add_child(close)
	dim.visible = false
	return dim


func _on_window_mode(m: int) -> void:
	AudioMgr.play("click")
	GameState.set_window_mode(m)
	_refresh_settings()


## 静音开关：切换后立即生效并记忆
func _on_mute_toggle() -> void:
	GameState.set_muted(not GameState.muted)
	_refresh_settings()


## 刷新选项高亮与"（当前）"标记
func _refresh_settings() -> void:
	if settings_popup == null:
		return
	var opts: Array = settings_popup.get_meta("opts")
	for i in opts.size():
		var b: Button = opts[i]
		b.button_pressed = GameState.window_mode == i
		b.text = RES_OPTS[i] + ("（当前）" if GameState.window_mode == i else "")
	var mb: Button = settings_popup.get_meta("mute_btn")
	mb.text = "静音：开（游戏全程无声）" if GameState.muted else "静音：关"
