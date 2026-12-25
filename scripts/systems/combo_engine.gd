## 组合枚举与结算规则（与网页版完全一致 + 锁链师特殊处理）
extends RefCounted
class_name ComboEngine


## 当前骰面信息：数字骰 → {type:"num", value}，角色骰 → faces[face_idx]
static func cur_face(d: Dictionary) -> Dictionary:
	if d.get("kind") == "num":
		return {"type": "num", "value": d.get("value", 1)}
	return d["faces"][d["face_idx"]]


## 枚举一组骰子的全部合法组合
## attack: 角色面 x 数字骰（两颗数字骰可相加）→ dmg = floor(mult * sum)
## skill : 武器面单独使用（攻击/护盾/治疗固定值）
static func enumerate_combos(dice: Array) -> Array:
	var chars: Array = []
	var nums: Array = []
	var weapons: Array = []
	for d in dice:
		if d.get("used", false):
			continue
		var f := cur_face(d)
		match f.type:
			"char":
				chars.append(d)
			"num":
				nums.append(d)
			"weapon":
				weapons.append(d)
	var combos: Array = []
	for c in chars:
		for n in nums:
			combos.append({"kind": "attack", "dice": [c, n],
				"dmg": int(floor(c["mult"] * n["value"])),
				"label": "%s%s +%d" % [c["name"], DiceDefs.mult_text(c["mult"]), n["value"]]})
		if nums.size() == 2:
			combos.append({"kind": "attack", "dice": [c, nums[0], nums[1]],
				"dmg": int(floor(c["mult"] * (nums[0]["value"] + nums[1]["value"]))),
				"label": "%s%s +%d+%d" % [c["name"], DiceDefs.mult_text(c["mult"]), nums[0]["value"], nums[1]["value"]]})
	for w in weapons:
		combos.append({"kind": "skill", "dice": [w], "effect": w["weapon"], "label": w["name"]})
	return combos


static func dmg_of(c: Dictionary) -> int:
	if c["kind"] == "attack":
		return c["dmg"]
	return c["effect"]["v"]


## 伤害结算：护盾优先抵挡
## 返回 {"to_shield": int, "to_hp": int}
static func apply_damage(target: Dictionary, dmg: int) -> Dictionary:
	var to_hp := dmg
	var to_shield := 0
	if target.get("shield", 0) > 0:
		to_shield = mini(target["shield"], dmg)
		target["shield"] -= to_shield
		to_hp = dmg - to_shield
	if target.get("endless", false):   # 无尽模式：HP 从 0 起步只减不判负（负值=净损失）
		target["hp"] = mini(0, target["hp"] - to_hp)
	else:
		target["hp"] = maxi(0, target["hp"] - to_hp)
	return {"to_shield": to_shield, "to_hp": to_hp}


## 结算一个组合，修改双方状态。
## 返回事件字典供演出层使用：
## {"type":"attack"/"shield"/"heal", "amount":int, "dice":Array, "chain_rerolled":bool}
static func execute_combo(combo: Dictionary, self_side: Dictionary, enemy_side: Dictionary) -> Dictionary:
	var ev := {"dice": combo["dice"], "chain_rerolled": false}
	if combo["kind"] == "attack":
		var res := apply_damage(enemy_side, combo["dmg"])
		ev["type"] = "attack"
		ev["amount"] = combo["dmg"]
		ev["to_shield"] = res["to_shield"]
		ev["to_hp"] = res["to_hp"]
	else:
		var e: Dictionary = combo["effect"]
		ev["type"] = e["type"]
		match e["type"]:
			"attack":
				var res := apply_damage(enemy_side, e["v"])
				ev["amount"] = e["v"]
				ev["to_shield"] = res["to_shield"]
				ev["to_hp"] = res["to_hp"]
			"shield":
				self_side["shield"] += e["v"]
				ev["amount"] = e["v"]
			"heal":
				var h: int = mini(e["v"], self_side["max_hp"] - self_side["hp"])
				self_side["hp"] += h
				ev["amount"] = h
	# 骰子消耗；锁链师攻击命中后免费重掷一次（每回合每颗一次）
	for d in combo["dice"]:
		var is_attack: bool = combo["kind"] == "attack" or combo["effect"].get("type") == "attack"
		if d.get("special") == "chain" and is_attack and not d.get("chain_used", false):
			d["chain_used"] = true
			d["face_idx"] = randi() % d["faces"].size()
			ev["chain_rerolled"] = true
		else:
			d["used"] = true
	return ev


## 回合开始重置骰子
static func reset_side_dice(side: Dictionary) -> void:
	for d in side["dice"]:
		d["used"] = false
		d["zone"] = "hand"
		d["chain_used"] = false


## 重掷一颗骰子
static func roll_die(d: Dictionary) -> void:
	if d["kind"] == "num":
		d["value"] = randi_range(1, 6)
	else:
		d["face_idx"] = randi() % d["faces"].size()
