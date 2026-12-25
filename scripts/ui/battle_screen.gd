## 对局界面：回合流转 + AI 分步演出 + 打击感动效 + 音效
extends Control

const ROLLS := DiceDefs.ROUNDS_PER_TURN

var player: Dictionary
var ai: Dictionary
var cfg: Dictionary
var turn := "player"
var rolls := 0
var rolls_ai := 0
var busy := false
var over := false
var paused := false

## 无尽模式统计
var last_leader := "tie"       # 上次优势方：player / ai / tie（反超检测用）
var stat_damage := 0            # 累计造成伤害
var stat_combos := 0            # 发动组合次数
var stat_turns := 0             # 进行回合数

var log_box: RichTextLabel
var action_bar: GridContainer
var rule_popup: Control = null
var root_shake: Control

## 文字演出
var ai_short := "对手"           # 对手简称（影主 / 薇拉 / 福尔摩沙 / 阿布）
var bubble_node: Control = null  # 当前台词气泡
var narrate_node: Control = null # 当前骰灵旁白条
var said_ai_low := false         # 对手残血台词只触发一次
var said_p_low := false          # 玩家残血旁白只触发一次
var last_narrate_ms := 0         # 旁白节流
var player_rerolls := 0          # 本回合玩家重摇次数（第 2 次触发嘲讽）
var compensate := ""             # 后手补偿："player"/"ai"，首回合生效一次
var comp_active := false         # 玩家后手补偿是否处于生效回合（控制 UI 注明）
var ach_toast_count := 0         # 成就提示横幅堆叠数

@onready var ai_hp: TextureProgressBar = $Banner/AiHpFrame/AiHpBar
@onready var player_hp: TextureProgressBar = $Banner/PlayerHpFrame/PlayerHpBar
@onready var ai_hp_text: Label = $Banner/AiHpFrame/AiHpText
@onready var player_hp_text: Label = $Banner/PlayerHpFrame/PlayerHpText
@onready var ai_shield: Control = $Banner/AiHpFrame/AiShield
@onready var ai_shield_num: Label = $Banner/AiHpFrame/AiShield/Num
@onready var player_shield: Control = $Banner/PlayerHpFrame/PlayerShield
@onready var player_shield_num: Label = $Banner/PlayerHpFrame/PlayerShield/Num
@onready var ai_name: Label = $Banner/AiName
@onready var rolls_label: Label = $Bottom/RollsLabel
@onready var roll_btn: TextureButton = $Bottom/RollBtn
@onready var end_btn: TextureButton = $Bottom/EndBtn
@onready var rule_btn: TextureButton = $Bottom/RuleBtn
@onready var pause_btn: Button = $Bottom/PauseBtn
@onready var ai_reveal: Control = $Table/AiReveal
@onready var table_zone: Control = $Table/TableZone
@onready var hand_zone: Control = $Table/HandZone
@onready var zone_label: Label = $Table/ZoneLabel
@onready var ai_bust: TextureRect = $Banner/AiBust
@onready var player_bust: TextureRect = $Banner/PlayerBust


func _ready() -> void:
	root_shake = self
	log_box = $Table/LogBox
	action_bar = $Table/ActionBar
	# 全局像素字体
	var pixel_font: FontFile = load("res://assets/fonts/fusion-pixel-12px-proportional-zh_hans.ttf")
	var th := Theme.new()
	th.default_font = pixel_font
	th.default_font_size = 10
	theme = th
	cfg = GameState.get_diff()
	if GameState.endless:
		player = GameState.make_player_side(0)   # HP 从 0 起步：负值=净损失，永不判负
		ai = GameState.make_side(cfg["dice"], 0)
		player["endless"] = true
		ai["endless"] = true
		last_leader = "tie"
	else:
		player = GameState.make_player_side(cfg["hp"])
		ai = GameState.make_ai_side(cfg)
	ai_name.text = cfg["name"]
	ai_short = cfg["name"].split("·")[1].strip_edges() if "·" in cfg["name"] else "对手"
	ai_bust.texture = load("res://assets/textures/bust_%s.png" % cfg["bust"])
	player_bust.texture = load("res://assets/textures/bust_wood.png")
	if GameState.endless:
		_log("无尽模式开始！对手：%s（HP 从 0 起步 · 净损少者占优）" % cfg["name"], Color("b98fe0"))
	else:
		_log("对局开始！对手：%s（血量 %d）" % [cfg["name"], ai["max_hp"]], Color("e8a93e"))
	roll_btn.pressed.connect(_on_roll)
	end_btn.pressed.connect(_on_end)
	rule_btn.pressed.connect(_on_rule)
	pause_btn.pressed.connect(_on_pause)
	_start_initiative()


