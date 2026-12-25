## 先手概率蒙特卡洛验证：复用游戏内 ComboEngine.roll_die 真实路径
## 运行：Godot --headless --path . -s tests/initiative_sim.gd
extends SceneTree

const N := 200000

func _init() -> void:
	randomize()
	var pw := 0
	var aw := 0
	var max_rerolls := 0
	var reroll_rounds := 0
	for i in N:
		var pd := {"kind": "num", "value": 0}
		var ad := {"kind": "num", "value": 0}
		var rounds := 0
		while true:
			ComboEngine.roll_die(pd)   # 与 battle_screen._start_initiative 完全一致
			ComboEngine.roll_die(ad)
			rounds += 1
			if pd["value"] != ad["value"]:
				break
		if pd["value"] > ad["value"]:
			pw += 1
		else:
			aw += 1
		reroll_rounds += rounds
		max_rerolls = maxi(max_rerolls, rounds)
	print("样本数: %d" % N)
	print("玩家先手: %d (%.2f%%)" % [pw, 100.0 * pw / N])
	print("对手先手: %d (%.2f%%)" % [aw, 100.0 * aw / N])
	print("平均判定轮数: %.3f（理论 1.2）最高 %d 轮" % [reroll_rounds / float(N), max_rerolls])
	print("单次掷骰分布检查（对称性）: 上面两值之差 %.3f%% 在 ±0.3%% 内即正常随机涨落" % [absf(100.0 * pw / N - 50.0)])
	quit()
