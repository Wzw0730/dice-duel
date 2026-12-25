## 成就系统单元验证：fabricated 统计触发解锁，打印结果（跑完还原存档）
extends Node

func _ready() -> void:
	# 清空成就状态，伪造生涯统计
	GameState.unlocked = {}
	GameState.wins = 0
	GameState.best_streak = 0
	var live := {"turns": 12, "damage": 520, "combos": 16}
	GameState.max_combo_dmg = 35
	GameState.defeats["stone"] = 1
	var fresh: Array = Achievements.check(GameState.snapshot(live))
	print("[ACH] 解锁 %d 枚：%s" % [fresh.size(), str(fresh)])
	# 期望：first_win? wins=0 否；streak 无；combos_15 ✓；max_hit_30 ✓；
	# beat_stone ✓；beat_bronze/gold ✗；endless_10 (turns 12) ✓；endless_dmg (520) ✓
	var expect := ["combos_15", "max_hit_30", "beat_stone", "endless_10", "endless_dmg"]
	fresh.sort()
	expect.sort()
	print("[ACH] %s" % ("与预期一致 PASS" if fresh == expect else "不一致 FAIL"))
	get_tree().quit()
