## 成就系统：12 枚精选成就（四类），条件为数据化的"统计项 ≥ 阈值"
## 解锁状态由 GameState.unlocked 持久化；check() 返回本次新解锁的 id 数组
extends RefCounted
class_name Achievements

## 成就定义（纯数据条件，const 兼容）：
## stat = snapshot 键；key = defeats 子键（仅对手类）；min = 解锁阈值
const DEFS := [
	{"id": "first_win", "name": "初来乍到", "cat": "生涯", "desc": "赢下第一场对局",
		"stat": "wins", "min": 1},
	{"id": "wins_10", "name": "崭露头角", "cat": "生涯", "desc": "累计胜场达到 10",
		"stat": "wins", "min": 10},
	{"id": "wins_30", "name": "赌坊常客", "cat": "生涯", "desc": "累计胜场达到 30",
		"stat": "wins", "min": 30},
	{"id": "streak_3", "name": "三连胜", "cat": "生涯", "desc": "最高连胜达到 3",
		"stat": "best_streak", "min": 3},
	{"id": "streak_5", "name": "势不可挡", "cat": "生涯", "desc": "最高连胜达到 5",
		"stat": "best_streak", "min": 5},
	{"id": "combos_15", "name": "组合大师", "cat": "战斗", "desc": "无尽模式单局发动 15 次组合",
		"stat": "combos", "min": 15},
	{"id": "max_hit_30", "name": "一击入魂", "cat": "战斗", "desc": "单次组合伤害达到 30",
		"stat": "max_combo_dmg", "min": 30},
	{"id": "beat_stone", "name": "新手终结者", "cat": "对手", "desc": "击败新手·阿布",
		"stat": "defeats", "key": "stone", "min": 1},
	{"id": "beat_bronze", "name": "老手克星", "cat": "对手", "desc": "击败老手·薇拉",
		"stat": "defeats", "key": "bronze", "min": 1},
	{"id": "beat_gold", "name": "赌王陨落", "cat": "对手", "desc": "击败赌王·福尔摩沙",
		"stat": "defeats", "key": "gold", "min": 1},
	{"id": "endless_10", "name": "无尽行者", "cat": "无尽", "desc": "无尽模式单次挑战坚持 10 回合",
		"stat": "turns", "min": 10},
	{"id": "endless_dmg", "name": "伤害大师", "cat": "无尽", "desc": "无尽模式累计伤害达到 500",
		"stat": "damage", "min": 500},
]


## 单条成就条件判定
static func _met(def: Dictionary, stats: Dictionary) -> bool:
	var v: int
	if def["stat"] == "defeats":
		v = int(stats["defeats"].get(def["key"], 0))
	else:
		v = int(stats.get(def["stat"], 0))
	return v >= int(def["min"])


## 检查所有未解锁成就，返回本次新解锁的 id 数组（GameState 持久化解锁状态）
static func check(stats: Dictionary) -> Array:
	var fresh: Array = []
	for def in DEFS:
		var id: String = def["id"]
		if GameState.unlocked.has(id):
			continue
		if _met(def, stats):
			GameState.unlock_achievement(id)
			fresh.append(id)
	if not fresh.is_empty():
		GameState._save()
	return fresh


## 已解锁数量（标题页按钮 n/12）
static func unlocked_count() -> int:
	return GameState.unlocked.size()