## ================= 先手判定 =================
func _start_initiative() -> void:
	busy = true
	var dim := _dim_layer()
	var panel := _popup_panel(360, 190)
	dim.add_child(panel)
	var title := _mk_label("先手判定", 16, Color("8b2e22"))
	title.position = Vector2(148, 12)
	panel.add_child(title)
	# 双方先手骰（数字骰：红=你，蓝=对手），复用 DiceView 像素骰面
	var pd := {"kind": "num", "color": "red", "value": 1}
	var ad := {"kind": "num", "color": "blue", "value": 1}
	var pv := DiceView.make_view(pd, 56)
	var av := DiceView.make_view(ad, 56)
	pv.position = Vector2(94, 44)
	av.position = Vector2(210, 44)
	panel.add_child(pv)
	panel.add_child(av)
	var vs := _mk_label("VS", 22, Color("8b2e22"))
	vs.position = Vector2(164, 58)
	panel.add_child(vs)
	for pair in [[pv, "你", 94.0], [av, "对手", 210.0]]:
		var lbl := _mk_label(pair[1], 10, Color("5a4632"))
		lbl.position = Vector2(pair[2], 104)
		lbl.custom_minimum_size = Vector2(56, 16)
		lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		panel.add_child(lbl)
	var info := _mk_label("", 10, Color("5a4632"))
	info.position = Vector2(60, 134)
	info.custom_minimum_size = Vector2(240, 30)
	info.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel.add_child(info)

	# 翻滚 → 落定 → 平局重掷
	var pr := 0
	var ar := 0
	while true:
		for i in 6:
			ComboEngine.roll_die(pd)
			ComboEngine.roll_die(ad)
			DiceView.refresh(pv)
			DiceView.refresh(av)
			pv.rotation_degrees = randf_range(-15.0, 15.0)
			av.rotation_degrees = randf_range(-15.0, 15.0)
			AudioMgr.play("roll", -8.0)
			await get_tree().create_timer(0.07).timeout
		for pair in [[pv, pd], [av, ad]]:
			var v: Control = pair[0]
			var dd: Dictionary = pair[1]
			var tw := create_tween().set_parallel(true) \
				.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
			tw.tween_property(v, "scale", Vector2(1.15, 1.15), 0.08)
			tw.chain().tween_property(v, "scale", Vector2.ONE, 0.12)
			tw.tween_property(v, "rotation_degrees",
				float(dd.get("tilt", 0.0)), 0.18)
		AudioMgr.play("keep")
		await get_tree().create_timer(0.3).timeout
		pr = pd["value"]
		ar = ad["value"]
		if pr != ar:
			break
		info.text = "平局！重新判定"
		await get_tree().create_timer(0.8).timeout
	var first := "你" if pr > ar else ai_short
	compensate = "ai" if pr > ar else "player"   # 后手方首回合 +1 重摇
	info.text = "%d 比 %d —— %s 获得先手！\n后手获得补偿：首回合重摇 +1" % [pr, ar, first]
	AudioMgr.play("cup_reveal")
	await get_tree().create_timer(1.0).timeout
	dim.queue_free()
	busy = false
	_say(BattleLines.line(_persona(), "open"))   # 开场放话
	if pr > ar:
		_start_player_turn()
	else:
		_ai_turn()


## ================= 玩家回合 =================
func _start_player_turn() -> void:
	if over:
		return
	turn = "player"
	rolls = ROLLS
	comp_active = false
	if compensate == "player":   # 后手补偿：首回合 +1 重摇，仅一次
		compensate = ""
		comp_active = true
		rolls += 1
	busy = false
	stat_turns += 1
	player_rerolls = 0
	ComboEngine.reset_side_dice(player)
	_log("—— 你的回合 ——", Color("e8a93e"))
	await _roll_animation(player, hand_zone, true)
	_render()


func _on_roll() -> void:
	if turn != "player" or busy or paused or rolls <= 0:
		return
	rolls -= 1
	player_rerolls += 1
	busy = true
	_render_hud()
	await _cup_ceremony(hand_zone)
	await _roll_animation(player, hand_zone, false)
	busy = false
	_render()
	# 每回合第二次重摇 → 对手嘲讽台词
	if player_rerolls == 2:
		_say(BattleLines.line(_persona(), "mock"))
	_after_player_action()


## 骰盅演出：扣下盖住手牌 → 摇晃交替帧 → 掀开移出 → 骰子翻滚落定
func _cup_ceremony(row: Control) -> void:
	if row == null:
		return
	var c: Vector2 = row.get_global_rect().get_center()
	# 阴影 + 扣下的骰盅
	var shadow := TextureRect.new()
	shadow.texture = load("res://assets/textures/cup_shadow.png")
	shadow.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(shadow)
	shadow.global_position = c - Vector2(22, 6)
	var cup := TextureRect.new()
	cup.texture = load("res://assets/textures/cup_closed.png")
	cup.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(cup)
	cup.global_position = c - Vector2(20, 38)
	AudioMgr.play("cup_place")
	await get_tree().create_timer(0.25).timeout
	# 摇晃：交替帧 + 左右摆动，共 ~0.8s
	AudioMgr.play("cup_shake")
	var base: Vector2 = cup.global_position
	var sway := create_tween()
	for i in 6:
		var dx := 6.0 if i % 2 == 0 else -6.0
		sway.tween_property(cup, "global_position", base + Vector2(dx, 0), 0.13)
	sway.tween_property(cup, "global_position", base, 0.13)
	for i in 5:
		cup.texture = load("res://assets/textures/cup_shake_a.png" if i % 2 == 0
			else "res://assets/textures/cup_shake_b.png")
		await get_tree().create_timer(0.16).timeout
	# 掀开：斜抬移出 + 淡出（与骰子翻滚动画重叠衔接）
	AudioMgr.play("cup_reveal")
	cup.texture = load("res://assets/textures/cup_tilted.png")
	shadow.visible = false
	var tw := create_tween().set_parallel(true)
	tw.tween_property(cup, "global_position", base + Vector2(170, -36), 0.45) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_IN)
	tw.tween_property(cup, "modulate:a", 0.0, 0.45).set_delay(0.12)
	tw.chain().tween_callback(cup.queue_free)
	await get_tree().create_timer(0.3).timeout


func _on_end() -> void:
	if turn != "player" or busy or paused:
		return
	AudioMgr.play("click")
	_ai_turn()


## 点击骰子：手牌 ↔ 备战区
func _on_die_clicked(view: Control) -> void:
	if turn != "player" or busy or paused:
		return
	var d: Dictionary = view.get_meta("die_ref")
	if d.get("used", false):
		return
	var from_center: Vector2 = view.get_global_rect().get_center()   # 飞行起点（全局中心）
	d["zone"] = "table" if d["zone"] == "hand" else "hand"
	AudioMgr.play("keep")
	_render()
	_animate_zone_move(d, from_center)


