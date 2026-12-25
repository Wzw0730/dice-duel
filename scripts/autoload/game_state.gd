## 全局状态 autoload：选骰/难度/胜场持久化 + 骰子实例构造
extends Node

var picked: Array = []          # 已选骰子 id（3 颗）
var diff_index: int = -1        # 所选难度
var wins: int = 0               # 总胜场
var win_streak: int = 0         # 当前连胜（失败归零）
var best_streak: int = 0        # 历史最高连胜
var defeats := {"stone": 0, "bronze": 0, "gold": 0}  # 各对手击败次数（按 bust 键）
var max_combo_dmg: int = 0      # 历史最大单次组合伤害
var unlocked := {}              # 已解锁成就 id → true（成就系统持久化）
var setup_page: int = 0         # setup_screen 初始页：0 对手页 / 1 骰子页
var endless: bool = false       # 无尽模式：双方 HP 无限，刷分纪录
var endless_best := {"damage": 0, "combos": 0, "turns": 0}  # 历史最高纪录
var window_mode: int = 0        # 窗口模式：0 标准 720p / 1 高清 1080p / 2 全屏
var muted := false              # 静音开关：true 时所有音效静默

const SAVE_PATH := "user://dice_duel_save.cfg"
const WINDOW_SIZES := [Vector2i(1280, 720), Vector2i(1920, 1080)]


func _ready() -> void:
	randomize()
	_load()
	apply_window_mode()


func set_window_mode(m: int) -> void:
	window_mode = clampi(m, 0, 2)
	_save()
	apply_window_mode()


## 静音开关：持久化并同步 AudioMgr
func set_muted(on: bool) -> void:
	muted = on
	_save()
	AudioMgr.set_muted(on)


## 应用窗口模式：整数倍窗口居中显示（像素风保持锐利）/ 无边框全屏
func apply_window_mode() -> void:
	var win := get_window()
	if win == null:
		return
	if window_mode == 2:
		win.mode = Window.MODE_FULLSCREEN
		return
	win.mode = Window.MODE_WINDOWED
	var size: Vector2i = WINDOW_SIZES[clampi(window_mode, 0, WINDOW_SIZES.size() - 1)]
	win.size = size
	var screen := DisplayServer.screen_get_usable_rect(win.current_screen)
	win.position = screen.position + (screen.size - size) / 2


func get_diff() -> Dictionary:
	var d: Dictionary = DiceDefs.DIFFS[diff_index] if (diff_index >= 0 and diff_index < DiceDefs.DIFFS.size()) else DiceDefs.DIFFS[0]
	if endless:   # 无尽模式：借中等骰组但换专属身份
		d = d.duplicate()
		d["name"] = "无尽 · 影主"
		d["bust"] = "endless"
	return d


func add_win() -> void:
	wins += 1
	win_streak += 1
	best_streak = maxi(best_streak, win_streak)
	_save()


## 失败结算：当前连胜归零
func add_lose() -> void:
	win_streak = 0
	_save()


## 记录击败对手（普通模式胜利时按 bust 键）
func record_defeat(bust: String) -> void:
	if defeats.has(bust):
		defeats[bust] = int(defeats[bust]) + 1
		_save()


## 记录历史最大单次组合伤害（玩家侧）
func record_max_hit(dmg: int) -> void:
	if dmg > max_combo_dmg:
		max_combo_dmg = dmg
		_save()


## 解锁成就（Achievements.check 调用）
func unlock_achievement(id: String) -> void:
	unlocked[id] = true


## 合并持久化统计与对局实时统计，供成就检查
func snapshot(live := {}) -> Dictionary:
	return {
		"wins": wins,
		"best_streak": best_streak,
		"defeats": defeats,
		"max_combo_dmg": max_combo_dmg,
		"turns": int(live.get("turns", 0)),
		"damage": int(live.get("damage", 0)),
		"combos": int(live.get("combos", 0)),
	}


## 无尽模式结算：三项统计各自对比历史最高，返回破纪录项名列表
func submit_endless(stats: Dictionary) -> Array:
	var new_records: Array = []
	for key in ["damage", "combos", "turns"]:
		var v: int = int(stats.get(key, 0))
		if v > int(endless_best[key]):
			endless_best[key] = v
			new_records.append(key)
	if not new_records.is_empty():
		_save()
	return new_records


func _save() -> void:
	var cf := ConfigFile.new()
	cf.set_value("stats", "wins", wins)
	cf.set_value("stats", "win_streak", win_streak)
	cf.set_value("stats", "best_streak", best_streak)
	cf.set_value("stats", "defeats", defeats)
	cf.set_value("stats", "max_combo_dmg", max_combo_dmg)
	cf.set_value("achievements", "unlocked", unlocked.keys())
	cf.set_value("endless", "best", endless_best)
	cf.set_value("window", "mode", window_mode)
	cf.set_value("audio", "muted", muted)
	cf.save(SAVE_PATH)


func _load() -> void:
	var cf := ConfigFile.new()
	if cf.load(SAVE_PATH) == OK:
		wins = int(cf.get_value("stats", "wins", 0))
		win_streak = int(cf.get_value("stats", "win_streak", 0))
		best_streak = int(cf.get_value("stats", "best_streak", 0))
		var df: Dictionary = cf.get_value("stats", "defeats", {})
		for key in defeats:
			defeats[key] = int(df.get(key, 0))
		max_combo_dmg = int(cf.get_value("stats", "max_combo_dmg", 0))
		for id in cf.get_value("achievements", "unlocked", []):
			unlocked[id] = true
		var b: Dictionary = cf.get_value("endless", "best", {})
		for key in endless_best:
			endless_best[key] = int(b.get(key, 0))
		window_mode = clampi(int(cf.get_value("window", "mode", 0)), 0, 2)
		muted = bool(cf.get_value("audio", "muted", false))


## ---- 骰子实例构造 ----

## 角色骰：faces 数组随机洗牌（char/weapon/blank）
func build_char_dice(def: Dictionary) -> Dictionary:
	var faces: Array = []
	for i in def["n_char"]:
		faces.append({"type": "char"})
	for i in def["n_weapon"]:
		faces.append({"type": "weapon"})
	for i in def["n_blank"]:
		faces.append({"type": "blank"})
	faces.shuffle()
	var d := {
		"kind": "char", "name": def["name"], "color": def["color"],
		"face": def.get("id", "char"), "mult": def["mult"], "weapon": def["weapon"],
		"special": def.get("special", ""),
		"faces": faces, "face_idx": 0, "value": 0,
		"zone": "hand", "used": false, "chain_used": false,
	}
	return d


func build_num_die() -> Dictionary:
	return {"kind": "num", "name": "数字骰", "face_idx": 0, "value": 1,
		"zone": "hand", "used": false, "color": "white"}


## 构造一方（玩家或 AI）：3 颗角色骰 + 2 颗数字骰
## def_dice 为空 → 用 picked；hp 覆盖血量（双方同档）
func make_side(def_dice: Array, hp: int) -> Dictionary:
	var dice: Array = []
	for def in def_dice:
		dice.append(build_char_dice(def))
	dice.append(build_num_die())
	dice.append(build_num_die())
	return {"hp": hp, "max_hp": hp, "shield": 0, "dice": dice}


func make_player_side(hp: int) -> Dictionary:
	var defs: Array = []
	for pid in picked:
		for def in DiceDefs.PLAYER_POOL:
			if def["id"] == pid:
				defs.append(def)
				break
	return make_side(defs, hp)


func make_ai_side(diff: Dictionary) -> Dictionary:
	return make_side(diff["dice"], diff["hp"])
