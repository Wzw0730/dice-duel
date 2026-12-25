## 贪心策略 AI（与网页版 aiChoose 逻辑一致）
extends RefCounted
class_name AIGreedy


## 从 AI 当前可用骰子里挑一个要发动的组合；返回空字典表示"不发动"
## 优先级：残血治疗 > 斩杀 > 达阈值/最后机会的最大伤害 > 残血护盾 > 小额伤害
static func choose(ai_side: Dictionary, player_side: Dictionary, cfg: Dictionary, rolls_ai: int) -> Dictionary:
	var usable: Array = []
	for d in ai_side["dice"]:
		if not d.get("used", false):
			usable.append(d)
	var combos := ComboEngine.enumerate_combos(usable)
	if combos.is_empty():
		return {}
	var heals: Array = []
	var atks: Array = []
	var shields: Array = []
	for c in combos:
		if c["kind"] == "skill":
			match c["effect"]["type"]:
				"heal":
					if ai_side["hp"] + c["effect"]["v"] <= ai_side["max_hp"]:
						heals.append(c)
				"shield":
					shields.append(c)
				"attack":
					atks.append(c)
		else:
			atks.append(c)
	# 无尽模式（HP 从 0 起步）：净损落后 ≥6 点才算"危险"，否则照常进攻，避免无脑奶/盾
	var endless: bool = ai_side.get("endless", false)
	var behind: bool = endless and (-ai_side["hp"]) - (-player_side["hp"]) >= 6
	var crit: bool = behind if endless else ai_side["hp"] <= ai_side["max_hp"] * cfg["hurt_ratio"]
	var low: bool = behind if endless else ai_side["hp"] <= ai_side["max_hp"] * 0.7
	# 1) 血量危险 → 优先最大治疗
	if crit and not heals.is_empty():
		heals.sort_custom(func(a, b): return a["effect"]["v"] > b["effect"]["v"])
		return heals[0]
	# 2) 能斩杀 → 直接打
	for c in atks:
		if ComboEngine.dmg_of(c) >= player_side["hp"] + player_side.get("shield", 0):
			return c
	# 3) 最大伤害达到阈值，或投掷机会将尽
	atks.sort_custom(func(a, b): return ComboEngine.dmg_of(a) > ComboEngine.dmg_of(b))
	if not atks.is_empty():
		var best: Dictionary = atks[0]
		if ComboEngine.dmg_of(best) >= cfg["threshold"] or rolls_ai <= 1:
			return best
	# 4) 血量偏低且还有护盾可用
	if low and not shields.is_empty():
		shields.sort_custom(func(a, b): return a["effect"]["v"] > b["effect"]["v"])
		return shields[0]
	# 5) 有不错的伤害就打
	if not atks.is_empty() and ComboEngine.dmg_of(atks[0]) > 4:
		return atks[0]
	return {}


## 挑选值得重投的骰子：空白面、点数 ≤3 的数字骰
static func rerollable_dice(ai_side: Dictionary) -> Array:
	var out: Array = []
	for d in ai_side["dice"]:
		if d.get("used", false):
			continue
		var f := ComboEngine.cur_face(d)
		if f["type"] == "blank":
			out.append(d)
		elif d["kind"] == "num" and f["value"] <= 3:
			out.append(d)
	return out