## 骰子进出备战区的飞行过渡：渲染后把新视图从原位置平滑滑到最终散布位
func _animate_zone_move(d: Dictionary, from_global: Vector2) -> void:
	var v := _find_view(d)
	if v == null:
		return
	var row: Control = v.get_parent()
	var target: Vector2 = v.position
	# 起点换算到目标行局部坐标（全局中心 → 左上角，骰子 44px）
	v.position = from_global - row.global_position - Vector2(22.0, 22.0)
	v.pivot_offset = v.size / 2.0
	busy = true
	_render_hud()
	var tw := create_tween().set_parallel(true) \
		.set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(v, "position", target, 0.25)
	tw.tween_property(v, "scale", Vector2.ONE, 0.25).from(Vector2(1.15, 1.15))
	tw.chain().tween_callback(func() -> void:
		busy = false
		_render_hud())


func _after_player_action() -> void:
	var unused: Array = player["dice"].filter(func(d): return not d.get("used", false))
	if unused.is_empty():
		_log("没有可用骰子了，回合结束", Color(0.7, 0.7, 0.7))
		busy = true
		await get_tree().create_timer(0.7).timeout
		_ai_turn()
	# 投掷次数用尽后不自动结束：仍可发动组合，自行点"结束回合"


## 发动组合（点击技能横幅）
func _on_combo(idx: int) -> void:
	if turn != "player" or busy or paused:
		return
	var combos := _combos()
	if idx >= combos.size():
		return
	busy = true
	_render_hud()
	var ev := ComboEngine.execute_combo(combos[idx], player, ai)
	stat_combos += 1
	await _play_combo_effects(ev, combos[idx], true)
	busy = false
	_render()
	_check_achievements()
	if _check_end():
		return
	_after_player_action()


func _combos() -> Array:
	var table: Array = player["dice"].filter(
		func(d): return not d.get("used", false) and d["zone"] == "table")
	return ComboEngine.enumerate_combos(table)


## ================= AI 回合（分步演出） =================
func _ai_turn() -> void:
	if over:
		return
	turn = "ai"
	rolls_ai = ROLLS
	if compensate == "ai":       # AI 后手补偿：首回合 +1 重投，仅一次
		compensate = ""
		rolls_ai += 1
		_log("对手获得后手补偿：首回合重摇 +1", Color("b98fe0"))
	busy = true
	ComboEngine.reset_side_dice(ai)
	_log("—— 对方回合 ——", Color("e8a93e"))
	# 分步揭示骰面（只在本回合于桌面中带展示）
	await _roll_animation(ai, ai_reveal, true)
	_render()

	while rolls_ai > 0 and not over:
		# 逐步决策：每次最多发动一个组合，演出后停留
		var pick := AIGreedy.choose(ai, player, cfg, rolls_ai)
		if pick.is_empty():
			break
		var ev := ComboEngine.execute_combo(pick, ai, player)
		await _play_combo_effects(ev, pick, false)
		_render()
		if _check_end():
			return
		if ai["dice"].all(func(d): return d.get("used", false)):
			break
		# AI 重投不理想骰子（空白面/低点数）
		var reroll: Array = AIGreedy.rerollable_dice(ai)
		var still: bool = ai["dice"].any(func(d): return not d.get("used", false))
		if rolls_ai > 1 and not reroll.is_empty() and still:
			_log("对方重投了 %d 颗不理想的骰子" % reroll.size(), Color(0.75, 0.75, 0.75))
			rolls_ai -= 1
			await _roll_reroll(ai, reroll)
			_render()
		else:
			break
	await get_tree().create_timer(0.4).timeout
	_start_player_turn()


## ================= 效果演出 =================
## 发动组合的打击感：横幅弹出 + 骰子弹跳 + 受击晃动 + 伤害数字 + 音效 + 震屏
func _play_combo_effects(ev: Dictionary, combo: Dictionary, is_player: bool) -> void:
	var attacker_bust := player_bust if is_player else ai_bust
	var victim_bust := ai_bust if is_player else player_bust
	var banner_color := "red"
	var main_text := ""
	match ev["type"]:
		"attack":
			banner_color = "red"
			main_text = "攻击：%d" % ev["amount"]
			AudioMgr.play("attack")
		"shield":
			banner_color = "blue"
			main_text = "护壁：%d" % ev["amount"]
			AudioMgr.play("shield")
		"heal":
			banner_color = "green"
			main_text = "治愈：%d" % ev["amount"]
			AudioMgr.play("heal")
	# 1) 技能横幅弹出
	var banner := _spawn_banner(banner_color, main_text, combo["label"])
	# 2) 发动骰子逐个弹跳
	for d in ev["dice"]:
		var v := _find_view(d)
		if v:
			_bounce(v)
			await get_tree().create_timer(0.12).timeout
	# 3) 命中演出
	if ev["type"] == "attack":
		if is_player:
			GameState.record_max_hit(int(ev["amount"]))   # 成就：单次组合伤害
			if GameState.endless:
				stat_damage += int(ev["amount"])
		await get_tree().create_timer(0.15).timeout
		_shake_bust(victim_bust)
		_flash_bust(victim_bust)
		_spawn_damage_number(ev, victim_bust, is_player)
		_shake_screen()
		if ev.get("to_shield", 0) > 0:
			_log("护盾抵挡了 %d 点伤害" % ev["to_shield"], Color("6aa5e0"))
		if ev.get("to_hp", 0) > 0:
			_log("%s受到 %d 点伤害" % ["对手" if is_player else "你", ev["to_hp"]], Color("e76e5c"))
		# 大伤害文字演出：骰灵旁白（节流）+ 对手吃痛台词
		if ev.get("to_hp", 0) >= 10:
			if is_player:
				if _narrate_ok():
					_narrate(BattleLines.narrator("player_big").replace("{d}", str(ev["to_hp"])))
				_say(BattleLines.line(_persona(), "hurt_big"))
			elif _narrate_ok():
				_narrate(BattleLines.narrator("ai_big").replace("{d}", str(ev["to_hp"])))
	elif ev["type"] == "shield":
		_log("%s获得 %d 点护盾" % ["你" if is_player else "对方", ev["amount"]], Color("6aa5e0"))
	elif ev["type"] == "heal":
		_log("%s回复 %d 点血量" % ["你" if is_player else "对方", ev["amount"]], Color("4e9650"))
	if ev.get("chain_rerolled", false):
		_log("锁链师发动！免费重掷一次！", Color("4e9650"))
	await get_tree().create_timer(0.75).timeout
	banner.queue_free()


