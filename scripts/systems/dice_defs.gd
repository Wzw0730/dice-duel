## 骰子定义与静态数据（与网页版数值一致 + 新增 3 颗机制骰）
extends RefCounted
class_name DiceDefs

const WEAPON_CN := {"attack": "攻击", "shield": "护盾", "heal": "治疗"}
const ROUNDS_PER_TURN := 3
const PLAYER_MAX_HP := 50

## 玩家骰池（6 经典 + 3 机制骰 + 3 新角色骰）
const PLAYER_POOL := [
	{"id": "drago", "name": "小火龙", "color": "red", "mult": 2.0, "weapon": {"type": "attack", "v": 6},
		"n_char": 2, "n_weapon": 2, "n_blank": 2, "stars": 4, "price": 15},
	{"id": "sword", "name": "剑士", "color": "red", "mult": 1.0, "weapon": {"type": "attack", "v": 9},
		"n_char": 3, "n_weapon": 3, "n_blank": 0, "stars": 5, "price": 25},
	{"id": "knight", "name": "骑士", "color": "blue", "mult": 1.0, "weapon": {"type": "shield", "v": 6},
		"n_char": 3, "n_weapon": 2, "n_blank": 1, "stars": 3, "price": 12},
	{"id": "sister", "name": "修女", "color": "yellow", "mult": 1.0, "weapon": {"type": "heal", "v": 6},
		"n_char": 3, "n_weapon": 2, "n_blank": 1, "stars": 3, "price": 12},
	{"id": "gambler", "name": "赌徒", "color": "red", "mult": 1.5, "weapon": {"type": "attack", "v": 4},
		"n_char": 3, "n_weapon": 2, "n_blank": 1, "stars": 4, "price": 18},
	{"id": "lucky", "name": "幸运星", "color": "yellow", "mult": 2.0, "weapon": {"type": "heal", "v": 4},
		"n_char": 2, "n_weapon": 2, "n_blank": 2, "stars": 4, "price": 20},
	# ---- 机制骰（新增）----
	{"id": "guard", "name": "盾卫", "color": "blue", "mult": 1.5, "weapon": {"type": "shield", "v": 5},
		"n_char": 2, "n_weapon": 3, "n_blank": 1, "stars": 3, "price": 16},
	{"id": "greedy", "name": "守财奴", "color": "purple", "mult": 3.0, "weapon": {"type": "attack", "v": 2},
		"n_char": 1, "n_weapon": 3, "n_blank": 2, "stars": 5, "price": 28},
	{"id": "chain", "name": "锁链师", "color": "green", "mult": 1.0, "weapon": {"type": "attack", "v": 5},
		"n_char": 3, "n_weapon": 2, "n_blank": 1, "stars": 4, "price": 20, "special": "chain"},
	# ---- 新角色骰 ----
	{"id": "berserk", "name": "狂战士", "color": "red", "mult": 2.5, "weapon": {"type": "attack", "v": 4},
		"n_char": 2, "n_weapon": 3, "n_blank": 1, "stars": 4, "price": 22},
	{"id": "aegis", "name": "圣盾使", "color": "blue", "mult": 2.0, "weapon": {"type": "shield", "v": 3},
		"n_char": 2, "n_weapon": 3, "n_blank": 1, "stars": 4, "price": 20},
	{"id": "neko", "name": "猫妖", "color": "yellow", "mult": 1.5, "weapon": {"type": "heal", "v": 5},
		"n_char": 3, "n_weapon": 2, "n_blank": 1, "stars": 3, "price": 15},
]

## 难度对手（血量三档：50/75/100，玩家同档）
const DIFFS := [
	{"key": "easy", "name": "新手 · 阿布", "hp": 50, "bust": "stone",
		"desc": "血量 50 · 骰子偏弱，出招随性",
		"dice": [
			{"id": "bird", "name": "呆呆鸟", "color": "red", "mult": 1.0, "weapon": {"type": "attack", "v": 4},
				"n_char": 2, "n_weapon": 2, "n_blank": 2},
			{"id": "shield_s", "name": "小盾牌", "color": "blue", "mult": 1.0, "weapon": {"type": "shield", "v": 4},
				"n_char": 2, "n_weapon": 2, "n_blank": 2},
			{"id": "sprout", "name": "奶苗", "color": "yellow", "mult": 1.0, "weapon": {"type": "heal", "v": 4},
				"n_char": 2, "n_weapon": 2, "n_blank": 2},
		],
		"threshold": 0, "hurt_ratio": 0.35},
	{"key": "normal", "name": "老手 · 薇拉", "hp": 75, "bust": "bronze",
		"desc": "血量 75 · 标准骰组，会重投取舍",
		"dice": [
			{"id": "mane", "name": "红鬃", "color": "red", "mult": 1.5, "weapon": {"type": "attack", "v": 6},
				"n_char": 3, "n_weapon": 2, "n_blank": 1},
			{"id": "wall", "name": "铁壁", "color": "blue", "mult": 1.0, "weapon": {"type": "shield", "v": 6},
				"n_char": 3, "n_weapon": 2, "n_blank": 1},
			{"id": "dove", "name": "白鸽", "color": "yellow", "mult": 1.0, "weapon": {"type": "heal", "v": 6},
				"n_char": 3, "n_weapon": 2, "n_blank": 1},
		],
		"threshold": 7, "hurt_ratio": 0.45},
	{"key": "hard", "name": "赌王 · 福尔摩沙", "hp": 100, "bust": "gold",
		"desc": "血量 100 · 无空白面强骰，计算精准",
		"dice": [
			{"id": "burst", "name": "爆炎", "color": "red", "mult": 2.0, "weapon": {"type": "attack", "v": 6},
				"n_char": 2, "n_weapon": 4, "n_blank": 0},
			{"id": "scales", "name": "龙鳞", "color": "blue", "mult": 1.5, "weapon": {"type": "shield", "v": 8},
				"n_char": 3, "n_weapon": 3, "n_blank": 0},
			{"id": "fortune", "name": "福运", "color": "yellow", "mult": 2.0, "weapon": {"type": "heal", "v": 6},
				"n_char": 2, "n_weapon": 3, "n_blank": 1},
		],
		"threshold": 9, "hurt_ratio": 0.5},
]

const COLOR_HEX := {
	"red": Color("c0392b"), "blue": Color("3b7dd8"), "yellow": Color("e8a93e"),
	"purple": Color("7a429e"), "green": Color("4e9650"),
}


## 倍率纹理后缀：2.0→"2"，1.5→"1_5"
static func mult_tag(mult: float) -> String:
	var m := int(round(mult * 10))
	if m % 10 == 0:
		return str(m / 10)
	return "%d_%d" % [m / 10, m % 10]


## 倍率显示文本：×2 / ×1.5
static func mult_text(mult: float) -> String:
	var m := int(round(mult * 10))
	if m % 10 == 0:
		return "x%d" % (m / 10)
	return "x%d.%d" % [m / 10, m % 10]


## 角色骰面纹理路径（按角色 id 取专属徽记）
static func char_face_path(face_id: String) -> String:
	return "res://assets/textures/face_char_%s.png" % face_id