func _spawn_banner(color_key: String, main_text: String, sub_text: String) -> Control:
	var b := TextureRect.new()
	b.texture = load("res://assets/textures/banner_%s.png" % color_key)
	b.size = Vector2(280, 44)
	b.position = Vector2(180, 96)
	b.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(b)
	var m := _mk_label(main_text, 14, Color.WHITE)
	m.position = Vector2(20, 6)
	m.custom_minimum_size = Vector2(240, 18)
	m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_child(m)
	var s := _mk_label(sub_text, 8, Color(1, 1, 1, 0.85))
	s.position = Vector2(20, 26)
	s.custom_minimum_size = Vector2(240, 12)
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	b.add_child(s)
	b.scale = Vector2(0.6, 0.6)
	b.pivot_offset = b.size / 2.0
	var tw := create_tween().set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(b, "scale", Vector2.ONE, 0.22)
	return b


func _shake_bust(bust: Control) -> void:
	var base: Vector2 = bust.position
	var tw := create_tween()
	for i in 4:
		var dx := 4 if i % 2 == 0 else -4
		tw.tween_property(bust, "position", base + Vector2(dx, 0), 0.05)
	tw.tween_property(bust, "position", base, 0.05)


func _flash_bust(bust: Control) -> void:
	bust.modulate = Color(1, 0.3, 0.3)
	var tw := create_tween()
	tw.tween_property(bust, "modulate", Color.WHITE, 0.35)


func _shake_screen() -> void:
	if root_shake == null:
		return
	var base: Vector2 = root_shake.position
	var tw := create_tween()
	for i in 3:
		var d := Vector2(randf_range(-3, 3), randf_range(-2, 2))
		tw.tween_property(root_shake, "position", base + d, 0.04)
	tw.tween_property(root_shake, "position", base, 0.04)


func _spawn_damage_number(ev: Dictionary, victim_bust: Control, is_player: bool) -> void:
	var total: int = ev.get("to_hp", 0)
	if total <= 0:
		return
	var lbl := _mk_label("-%d" % total, 20, Color("e74c3c"))
	lbl.add_theme_color_override("font_outline_color", Color.BLACK)
	lbl.add_theme_constant_override("outline_size", 4)
	var pos: Vector2 = victim_bust.get_global_rect().position + Vector2(30, 10)
	lbl.global_position = pos
	add_child(lbl)
	var tw := create_tween().set_parallel(true)
	tw.tween_property(lbl, "global_position", pos + Vector2(0, -26), 0.6).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	tw.tween_property(lbl, "modulate:a", 0.0, 0.6).set_delay(0.2)
	tw.chain().tween_callback(lbl.queue_free)


func _bounce(v: Control) -> void:
	v.pivot_offset = v.size / 2.0
	var base_rot: float = float(v.get_meta("die_ref").get("tilt", 0.0))
	var tw := create_tween()
	tw.set_parallel(true)
	tw.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_property(v, "scale", Vector2(1.25, 1.25), 0.1)
	tw.tween_property(v, "rotation_degrees", base_rot + 10.0, 0.08)
	tw.chain().set_parallel(true)
	tw.tween_property(v, "scale", Vector2.ONE, 0.12)
	tw.tween_property(v, "rotation_degrees", base_rot - 8.0, 0.1)
	tw.chain().tween_property(v, "rotation_degrees", base_rot, 0.1)


## 摇骰动画：旋转翻滚 → 落定回弹到各自持久化倾角（只重投手牌区）
func _roll_animation(side: Dictionary, row: Control, is_new_turn: bool) -> void:
	AudioMgr.play("roll")
	var dice: Array = side["dice"].filter(
		func(d): return not d.get("used", false) and d.get("zone", "hand") == "hand")
	for i in 6:
		for d in dice:
			ComboEngine.roll_die(d)
			DiceView.rescatter(d)   # 翻滚中持续换落点
		_render_rows()
		if row:
			for v in row.get_children():
				v.modulate.a = 0.6
				v.rotation_degrees = randf_range(-15.0, 15.0)   # 翻滚
		await get_tree().create_timer(0.07).timeout
	_render_rows()
	for v in (row.get_children() if row else []):
		var d: Dictionary = v.get_meta("die_ref")
		v.modulate.a = 1.0
		var tw := create_tween().set_parallel(true) \
			.set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
		tw.tween_property(v, "scale", Vector2(1.1, 1.1), 0.08)
		tw.chain().tween_property(v, "scale", Vector2.ONE, 0.1)
		tw.tween_property(v, "rotation_degrees",
			float(d.get("tilt", 0.0)), 0.18)   # 落定回各自倾角
	await get_tree().create_timer(0.15).timeout
	_render()


func _roll_reroll(side: Dictionary, dice: Array) -> void:
	AudioMgr.play("roll")
	for i in 5:
		for d in dice:
			ComboEngine.roll_die(d)
			DiceView.rescatter(d)
		_render_rows()
		await get_tree().create_timer(0.07).timeout
	_render_rows()


## ================= 渲染 =================
func _render() -> void:
	_render_hud()
	_render_rows()
	_render_combos()


func _render_hud() -> void:
	var txt_a: String
	var txt_p: String
	if GameState.endless:
		# 净损记分牌：条长 = 各自净损 / 较大者，占优方条更亮
		var loss_a: int = -ai["hp"]
		var loss_p: int = -player["hp"]
		var mx: int = maxi(1, maxi(loss_a, loss_p))
		ai_hp.value = 100.0 * loss_a / mx
		player_hp.value = 100.0 * loss_p / mx
		var ai_lead: bool = loss_a < loss_p
		var p_lead: bool = loss_p < loss_a
		ai_hp.modulate = Color(1.3, 1.3, 1.3) if ai_lead else (Color(0.5, 0.5, 0.5) if p_lead else Color.WHITE)
		player_hp.modulate = Color(1.3, 1.3, 1.3) if p_lead else (Color(0.5, 0.5, 0.5) if ai_lead else Color.WHITE)
		txt_a = "净损 %d" % loss_a
		txt_p = "净损 %d" % loss_p
	else:
		ai_hp.value = 100.0 * ai["hp"] / ai["max_hp"]
		player_hp.value = 100.0 * player["hp"] / player["max_hp"]
		txt_a = "%d/%d" % [ai["hp"], ai["max_hp"]]
		txt_p = "%d/%d" % [player["hp"], player["max_hp"]]
		ai_hp.modulate = Color.WHITE
		player_hp.modulate = Color.WHITE
	ai_hp_text.text = txt_a
	player_hp_text.text = txt_p
	# 盾牌动态贴住 HP 数字：数字在血条框内居中（内宽 200，中心 x=100）
	var f_a: Font = ai_hp_text.get_theme_font("font")
	var f_p: Font = player_hp_text.get_theme_font("font")
	var sz_a: int = ai_hp_text.get_theme_font_size("font")
	var sz_p: int = player_hp_text.get_theme_font_size("font")
	var end_a := 100.0 + f_a.get_string_size(txt_a, HORIZONTAL_ALIGNMENT_LEFT, -1, sz_a).x / 2.0
	var start_p := 100.0 - f_p.get_string_size(txt_p, HORIZONTAL_ALIGNMENT_LEFT, -1, sz_p).x / 2.0
	_layout_shield(ai_shield, ai_shield_num, ai["shield"], f_a, sz_a, end_a, true)
	_layout_shield(player_shield, player_shield_num, player["shield"], f_p, sz_p, start_p, false)
	rolls_label.text = ("剩余次数：%d\n（后手补偿 +1）" % rolls) \
		if (turn == "player" and comp_active) \
		else ("剩余次数：%d" % rolls if turn == "player" else "对方行动中……")
	roll_btn.disabled = turn != "player" or busy or rolls <= 0
	end_btn.disabled = turn != "player" or busy
	end_btn.modulate = Color(1.25, 1.25, 1.0) if (turn == "player" and not busy and rolls <= 0) else Color.WHITE


## 盾牌组（图标+数字）紧贴 HP 数字排版：AI 侧在数字右侧，玩家侧在数字左侧
func _layout_shield(ctl: Control, num: Label, shield: int, f: Font, sz: int, edge_x: float, on_right: bool) -> void:
	ctl.visible = shield > 0
	if shield <= 0:
		return
	var num_w := f.get_string_size(str(shield), HORIZONTAL_ALIGNMENT_LEFT, -1, sz).x
	var group_w := 11.0 + num_w
	if on_right:
		ctl.offset_left = edge_x + 3.0
	else:
		ctl.offset_left = edge_x - 3.0 - group_w
	ctl.offset_right = ctl.offset_left + group_w
	num.text = str(shield)
	num.offset_right = num.offset_left + ceil(num_w) + 2.0


func _render_rows() -> void:
	# 对手骰子仅在其回合展示（桌面中带），回合结束即隐藏
	ai_reveal.visible = turn == "ai" and not over
	if ai_reveal.visible:
		_fill_row(ai_reveal, ai["dice"].filter(func(d): return not d.get("used", false)), false)
	_fill_row(hand_zone, player["dice"].filter(func(d): return d["zone"] == "hand" and not d.get("used", false)), true)
	_fill_row(table_zone, player["dice"].filter(func(d): return d["zone"] == "table" and not d.get("used", false)), true)
	# 备战区动态提示
	var zone: Array = player["dice"].filter(func(d): return d["zone"] == "table" and not d.get("used", false))
	zone_label.text = _zone_hint(zone)


func _zone_hint(zone: Array) -> String:
	if zone.is_empty():
		return "备战区（点击手牌骰子放入，不会被重投影响）"
	var has_char := false
	var has_num := false
	var has_weapon := false
	for d in zone:
		var f := ComboEngine.cur_face(d)
		match f["type"]:
			"char": has_char = true
			"num": has_num = true
			"weapon": has_weapon = true
	if has_char and not has_num and not has_weapon:
		return "提示：角色面需要搭配数字骰（伤害 = 倍率 × 点数）"
	if has_num and not has_char and not has_weapon:
		return "提示：数字骰需要搭配角色面才能打出伤害"
	return "备战区（凑出组合后点击上方横幅发动）"


## 散布布局：槽位均分 + 各自随机偏移（ox/oy 持久化在骰子数据中，重渲染不跳动）
func _fill_row(row: Control, dice: Array, clickable: bool) -> void:
	for c in row.get_children():
		c.queue_free()
	var n := dice.size()
	if n == 0:
		return
	var slot := row.size.x / n
	for i in n:
		var d: Dictionary = dice[i]
		var v := DiceView.make_view(d, 44)
		v.position = Vector2(
			slot * i + (slot - 44.0) / 2.0 + float(d.get("ox", 0.0)),
			(row.size.y - 44.0) / 2.0 + float(d.get("oy", 0.0)))
		if clickable:
			v.gui_input.connect(func(ev):
				if ev is InputEventMouseButton and ev.pressed:
					_on_die_clicked(v))
			v.mouse_filter = Control.MOUSE_FILTER_STOP
		else:
			v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		row.add_child(v)


func _render_combos() -> void:
	for c in action_bar.get_children():
		c.queue_free()
	if turn != "player":
		return
	var combos := _combos()
	for i in combos.size():
		var c: Dictionary = combos[i]
		var color_key := "red"
		var main := ""
		if c["kind"] == "attack":
			color_key = "red"
			main = "攻击：%d" % c["dmg"]
		else:
			match c["effect"]["type"]:
				"attack":
					color_key = "red"
					main = "攻击：%d" % c["effect"]["v"]
				"shield":
					color_key = "blue"
					main = "护壁：%d" % c["effect"]["v"]
				"heal":
					color_key = "green"
					main = "治愈：%d" % c["effect"]["v"]
		var btn := TextureButton.new()
		btn.texture_normal = load("res://assets/textures/banner_%s.png" % color_key)
		btn.ignore_texture_size = true
		btn.stretch_mode = TextureButton.STRETCH_SCALE
		btn.custom_minimum_size = Vector2(280, 44)
		var m := _mk_label(main, 14, Color.WHITE)
		m.position = Vector2(20, 6)
		m.custom_minimum_size = Vector2(240, 18)
		m.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		m.mouse_filter = Control.MOUSE_FILTER_IGNORE
		btn.add_child(m)
		var s := _mk_label(c["label"], 8, Color(1, 1, 1, 0.85))
		s.position = Vector2(20, 26)
		s.custom_minimum_size = Vector2(240, 12)
		s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		s.mouse_filter = Control.MOUSE_FILTER_IGNORE
		btn.add_child(s)
		btn.pressed.connect(_on_combo.bind(i))
		action_bar.add_child(btn)


func _find_view(d: Dictionary) -> Control:
	var rows := [ai_reveal, hand_zone, table_zone]
	for row in rows:
		for v in row.get_children():
			if v.is_queued_for_deletion():
				continue   # queue_free 的旧视图帧末才移除，必须跳过
			if v.get_meta("die_ref", null) == d:
				return v
	return null


## ================= 日志 =================
func _log(text: String, color: Color = Color(0.85, 0.82, 0.78)) -> void:
	log_box.append_text("[color=#%s]%s\n[/color]" % [color.to_html(false), text])
	if log_box.get_line_count() > 60:
		log_box.clear()


## ================= 文字演出 =================
## 当前对手 persona 键：普通模式 = bust（stone/bronze/gold），无尽 = endless
func _persona() -> String:
	return "endless" if GameState.endless else cfg["bust"]


## 骰灵旁白节流：8 秒内不重复插播
func _narrate_ok() -> bool:
	var now := Time.get_ticks_msec()
	if now - last_narrate_ms < 8000:
		return false
	last_narrate_ms = now
	return true


## 对手台词气泡：头像右侧弹出，2.6 秒后淡出
func _say(text: String) -> void:
	if text.is_empty():
		return
	if bubble_node:
		bubble_node.queue_free()
		bubble_node = null
	_log("%s：「%s」" % [ai_short, text], Color("b8a888"))
	var bubble := Panel.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("f7ecd2")
	sb.border_color = Color("5a4632")
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(4)
	bubble.add_theme_stylebox_override("panel", sb)
	bubble.size = Vector2(190, 42)
	# 紧贴对手头像右侧、垂直居中，尾巴从左缘指向头像
	var r: Rect2 = ai_bust.get_global_rect()
	bubble.position = Vector2(
		minf(r.position.x + r.size.x + 6.0, 640.0 - 196.0),
		maxf(4.0, r.position.y + r.size.y * 0.5 - 21.0))
	bubble.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var lbl := _mk_label(text, 8, Color("3a2c1c"))
	lbl.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	lbl.position = Vector2(8, 3)
	lbl.size = Vector2(174, 36)
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bubble.add_child(lbl)
	# 左缘小尾巴：菱形骑在左边框上，指向头像
	var tail := ColorRect.new()
	tail.color = Color("5a4632")
	tail.size = Vector2(8, 8)
	tail.rotation_degrees = 45.0
	tail.position = Vector2(-4, 17)
	tail.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bubble.add_child(tail)
	add_child(bubble)
	bubble_node = bubble
	bubble.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(bubble, "modulate:a", 1.0, 0.15)
	tw.tween_interval(2.6)
	tw.tween_property(bubble, "modulate:a", 0.0, 0.4)
	tw.tween_callback(bubble.queue_free)


## ================= 成就 =================
## 用持久化统计 + 局内实时统计检查成就，新解锁弹顶部金色横幅
func _check_achievements() -> void:
	var live := {"turns": stat_turns, "damage": stat_damage, "combos": stat_combos}
	var fresh: Array = Achievements.check(GameState.snapshot(live))
	for id in fresh:
		_show_ach_toast(id)


## 成就解锁提示：顶部居中金边横幅，纵向堆叠，2.5 秒后淡出
func _show_ach_toast(id: String) -> void:
	var def := {}
	for d in Achievements.DEFS:
		if d["id"] == id:
			def = d
			break
	if def.is_empty():
		return
	_log("★ 成就达成：%s" % def["name"], Color("d8aa3c"))
	var strip := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.12, 0.09, 0.05, 0.9)
	sb.border_color = Color("d8aa3c")
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(3)
	sb.content_margin_left = 12
	sb.content_margin_right = 12
	sb.content_margin_top = 3
	sb.content_margin_bottom = 3
	strip.add_theme_stylebox_override("panel", sb)
	var lbl := Label.new()
	lbl.text = "★ 成就达成：%s" % def["name"]
	lbl.add_theme_font_size_override("font_size", 10)
	lbl.add_theme_color_override("font_color", Color("ffd700"))
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strip.add_child(lbl)
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(strip)
	strip.reset_size()
	strip.position = Vector2((640 - strip.size.x) / 2.0, 6 + ach_toast_count * 24)
	ach_toast_count += 1
	strip.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(strip, "modulate:a", 1.0, 0.25)
	tw.tween_interval(2.3)
	tw.tween_property(strip, "modulate:a", 0.0, 0.4)
	tw.tween_callback(func():
		ach_toast_count -= 1
		strip.queue_free())


## 骰灵旁白：屏幕下方居中插播一条金色横幅文字
func _narrate(text: String) -> void:
	if text.is_empty():
		return
	_log("【骰灵】%s" % text, Color("c9b070"))
	if narrate_node:
		narrate_node.queue_free()
		narrate_node = null
	var strip := ColorRect.new()
	strip.color = Color(0.05, 0.03, 0.02, 0.66)
	strip.size = Vector2(640, 22)
	strip.position = Vector2(0, 306)
	strip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var lbl := _mk_label(text, 10, Color("f2c14e"))
	lbl.custom_minimum_size = Vector2(640, 22)
	lbl.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	lbl.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	lbl.mouse_filter = Control.MOUSE_FILTER_IGNORE
	strip.add_child(lbl)
	add_child(strip)
	narrate_node = strip
	strip.modulate.a = 0.0
	var tw := create_tween()
	tw.tween_property(strip, "modulate:a", 1.0, 0.25)
	tw.tween_interval(1.6)
	tw.tween_property(strip, "modulate:a", 0.0, 0.4)
	tw.tween_callback(strip.queue_free)


## 残血/危局演出（各自整局只触发一次）
func _flavor() -> void:
	if GameState.endless:
		var la: int = -ai["hp"]
		var lp: int = -player["hp"]
		if not said_ai_low and la - lp >= 15:   # 影主净损明显更多
			said_ai_low = true
			_say(BattleLines.line(_persona(), "low"))
		if not said_p_low and lp >= 20:
			said_p_low = true
			_narrate(BattleLines.narrator("player_low"))
	else:
		if not said_ai_low and ai["hp"] <= ai["max_hp"] * 0.25:
			said_ai_low = true
			_say(BattleLines.line(_persona(), "low"))
		if not said_p_low and player["hp"] <= player["max_hp"] * 0.25:
			said_p_low = true
			_narrate(BattleLines.narrator("player_low"))


## ================= 无尽模式 · 优势易主检测 =================
func _check_lead() -> void:
	var la: int = -ai["hp"]      # AI 净损失
	var lp: int = -player["hp"]  # 玩家净损失（少者占优）
	var leader := "tie"
	if lp < la:
		leader = "player"
	elif la < lp:
		leader = "ai"
	if last_leader != "tie" and leader != "tie" and leader != last_leader:
		if leader == "player":
			_log("领先易主！你反超了影主！", Color("f2c14e"))
			_spawn_banner("purple", "领先易主！", "你反超了影主")
		else:
			_log("领先易主！影主反超了你！", Color("b98fe0"))
			_spawn_banner("purple", "领先易主！", "影主反超了你")
	last_leader = leader


## ================= 胜负 =================
func _check_end() -> bool:
	if over:
		return true
	_flavor()   # 残血/危局文字演出（各自只触发一次）
	if GameState.endless:   # 无尽模式永不结算，但检测优势易主
		_check_lead()
		return false
	if ai["hp"] <= 0:
		over = true
		GameState.add_win()
		GameState.record_defeat(cfg["bust"])   # 成就：击败对手
		_check_achievements()
		_show_result(true)
		return true
	if player["hp"] <= 0:
		over = true
		GameState.add_lose()
		_show_result(false)
		return true
	return false


func _show_result(win: bool) -> void:
	if win:
		AudioMgr.play("win")
	else:
		AudioMgr.play("lose")
	# 胜负文字演出：对手感言 + 骰灵总结
	var res_line := BattleLines.line(_persona(), "win" if win else "lose")
	_say(res_line)
	_log("%s：「%s」" % [ai_short, res_line], Color("b8a888"))
	_narrate(BattleLines.narrator("win" if win else "lose"))
	await get_tree().create_timer(0.6).timeout
	var dim := _dim_layer()
	var panel := _popup_panel(340, 200)
	dim.add_child(panel)
	var title := _mk_label("胜 利 ！" if win else "失 败 ……", 24,
		Color("8b2e22") if win else Color("555555"))
	title.position = Vector2(120, 20)
	panel.add_child(title)
	var body_text := ""
	if win:
		body_text = "你击败了 %s！\n当前总胜场：%d" % [cfg["name"], GameState.wins]
	else:
		body_text = "%s 笑着收走了骰子。\n再研究一下组合策略吧！" % cfg["name"]
	var body := _mk_label(body_text, 11, Color("5a4632"))
	body.position = Vector2(60, 70)
	body.custom_minimum_size = Vector2(220, 50)
	body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	panel.add_child(body)
	var again := Button.new()
	again.text = "再来一局"
	again.position = Vector2(50, 150)
	again.custom_minimum_size = Vector2(110, 30)
	again.pressed.connect(func():
		get_tree().reload_current_scene())
	panel.add_child(again)
	var back := Button.new()
	back.text = "返回选择"
	back.position = Vector2(180, 150)
	back.custom_minimum_size = Vector2(110, 30)
	back.pressed.connect(func():
		GameState.setup_page = 1   # 直达选骰页，改骰组再战
		get_tree().change_scene_to_file("res://scenes/main/setup_screen.tscn"))
	panel.add_child(back)


## ================= 通用 UI 工具 =================
func _dim_layer() -> ColorRect:
	var dim := ColorRect.new()
	dim.color = Color(0, 0, 0, 0.6)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(dim)
	return dim


func _popup_panel(w: float, h: float) -> TextureRect:
	var panel := TextureRect.new()
	panel.texture = load("res://assets/textures/panel_parchment_380x300.png")
	panel.ignore_texture_size = true
	panel.stretch_mode = TextureRect.STRETCH_SCALE
	panel.custom_minimum_size = Vector2(w, h)
	panel.size = Vector2(w, h)
	panel.position = Vector2((640 - w) / 2.0, (360 - h) / 2.0)
	return panel


func _mk_label(text: String, size: int, color: Color) -> Label:
	var lbl := Label.new()
	lbl.text = text
	lbl.add_theme_font_size_override("font_size", size)
	lbl.add_theme_color_override("font_color", color)
	return lbl


func _on_rule() -> void:
	AudioMgr.play("click")
	if paused:
		return
	if rule_popup == null:   # 与标题页共用图文版规则弹窗
		rule_popup = RulePopup.make()
		add_child(rule_popup)
	rule_popup.visible = true


## ================= 暂停菜单 =================
func _on_pause() -> void:
	if over or paused:
		return
	AudioMgr.play("click")
	paused = true
	var dim := _dim_layer()
	var panel := _popup_panel(320, 170)
	dim.add_child(panel)
	var title := _mk_label("暂 停", 16, Color("8b2e22"))
	title.position = Vector2(135, 14)
	panel.add_child(title)
	var resume := Button.new()
	resume.text = "继续对局"
	resume.position = Vector2(45, 105)
	resume.custom_minimum_size = Vector2(110, 32)
	resume.pressed.connect(func():
		AudioMgr.play("click")
		paused = false
		dim.queue_free())
	panel.add_child(resume)
	var quit := Button.new()
	quit.text = "结束挑战" if GameState.endless else "回到主页面"
	quit.position = Vector2(165, 105)
	quit.custom_minimum_size = Vector2(110, 32)
	quit.pressed.connect(func():
		AudioMgr.play("click")
		paused = false
		dim.queue_free()
		if GameState.endless:
			_show_endless_result()
		else:
			get_tree().change_scene_to_file("res://scenes/main/title_screen.tscn"))
	panel.add_child(quit)


## ================= 无尽模式 · 结束挑战结算 =================
func _show_endless_result() -> void:
	var stats := {"damage": stat_damage, "combos": stat_combos, "turns": stat_turns}
	var records: Array = GameState.submit_endless(stats)
	var best: Dictionary = GameState.endless_best
	await get_tree().create_timer(0.3).timeout
	var dim := _dim_layer()
	var panel := _popup_panel(360, 230)
	dim.add_child(panel)
	var title := _mk_label("挑战结束", 20, Color("8b2e22"))
	title.position = Vector2(138, 12)
	panel.add_child(title)
	var rows := [
		["累计伤害", stats["damage"], best["damage"]],
		["发动组合", stats["combos"], best["combos"]],
		["进行回合", stats["turns"], best["turns"]],
	]
	var keys := ["damage", "combos", "turns"]
	var y := 46.0
	var idx := 0
	for r in rows:
		var is_new: bool = records.has(keys[idx])
		var rec_txt: String = "　★ 新纪录！" if is_new else "（最高 %d）" % r[2]
		var line := _mk_label("%s：%d%s" % [r[0], r[1], rec_txt], 11,
			Color("d8aa3c") if is_new else Color("5a4632"))
		line.position = Vector2(60, y)
		panel.add_child(line)
		y += 26.0
		idx += 1
	# 终局优势对比（净损少者占优）
	var la: int = -ai["hp"]
	var lp: int = -player["hp"]
	var adv_txt := "平分秋色"
	var adv_col := Color("5a4632")
	if la > lp:
		adv_txt = "你占优（领先 %d 点）" % (la - lp)
		adv_col = Color("d8aa3c")
	elif lp > la:
		adv_txt = "影主占优（领先 %d 点）" % (lp - la)
		adv_col = Color("b98fe0")
	var adv := _mk_label("终局优势：%s" % adv_txt, 11, adv_col)
	adv.position = Vector2(60, y)
	panel.add_child(adv)
	var again := Button.new()
	again.text = "再来一局"
	again.position = Vector2(50, 178)
	again.custom_minimum_size = Vector2(120, 32)
	again.pressed.connect(func():
		AudioMgr.play("click")
		get_tree().reload_current_scene())
	panel.add_child(again)
	var home := Button.new()
	home.text = "回标题页"
	home.position = Vector2(190, 178)
	home.custom_minimum_size = Vector2(120, 32)
	home.pressed.connect(func():
		AudioMgr.play("click")
		get_tree().change_scene_to_file("res://scenes/main/title_screen.tscn"))
	panel.add_child(home)
